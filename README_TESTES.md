# 🧪 Guia de Testes Automatizados - IA NutriMind

## 📋 Índice
- [Visão Geral](#visão-geral)
- [Estrutura de Testes](#estrutura-de-testes)
- [Como Executar os Testes](#como-executar-os-testes)
- [Cobertura de Testes](#cobertura-de-testes)
- [Tipos de Testes](#tipos-de-testes)
- [Boas Práticas](#boas-práticas)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Visão Geral

Este projeto implementa testes automatizados **determinísticos** para garantir a qualidade e confiabilidade do sistema de IA NutriMind. Os testes utilizam **pytest**, **mocks** e **fixtures** para validar a lógica sem depender de APIs externas ou respostas variáveis da IA.

### Tecnologias Utilizadas
- **pytest**: Framework de testes Python
- **pytest-asyncio**: Suporte para testes assíncronos
- **pytest-cov**: Relatórios de cobertura de código
- **unittest.mock**: Mocks e simulações

### Princípios dos Testes
✅ **Testes Determinísticos**: Focados em estrutura, validação e lógica previsível  
✅ **Sem Dependências Externas**: Uso de mocks para APIs e serviços externos  
✅ **Sem Testes de Conteúdo Variável**: Não testamos respostas da IA Gemini  
✅ **Isolamento**: Cada teste é independente e não afeta outros  

❌ **Não Testamos**:
- Respostas geradas pela IA (conteúdo variável)
- Embeddings reais do ChromaDB
- Chamadas reais a APIs externas

---

## 📁 Estrutura de Testes

```
IA-NutriMind-Xertica/
├── tests/
│   ├── __init__.py                 # Marca o diretório como pacote
│   ├── conftest.py                 # Configurações globais e fixtures
│   ├── test_tools.py               # ✅ Testes das ferramentas (tools.py)
│   ├── test_agents.py              # ✅ Testes dos agentes (estrutura)
│   └── test_server.py              # ✅ Testes do servidor Flask
├── pytest.ini                      # Configuração do pytest
└── requirements-test.txt           # Dependências de teste
```

---

## 🚀 Como Executar os Testes

### 1️⃣ Instalar Dependências de Teste

```bash
# Ative o ambiente virtual primeiro
.\venv\Scripts\activate  # Windows
# ou
source venv/bin/activate  # Linux/Mac

# Instale as dependências de teste
pip install -r requirements-test.txt
```

### 2️⃣ Executar Todos os Testes

```bash
pytest
```

### 3️⃣ Executar Testes de um Arquivo Específico

```bash
# Testes das ferramentas
pytest tests/test_tools.py

# Testes dos agentes
pytest tests/test_agents.py

# Testes do servidor
pytest tests/test_server.py
```

### 4️⃣ Executar um Teste Específico

```bash
# Sintaxe: pytest caminho::Classe::metodo
pytest tests/test_tools.py::TestQueryNutritionDatabase::test_query_returns_context_when_found
```

### 5️⃣ Executar com Relatório de Cobertura

```bash
pytest --cov=nutrimind_agent --cov-report=html --cov-report=term
```

O relatório HTML será gerado em `htmlcov/index.html`.

---

## 📊 Cobertura de Testes

### Testes Implementados

#### ✅ **test_tools.py** (21 testes automatizados)

**TestQueryNutritionDatabase** (4 testes):
- ✅ Importação da função
- ✅ Retorno de contexto quando encontra documentos
- ✅ Mensagem apropriada quando não encontra documentos
- ✅ Tratamento de exceções

**TestGetUserHealthProfile** (6 testes):
- ✅ Importação da função
- ✅ Erro quando não há token de autenticação
- ✅ Retorno de perfil em caso de sucesso
- ✅ Mensagem quando perfil não é encontrado (404)
- ✅ Mensagem de erro quando API falha
- ✅ Tratamento de exceções de requisição

**TestSaveMealPlanToBackend** (6 testes):
- ✅ Importação da função
- ✅ Erro quando JSON é inválido
- ✅ Salvamento com sucesso
- ✅ Erro quando backend falha
- ✅ Tratamento de exceções de conexão

**TestToolsConfiguration** (5 testes):
- ✅ URL do backend configurada
- ✅ Diretório de persistência configurado
- ✅ Modelo de embedding configurado
- ✅ Nome da coleção configurado
- ✅ FunctionTools criadas corretamente

---

#### ✅ **test_agents.py** (15 testes automatizados)

**TestRootAgent** (6 testes principais + 1 cenário marcado como *skip*):
- ✅ Importação do agente
- ✅ Nome correto
- ✅ Descrição presente
- ✅ Instruções presentes
- ✅ Sub-agentes configurados
-- ✅ Todos os especialistas atualmente implementados presentes (`NutriAgent`, `RecipeAgent`, `MealPlanAgent`)
-- ⏭️ Cenário de erro quando chave API ausente está marcado como *skip* (não é suportado recarregar o módulo com o agente já instanciado)


**TestMealPlanAgent** (4 testes):
- ✅ Importação do agente
- ✅ Nome correto
- ✅ Ferramentas necessárias (3 ferramentas)
- ✅ Descrição presente

**TestRecipeAgent** (2 testes):
- ✅ Importação do agente
- ✅ Nome correto

**TestAllAgentsConfiguration** (2 testes):
- ✅ Todos os especialistas implementados (`nutri_agent`, `recipe_agent`, `meal_plan_agent`) são importáveis
- ✅ Nomes únicos para cada agente implementado

---

#### ✅ **test_server.py** (22 testes)

**TestChatEndpoint** (7 testes):
- ✅ Rejeita requisições vazias
- ✅ Rejeita requisições sem userMessage
- ✅ Rejeita requisições sem sessionId
- ✅ Rejeita requisições sem userId
- ✅ Rejeita requisições sem authorization
- ✅ Aceita requisições válidas
- ✅ Trata erros internos

**TestServerConfiguration** (3 testes):
- ✅ CORS habilitado
- ✅ Nome da aplicação configurado
- ✅ URL/serviço de sessão de banco configurado (valida `session_service` em vez de exigir uma constante `DATABASE_URL`)

**TestHandleConversationTurn** (2 testes):
- ✅ Formatação correta do prompt
- ✅ Criação de nova sessão se não existir

**TestFlaskAppStructure** (5 testes):
- ✅ App pode ser importado
- ✅ Rota /api/chat existe
- ✅ Rota aceita método POST
- ✅ Session service configurado
- ✅ Runner configurado

---

### Estatísticas

> Números atualizados conforme a suíte atual de testes automatizados.

| Categoria          | Testes (incl. *skip*) | Status                       |
|--------------------|------------------------|------------------------------|
| **test_tools.py**  | 21                     | ✅ 100% passando             |
| **test_agents.py** | 15                     | ✅ 14 passando / 1 *skipped* |
| **test_server.py** | 16                     | ✅ 100% passando             |
| **TOTAL**          | **52**                 | **✅ 51 passando / 1 *skipped*** |

---

## 🔍 Tipos de Testes

### 1. Testes de Estrutura e Configuração
**Objetivo**: Validar que componentes existem e estão configurados corretamente.

**Exemplo**:
```python
def test_root_agent_has_correct_name(self):
    """Testa se o agente raiz tem o nome correto."""
    from nutrimind_agent.root_agent import root_agent
    assert root_agent.name == "NutriMindAgent"
```

### 2. Testes de Validação de Entrada
**Objetivo**: Garantir que funções validam corretamente os parâmetros.

**Exemplo**:
```python
def test_returns_error_when_no_auth_token(self):
    """Testa se retorna erro quando não há token."""
    result = get_user_health_profile(user_id="user123", auth_token="")
    assert "token de autenticação" in result.lower()
```

### 3. Testes com Mocks
**Objetivo**: Simular comportamentos de APIs externas sem chamadas reais.

**Exemplo**:
```python
@patch('nutrimind_agent.tools.requests.get')
def test_returns_profile_on_success(self, mock_get):
    """Testa se retorna o perfil quando API responde sucesso."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {'userId': 'user123'}
    mock_get.return_value = mock_response
    
    result = get_user_health_profile("user123", "Bearer token")
    assert result['userId'] == 'user123'
```

### 4. Testes de Tratamento de Erros
**Objetivo**: Validar que exceções são tratadas adequadamente.

**Exemplo**:
```python
def test_query_handles_exception(self):
    """Testa se trata exceções adequadamente."""
    with patch('chromadb.PersistentClient', side_effect=Exception("Erro")):
        result = query_nutrition_database("Query")
        assert "erro" in result.lower()
```

### 5. Testes de Endpoints (Flask)
**Objetivo**: Validar comportamento da API REST.

**Exemplo**:
```python
def test_endpoint_rejects_empty_request(self, client):
    """Testa se endpoint rejeita requisições vazias."""
    response = client.post('/api/chat', json={})
    assert response.status_code == 400
```

---

## ✅ Boas Práticas

### 1. Nomenclatura de Testes

```python
# ✅ BOM: Nome descritivo
def test_returns_error_when_no_auth_token(self):
    pass

# ❌ RUIM: Nome vago
def test_1(self):
    pass
```

### 2. Estrutura AAA (Arrange, Act, Assert)

```python
def test_returns_profile_on_success(self):
    # Arrange (Preparar)
    mock_response = Mock()
    mock_response.status_code = 200
    
    # Act (Agir)
    result = get_user_health_profile("user123", "Bearer token")
    
    # Assert (Verificar)
    assert result['userId'] == 'user123'
```

### 3. Usar Docstrings

```python
def test_agent_has_correct_name(self):
    """Testa se o agente tem o nome correto."""
    assert agent.name == "NutriMindAgent"
```

### 4. Organizar em Classes

```python
class TestQueryNutritionDatabase:
    """Testes para a ferramenta query_nutrition_database."""
    
    def test_import_function(self):
        pass
    
    def test_returns_context(self):
        pass
```

### 5. Usar Fixtures

```python
@pytest.fixture
def sample_user_data():
    return {'user_id': 'user123', 'token': 'Bearer xyz'}

def test_something(sample_user_data):
    assert sample_user_data['user_id'] == 'user123'
```

---

## 🔧 Configuração de Ambiente

### conftest.py
Contém fixtures globais e configurações compartilhadas:
- `mock_gemini_api_key`: Mock da chave de API
- `mock_chromadb_client`: Mock do cliente ChromaDB
- `mock_requests_get`: Mock para requisições GET
- `mock_requests_post`: Mock para requisições POST
- `sample_user_data`: Dados de exemplo
- `sample_health_profile`: Perfil de saúde de exemplo
- `sample_meal_plan_json`: JSON de plano alimentar

### pytest.ini
Configurações do pytest:
- Padrões de descoberta de testes
- Diretórios ignorados
- Marcadores personalizados

---

## ❗ Troubleshooting

### Problema 1: "ModuleNotFoundError: No module named 'nutrimind_agent'"
**Solução**: Certifique-se de estar no diretório raiz do projeto e que o ambiente virtual está ativado.

```bash
cd IA-NutriMind-Xertica
.\venv\Scripts\activate
pytest
```

### Problema 2: "ValueError: A chave de API do Gemini não foi encontrada"
**Solução**: Os testes usam mocks. Verifique se o `conftest.py` está configurando o mock corretamente com `@patch.dict('os.environ', {'GEMINI_API_KEY': 'test_key_123'})`.

### Problema 3: Testes assíncronos falhando
**Solução**: Certifique-se de que `pytest-asyncio` está instalado e use o decorador `@pytest.mark.asyncio`.

```python
@pytest.mark.asyncio
async def test_async_function(self):
    result = await my_async_function()
    assert result is not None
```

### Problema 4: Mocks não funcionando
**Solução**: Verifique se o caminho do patch está correto. Use o caminho completo do módulo onde a função é **usada**, não onde é **definida**.

```python
# ✅ CORRETO: Patch onde a função é usada
@patch('nutrimind_agent.tools.requests.get')

# ❌ ERRADO: Patch onde a função é definida
@patch('requests.get')
```

### Problema 5: Erro "fixture not found"
**Solução**: Verifique se a fixture está no `conftest.py` ou se está definida na mesma classe/módulo.

---

## 📈 Métricas e Relatórios

### Executar com Relatório HTML

```bash
pytest --cov=nutrimind_agent --cov-report=html
```

Abre `htmlcov/index.html` no navegador.

### Executar com Relatório no Terminal

```bash
pytest --cov=nutrimind_agent --cov-report=term
```

---

## 🚫 O Que NÃO Testamos

### ❌ Respostas da IA Gemini
**Motivo**: Conteúdo variável e não determinístico.

**Alternativa**: Testar manualmente ou em ambiente de staging.

### ❌ Embeddings Reais
**Motivo**: Dependem de modelos externos e são custosos.

**Alternativa**: Usar mocks que retornam valores fixos.

### ❌ Chamadas Reais a APIs
**Motivo**: Podem falhar por problemas de rede ou limites de rate.

**Alternativa**: Usar mocks com `unittest.mock`.

### ❌ Conteúdo de Planos Alimentares Gerados
**Motivo**: Conteúdo varia com base no contexto da IA.

**Alternativa**: Testar apenas estrutura JSON e campos obrigatórios.


---


## 📞 Comandos Úteis

```bash
# Instalar dependências de teste
pip install -r requirements-test.txt

# Executar todos os testes
pytest

# Executar com cobertura
pytest --cov=nutrimind_agent --cov-report=html

# Executar testes específicos
pytest tests/test_tools.py

# Executar em modo verboso
pytest -v

# Executar apenas testes rápidos
pytest -m "not slow"

# Ver ajuda do pytest
pytest --help
```

---

## 🔄 Integração com GitLab CI

Este repositório está preparado para rodar testes automaticamente no **GitLab CI** usando o arquivo `.gitlab-ci.yml`.

- **Job principal**: `ia_tests`
- **Comandos executados no CI**:

```bash
pip install -r requirements.txt -r requirements-test.txt
pytest
```

### Fluxo ao criar Merge Request

1. Criar um MR da sua branch para o branch de destino (por exemplo, `dev` ou `main`).
2. A pipeline será executada automaticamente e o job `ia_tests` rodará os testes com `pytest`.
3. **Somente faça merge se a pipeline estiver verde** (`Pipeline passed`).

### Se a pipeline falhar

1. Abrir o job com erro no GitLab e verificar o log do `ia_tests`.
2. Rodar **localmente** os mesmos comandos (dentro do `venv`):

```bash
.\venv\Scripts\activate   # Windows
pip install -r requirements.txt -r requirements-test.txt
pytest
```

3. Corrigir o código, dependências ou testes até que tudo passe localmente.
4. Fazer `git commit` das correções e `git push` para a mesma branch.
5. A pipeline será reexecutada automaticamente; aguarde ficar verde antes de fazer o merge.

---

## 🎯 Objetivo de Cobertura

- **Tools (tools.py)**: 80%+ ✅
- **Agents (root_agent, specialists)**: 70%+ ✅
- **Server (server.py)**: 80%+ ✅

---

## 🏆 Resultados Atuais

### ✅ Conquistas
- **52 testes automatizados configurados (51 passando / 1 marcados como *skip*)**
- **Testes determinísticos focados em estrutura, configuração e fluxo**
- **Infraestrutura robusta de testes com mocks e testes assíncronos**
- **Documentação atualizada refletindo o comportamento real do código**

---

## 📋 Testes Manuais

Esta seção documenta os testes manuais que devem ser realizados para validar a qualidade das respostas da IA e a experiência do usuário.

### 1.1 Testes de Funcionalidade e Lógica da IA

#### Pergunta Aberta sobre Nutrição
**Cenário**: Validar resposta a perguntas sobre nutrição  
**Pré-condição**: Usuário acessa o chat da IA  
**Passos**:
1. Fazer pergunta sobre nutrição (ex: "O que são macronutrientes?")
2. Aguardar resposta da IA
3. Verificar se a resposta está correta
4. Verificar se a resposta é coerente com o assunto
5. Verificar se a resposta é clara e educativa

**Resultado Esperado**: IA retorna resposta correta e coerente sobre nutrição

---

#### Receber Dicas de Hábitos Alimentares
**Cenário**: Solicitar dicas de hábitos saudáveis  
**Pré-condição**: Usuário acessa o chat da IA  
**Passos**:
1. Pedir dicas de hábitos alimentares
2. Aguardar resposta da IA
3. Verificar se as dicas são claras
4. Verificar se o tom é humanizado
5. Verificar se as dicas são práticas e aplicáveis

**Resultado Esperado**: IA fornece dicas claras e humanizadas

---

#### Pergunta sobre Dados do Usuário
**Cenário**: IA utiliza dados do perfil para responder  
**Pré-condição**: Usuário forneceu idade, peso e objetivo  
**Passos**:
1. Perguntar à IA sobre plano alimentar personalizado
2. Verificar se a IA considera os dados do perfil
3. Verificar se a resposta é personalizada
4. Verificar se as recomendações são adequadas ao perfil

**Resultado Esperado**: IA considera dados do perfil para responder

---

#### Recalcular Dieta com Alimentos Extras
**Cenário**: Adicionar alimentos e recalcular dieta  
**Pré-condição**: Usuário tem dieta inicial  
**Passos**:
1. Adicionar alimentos extras pelo chat
2. Solicitar recalculo da dieta
3. Verificar se a IA recalcula corretamente
4. Verificar se as calorias atualizadas são mostradas
5. Verificar se o resumo nutricional é atualizado

**Resultado Esperado**: Dieta recalculada corretamente com calorias atualizadas

---

#### Atualização de Perfil via Chat
**Cenário**: Atualizar dados do perfil pelo chat  
**Pré-condição**: Usuário autenticado  
**Passos**:
1. Enviar alterações de peso, altura ou restrições pelo chat
2. Verificar se a IA recebe e confirma os dados
3. Verificar se o perfil é atualizado corretamente
4. Fazer nova pergunta e verificar se a IA usa os novos dados

**Resultado Esperado**: Perfil atualizado e IA utiliza novos dados

---

### 1.2 Testes de Integração (Chat + Backend + IA)

#### Fluxo de Pergunta do Chat
**Cenário**: Validar fluxo completo de comunicação  
**Pré-condição**: Usuário autenticado  
**Passos**:
1. Enviar pergunta pelo chat
2. Verificar se backend recebe a requisição
3. Verificar se backend processa e envia para a IA
4. Verificar se a IA retorna resposta
5. Verificar se a resposta aparece corretamente no frontend

**Resultado Esperado**: Resposta da IA exibida corretamente no frontend

---

#### Atualização de Perfil com Efeito Imediato
**Cenário**: Atualizar perfil e verificar uso imediato  
**Pré-condição**: Usuário autenticado  
**Passos**:
1. Atualizar dados do perfil via chat
2. Verificar se backend salva as alterações
3. Fazer nova pergunta à IA
4. Verificar se a IA considera os novos dados na resposta

**Resultado Esperado**: IA considera novos dados nas próximas respostas

---

#### Upload de Foto de Refeição
**Cenário**: Analisar foto enviada pelo usuário  
**Pré-condição**: Usuário autenticado  
**Passos**:
1. Enviar foto pelo chat
2. Verificar se backend recebe a imagem
3. Verificar se backend envia para análise da IA
4. Aguardar resposta da análise
5. Verificar se a análise é exibida no frontend

**Resultado Esperado**: Análise da imagem exibida corretamente no frontend

---

### 1.3 Testes de Usabilidade / Qualidade das Respostas

#### Tom de Voz Consistente
**Cenário**: Verificar consistência da persona  
**Pré-condição**: Usuário conversa com a IA  
**Passos**:
1. Fazer várias perguntas diferentes
2. Observar o tom de voz em cada resposta
3. Verificar se o tom é consistente com a persona definida
4. Verificar se não há mudanças bruscas de estilo
5. Verificar se o tom é sempre amigável e profissional

**Resultado Esperado**: Tom de voz consistente com a persona

---

#### Respostas Coerentes com Perfil
**Cenário**: Validar personalização das respostas  
**Pré-condição**: Usuário tem perfil definido  
**Passos**:
1. Fazer perguntas sobre dieta e hábitos
2. Verificar se respostas consideram o perfil (idade, peso, objetivo)
3. Verificar se recomendações são adequadas
4. Verificar se há menção a restrições alimentares quando aplicável

**Resultado Esperado**: Respostas alinhadas com o perfil do usuário

---

#### Conversa Fluida e Natural
**Cenário**: Avaliar naturalidade da conversa  
**Pré-condição**: Usuário interage com o chat  
**Passos**:
1. Fazer perguntas em linguagem natural
2. Verificar se as respostas são claras
3. Verificar se não há termos técnicos desnecessários
4. Verificar se a IA evita respostas como "não tenho essa informação na base"
5. Verificar se a conversa flui naturalmente

**Resultado Esperado**: Respostas claras, naturais e sem termos técnicos desnecessários

---

### 1.4 Testes de Performance

#### Resposta Rápida do Chat
**Cenário**: Medir tempo de resposta  
**Pré-condição**: Usuário envia mensagem  
**Passos**:
1. Enviar mensagem pelo chat
2. Medir tempo até receber resposta
3. Verificar se o tempo é menor que 2 segundos
4. Testar com diferentes tipos de perguntas
5. Verificar se há indicador de loading

**Resultado Esperado**: Resposta exibida em menos de 2 segundos

---

#### Recalculo de Dieta em Tempo Real
**Cenário**: Testar performance do recalculo  
**Pré-condição**: Usuário tem dieta e adiciona alimentos  
**Passos**:
1. Adicionar alimentos extras
2. Solicitar recalculo da dieta
3. Medir tempo de processamento
4. Verificar se resultado aparece rapidamente
5. Verificar se não há erros durante processamento

**Resultado Esperado**: Resultado do recalculo aparece rapidamente sem erros

---

#### Processamento de Imagem
**Cenário**: Testar velocidade de análise de imagem  
**Pré-condição**: Usuário envia foto para análise  
**Passos**:
1. Fazer upload de foto de refeição
2. Verificar indicador de processamento
3. Medir tempo até receber análise
4. Verificar se a resposta é exibida rapidamente
5. Verificar qualidade da análise

**Resultado Esperado**: Análise exibida rapidamente no frontend

---

**Última atualização**: Novembro 2025  
**Status**: ✅

---

## 📖 Referências

- [Documentação do pytest](https://docs.pytest.org/)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
- [pytest-cov](https://pytest-cov.readthedocs.io/)

