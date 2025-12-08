import requests
import chromadb
import json
from sentence_transformers import SentenceTransformer
from google.adk.tools import ToolContext, FunctionTool
from datetime import datetime, timedelta, timezone


PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
COLLECTION_NAME = "nutrimind_knowledge"

print("Carregando o modelo de embedding para a ferramenta de busca...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)
print("Modelo carregado.")

# backend API URL
BACKEND_API_URL = 'http://localhost:8081'

# função auxiliar para normalizar token
def normalize_token(token: str) -> str:
    if not token:
        return ""
    token = token.strip()
    if not token.lower().startswith("bearer "):
        token = f"Bearer {token}"
    return token

# função auxiliar para extrair o estado da sessão corretamente
def get_session_state(tool_context: ToolContext) -> dict:
    """
    Recupera o dicionário de estado da sessão de forma segura, compatível com DatabaseSessionService.
    """
    try:
        session_obj = tool_context.session
        
        # tenta acessar o atributo .state
        if hasattr(session_obj, 'state'):
            state = session_obj.state
            # se o state for none ou não for dict, retorna vazio
            if state is None:
                return {}
            # se o state for uma string JSON, faz parse
            if isinstance(state, str):
                try:
                    return json.loads(state)
                except:
                    return {}
            return state
            
        # se for um dicionário direto
        if isinstance(session_obj, dict):
            return session_obj
            
        return {}
    except Exception as e:
        print(f"[ERROR] Falha ao recuperar estado da sessão: {e}")
        return {}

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
    clean_token = normalize_token(auth_token)
    headers = {"Authorization": clean_token, "Accept": "*/*"}
    try:
        response = requests.get(endpoint, headers=headers, timeout=3) # timeout curto para não demorar muito
        if response.status_code == 200:
            return response.json()
        return [] # se não tiver dados ou der 404 no sub-recurso, retorna vazio
    except Exception:
        return [] # em caso de erro de conexão no sub-recurso, ignora e retorna vazio
    
def get_user_health_profile(tool_context: ToolContext) -> dict:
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

    state = get_session_state(tool_context)

    # pega token da sessão
    auth_token = state.get("auth_token")
    user_id = state.get("user_id")

    print(f"DEBUG TOOL: AUTH TOKEN recuperado: {'Sim' if auth_token else 'Não'}")
    print(f"DEBUG TOOL: USER_ID recuperado: {user_id}")

    if not auth_token:
        # tenta recuperar de um fallback se o ADK tiver passado de outra forma
        return "Erro: O token de autenticação não foi encontrado na sessão. Peça ao usuário para recarregar a página."
    
    clean_token = normalize_token(auth_token)

    base_endpoint = f"{BACKEND_API_URL}/api/health-profiles/me"
    headers = {"Authorization": clean_token, "Accept": "*/*"}

    print("TOOL CONTEXT SESSION:", tool_context.session)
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

def save_meal_plan_to_backend(tool_context: ToolContext, plan_json_string: str):
    """
    Salva um plano alimentar (em formato JSON) no banco de dados através do backend.

    Args:
        auth_token (str): O token de autorização (Bearer token) do usuário.
        plan_json_string (str): Uma string de texto contendo o plano alimentar 
                                   completo em formato JSON válido.
    """
    state = get_session_state(tool_context)

    auth_token = state.get("auth_token")
    user_id = state.get("user_id")

    if not auth_token:
        return "Erro: Usuário não autenticado."
    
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
        
        clean_token = normalize_token(auth_token)
        headers = {
            "Authorization": clean_token, 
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

def update_health_profile(tool_context: ToolContext, healthProfileId: int, updates: dict):
    """
    Atualiza os dados do perfil de saúde.
    Versão completa - trata tanto adição quanto remoção para listas e campos simples.
    """
    state = get_session_state(tool_context)
    auth_token = state.get("auth_token")

    # Validação básica
    if not auth_token:
        return "Erro: Token de autenticação não fornecido."
    if not isinstance(healthProfileId, int):
        return f"Erro: healthProfileId inválido ({healthProfileId})."

    strict_writable_fields = {
        "birthDate", "gender", 
        "profession", "weight", "height", "goal", 
        "qualitySleep", "sleep", 
        "bowelHabits", "isMedicationInUse", "medicationName",
        "stressLevel", "alcoholConsumption", 
        "isSmoker", "hydrationLevel"
    }

    results = []
    ignored_fields = []
    
    clean_token = normalize_token(auth_token)
    headers = {
        "Content-Type": "application/json",
        "Authorization": clean_token
    }

    # Função auxiliar para POST (Adicionar itens em listas)
    def send_list_update(endpoint_suffix, ids_list, label):
        success_count = 0
        error_messages = []
        
        if not isinstance(ids_list, list):
            ids_list = [ids_list]

        for item_id in ids_list:
            url = f"{BACKEND_API_URL}/api/health-profiles/{healthProfileId}/{endpoint_suffix}/{item_id}"
            try:
                response = requests.post(url, headers=headers)
                if response.status_code in [200, 201, 204]:
                    success_count += 1
                else:
                    error_msg = f"Falha ao adicionar {label} (ID {item_id}): {response.status_code}"
                    error_messages.append(error_msg)
            except requests.exceptions.ConnectionError:
                error_messages.append(f"Erro de conexão ao tentar acessar {url}. O backend está online?")
            except Exception as e:
                error_messages.append(f"Erro genérico em {label} (ID {item_id}): {str(e)}")
        
        if success_count > 0:
            results.append(f"{success_count} {label} adicionado(a)s.")
        if error_messages:
            results.extend(error_messages)

    # Função auxiliar para DELETE (Remover itens de listas)
    def remove_list_update(endpoint_suffix, ids_list, label):
        success_count = 0
        error_messages = []

        if not isinstance(ids_list, list):
            ids_list = [ids_list]
        
        for item_id in ids_list:
            url = f"{BACKEND_API_URL}/api/health-profiles/{healthProfileId}/{endpoint_suffix}/{item_id}"
            try:
                response = requests.delete(url, headers=headers)
                if response.status_code in [200, 204]:
                    success_count += 1
                else:
                    error_msg = f"Falha ao remover {label} (ID {item_id}): {response.status_code}"
                    error_messages.append(error_msg)
            except requests.exceptions.ConnectionError:
                error_messages.append(f"Erro de conexão ao remover {label}.")
            except Exception as e:
                error_messages.append(f"Erro genérico ao remover {label} (ID {item_id}): {str(e)}")
        
        if success_count > 0:
            results.append(f"{success_count} {label} removido(a)s.")
        if error_messages:
            results.extend(error_messages)

    # Separação de campos simples e listas
    simple_updates = {}
    
    for field, value in updates.items():
        if field in strict_writable_fields:
            simple_updates[field] = value
        elif field == "add_allergy":
            send_list_update("allergies", value, "Alergias")
        elif field == "add_disease":
            send_list_update("diseases", value, "Doenças")
        elif field == "add_intolerance":
            send_list_update("intolerances", value, "Intolerâncias")
        elif field == "add_dietary_preference":
            send_list_update("dietary-preferences", value, "Preferências Alimentares")
        elif field == "add_surgery":
            send_list_update("surgeries", value, "Cirurgias")
        elif field == "remove_allergy":
            remove_list_update("allergies", value, "Alergias")
        elif field == "remove_disease":
            remove_list_update("diseases", value, "Doenças")
        elif field == "remove_intolerance":
            remove_list_update("intolerances", value, "Intolerâncias")
        elif field == "remove_dietary_preference":
            remove_list_update("dietary-preferences", value, "Preferências Alimentares")
        elif field == "remove_surgery":
            remove_list_update("surgeries", value, "Cirurgias")
        else:
            ignored_fields.append(field)

    # Processamento de campos simples (PUT no perfil inteiro)
    if simple_updates:
        url_profile = f"{BACKEND_API_URL}/api/health-profiles/{healthProfileId}"
        
        try:
            get_response = requests.get(url_profile, headers=headers)
            
            if get_response.status_code == 200:
                current_data = get_response.json()
                # Atualiza o dicionário atual com os novos valores
                updated_data = current_data.copy()
                
                for field, new_value in simple_updates.items():
                    updated_data[field] = new_value

                # Remove campos de metadados que o backend não aceita no PUT
                fields_to_remove = [
                    'id', 'userId', 'userName', 'genderDescription', 'goalDescription',
                    'qualitySleepDesc', 'sleepDescription', 'bowelHabitsDesc', 
                    'stressLevelDesc', 'alcConsumpDesc', 'hydrationLevelDesc',
                    'imc', 'age', 'createdAt', 'updatedAt'
                ]
                
                for field in fields_to_remove:
                    updated_data.pop(field, None)
                
                # Envia o PUT
                response = requests.put(url_profile, json=updated_data, headers=headers)
                
                if response.status_code in [200, 204]:
                    results.append("Dados básicos atualizados.")
                else:
                    results.append(f"Erro ao atualizar dados básicos: {response.status_code} - {response.text}")
            else:
                results.append(f"Erro ao buscar perfil atual para merge: {get_response.status_code}")
                
        except requests.exceptions.ConnectionError:
            return "ERRO CRÍTICO: Não foi possível conectar ao servidor backend em localhost:8080."
        except Exception as e:
            results.append(f"Erro de execução: {str(e)}")
    
    if not results and not ignored_fields:
        return "Processado, mas nenhuma alteração foi enviada ao backend."

    final_msg = " | ".join(results)
    if ignored_fields:
        final_msg += f" (Campos ignorados: {ignored_fields})"
        
    return final_msg

update_health_profile_tool = FunctionTool(func=update_health_profile)
def get_meal_plan_tool(tool_context: ToolContext):
    """
    Busca o plano alimentar ativo do usuário utilizando o user_id.
    Retorna o JSON completo do plano.
    
    Args:
        user_id (int): O ID do usuário.
        auth_token (str): O token de autenticação (Bearer token).
    """
    state = get_session_state(tool_context)
    auth_token = state.get("auth_token")
    user_id = state.get("user_id")

    if not auth_token:
        return "Erro: Usuário não autenticado."

    clean_token = normalize_token(auth_token)
    headers = {
        "Authorization": clean_token,
        "Accept": "application/json"
    }
    
    try:
        # Adicionado headers na requisição
        response = requests.get(
            f"{BACKEND_API_URL}/meal-plans", 
            params={'userId': user_id},
            headers=headers
        )
        
        if response.status_code == 200:
            plans = response.json()
            
            if isinstance(plans, list):
                if len(plans) > 0:
                    return plans[0] 
                else:
                    return "Nenhum plano encontrado para este usuário."
            elif isinstance(plans, dict):
                if 'mealList' in plans or 'id' in plans:
                    return plans
                
            return f"Formato de resposta inesperado: {str(plans)}"
        elif response.status_code == 403:
            return "Erro 403: Acesso negado. Verifique se o token de autenticação é válido."
        else:
            return f"Erro ao buscar plano: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Erro de conexão ao buscar plano: {str(e)}"

def update_meal_plan_tool(tool_context: ToolContext, plan_id: int, plan_data: dict):
    """
    Atualiza um plano alimentar existente.
    
    Args:
        plan_id (int): O ID do plano.
        plan_data (dict): O JSON do plano.
        auth_token (str): O token de autenticação.
    """
    state = get_session_state(tool_context)
    auth_token = state.get("auth_token")
    
    if not auth_token:
        return "Erro: Token de autenticação ausente."
    
    clean_token = normalize_token(auth_token)
    headers = {
        "Content-Type": "application/json",
        "Authorization": clean_token
    }
    
    try:
        # Adicionado auth_token nos headers
        response = requests.put(
            f"{BACKEND_API_URL}/meal-plans/{plan_id}", 
            json=plan_data, 
            headers=headers
        )
        
        if response.status_code == 200 or response.status_code == 204:
            return "Plano alimentar atualizado com sucesso!"
        elif response.status_code == 403:
            return "Erro 403: Acesso negado ao tentar salvar."
        else:
            return f"Erro ao atualizar plano: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Erro de conexão ao atualizar plano: {str(e)}"
    
def update_single_meal_tool(tool_context: ToolContext, day_of_week: str, meal_name: str, new_items: str, new_detailed_items: list[dict]):
    """
    Ferramenta inteligente para atualizar APENAS UMA refeição no plano, mantendo as outras intactas.
    
    Args:
        user_id (int): ID do usuário.
        day_of_week (str): Dia da semana (ex: "Segunda-Feira").
        meal_name (str): Nome da refeição (ex: "Jantar", "Almoço").
        new_items (str): Nova descrição resumida da refeição.
        new_detailed_items (list[dict]): Lista de dicionários contendo os detalhes dos novos alimentos. 
                                         Cada dicionário deve ter chaves: 'food', 'quantity', 'calories'.
        auth_token (str): Token de autenticação.
    """
    state = get_session_state(tool_context)
    auth_token = state.get("auth_token")
    user_id = state.get("user_id")

    if not auth_token:
        return "Erro: Token de autenticação ausente."
    
    clean_token = normalize_token(auth_token)

    # Cabeçalhos específicos para LEITURA (GET) - Sem Content-Type
    headers_get = {
        "Authorization": clean_token,
        "Accept": "application/json"
    }

    # Cabeçalhos específicos para ESCRITA (PUT) - Com Content-Type
    headers_put = {
        "Authorization": clean_token,
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    try:
        # Buscar o plano atual (GET)
        get_response = requests.get(
            f"{BACKEND_API_URL}/meal-plans", 
            params={'userId': user_id}, 
            headers=headers_get
        )
        
        if get_response.status_code != 200:
            return f"Erro ao buscar plano original: {get_response.status_code} - {get_response.text}"
            
        plans = get_response.json()
        current_plan = plans[0] if isinstance(plans, list) and plans else plans if isinstance(plans, dict) else None
        
        if not current_plan:
            return "Plano não encontrado para este usuário."

        # Preparar o objeto para o PUT
        plan_id = current_plan.get('id')
        update_payload = {
            "userId": current_plan.get('userId'),
            "title": current_plan.get('title'),
            "goal": current_plan.get('goal'),
            "description": current_plan.get('description'),
            "meals": [] 
        }

        # Iterar e substituir a refeição alvo
        meal_found = False
        original_list = current_plan.get('mealList', []) or current_plan.get('meals', [])
        
        for meal in original_list:
            # Copia limpa
            clean_meal = {
                "name": meal.get('name'),
                "time": meal.get('time'),
                "dayOfWeek": meal.get('dayOfWeek'),
                "items": meal.get('items'),
                "detailedItems": []
            }
            
            # Copia itens detalhados originais
            for item in meal.get('detailedItems', []):
                clean_meal['detailedItems'].append({
                    "food": item.get('food'),
                    "quantity": item.get('quantity'),
                    "calories": item.get('calories')
                })

            # Verifica se é a refeição que queremos alterar
            # Compara ignorando maiúsculas/minúsculas
            if (meal.get('dayOfWeek', '').strip().lower() == day_of_week.strip().lower() and 
                meal.get('name', '').strip().lower() == meal_name.strip().lower()):
                
                # Substitui pelos novos dados vindos da IA
                clean_meal['items'] = new_items
                clean_meal['detailedItems'] = new_detailed_items 
                meal_found = True
                print(f"DEBUG: Atualizando refeição: {day_of_week} - {meal_name}")

            update_payload['meals'].append(clean_meal)

        if not meal_found:
            return f"Não encontrei a refeição '{meal_name}' na '{day_of_week}' para substituir. Verifique se os nomes estão exatos."

        # Enviar a atualização (PUT)
        put_response = requests.put(
            f"{BACKEND_API_URL}/meal-plans/{plan_id}", 
            json=update_payload, 
            headers=headers_put
        )

        if put_response.status_code in [200, 204]:
            return "Sucesso! A refeição foi atualizada no plano alimentar."
        else:
            return f"Erro no backend ao salvar: {put_response.status_code} - {put_response.text}"

    except Exception as e:
        return f"Erro técnico na ferramenta update_single_meal: {str(e)}"

update_single_meal_tool = FunctionTool(func=update_single_meal_tool)


def get_current_date_str() -> str:
    """
    Retorna a data, hora e dia da semana atuais no fuso de Brasília (UTC-3).
    Use esta ferramenta SEMPRE que precisar saber 'que dia é hoje', 'amanhã' ou verificar o horário atual.
    """
    # Define fuso horário de Brasília (UTC-3)
    brasilia_tz = timezone(timedelta(hours=-3))
    now = datetime.now(brasilia_tz)
    
    # Mapeia para os nomes usados no seu JSON
    days_map = {
        0: "Segunda-Feira", 1: "Terça-Feira", 2: "Quarta-Feira", 3: "Quinta-Feira",
        4: "Sexta-Feira", 5: "Sábado", 6: "Domingo"
    }
    
    day_name = days_map[now.weekday()]
    date_str = now.strftime("%d/%m/%Y %H:%M")
    
    return f"Agora são {date_str} (Horário de Brasília). Hoje é {day_name}."

# Registre a ferramenta
get_current_date_tool = FunctionTool(func=get_current_date_str)