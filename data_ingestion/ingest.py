import os
import chromadb
import pandas as pd
import camelot
import fitz
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter
import nltk
from nltk.corpus import wordnet
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

SOURCE_DIRECTORY = "source_documents"
PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 300
CHUNK_OVERLAP = 40
BATCH_SIZE = 1000

def setup_nltk():
    """Baixa todos os pacotes NLTK necessários."""
    print("Verificando e baixando todos os pacotes NLTK necessários...")
    
    # Lista de todos os pacotes que agora sabemos que são necessários
    pacotes = [
        'punkt', 
        'punkt_tab',  # Que descobrimos no erro anterior
        'averaged_perceptron_tagger', 
        'averaged_perceptron_tagger_eng', # O pacote que faltou agora
        'wordnet', 
        'omw-1.4'
    ]
    
    for pacote in pacotes:
        print(f"--- Verificando/Baixando: {pacote} ---")
        # Usamos quiet=False para ver o que acontece (se dá erro 429 ou sucesso)
        # O nltk.download é inteligente, ele não baixa de novo se já existir
        nltk.download(pacote, quiet=False) 
        
    print("--- Verificação de pacotes NLTK concluída ---")

def get_wordnet_pos(treebank_tag):
    """Converte tags POS do NLTK para o formato do WordNet."""
    if treebank_tag.startswith('J'):
        return wordnet.ADJ
    elif treebank_tag.startswith('V'):
        return wordnet.VERB
    elif treebank_tag.startswith('N'):
        return wordnet.NOUN
    elif treebank_tag.startswith('R'):
        return wordnet.ADV
    else:
        return wordnet.NOUN # Padrão

def lemmatize_text(text):
    """Lematiza um texto usando NLTK e POS-tagging."""
    lemmatizer = WordNetLemmatizer()
    tokens = word_tokenize(text.lower())
    pos_tags = nltk.pos_tag(tokens)
    lemmatized_words = [lemmatizer.lemmatize(word, get_wordnet_pos(tag)) for word, tag in pos_tags]
    return " ".join(lemmatized_words)

def extract_text_from_pdf(file_path):
    """Extrai texto e tabelas de um arquivo PDF."""
    print(f"Extraindo dados de: {file_path}")
    full_text = ""


    try:
        tables = camelot.read_pdf(file_path, pages='all', line_scale=40)
        if tables.n > 0:
            for table in tables:
                full_text += table.df.to_string() + "\n\n"
    except Exception as e:
        print(f"  - Não foi possível extrair tabelas com Camelot: {e}")

    try:
        doc = fitz.open(file_path)
        for page in doc:
            full_text += page.get_text() + "\n"
        doc.close()
    except Exception as e:
        print(f"  - Não foi possível extrair texto com PyMuPDF: {e}")

    return full_text

def extract_text_from_xlsx(file_path):
    """Extrai texto de todas as planilhas de um arquivo XLSX."""
    print(f"Extraindo dados de: {file_path}")
    try:
        xls = pd.ExcelFile(file_path)
        full_text = ""
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet_name)
            full_text += df.to_string() + "\n\n"
        return full_text
    except Exception as e:
        print(f"  - Não foi possível extrair de XLSX: {e}")
        return ""

def load_documents():
    """Carrega documentos de 'source_documents' e extrai o texto."""
    documents = []
    for filename in os.listdir(SOURCE_DIRECTORY):
        file_path = os.path.join(SOURCE_DIRECTORY, filename)
        text = ""
        if filename.endswith(".pdf"):
            text = extract_text_from_pdf(file_path)
        elif filename.endswith((".xlsx", ".xls")):
            text = extract_text_from_xlsx(file_path)

        if text:
            documents.append({"text": text, "source": filename})
    return documents

def process_and_store_documents():
    """Função principal para carregar, processar e armazenar os documentos."""
 
    setup_nltk() # Adicionado: Baixa os pacotes NLTK
 
    print("Carregando documentos...")
    docs = load_documents()
    if not docs:
        print("Nenhum documento encontrado. Verifique a pasta 'source_documents'.")
        return


    print("Dividindo documentos em chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    all_chunks = []
    for doc in docs:
        chunks = text_splitter.split_text(doc["text"])
        for chunk in chunks:
            all_chunks.append({"text": chunk, "source": doc["source"]})

    # --- Bloco de Lematização Adicionado ---
    print(f"Iniciando lematização de {len(all_chunks)} chunks...")
    lemmatized_chunks_data = []
    for i, chunk_data in enumerate(all_chunks):
        if (i + 1) % 500 == 0: # Log de progresso
            print(f"  - Lematizando chunk {i + 1}/{len(all_chunks)}")
        lemmatized_text = lemmatize_text(chunk_data["text"])
        lemmatized_chunks_data.append({"text": lemmatized_text, "source": chunk_data["source"]})
    all_chunks = lemmatized_chunks_data # Substitui chunks originais pelos lematizados
    print("Lematização concluída.")
    # --- Fim do Bloco ---

    if not all_chunks:
        print("Nenhum chunk foi gerado a partir dos documentos.")
        return

   
    print(f"Carregando modelo de embedding: {EMBEDDING_MODEL}...")
    embedding_model = SentenceTransformer(EMBEDDING_MODEL)

 
    print("Gerando embeddings (isso pode levar um tempo)...")
    # Agora [chunk["text"] for chunk in all_chunks] usa o texto lematizado
    embeddings = embedding_model.encode([chunk["text"] for chunk in all_chunks], show_progress_bar=True)

    documents_to_store = [chunk["text"] for chunk in all_chunks]
    metadatas_to_store = [{"source": chunk["source"]} for chunk in all_chunks]
    ids_to_store = [f"id_{i}" for i in range(len(all_chunks))]

    
    print(f"Conectando ao ChromaDB e persistindo em: '{PERSIST_DIRECTORY}'...")
    client = chromadb.PersistentClient(path=PERSIST_DIRECTORY)
    collection = client.get_or_create_collection(name="nutrimind_knowledge")

    total_batches = (len(all_chunks) + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, len(all_chunks), BATCH_SIZE):
        batch_end = i + BATCH_SIZE
        print(f"Adicionando lote {i//BATCH_SIZE + 1}/{total_batches} ao ChromaDB...")

        collection.add(
            ids=ids_to_store[i:batch_end],
            embeddings=embeddings[i:batch_end],
            documents=documents_to_store[i:batch_end],
            metadatas=metadatas_to_store[i:batch_end]
        )

    print("\n--- Processo concluído! ---")
    print(f"{len(all_chunks)} chunks foram processados e armazenados com sucesso.")
    print(f"O banco de dados vetorial está salvo em '{PERSIST_DIRECTORY}'.")