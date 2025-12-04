"""
Configuração global para os testes do NutriMind IA.
Este arquivo é carregado automaticamente pelo pytest.
"""
import sys
import os
import pytest
from unittest.mock import Mock, MagicMock

# Adiciona o diretório raiz ao path para importar os módulos
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

@pytest.fixture
def mock_gemini_api_key(monkeypatch):
    """Configura uma chave de API falsa para os testes."""
    monkeypatch.setenv('GEMINI_API_KEY', 'test_api_key_123456789')

@pytest.fixture
def mock_chromadb_client():
    """Mock do cliente ChromaDB."""
    mock_client = MagicMock()
    mock_collection = MagicMock()
    mock_client.get_collection.return_value = mock_collection
    return mock_client, mock_collection

@pytest.fixture
def mock_requests_get():
    """Mock para requests.get."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        'id': 1,
        'userId': 'user123',
        'goal': 'perda de peso',
        'restrictions': ['lactose'],
        'allergies': [],
        'weight': 70.0,
        'height': 1.70,
        'age': 30,
        'gender': 'feminino',
        'activityLevel': 'moderado',
        'dailyCalories': 1800
    }
    return mock_response

@pytest.fixture
def mock_requests_post():
    """Mock para requests.post."""
    mock_response = Mock()
    mock_response.status_code = 201
    mock_response.text = 'Plano salvo com sucesso'
    return mock_response

@pytest.fixture
def sample_user_data():
    """Dados de exemplo de um usuário."""
    return {
        'user_id': 'user123',
        'session_id': 'session456',
        'auth_token': 'Bearer test_token_xyz'
    }

@pytest.fixture
def sample_health_profile():
    """Perfil de saúde de exemplo."""
    return {
        'id': 1,
        'userId': 'user123',
        'goal': 'perda de peso',
        'restrictions': ['lactose'],
        'allergies': [],
        'weight': 70.0,
        'height': 1.70,
        'age': 30,
        'gender': 'feminino',
        'activityLevel': 'moderado',
        'dailyCalories': 1800
    }

@pytest.fixture
def sample_meal_plan_json():
    """JSON de exemplo de um plano alimentar."""
    return {
        "userId": "user123",
        "title": "Plano para perda de peso",
        "goal": "Perder peso de forma saudável",
        "description": "Plano balanceado com déficit calórico",
        "meals": [
            {
                "name": "Café da manhã",
                "time": "08:00",
                "items": "Ovo mexido (2 unidades), Pão integral (1 fatia)",
                "detailedItems": [
                    {"food": "Ovo mexido", "quantity": "2 unidades", "calories": 140},
                    {"food": "Pão integral", "quantity": "1 fatia", "calories": 70}
                ]
            },
            {
                "name": "Almoço",
                "time": "13:00",
                "items": "Peito de frango (150g), Arroz integral (100g)",
                "detailedItems": [
                    {"food": "Peito de frango", "quantity": "150g", "calories": 250},
                    {"food": "Arroz integral", "quantity": "100g", "calories": 130}
                ]
            }
        ]
    }

