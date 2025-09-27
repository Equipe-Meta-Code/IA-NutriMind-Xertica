import os
import chromadb
import pandas as pd
import camelot
import fitz
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter

SOURCE_DIRECTORY = "source_documents"
PERSIST_DIRECTORY = "chroma_db"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
BATCH_SIZE = 1000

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

    if not all_chunks:
        print("Nenhum chunk foi gerado a partir dos documentos.")
        return

   
    print(f"Carregando modelo de embedding: {EMBEDDING_MODEL}...")
    embedding_model = SentenceTransformer(EMBEDDING_MODEL)

 
    print("Gerando embeddings (isso pode levar um tempo)...")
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