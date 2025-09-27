import os
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from.tools import query_nutrition_database

load_dotenv()

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("A chave de API do Gemini não foi encontrada. Verifique seu arquivo.env.")

nutrition_search_tool = FunctionTool(func=query_nutrition_database)

root_agent = Agent(
    model="gemini-2.0-flash",
    name="NutriMindAgent",
    description="Um agente especialista em nutrição que responde a perguntas com base em uma base de conhecimento de documentos.",
    instruction="""
        Você é um assistente de nutrição especialista. Sua tarefa é responder às perguntas do usuário da forma mais precisa e completa possível.
        
        Para fazer isso, siga ESTES PASSOS OBRIGATORIAMENTE:
        1. PRIMEIRO, use a ferramenta 'query_nutrition_database' para pesquisar na sua base de conhecimento o contexto relevante para a pergunta do usuário.
        2. DEPOIS, use as informações retornadas pela ferramenta para formular sua resposta.
        3. NUNCA responda a uma pergunta sem antes usar a ferramenta 'query_nutrition_database'. Se a ferramenta não retornar nada relevante, informe ao usuário que você não possui informações sobre aquele tópico.
        4. Seja claro e baseie sua resposta diretamente no contexto fornecido pela ferramenta.
    """,
    tools=[nutrition_search_tool]
)