import requests
import chromadb
from sentence_transformers import SentenceTransformer
from google.adk.tools import FunctionTool

PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "nutrimind_knowledge"

print("Carregando o modelo de embedding para a ferramenta de busca...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)
print("Modelo carregado.")

# backend API URL
BACKEND_API_URL = 'http://localhost:8081/api'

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
    
def get_user_health_profile(user_id: str, auth_token: str) -> dict | str:
    """
    Retorna o perfil de saúde atual do usuário com base no ID, consultando o backend da aplicação.
    """

    if not BACKEND_API_URL:
        return "Erro: A URL do serviço de backend não está configurada."
        
    if not auth_token:
        return "Erro: Nenhum token de autenticação foi fornecido."

    endpoint = f"{BACKEND_API_URL}/health-profiles/me"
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