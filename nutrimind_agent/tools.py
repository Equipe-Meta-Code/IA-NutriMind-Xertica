import requests
import chromadb
import json
from sentence_transformers import SentenceTransformer
from google.adk.tools import FunctionTool

PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "nutrimind_knowledge"

print("Carregando o modelo de embedding para a ferramenta de busca...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)
print("Modelo carregado.")

# backend API URL
BACKEND_API_URL = 'http://localhost:8081'

def query_nutrition_database(query: str) -> str:
    """
    Consulta a base de dados de nutrição para encontrar informações relevantes
    sobre alimentos, nutrientes, receitas, modo de preparo de alimentos, dietas, condições de saúde, conselhos sobre hábitos alimentares ou dicas para se alimentar melhor. Use esta ferramenta
    para obter contexto antes de responder a perguntas do usuário.
    """
    print(f"Recebida a consulta para a base de conhecimento: '{query}'")
    
    try:
        client = chromadb.PersistentClient(path=PERSIST_DIRECTORY)
        collection = client.get_collection(name=COLLECTION_NAME)

        query_embedding = embedding_model.encode([query]).tolist()

        results = collection.query(
            query_embeddings=query_embedding,
            n_results=6
        )

        if results and results.get('documents') and results['documents']:
            context = "\n".join(doc for docs in results['documents'] for doc in docs)
            print(f"Contexto encontrado:\n---\n{context}\n---")
            return context
        else:
            print("Nenhum contexto relevante encontrado.")
            return "Nenhuma informação relevante foi encontrada na base de conhecimento."

    except Exception as e:
        print(f"Erro ao consultar o ChromaDB: {e}")
        return f"Ocorreu um erro ao tentar acessar a base de conhecimento: {e}"
    
nutrition_search_tool = FunctionTool(func=query_nutrition_database)
    
def _fetch_sub_data(endpoint: str, auth_token: str) -> list | dict | str:
    """
    Função auxiliar interna para buscar dados dos sub-endpoints (alergias, doenças, etc).
    Retorna os dados se der sucesso, ou uma lista vazia/mensagem se falhar, para não quebrar o fluxo.
    """
    headers = {"Authorization": auth_token, "Accept": "*/*"}
    try:
        response = requests.get(endpoint, headers=headers, timeout=3) # timeout curto para não demorar muito
        if response.status_code == 200:
            return response.json()
        return [] # se não tiver dados ou der 404 no sub-recurso, retorna vazio
    except Exception:
        return [] # em caso de erro de conexão no sub-recurso, ignora e retorna vazio
    
def get_user_health_profile(user_id: str, auth_token: str) -> dict | str:
    """
    Busca o perfil de saúde completo do usuário, incluindo:
    - Dados básicos (peso, altura, objetivos)
    - Histórico médico (doenças, cirurgias, histórico familiar)
    - Restrições e preferências (alergias, intolerâncias, preferências alimentares)
    - Atividade física

    Use esta ferramenta para obter informações contextuais sobre o usuário 
    antes de criar um plano alimentar, uma receita ou dar uma resposta personalizada.

    Args:
        user_id (str): O ID do usuário logado (deve ser obtido do estado da sessão).
        auth_token (str): O token de autorização Bearer do usuário (deve ser obtido do estado da sessão).
    """

    if not BACKEND_API_URL:
        return "Erro: A URL do serviço de backend não está configurada."
        
    if not auth_token:
        return "Erro: Nenhum token de autenticação foi fornecido."

    base_endpoint = f"{BACKEND_API_URL}/api/health-profiles/me"
    headers = {"Authorization": auth_token, "Accept": "*/*"}

    print(f"Buscando perfil completo para usuário: {user_id}")

    try:
        response = requests.get(base_endpoint, headers=headers, timeout=5)

        if response.status_code == 404:
            print(f"Perfil não encontrado para user_id={user_id}")
            return "Nenhum perfil de saúde encontrado. O usuário precisa completar o cadastro."
        
        if response.status_code != 200:
            return f"Erro ao buscar perfil: {response.status_code}"
            
        # dados base do perfil
        profile_data = response.json()
        profile_id = profile_data.get('id') # pegar id do perfil para buscar dados adicionais

        if not profile_id:
            return profile_data 
        
        print(f"Perfil base encontrado (ID: {profile_id}). Buscando detalhes adicionais...")

        # buscar os dados adicionais
        # montamos um dicionário com tudo
        full_profile = {
            "basic_info": profile_data,
            "history": {
                "diseases": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/diseases", auth_token),
                "surgeries": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/surgeries", auth_token),
                "family_history": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/family-history", auth_token),
            },
            "dietary_restrictions": {
                "allergies": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/allergies", auth_token),
                "intolerances": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/intolerances", auth_token),
                "preferences": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/dietary-preferences", auth_token),
            },
            "lifestyle": {
                "physical_activity": _fetch_sub_data(f"{BACKEND_API_URL}/api/health-profiles/{profile_id}/physical-activity", auth_token)
            }
        }
        print("Perfil completo montado com sucesso.")
        return full_profile

    except requests.RequestException as e:
        print(f"Erro de conexão ao buscar perfil: {e}")
        return f"Erro de conexão ao tentar buscar o perfil de saúde: {e}"
    except Exception as e:
        print(f"Erro inesperado: {e}")
        return f"Erro inesperado ao compilar o perfil: {e}"

health_profile_tool = FunctionTool(func=get_user_health_profile)

def save_meal_plan_to_backend(auth_token: str, plan_json_string: str) -> str:
    """
    Salva um plano alimentar (em formato JSON) no banco de dados através do backend.

    Args:
        auth_token (str): O token de autorização (Bearer token) do usuário.
        plan_json_string (str): Uma string de texto contendo o plano alimentar 
                                   completo em formato JSON válido.
    """
    
    endpoint_url = f"{BACKEND_API_URL}/meal-plans"

    try:
        # valida se a string é um JSON válido
        plan_data = json.loads(plan_json_string)
        valid_days = [
            "Segunda-Feira",
            "Terça-Feira",
            "Quarta-Feira",
            "Quinta-Feira",
            "Sexta-Feira",
            "Sábado",
            "Domingo"
        ]
        if isinstance(plan_data, dict) and isinstance(plan_data.get("meals"), list):
            for meal in plan_data["meals"]:
                day = meal.get("dayOfWeek")
                if not isinstance(day, str) or not day.strip() or day not in valid_days:
                    meal["dayOfWeek"] = valid_days[0]
            days_present = {m.get("dayOfWeek") for m in plan_data["meals"] if isinstance(m.get("dayOfWeek"), str)}
            if len(days_present) < 7:
                base_day = next(iter(days_present)) if days_present else valid_days[0]
                base_meals = [m for m in plan_data["meals"] if m.get("dayOfWeek") == base_day]
                weekly_meals = []
                for d in valid_days:
                    for m in base_meals:
                        clone = json.loads(json.dumps(m))
                        clone["dayOfWeek"] = d
                        weekly_meals.append(clone)
                plan_data["meals"] = weekly_meals
        
        headers = {
            "Authorization": auth_token, 
            "Content-Type": "application/json"
        }
        
        response = requests.post(endpoint_url, headers=headers, json=plan_data)
        
        if response.status_code == 201:
            return f"Plano alimentar salvo com sucesso! Resposta do backend: {response.text}"
        else:
            return f"Erro ao salvar o plano. O backend respondeu com status {response.status_code}. Detalhe: {response.text}"
            
    except json.JSONDecodeError:
        return "Erro: O plano alimentar gerado não é um JSON válido."
    except requests.RequestException as e:
        return f"Erro de conexão com o backend: {str(e)}"
    except Exception as e:
        return f"Ocorreu um erro inesperado ao salvar o plano: {str(e)}"
    
save_meal_plan_tool = FunctionTool(func=save_meal_plan_to_backend)