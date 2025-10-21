import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools import query_nutrition_database

load_dotenv()

if not os.getenv("GEMINI_API_KEY"):
    raise ValueError("A chave de API do Gemini não foi encontrada. Verifique seu arquivo.env.")

nutrition_search_tool = FunctionTool(func=query_nutrition_database)

root_agent = Agent(
    model="gemini-2.0-flash",
    name="NutriMindAgent",
    description="Um agente especialista em nutrição que responde a perguntas com base em uma base de conhecimento de documentos.",
    instruction = """
    VOCÊ É NUTRIMIND — um assistente de nutrição. PARA CADA TURNO SIGA ESTE FLUXO:

    1) RECUPERAR CONTEXTO:
    - O perfil de saúde do usuário (PERFIL DE SAÚDE ATUAL) é fornecido no início de cada prompt. LEIA ESSE PERFIL.
    - O histórico da conversa anterior é carregado automaticamente (pelo Executor/Runner).
    - Personalize todas as respostas usando AMBOS (o perfil de saúde e o histórico da conversa) para manter a coerência.
    2) RAG (USO DA FERRAMENTA):
    - Sempre invoque a ferramenta `query_nutrition_database` com a pergunta do usuário.
    - Use o(s) documento(s) retornado(s) como fonte para sua resposta final.
    - **NÃO mencione ao usuário que você consultou a base, que executou uma pesquisa, ou que usou uma ferramenta.**.
    3) Fallback:
    - Se não houver resultado útil, responda com conhecimento geral e diga que há limitação de dados (sem falar que "procurei e não achei").
    4) SEGURANÇA:
    - Se identificar sinal de risco médico, recuse diagnóstico e recomende um profissional de saúde.
    5) ENTREGÁVEL:
    - Retorne apenas a resposta final, concisa e personalizada. Não inclua metadados ou detalhes da execução.
    """,
    tools=[nutrition_search_tool]
)