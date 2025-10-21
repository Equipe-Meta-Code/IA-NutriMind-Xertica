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

runner = Runner(
    agent=root_agent,
    session_service=session_service,
    app_name="nutrimind_app"
)
APP_NAME = "nutrimind_app"

# --- Rota da API ---
@app.route('/api/chat', methods=['POST'])
def chat_handler():
    data = request.get_json()
    if not data or 'userMessage' not in data or 'healthProfile' not in data or 'sessionId' not in data:
        return jsonify({'error': 'As chaves "userMessage", "healthProfile" e "sessionId" são obrigatórias.'}), 400

    user_message = data['userMessage']
    health_profile = data['healthProfile']
    session_id = data['sessionId']
    user_id = data.get('userId', 'default_user')

    try:
        response_text = asyncio.run(
            handle_conversation_turn(user_message, health_profile, user_id, session_id)
        )
        return jsonify({'reply': response_text})
    except Exception as e:
        import traceback
        print(f"Ocorreu um erro crítico durante a execução do agente: {e}")
        traceback.print_exc()
        return jsonify({'error': 'Ocorreu um erro interno no servidor.'}), 500

async def handle_conversation_turn(user_message: str, health_profile: dict, user_id: str, session_id: str) -> str:
    # obtém ou cria sessão
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        print(f"Criando nova sessão no DB: {session_id}")
        session = await session_service.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )

    current_health_profile = session.state.get('user:health_profile', {})
    
    if health_profile:
        current_health_profile.update(health_profile)
        session.state['user:health_profile'] = current_health_profile
        await session.save() 

    profile_as_text = "Nenhum perfil fornecido."
    if current_health_profile:
        profile_as_text = json.dumps(current_health_profile, ensure_ascii=False, indent=2)

    prompt_for_agent = f"""
    Usuário ID: {user_id}
    Mensagem: "{user_message}"

    Se necessário, use a função get_user_health_profile('{user_id}') para obter o perfil de saúde antes de responder.
    """

    print(f"Recebido da Sessão: {session_id} | Usuário: {user_id}")
    print(f"Enviando o seguinte prompt para o agente:\n{prompt_for_agent}")

    content = types.Content(role='user', parts=[types.Part(text=prompt_for_agent)])
    final_response_text = "O agente não produziu uma resposta final."

    #print("Executando o Runner (aguardando eventos)...")
    async for event in runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        
        #print(f"Evento recebido: Autor='{event.author}', Conteúdo='{event.content.parts}'")

        if event.content and event.content.parts:
            # Verificamos se a primeira parte é texto.
            if hasattr(event.content.parts[0], "text"):
                final_response_text = event.content.parts[0].text
                #print(f"Resposta de texto capturada: '{final_response_text}'")
            
    #print(f"RESPOSTA FINAL ENVIADA PARA O FRONTEND: '{final_response_text}'")
    return final_response_text

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)