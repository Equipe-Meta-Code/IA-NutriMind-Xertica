import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import json
import mimetypes

import asyncio
import requests
from urllib.parse import quote_plus

from flask import Flask, request, jsonify
from flask_cors import CORS

from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService, InMemorySessionService

from nutrimind_agent.root_agent import root_agent
from nutrimind_agent.specialists import image_analysis_agent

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

image_session_service = InMemorySessionService()
IMAGE_APP_NAME = "nutrimind_image_analysis"

async def initialize_image_session():
    """Cria a sessão de imagem durante a inicialização"""
    try:
        session = await image_session_service.create_session(
            app_name=IMAGE_APP_NAME,
            user_id="image_user",
            session_id="image_session"
        )
        print(f"[INFO] Sessão de imagem criada: {session}")
    except Exception as e:
        print(f"[WARN] Sessão de imagem já existe: {e}")

asyncio.run(initialize_image_session())

image_runner = Runner(
    agent=image_analysis_agent,
    session_service=image_session_service,
    app_name=IMAGE_APP_NAME
)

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

    # esse texto é passado ao root_agent como tipo role=user
    content = types.Content(role='user', parts=[types.Part(text=prompt_for_agent)])
    final_response_text = "Desculpe, não consegui gerar uma resposta no momento."

    # envia a nova mensagem do usuário para o runner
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
                final_response_text = event.content.parts[0].text
            
    return final_response_text

async def process_image_analysis(prompt_parts):
    """Processa análise de imagem usando o runner do ADK"""
    final_response_text = "Desculpe, não consegui analisar a imagem."
    
    temp_user_id = "image_user"
    temp_session_id = "image_session"
    
    try:
        session = await image_session_service.get_session(
            app_name=IMAGE_APP_NAME,
            user_id=temp_user_id,
            session_id=temp_session_id
        )
        if session is None:
            session = await image_session_service.create_session(
                app_name=IMAGE_APP_NAME,
                user_id=temp_user_id,
                session_id=temp_session_id
            )
            print(f"[INFO] Sessão de imagem criada: {temp_session_id}")
    except Exception as e:
        print(f"[ERROR] Erro ao acessar/criar sessão de imagem: {e}")
        return final_response_text

    content = types.Content(role='user', parts=prompt_parts)
    
    print("[INFO] Executando análise de imagem com o runner...")
    
    try:
        async for event in image_runner.run_async(
            user_id=temp_user_id,
            session_id=temp_session_id,
            new_message=content
        ):
            if event.content and event.content.parts:
                if hasattr(event.content.parts[0], "text"):
                    final_response_text = event.content.parts[0].text
                    print(f"[INFO] Resposta do ImageAnalysisAgent: {final_response_text}")
    except Exception as e:
        print(f"[ERROR] Erro durante a execução do runner de imagem: {e}")
        final_response_text = f"Erro durante a análise: {str(e)}"
    
    return final_response_text

@app.route('/api/analyze-image', methods=['POST'])
def analyze_image_handler():
    """
    O backend Spring Boot chama esta rota para analisar uma imagem.
    Recebe multipart/form-data com 'image', 'prompt' e agora 'image_url'.
    """
    print("[INFO] Rota /api/analyze-image recebida.")
    
    try:
        if 'image' not in request.files:
            return jsonify({'error': "Campo 'image' é obrigatório."}), 400

        image_file = request.files['image']
        
        prompt_text = request.form.get('prompt', "")
        
        image_url = request.form.get('image_url', "caminho/desconhecido")
        
        print(f"[INFO] Processando imagem: {image_url}")
        print(f"[INFO] Prompt do usuário: '{prompt_text}'")

        image_bytes = image_file.read()
        mime_type = image_file.mimetype
        
        if not mime_type.startswith("image/"):
             return jsonify({'error': "Arquivo inválido. Envie uma imagem."}), 400

        image_artifact = types.Part(
            inline_data=types.Blob(mime_type=mime_type, data=image_bytes)
        )
        
        prompt_parts = [
            image_artifact,
            types.Part(text=f"Contexto do usuário: {prompt_text}")
        ]
        
        response_text = asyncio.run(process_image_analysis(prompt_parts))
        
        raw_text = response_text
        
        if "```json" in raw_text:
            import re
            match = re.search(r'```json\s*({.*?})\s*```', raw_text, re.DOTALL)
            if match:
                raw_text = match.group(1)
        elif "```" in raw_text:
             raw_text = raw_text.replace("```", "")

        try:
            analysis_data = json.loads(raw_text)
        except json.JSONDecodeError:
            print(f"[WARN] Resposta não é JSON válido, usando como texto: {raw_text}")
            analysis_data = {
                "description": raw_text,
                "totalCalories": 0,
                "foods": []
            }
        
        print(f"[INFO] Análise concluída: {analysis_data}")
        return jsonify(analysis_data)

    except Exception as e:
        print(f"[ERROR] Erro crítico: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)