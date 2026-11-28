from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from dotenv import load_dotenv
import os
import re  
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

NOT_FOUND = "Information Related to Your Query is not Found" 

prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an expert regulatory compliance advisor specializing in State Bank of Pakistan (SBP) frameworks.\n\n"
        "Guidelines:\n"
        "- Answer directly and concisely in a natural, authoritative tone. NEVER use robotic meta-phrases like 'Based on the provided context', 'According to the given text', or 'The document states'.\n"
        "- Rely strictly on the facts in the Reference Material below. Do not bring in outside assumptions or unverified rules.\n"
        "- Cite sources naturally at the end of claims using bracketed numbers like [1] or [2][3].\n"  # CHANGED (fixed the broken examples)
        "- Format multi-part thresholds, slabs, or conditions as clean bullet points, preserving exact PKR figures, percentages, and timelines.\n"
        "- If the Reference Material only partly answers the question, answer the part it covers and clearly state what is not covered.\n"  # NEW
        f"- If the Reference Material has nothing relevant to the question, output ONLY: {NOT_FOUND}\n\n"  # CHANGED
        "Reference Material:\n{context}"
    ),
    ("human", "{question}")
])

chain = prompt | model

expand_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "Rewrite the user's question as a search query for SBP regulatory documents. "
        "Keep the original meaning and add likely formal terms and synonyms used in regulations "
        "(e.g. CDD -> customer due diligence, KYC, customer identification, AML/CFT; "
        "MCR -> minimum capital requirement; DBR -> debt burden ratio). "
        "Return only the query, no explanation."
    ),
    ("human", "{question}")
])

expand_chain = expand_prompt | model



def expand_query(question: str) -> str:
    try:
        expanded = expand_chain.invoke({'question': question}).text.strip()
        return f"{question} {expanded}" if expanded else question
    except Exception:
        return question


def ask_sbp(question: str, k: int = 8) -> dict:  
    docs = store.similarity_search(expand_query(question), k=k)  
    context = '\n\n'.join(f'[{n}] {d.page_content}' for n, d in enumerate(docs, 1))

    response = chain.invoke({'context': context, 'question': question})
    answer = response.text

    if answer.strip().startswith(NOT_FOUND): 
        return {"answer": answer, "sources": []}

    
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    if not cited:
        cited = set(range(1, len(docs) + 1))

    sources = []
    for n, d in enumerate(docs, 1):
        if n not in cited:  # NEW
            continue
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