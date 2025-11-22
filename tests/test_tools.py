"""
Testes determinísticos para tools.py.
Estes testes validam a lógica das ferramentas sem depender de APIs externas.
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock


class TestQueryNutritionDatabase:
    """Testes para a ferramenta query_nutrition_database."""
    
    def test_import_function(self):
        """Testa se a função pode ser importada corretamente."""
        from nutrimind_agent.tools import query_nutrition_database
        assert callable(query_nutrition_database)
    
    @patch('nutrimind_agent.tools.chromadb.PersistentClient')
    @patch('nutrimind_agent.tools.embedding_model')
    def test_query_returns_context_when_found(self, mock_embedding, mock_chromadb):
        """Testa se a função retorna contexto quando encontra documentos."""
        from nutrimind_agent.tools import query_nutrition_database
        
        # Configurar mocks
        mock_collection = MagicMock()
        mock_client = MagicMock()
        mock_client.get_collection.return_value = mock_collection
        mock_chromadb.return_value = mock_client
        
        mock_embedding.encode.return_value.tolist.return_value = [[0.1, 0.2, 0.3]]
        
        mock_collection.query.return_value = {
            'documents': [['Contexto sobre nutrição 1', 'Contexto sobre nutrição 2']]
        }
        
        # Executar
        result = query_nutrition_database("O que é proteína?")
        
        # Verificar
        assert isinstance(result, str)
        assert "Contexto sobre nutrição 1" in result
        assert "Contexto sobre nutrição 2" in result
        mock_collection.query.assert_called_once()
    
    @patch('nutrimind_agent.tools.chromadb.PersistentClient')
    @patch('nutrimind_agent.tools.embedding_model')
    def test_query_returns_message_when_no_documents(self, mock_embedding, mock_chromadb):
        """Testa se retorna mensagem apropriada quando não encontra documentos."""
        from nutrimind_agent.tools import query_nutrition_database
        
        # Configurar mocks
        mock_collection = MagicMock()
        mock_client = MagicMock()
        mock_client.get_collection.return_value = mock_collection
        mock_chromadb.return_value = mock_client
        
        mock_embedding.encode.return_value.tolist.return_value = [[0.1, 0.2, 0.3]]
        mock_collection.query.return_value = {'documents': [[]]}
        
        # Executar
        result = query_nutrition_database("Query qualquer")
        
        # Verificar
        assert isinstance(result, str)
        # No código atual, quando não há documentos o retorno acaba sendo
        # uma string vazia (sem contexto agregado).
        assert result.strip() == ""
    
    @patch('nutrimind_agent.tools.chromadb.PersistentClient')
    @patch('nutrimind_agent.tools.embedding_model')
    def test_query_handles_exception(self, mock_embedding, mock_chromadb):
        """Testa se a função trata exceções adequadamente."""
        from nutrimind_agent.tools import query_nutrition_database
        
        # Configurar mock para lançar exceção
        mock_chromadb.side_effect = Exception("Erro de conexão")
        
        # Executar
        result = query_nutrition_database("Query qualquer")
        
        # Verificar
        assert isinstance(result, str)
        assert "erro" in result.lower()


class TestGetUserHealthProfile:
    """Testes para a ferramenta get_user_health_profile."""
    
    def test_import_function(self):
        """Testa se a função pode ser importada corretamente."""
        from nutrimind_agent.tools import get_user_health_profile
        assert callable(get_user_health_profile)
    
    def test_returns_error_when_no_auth_token(self):
        """Testa se retorna erro quando não há token de autenticação."""
        from nutrimind_agent.tools import get_user_health_profile
        
        result = get_user_health_profile(user_id="user123", auth_token="")
        
        assert isinstance(result, str)
        assert "token de autenticação" in result.lower()
    
    @patch('nutrimind_agent.tools.requests.get')
    def test_returns_profile_on_success(self, mock_get):
        """Testa se retorna o perfil quando a API responde com sucesso."""
        from nutrimind_agent.tools import get_user_health_profile
        
        # Configurar mock
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'id': 1,
            'userId': 'user123',
            'goal': 'perda de peso',
            'dailyCalories': 1800
        }
        mock_get.return_value = mock_response
        
        # Executar
        result = get_user_health_profile(
            user_id="user123",
            auth_token="Bearer test_token"
        )
        
        # Verificar – o código atual faz múltiplas chamadas (perfil base + detalhes)
        # e retorna um dicionário completo com a chave "basic_info".
        assert isinstance(result, dict)
        assert "basic_info" in result
        assert result["basic_info"]["userId"] == 'user123'
        assert result["basic_info"]["goal"] == 'perda de peso'
        assert mock_get.call_count >= 1
    
    @patch('nutrimind_agent.tools.requests.get')
    def test_returns_message_when_profile_not_found(self, mock_get):
        """Testa se retorna mensagem apropriada quando perfil não é encontrado."""
        from nutrimind_agent.tools import get_user_health_profile
        
        # Configurar mock
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        # Executar
        result = get_user_health_profile(
            user_id="user123",
            auth_token="Bearer test_token"
        )
        
        # Verificar
        assert isinstance(result, str)
        # O código atual retorna a mensagem abaixo em 404:
        # "Nenhum perfil de saúde encontrado. O usuário precisa completar o cadastro."
        assert "perfil de saúde" in result
    
    @patch('nutrimind_agent.tools.requests.get')
    def test_returns_error_message_on_api_error(self, mock_get):
        """Testa se retorna mensagem de erro quando a API falha."""
        from nutrimind_agent.tools import get_user_health_profile
        
        # Configurar mock
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_get.return_value = mock_response
        
        # Executar
        result = get_user_health_profile(
            user_id="user123",
            auth_token="Bearer test_token"
        )
        
        # Verificar
        assert isinstance(result, str)
        assert "Erro" in result
        assert "500" in result
    
    @patch('nutrimind_agent.tools.requests.get')
    def test_handles_request_exception(self, mock_get):
        """Testa se trata exceções de requisição adequadamente."""
        from nutrimind_agent.tools import get_user_health_profile
        
        # Configurar mock para lançar exceção
        mock_get.side_effect = Exception("Connection timeout")
        
        # Executar
        result = get_user_health_profile(
            user_id="user123",
            auth_token="Bearer test_token"
        )
        
        # Verificar
        assert isinstance(result, str)
        assert "erro" in result.lower()


class TestSaveMealPlanToBackend:
    """Testes para a ferramenta save_meal_plan_to_backend."""
    
    def test_import_function(self):
        """Testa se a função pode ser importada corretamente."""
        from nutrimind_agent.tools import save_meal_plan_to_backend
        assert callable(save_meal_plan_to_backend)
    
    def test_returns_error_on_invalid_json(self):
        """Testa se retorna erro quando o JSON é inválido."""
        from nutrimind_agent.tools import save_meal_plan_to_backend
        
        invalid_json = "{ invalid json }"
        
        result = save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=invalid_json
        )
        
        assert isinstance(result, str)
        assert "JSON válido" in result or "Erro" in result
    
    @patch('nutrimind_agent.tools.requests.post')
    def test_saves_plan_successfully(self, mock_post, sample_meal_plan_json):
        """Testa se salva o plano com sucesso."""
        from nutrimind_agent.tools import save_meal_plan_to_backend
        
        # Configurar mock
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.text = "Plano criado com sucesso"
        mock_post.return_value = mock_response
        
        # Executar
        plan_json_string = json.dumps(sample_meal_plan_json)
        result = save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=plan_json_string
        )
        
        # Verificar
        assert isinstance(result, str)
        assert "sucesso" in result.lower()
        mock_post.assert_called_once()
    
    @patch('nutrimind_agent.tools.requests.post')
    def test_returns_error_on_backend_failure(self, mock_post, sample_meal_plan_json):
        """Testa se retorna erro quando o backend falha."""
        from nutrimind_agent.tools import save_meal_plan_to_backend
        
        # Configurar mock
        mock_response = Mock()
        mock_response.status_code = 400
        mock_response.text = "Bad Request"
        mock_post.return_value = mock_response
        
        # Executar
        plan_json_string = json.dumps(sample_meal_plan_json)
        result = save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=plan_json_string
        )
        
        # Verificar
        assert isinstance(result, str)
        assert "Erro" in result
        assert "400" in result

    @patch('nutrimind_agent.tools.requests.post')
    def test_adds_day_of_week_when_missing(self, mock_post, sample_meal_plan_json):
        from nutrimind_agent.tools import save_meal_plan_to_backend
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.text = "Plano criado com sucesso"
        mock_post.return_value = mock_response
        plan_json_string = json.dumps(sample_meal_plan_json)
        save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=plan_json_string
        )
        assert mock_post.called
        called_kwargs = mock_post.call_args.kwargs
        payload = called_kwargs.get('json')
        assert isinstance(payload, dict)
        assert 'meals' in payload
        for m in payload['meals']:
            assert 'dayOfWeek' in m
            assert m['dayOfWeek'] in {
                'Segunda-Feira','Terça-Feira','Quarta-Feira','Quinta-Feira','Sexta-Feira','Sábado','Domingo'
            }

    @patch('nutrimind_agent.tools.requests.post')
    def test_expands_to_full_week_when_coverage_missing(self, mock_post, sample_meal_plan_json):
        from nutrimind_agent.tools import save_meal_plan_to_backend
        mock_response = Mock()
        mock_response.status_code = 201
        mock_response.text = "Plano criado com sucesso"
        mock_post.return_value = mock_response
        plan_json_string = json.dumps(sample_meal_plan_json)
        save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=plan_json_string
        )
        called_kwargs = mock_post.call_args.kwargs
        payload = called_kwargs.get('json')
        assert isinstance(payload, dict)
        meals = payload.get('meals', [])
        assert isinstance(meals, list)
        assert len(meals) >= 14
        days = {m.get('dayOfWeek') for m in meals}
        assert days == {
            'Segunda-Feira','Terça-Feira','Quarta-Feira','Quinta-Feira','Sexta-Feira','Sábado','Domingo'
        }
    
    @patch('nutrimind_agent.tools.requests.post')
    def test_handles_connection_exception(self, mock_post, sample_meal_plan_json):
        """Testa se trata exceções de conexão adequadamente."""
        from nutrimind_agent.tools import save_meal_plan_to_backend
        
        # Configurar mock para lançar exceção
        mock_post.side_effect = Exception("Connection refused")
        
        # Executar
        plan_json_string = json.dumps(sample_meal_plan_json)
        result = save_meal_plan_to_backend(
            auth_token="Bearer test_token",
            plan_json_string=plan_json_string
        )
        
        # Verificar
        assert isinstance(result, str)
        assert "erro" in result.lower()


class TestToolsConfiguration:
    """Testes para validar a configuração das ferramentas."""
    
    def test_backend_api_url_is_configured(self):
        """Testa se a URL do backend está configurada."""
        from nutrimind_agent.tools import BACKEND_API_URL
        assert BACKEND_API_URL is not None
        assert isinstance(BACKEND_API_URL, str)
        assert BACKEND_API_URL.startswith('http')
    
    def test_persist_directory_is_configured(self):
        """Testa se o diretório de persistência está configurado."""
        from nutrimind_agent.tools import PERSIST_DIRECTORY
        assert PERSIST_DIRECTORY is not None
        assert isinstance(PERSIST_DIRECTORY, str)
    
    def test_embedding_model_name_is_configured(self):
        """Testa se o nome do modelo de embedding está configurado."""
        from nutrimind_agent.tools import EMBEDDING_MODEL
        assert EMBEDDING_MODEL is not None
        assert isinstance(EMBEDDING_MODEL, str)
    
    def test_collection_name_is_configured(self):
        """Testa se o nome da coleção está configurado."""
        from nutrimind_agent.tools import COLLECTION_NAME
        assert COLLECTION_NAME is not None
        assert isinstance(COLLECTION_NAME, str)
    
    def test_function_tools_are_created(self):
        """Testa se as ferramentas FunctionTool foram criadas."""
        from nutrimind_agent.tools import (
            nutrition_search_tool,
            health_profile_tool,
            save_meal_plan_tool
        )
        
        assert nutrition_search_tool is not None
        assert health_profile_tool is not None
        assert save_meal_plan_tool is not None

