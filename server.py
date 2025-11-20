import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import requests
from urllib.parse import quote_plus

from flask import Flask, request, jsonify
from flask_cors import CORS

from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from nutrimind_agent.root_agent import root_agent

app = Flask(__name__)
CORS(app)

from dotenv import load_dotenv
load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASS = quote_plus(os.getenv("DB_PASSWORD", ""))
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "nutrimind_sessions")
BACKEND_API_URL = os.getenv("BACKEND_API_URL", "http://localhost:8081")

db_url = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
#print("Tentando conectar ao banco:", db_url)

# conecta no postgresql para armazenar sessões
session_service = DatabaseSessionService(db_url=db_url)

# runner é o motor do agente - o componente central que "liga os fios" e faz tudo funcionar
runner = Runner(
    # inicializa dando as três "peças" principais:
    agent=root_agent,
    session_service=session_service,
    app_name="nutrimind_app"
)
APP_NAME = "nutrimind_app"

def fetch_session_messages_from_backend(session_id: str, limit: int = 20, authorization: str | None = None):
    """
    busca as últimas mensagens da sessão no backend Java.
    """
    try:
        url = f"{BACKEND_API_URL}/api/chat/sessions/{session_id}/messages?size={limit}&page=0"
        headers = {"Accept": "application/json"}
        if authorization:
            headers["Authorization"] = authorization
        resp = requests.get(url, headers=headers, timeout=6)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 404:
            print("[INFO] Nenhum histórico encontrado para esta sessão (primeiro acesso).")
            return []
        else:
            print(f"[WARN] Erro ao buscar mensagens do backend: {resp.status_code} - {resp.text}")
            return []
    except requests.RequestException as e:
        print(f"[ERROR] Exceção ao buscar mensagens do backend: {e}")
        return []

# --- Rota da API ---
@app.route('/api/chat', methods=['POST'])
def chat_handler():
    """
    o frontend chama essa rota sempre que o usuário envia uma mensagem
    """
    data = request.get_json() #pega o json que o frontend enviou
    required_keys = ['userMessage', 'sessionId', 'userId', 'authorization', 'userName'] # verifica se o front enviou as chaves obrigatórias
    
    if not data or not all(key in data for key in required_keys):
        return jsonify({'error': f'As chaves {required_keys} são obrigatórias.'}), 400
    
    user_message = data['userMessage']
    session_id = data['sessionId']
    user_id = data['userId']
    authorization = data['authorization']
    user_name = data['userName']

    try:
        response_text = asyncio.run(
            handle_conversation_turn(user_message, user_id, session_id, authorization, user_name)
        )
        return jsonify({'reply': response_text}) # envia resposta final do agente para o frontend json
    except Exception as e:
        import traceback
        print(f"Ocorreu um erro crítico durante a execução do agente: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

async def handle_conversation_turn(user_message: str, user_id: str, session_id: str, authorization: str, user_name: str) -> str | None:
    # busca ou cria a sessão (o histórico do chat)
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id,
            state={"authorization": authorization, "user_id": user_id}
        )

    # busca histórico da sessão
    HISTORY_LIMIT = 6
    raw_backend_response = fetch_session_messages_from_backend(session_id=session_id, limit=HISTORY_LIMIT, authorization=authorization)

    # se a resposta for um dict e contiver a lista de mensagens
    if isinstance(raw_backend_response, dict) and "content" in raw_backend_response:
        backend_messages = raw_backend_response["content"]
    else:
        backend_messages = raw_backend_response  # se já for uma lista

    # formata para o prompt
    def format_message_for_prompt(msg):
        # senderType pode ser "USER" ou "ASSISTANT" 
        sender = str(msg.get('senderType', 'USER')).upper()
        label = "Usuário" if "USER" in sender else "Assistente"
        return f"{label}: {msg.get('content', '')}"
    
    # formata todo o histórico e texto
    conversation_history = "\n".join(format_message_for_prompt(m) for m in backend_messages[-HISTORY_LIMIT:]) if backend_messages else "(sem histórico)"

    # montar prompt para o agente
    prompt_for_agent = f"""
    - User ID: {user_id}
    - User Name: {user_name}
    - Session ID: {session_id}
    - Authorization: {authorization} 
    
    Contexto (histórico das últimas {HISTORY_LIMIT} mensagens):
    {conversation_history}

    Nova mensagem do usuário:
    "{user_message}"
    """

    # print(f"Recebido da Sessão: {session_id} | Usuário: {user_id}")
    # print(f"Enviando o seguinte prompt para o agente:\n{prompt_for_agent}")

    # esse texto é passado ao root_agent como tipo role=user
    content = types.Content(role='user', parts=[types.Part(text=prompt_for_agent)])
    final_response_text = "Desculpe, não consegui gerar uma resposta no momento."

    #print("Executando o Runner (aguardando eventos)...")

    # envia a nova mensagem do usuário para o runner
    # o agente pode gerar várias "respostas" ou "eventos" (ex: "estou pensando", "chamei uma ferramenta")
    # o loop async for processa cada um desses eventos
    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=content
    ):
        try:
            print(f"Evento recebido: Autor='{event.author}', Conteúdo='{getattr(event.content, 'parts', None)}'")
        except Exception:
            print("Evento recebido (impossível printar conteúdo)")

        if event.content and event.content.parts:
            if hasattr(event.content.parts[0], "text"):
                # a resposta conterá apenas o último pedaço de texto enviado pelo agente
                final_response_text = event.content.parts[0].text

                #print(f"Resposta de texto capturada: '{final_response_text}'")
            
    #print(f"RESPOSTA FINAL ENVIADA PARA O FRONTEND: '{final_response_text}'")
    return final_response_text

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)