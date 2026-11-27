from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path
from langchain_qdrant import QdrantVectorStore , FastEmbedSparse ,RetrievalMode
from langchain_google_genai import ChatGoogleGenerativeAI , GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
import os
import time

load_dotenv()

model = GoogleGenerativeAIEmbeddings(model = 'gemini-embedding-001')

pages = []

for pdf in Path("data/raw").glob("*.pdf"):
    pages += PyMuPDFLoader(str(pdf)).load()

splitter = RecursiveCharacterTextSplitter(
    chunk_size = 1200,
    chunk_overlap = 200
)

chunks = splitter.split_documents(pages)

sparse = FastEmbedSparse(model_name='Qdrant/bm25')
store = QdrantVectorStore.from_documents(
    chunks[:90],
    embedding=model,
    sparse_embedding = sparse,
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    retrieval_mode = RetrievalMode.HYBRID,
    collection_name='sbp',
    force_recreate = True,
    timeout = 60,
    batch_size = 10
)

for i in range(90,len(chunks),90):
    print("Stored so far" , i , "waiting 60 seconds")
    time.sleep(62)
    store.add_documents(chunks[i:i+90] , batch_size = 10)

print(len(chunks))
print("Stored" , store.client.count('sbp').count)