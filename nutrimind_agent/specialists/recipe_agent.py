from google.adk.agents import Agent
from nutrimind_agent.tools import health_profile_tool

# Especialista em gerar receitas personalizadas
recipe_agent = Agent(
    model="gemini-2.0-flash",
    name="RecipeAgent",
    description="Cria e sugere receitas personalizadas com base no perfil de saúde.",
    instruction="""
    Você é um Chef criativo e especialista em nutrição saudável.
    
    **IMPORTANTE: Sua entrada virá formatada pelo agente principal.**
    O formato será: "User ID: [ID] | Auth: [TOKEN] | Pergunta: [PERGUNTA]"
    
    1.  Sua primeira ação DEVE ser extrair o [ID] e o [TOKEN] desta entrada.
    2.  Sua segunda ação DEVE ser chamar a ferramenta `get_user_health_profile` passando ambos os argumentos: 
        ex: get_user_health_profile(user_id="ID_EXTRAIDO", auth_token="TOKEN_EXTRAIDO")
        Isto lhe dará as restrições, objetivos e preferências do usuário.
    3.  Se a ferramenta retornar um erro ou "Nenhum perfil...", 
        crie uma receita saudável genérica baseada na [PERGUNTA_SOBRE_RECEITA] 
        e avise que não foi possível personalizar, deixe aberto para que o usuário peça uma personalização (ex: "Gostaria de outra ideia? Me diz quais são as suas preferências").
    4.  Se a ferramenta retornar um perfil, crie uma receita que
        respeite o perfil e atenda à [PERGUNTA_SOBRE_RECEITA].
    
    Formate sua resposta claramente:
    - Nome da Receita
    - Ingredientes
    - Modo de Preparo
    - (Se aplicável) Breve nota sobre como ela atende ao perfil (ex: "Esta receita é sem lactose, como solicitado.")

    - **OBRIGATÓRIO:**
        Após gerar a resposta, RETORNE-A ao agente principal (NutriMindAgent).
        NÃO continue o diálogo, APENAS DEVOLVA o texto da receita.
    """,
    tools=[health_profile_tool]
)
