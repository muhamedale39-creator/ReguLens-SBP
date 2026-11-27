from langchain_google_genai import ChatGoogleGenerativeAI ,GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
import os
from langchain_qdrant import QdrantVectorStore ,FastEmbedSparse ,RetrievalMode
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()
model = ChatGoogleGenerativeAI(model = 'gemini-3.5-flash-lite')
embed_model = GoogleGenerativeAIEmbeddings(model = 'gemini-embedding-001')

sparse = FastEmbedSparse(model_name= "Qdrant/bm25")

store = QdrantVectorStore.from_existing_collection(
    embedding=embed_model,
    sparse_embedding=sparse,
    retrieval_mode=RetrievalMode.HYBRID,
    collection_name='sbp',
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    check_compatibility = False
)

while True:
    question = input("\n Questions (Press Exit to Exit)").strip()
    if question.lower() == 'exit':
        break
    if not question:
        continue

    docs = store.similarity_search(question,k=5)
    context = '\n\n'.join(f'[{n}] {d.page_content}' for n ,d in enumerate(docs,1))

    prompt = ChatPromptTemplate.from_messages(
        [
            ('system' , "Answer using only the context below."
            "Cite source like [1]."
            'if the answer is not there say "Not Found".\n\n'
            "Context:\n{context}"),
            ("human" , "{question}")
        ]
    
    )

    chain = prompt | model
    response = chain.invoke({'context' : context,
                             'question' : question})

    print(response.text)
    if response.text.strip().rstrip(".").lower() == "not found":
        print('No Citations Found')
    else :
        print("\nRetrieved sources:")
        for n, d in enumerate(docs, 1):
            source = os.path.basename(d.metadata.get('source', 'Unknown'))
            page = d.metadata.get('page', 0) + 1
            print(f"[{n}] {source}, page {page}")