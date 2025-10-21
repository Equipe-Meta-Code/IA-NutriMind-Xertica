# IA-NutriMind-Xertica

## Passos para rodar o agente:
```
cd IA-NutriMind-Xertica
```

### Crie o ambiente virtual
```
python -m venv venv
```

### Ative o ambiente virtual
```
.\venv\Scripts\activate
```

### Instale as dependências do backend
```
pip install -r requirements.txt
```

### Crie o Arquivo de Variáveis de Ambiente
O agente precisa de uma chave de API para o modelo Gemini. Modifique o arquivo ```.env``` na pasta ```nutrimind_agent``` e adicione sua chave.
```
GEMINI_API_KEY="SUA_CHAVE_DE_API_AQUI"
```

### Indexando os Dados (RAG)
Este passo só precisa ser executado uma vez, e pode demorar um pouco (cerca de 20 minutos). Ele irá ler seus documentos e armazenar os dados no banco de dados vetorial para que o agente possa consultá-los.
```
python main.py
```

### Rodando a Aplicação
```
python server.py
```

## Desenvolvimento e Testes
Rodar o Agente no ADK Web (Interface de Debug)
Para testar o agente isoladamente, sem o servidor Flask ou o frontend, você pode usar a interface web do ADK.

```
adk web
```
Abra o navegador no endereço fornecido e selecione ```nutrimind_agent``` no menu superior para interagir diretamente com ele.
