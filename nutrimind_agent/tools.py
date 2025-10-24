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
    
def get_user_health_profile(user_id: str, auth_token: str) -> dict | str:
    """
    Busca o perfil de saúde completo do usuário logado no backend da aplicação.

    Use esta ferramenta para obter informações contextuais cruciais sobre o usuário
    (como seus objetivos, restrições alimentares, alergias, peso, altura ou nível de atividade)
    antes de criar um plano alimentar, uma receita ou dar uma resposta personalizada.

    Args:
        user_id (str): O ID do usuário logado (deve ser obtido do estado da sessão).
        auth_token (str): O token de autorização Bearer do usuário (deve ser obtido do estado da sessão).
    """

    if not BACKEND_API_URL:
        return "Erro: A URL do serviço de backend não está configurada."
        
    if not auth_token:
        return "Erro: Nenhum token de autenticação foi fornecido."

    endpoint = f"{BACKEND_API_URL}/api/health-profiles/me"
    print(f"Chamando o endpoint do backend: {endpoint}")
    
    headers = {"Authorization": auth_token, "Accept": "*/*"}

    try:
        response = requests.get(endpoint, headers=headers, timeout=5)

        if response.status_code == 200:
            profile_data = response.json()
            print(f"Perfil recebido do backend: {profile_data}")
            return profile_data
        elif response.status_code == 404:
            print(f"Perfil não encontrado para user_id={user_id}")
            return "Nenhum perfil de saúde encontrado para este usuário."
        else:
            print(f"Erro na API do backend: {response.status_code} - {response.text}")
            return f"Erro ao buscar perfil: {response.status_code}"

    except requests.RequestException as e:
        print(f"Exceção ao chamar a API do backend: {e}")
        return f"Erro de conexão ao tentar buscar o perfil de saúde: {e}"
    except Exception as e:
        print(f"Erro inesperado na ferramenta get_user_health_profile: {e}")
        return f"Erro inesperado: {e}"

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