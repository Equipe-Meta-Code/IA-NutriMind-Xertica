import chromadb
from sentence_transformers import SentenceTransformer
from google.adk.tools import FunctionTool

PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "nutrimind_knowledge"

print("Carregando o modelo de embedding para a ferramenta de busca...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)
print("Modelo carregado.")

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
    
def get_user_health_profile(user_id: str) -> dict:
    """
    Retorna o perfil de saúde atual do usuário com base no ID.
    """
    print(f"Tool get_user_health_profile chamada para user_id={user_id}")

    return {
        "restricoes": ["sem lactose"],
        "objetivo": "ganho de massa magra",
        "preferencias": ["pratos rápidos", "com frango"]
    }

health_profile_tool = FunctionTool(func=get_user_health_profile)