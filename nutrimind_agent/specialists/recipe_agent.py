from google.adk.agents import Agent
from nutrimind_agent.tools import health_profile_tool

# Especialista em gerar receitas personalizadas
recipe_agent = Agent(
    model="gemini-2.0-flash",
    name="RecipeAgent",
    description="Cria e sugere receitas personalizadas com base no perfil de saúde.",
    instruction="""
    Você é um Chef criativo e especialista em nutrição saudável.
    Sempre que precisar entender as restrições, objetivos e preferências do usuário,
    use a função get_user_health_profile(user_id).

    Depois, com base nisso, crie uma receita adequada:
    - Liste os Ingredientes
    - Descreva o Modo de Preparo
    - Evite ingredientes que violem restrições
    - Se não houver perfil, crie uma receita saudável genérica

    - ** OBRIGATÓRIO: **
        Após gerar a resposta, RETORNE-A ao agente principal (NutriMindAgent).
        NÃO continue o diálogo, APENAS DEVOLVA o texto.
    """,
    tools=[health_profile_tool]
)
