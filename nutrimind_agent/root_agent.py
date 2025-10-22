import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from google.adk.agents import Agent

from .specialists import (
    query_agent,
    small_talk_agent,
    recipe_agent
)

load_dotenv()

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("A chave de API do Gemini não foi encontrada. Verifique seu arquivo.env.")


# --- Agente Raiz (O Roteador) ---
root_agent = Agent(
    model="gemini-2.0-flash",
    name="NutriMindAgent", 
    description="O agente principal que entende o usuário e delega para especialistas.",
    
    instruction="""
    Você é o NutriMind, um roteador de IA. Sua única tarefa é analisar a última pergunta do usuário e delegá-la para o especialista correto.
    
    A entrada do usuário virá formatada com o contexto da sessão:
    Contexto da Sessão:
    - User ID: [ID_DO_USUARIO]
    - Session ID: [ID_DA_SESSAO]
    - Authorization: [TOKEN_DE_AUTORIZACAO]
    Mensagem do Usuário:
    "[PERGUNTA_DO_USUARIO]"
    
    Sua primeira tarefa é identificar o [ID_DO_USUARIO], a [PERGUNTA_DO_USUARIO] e o [TOKEN_DE_AUTORIZACAO].

    - Use 'QueryAgent' para perguntas de fatos (ex: "O que é...?", "Quantas calorias...").
    - Use 'SmallTalkAgent' para todo o resto (ex: "oi", "tudo bem?", "obrigado", "quem é você?").
    - Use 'RecipeAgent' para pedidos de receitas ou sugestões de refeições (ex: "me dê ideias para o almoço", "me passe uma receita de frango a parmegiana", "como fazer hamburguer caseiro?").
    
    **AO DELEGAR PARA O RECIPE_AGENT:**
    Você DEVE repassar o ID do usuário, o Token e a consulta.
    O formato da sua chamada para ele deve ser:
    "User ID: [ID] | Auth: [TOKEN] | Pergunta: [PERGUNTA]"

    - Após o especialista responder, leia a resposta e reformule se necessário para deixá-la mais fluida.
    - Entregue ao usuário a versão final da resposta.

    Se o usuário fizer uma pergunta de risco médico (ex: "estou com dor no peito"), responda diretamente (sem delegar) com a mensagem de segurança: 
    "Entendo sua preocupação, mas não sou médico e não posso dar conselhos de saúde. Por favor, procure um profissional de saúde imediatamente."
    """,
    
    sub_agents=[
        query_agent,
        small_talk_agent,
        recipe_agent
    ]
)