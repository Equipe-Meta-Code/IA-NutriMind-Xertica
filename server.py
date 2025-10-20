import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from nutrimind_agent.agent import root_agent

app = Flask(__name__)
CORS(app)
session_service = InMemorySessionService()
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
    
    # espera o payload vindo do orquestrador Java
    if not data or 'userMessage' not in data or 'healthProfile' not in data:
        return jsonify({'error': 'As chaves "userMessage" e "healthProfile" são obrigatórias.'}), 400
    
    user_message = data['userMessage']
    health_profile = data['healthProfile']
    
    try:
        response_text = asyncio.run(
            handle_conversation_turn(user_message, health_profile)
        )
        return jsonify({'reply': response_text})
    except Exception as e:
        import traceback
        print(f"Ocorreu um erro crítico durante a execução do agente: {e}")
        traceback.print_exc()
        return jsonify({'error': 'Ocorreu um erro interno no servidor.'}), 500

# --- Lógica da Conversa ---
async def handle_conversation_turn(user_message: str, health_profile: dict) -> str:
    """
    Orquestra um turno da conversa: injeta o contexto recebido e executa o agente.
    """
    if health_profile:
        health_profile_context = json.dumps(health_profile, indent=2, ensure_ascii=False) # converte o dicionário do perfil de saúde para uma string json formatada para o prompt
    else:
        health_profile_context = "Nenhum perfil de saúde encontrado para este usuário."

    # monta prompt para o agente
    prompt_for_agent = f"""
    --- INÍCIO DO PERFIL DE SAÚDE DO USUÁRIO ---
    {health_profile_context}
    --- FIM DO PERFIL DE SAÚDE DO USUÁRIO ---

    PERGUNTA DO USUÁRIO: "{user_message}"
    """
    
    print(f"Enviando o seguinte prompt para o agente:\n{prompt_for_agent}")
    
    user_id = "orchestrated_user" 
    session_id = "single_turn_session"

    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        await session_service.create_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )

    # prepara a mensagem no formato do adk
    content = types.Content(role='user', parts=[types.Part(text=prompt_for_agent)])
    final_response_text = "O agente não produziu uma resposta final."

    # executa o agente com o prompt já enriquecido com o perfil de saúde
    async for event in runner.run_async(
        user_id=user_id, session_id=session_id, new_message=content
    ):
        if event.author == root_agent.name and event.content and event.content.parts:
            # Checamos se a parte é de texto antes de tentar acessá-la
            if hasattr(event.content.parts[0], "text"):
                final_response_text = event.content.parts[0].text

    # print(f"RESPOSTA FINAL ENVIADA PARA O FRONTEND: '{final_response_text}'")
            
    return final_response_text

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)