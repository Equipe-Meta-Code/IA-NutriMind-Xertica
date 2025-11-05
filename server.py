import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from nutrimind_agent.root_agent import root_agent

app = Flask(__name__)
CORS(app)

DATABASE_URL = "sqlite:///sessions.db"
session_service = DatabaseSessionService(db_url=DATABASE_URL)  

# runner é o motor do agente - o componente central que "liga os fios" e faz tudo funcionar
runner = Runner(
    # inicializa dando as três "peças" principais:
    agent=root_agent,
    session_service=session_service,
    app_name="nutrimind_app"
)
APP_NAME = "nutrimind_app"

# --- Rota da API ---
@app.route('/api/chat', methods=['POST'])
def chat_handler():
    data = request.get_json() #pega o json que o frontend enviou

    # verifica se o front enviou as chaves obrigatórias
    required_keys = ['userMessage', 'sessionId', 'userId', 'authorization', 'userName']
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
        return jsonify({'error': 'Ocorreu um erro interno no servidor.'}), 500

async def handle_conversation_turn(user_message: str, user_id: str, session_id: str, authorization: str, user_name: str) -> str:
    # busca ou cria a sessão (o histórico do chat)
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        print(f"Criando nova sessão no DB: {session_id}")
        session = await session_service.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )

    prompt_for_agent = f"""
    Contexto da Sessão:
    - User ID: {user_id}
    - User Name: {user_name}
    - Session ID: {session_id}
    - Authorization: {authorization} 

    Mensagem do Usuário:
    "{user_message}"
    """

    # print(f"Recebido da Sessão: {session_id} | Usuário: {user_id}")
    # print(f"Enviando o seguinte prompt para o agente:\n{prompt_for_agent}")

    content = types.Content(role='user', parts=[types.Part(text=prompt_for_agent)])
    final_response_text = "O agente não produziu uma resposta final."

    #print("Executando o Runner (aguardando eventos)...")

    # envia a nova mensagem do usuário para o runner
    # o agente pode gerar várias "respostas" ou "eventos" (ex: "estou pensando", "chamei uma ferramenta")
    # o loop async for processa cada um desses eventos
    async for event in runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        
        print(f"Evento recebido: Autor='{event.author}', Conteúdo='{event.content.parts}'")

        if event.content and event.content.parts:
            if hasattr(event.content.parts[0], "text"):
                # a resposta conterá apenas o último pedaço de texto enviado pelo agente
                final_response_text = event.content.parts[0].text

                #print(f"Resposta de texto capturada: '{final_response_text}'")
            
    #print(f"RESPOSTA FINAL ENVIADA PARA O FRONTEND: '{final_response_text}'")
    return final_response_text

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)