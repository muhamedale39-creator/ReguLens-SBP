from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
import os
from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()
model = ChatGoogleGenerativeAI(model='gemini-3.5-flash-lite')
embed_model = GoogleGenerativeAIEmbeddings(model='gemini-embedding-001')

sparse = FastEmbedSparse(model_name="Qdrant/bm25")

store = QdrantVectorStore.from_existing_collection(
    embedding=embed_model,
    sparse_embedding=sparse,
    retrieval_mode=RetrievalMode.HYBRID,
    collection_name='sbp',
    url=os.getenv("QDRANT_URL"),
    api_key=os.getenv("QDRANT_API_KEY"),
    check_compatibility=False
)

prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an expert regulatory compliance advisor specializing in State Bank of Pakistan (SBP) frameworks.\n\n"
        "Guidelines:\n"
        "- Answer directly and concisely in a natural, authoritative tone. NEVER use robotic meta-phrases like 'Based on the provided context', 'According to the given text', or 'The document states'.\n"
        "- Rely strictly on the facts in the Reference Material below. Do not bring in outside assumptions or unverified rules.\n"
        "- Cite sources naturally at the end of claims using bracketed numbers like or.\n"
        "- Format multi-part thresholds, slabs, or conditions as clean bullet points, preserving exact PKR figures, percentages, and timelines.\n"
        "- If the Reference Material does not cover the question, output ONLY: Information Related to Your Query is not Found\n\n"
        "Reference Material:\n{context}"
    ),
    ("human", "{question}")
])

chain = prompt | model


def ask_sbp(question: str, k: int = 5) -> dict:
    docs = store.similarity_search(question, k=k)
    context = '\n\n'.join(f'[{n}] {d.page_content}' for n, d in enumerate(docs, 1))

    response = chain.invoke({'context': context, 'question': question})
    answer = response.text

    if "not found" in answer.lower():
        return {"answer": answer, "sources": []}

    sources = []
    for n, d in enumerate(docs, 1):
        source = os.path.basename(d.metadata.get('source', 'Unknown'))
        page = d.metadata.get('page', 0) + 1
        sources.append({
            "index": n,
            "source": source,
            "page": page,
            "snippet": d.page_content[:250] + "..."
        })

    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    while True:
        question = input("\n Questions (Press Exit to Exit)").strip()
        if question.lower() == 'exit':
            break
        if not question:
            continue

        result = ask_sbp(question)
        print(result["answer"])
        if not result["sources"]:
            print('No Citations Found')
        else:
            print("\nRetrieved sources:")
            for s in result["sources"]:
                print(f"[{s['index']}] {s['source']}, page {s['page']}")
