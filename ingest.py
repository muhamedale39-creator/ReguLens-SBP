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

for pdf in sorted(Path("data/raw").glob("*.pdf")):
    pages += PyMuPDFLoader(str(pdf)).load()

splitter = RecursiveCharacterTextSplitter(
    chunk_size = 3500,
    chunk_overlap = 400
)

chunks = splitter.split_documents(pages)
print(len(chunks))
sparse = FastEmbedSparse(model_name='Qdrant/bm25')
store = QdrantVectorStore.from_documents(
    chunks[:25],
    embedding=model,
    sparse_embedding = sparse,
    url=os.getenv("QDRANT_URL"),
    ids = list(range(25)),
    api_key=os.getenv("QDRANT_API_KEY"),
    retrieval_mode = RetrievalMode.HYBRID,
    collection_name='sbp',
    force_recreate = False,
    timeout = 60,
    batch_size = 10
)

for i in range(25,len(chunks),25):
    print("Stored so far" , i , "waiting 60 seconds")
    time.sleep(62)
    batch= chunks[i:i+25]
    store.add_documents(batch,ids = list(range(i,i+len(batch))))

print(len(chunks))
print("Stored" , store.client.count('sbp').count)