import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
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
USER_ID = "default_user"
SESSION_ID = "main_session"

# --- Rota da API ---
@app.route('/api/chat', methods=['POST'])
def chat_handler():
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'A chave "message" não foi encontrada.'}), 400
    user_message = data['message']
    try:
        response_text = asyncio.run(
            handle_conversation_turn(user_message)
        )
        return jsonify({'reply': response_text})
    except Exception as e:
        import traceback
        print(f"Ocorreu um erro crítico durante a execução do agente: {e}")
        traceback.print_exc()
        return jsonify({'error': 'Ocorreu um erro interno no servidor.'}), 500

# --- Lógica da Conversa ---
async def handle_conversation_turn(user_message: str) -> str:
    """
    Gerencia um turno da conversa, permitindo o ciclo completo de
    chamada de ferramentas e aguardando a resposta final.
    """
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID
    )

    # Se a sessão não existir (retornar None), então a criamos.
    if session is None:
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=SESSION_ID,
        )

    # Prepara a mensagem do usuário no formato que o ADK/Gemini espera
    content = types.Content(role='user', parts=[types.Part(text=user_message)])

    final_response_text = "O agente não produziu uma resposta final."

    # Executa o agente e itera sobre os eventos em tempo real
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=SESSION_ID,
        new_message=content
    ):
        # print(f"EVENTO DO AGENTE: {event}") 
        if event.author == root_agent.name and event.content and event.content.parts:
            # Checamos se a parte é de texto antes de tentar acessá-la
            if hasattr(event.content.parts[0], "text"):
                final_response_text = event.content.parts[0].text

    # print(f"RESPOSTA FINAL ENVIADA PARA O FRONTEND: '{final_response_text}'")
            
    return final_response_text

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)