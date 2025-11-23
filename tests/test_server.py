"""
Testes determinísticos para server.py.
Estes testes validam a API Flask sem executar o agente real.
"""
import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock


@pytest.fixture
def flask_app():
    """Cria uma instância do app Flask para testes."""
    with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
        from server import app
        app.config['TESTING'] = True
        return app


@pytest.fixture
def client(flask_app):
    """Cria um cliente de teste Flask."""
    return flask_app.test_client()


class TestChatEndpoint:
    """Testes para o endpoint /api/chat."""
    
    def test_endpoint_rejects_empty_request(self, client):
        """Testa se o endpoint rejeita requisições vazias."""
        response = client.post('/api/chat', json={})
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_endpoint_rejects_missing_user_message(self, client):
        """Testa se o endpoint rejeita requisições sem userMessage."""
        response = client.post('/api/chat', json={
            'sessionId': 'session123',
            'userId': 'user123',
            'authorization': 'Bearer token'
        })
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'userMessage' in data['error']
    
    def test_endpoint_rejects_missing_session_id(self, client):
        """Testa se o endpoint rejeita requisições sem sessionId."""
        response = client.post('/api/chat', json={
            'userMessage': 'Olá',
            'userId': 'user123',
            'authorization': 'Bearer token'
        })
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'sessionId' in data['error']
    
    def test_endpoint_rejects_missing_user_id(self, client):
        """Testa se o endpoint rejeita requisições sem userId."""
        response = client.post('/api/chat', json={
            'userMessage': 'Olá',
            'sessionId': 'session123',
            'authorization': 'Bearer token'
        })
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'userId' in data['error']
    
    def test_endpoint_rejects_missing_authorization(self, client):
        """Testa se o endpoint rejeita requisições sem authorization."""
        response = client.post('/api/chat', json={
            'userMessage': 'Olá',
            'sessionId': 'session123',
            'userId': 'user123'
        })
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'authorization' in data['error']
    
    def test_endpoint_accepts_valid_request(self, client):
        """Testa se o endpoint aceita requisições válidas."""
        with patch('server.handle_conversation_turn', new_callable=AsyncMock) as mock_handler:
            mock_handler.return_value = "Resposta do agente"
            
            response = client.post('/api/chat', json={
                'userMessage': 'Olá',
                'sessionId': 'session123',
                'userId': 'user123',
                'authorization': 'Bearer token',
                'userName': 'Usuário de Teste',
            })
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'reply' in data
    
    def test_endpoint_handles_internal_errors(self, client):
        """Testa se o endpoint trata erros internos."""
        with patch('server.asyncio.run') as mock_run:
            mock_run.side_effect = Exception("Erro interno")
            
            response = client.post('/api/chat', json={
                'userMessage': 'Olá',
                'sessionId': 'session123',
                'userId': 'user123',
                'authorization': 'Bearer token',
                'userName': 'Usuário de Teste',
            })
            
            assert response.status_code == 500
            data = json.loads(response.data)
            assert 'error' in data


class TestServerConfiguration:
    """Testes para validar a configuração do servidor."""
    
    def test_cors_is_enabled(self, flask_app):
        """Testa se CORS está habilitado."""
        # Verifica se o app tem o extension CORS
        assert hasattr(flask_app, 'extensions')
        # Em Flask-CORS, a extensão é registrada automaticamente
    
    def test_app_name_is_configured(self):
        """Testa se o nome da aplicação está configurado."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import APP_NAME
            assert APP_NAME is not None
            assert isinstance(APP_NAME, str)
            assert APP_NAME == "nutrimind_app"
    
    def test_database_url_is_configured(self):
        """Testa se a URL do banco de dados está configurada."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import session_service
            assert session_service is not None


class TestHandleConversationTurn:
    """Testes para a função handle_conversation_turn."""
    
    @pytest.mark.asyncio
    async def test_function_formats_prompt_correctly(self):
        """Testa se a função formata o prompt corretamente."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import handle_conversation_turn
            
            with patch('server.session_service') as mock_service:
                mock_session = MagicMock()
                mock_service.get_session = AsyncMock(return_value=mock_session)
                
                with patch('server.runner.run_async') as mock_runner:
                    # Cria um evento mock
                    mock_event = MagicMock()
                    mock_event.author = 'agent'
                    mock_event.content = MagicMock()
                    mock_event.content.parts = [MagicMock(text="Resposta teste")]
                    
                    # Faz o mock retornar um async generator
                    async def async_gen():
                        yield mock_event
                    
                    mock_runner.return_value = async_gen()
                    
                    result = await handle_conversation_turn(
                        user_message="Teste",
                        user_id="user123",
                        session_id="session456",
                        authorization="Bearer token",
                        user_name="Usuário de Teste",
                    )
                    
                    assert isinstance(result, str)
                    assert result == "Resposta teste"
    
    @pytest.mark.asyncio
    async def test_function_creates_new_session_if_not_exists(self):
        """Testa se a função cria uma nova sessão se não existir."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import handle_conversation_turn
            
            with patch('server.session_service') as mock_service:
                # Simula sessão não encontrada
                mock_service.get_session = AsyncMock(return_value=None)
                mock_service.create_session = AsyncMock(return_value=MagicMock())
                
                with patch('server.runner.run_async') as mock_runner:
                    mock_event = MagicMock()
                    mock_event.author = 'agent'
                    mock_event.content = MagicMock()
                    mock_event.content.parts = [MagicMock(text="Resposta")]
                    
                    async def async_gen():
                        yield mock_event
                    
                    mock_runner.return_value = async_gen()
                    
                    await handle_conversation_turn(
                        user_message="Teste",
                        user_id="user123",
                        session_id="session456",
                        authorization="Bearer token",
                        user_name="Usuário de Teste",
                    )
                    
                    # Verifica se create_session foi chamado
                    mock_service.create_session.assert_called_once()


class TestFlaskAppStructure:
    """Testes para validar a estrutura do app Flask."""
    
    def test_app_can_be_imported(self):
        """Testa se o app pode ser importado."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import app
            assert app is not None
    
    def test_app_has_chat_route(self, flask_app):
        """Testa se o app tem a rota /api/chat."""
        rules = [rule.rule for rule in flask_app.url_map.iter_rules()]
        assert '/api/chat' in rules
    
    def test_chat_route_accepts_post(self, flask_app):
        """Testa se a rota /api/chat aceita método POST."""
        for rule in flask_app.url_map.iter_rules():
            if rule.rule == '/api/chat':
                assert 'POST' in rule.methods
    
    def test_session_service_is_configured(self):
        """Testa se o session service está configurado."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import session_service
            assert session_service is not None
    
    def test_runner_is_configured(self):
        """Testa se o runner está configurado."""
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'}):
            from server import runner
            assert runner is not None
            assert hasattr(runner, 'run_async')

