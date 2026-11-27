from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from rag import ask_sbp

app = FastAPI(
    title="SBP Compliance Copilot API",
    description="Hybrid RAG API for State Bank of Pakistan Regulatory Frameworks",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=2)
    k: int = Field(default=5, ge=1, le=10)


class SourceCitation(BaseModel):
    index: int
    source: str
    page: int
    snippet: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]

@app.get("/")
def root():
    return {"message": "SBP Compliance Copilot API is running", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "ok", "collection": "sbp"}


@app.post("/ask", response_model=QueryResponse)
def ask_question(payload: QueryRequest):
    try:
        return ask_sbp(payload.question, payload.k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
