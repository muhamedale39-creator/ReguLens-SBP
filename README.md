# ReguLens SBP | Regulatory Compliance Copilot

An end-to-end **Hybrid Retrieval-Augmented Generation (RAG)** assistant built to automate regulatory research and compliance verification across **16 State Bank of Pakistan (SBP)** frameworks, circulars, and prudential regulations.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Qdrant Cloud](https://img.shields.io/badge/Qdrant-Hybrid_Search-DC244C)
![Gemini](https://img.shields.io/badge/Google_Gemini-API-4285F4?logo=google&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

## Live Deployment

- **Web Application (Streamlit Cloud):** [Open ReguLens SBP](https://sbp-compliance-copilot-rbhrt5raovu84jpqxjgvzh.streamlit.app/)
- **REST API & Swagger Docs (Render):** [Open API Docs](https://sbp-compliance-copilot-1.onrender.com/docs)

> *Note: The backend runs on Render's free tier. Allow ~30 to 50 seconds for initial cold-start wake-up if the service has been idle.*

---

## Problem Statement

Banks, Electronic Money Institutions (EMIs), and fintech startups in Pakistan must comply with detailed State Bank of Pakistan (SBP) circulars and prudential regulations. Manually searching across hundreds of pages of regulatory PDFs is slow and prone to oversight.

**ReguLens SBP** enables compliance officers, legal teams, and product managers to query 16 official SBP frameworks in natural language and receive grounded answers with inline source citations and exact page numbers.

---

## Indexed Regulatory Corpus (16 Frameworks, 650 Chunks)

| Document | SBP Regulatory Framework |
| :--- | :--- |
| `Basel_III_Instructions.pdf` | Instructions for Basel III Implementation in Pakistan |
| `bcfrf.pdf` | Business Conduct & Fair Treatment Framework (BC&FRF) |
| `BPRD_Circular_No_10.pdf` | Branchless Banking Regulations (BPRD Circular No. 10) |
| `BPRD-2017-C5-Annex.pdf` | Enterprise Technology Governance & Risk Management (Cyber Security) |
| `BPRD-2019-C6-Annex-II.pdf` | Framework for Enterprise Risk Management & Outsourcing |
| `C1-Annex.pdf` | Prudential Regulations for Microfinance Banks (MFBs) |
| `C3-AnnexA_2.pdf` | Credit Risk Management & Regulatory Retail Portfolio |
| `C3-Enclosure-Regulations-EMIs.pdf` | Regulations for Electronic Money Institutions (EMIs) |
| `CL33-Annex-B.pdf` | AML / CFT / CPF Regulations for SBP-REs |
| `digital_banks.pdf` | Licensing & Regulatory Framework for Digital Banks |
| `IFPD-2024-C8-Annex.pdf` | Shariah Governance Framework for Islamic Banking |
| `PRsAgriApproved.pdf` | Prudential Regulations for Agriculture Financing |
| `PRs-Consumer.pdf` | Prudential Regulations for Consumer Financing |
| `PRs-IPF-June-24.pdf` | Prudential Regulations for Corporate / Commercial Banking |
| `SHSFD-C4-2026-Annex.pdf` | Prudential Regulations for Housing Finance |
| `Updated_Prudential_Regulations_for_SMEs.pdf` | Prudential Regulations for SME Financing |

---

## System Architecture

```text
[16 SBP PDFs (data/raw)]
        │
        ▼ (PyMuPDFLoader + RecursiveCharacterTextSplitter -> 650 chunks)
┌──────────────────────────────────────────────────────────┐
│ ingest.py: gemini-embedding-001 + FastEmbed (Qdrant/bm25) │
└────────────────────────────┬─────────────────────────────┘
                             │ (Rate-limited batch upsert with retry)
                             ▼
               ┌───────────────────────────┐
               │ Qdrant Cloud (Hybrid Mode)│
               └─────────────┬─────────────┘
                             │ (Dense + BM25 Top-8 Retrieval)
                             ▼
┌──────────────┐      ┌───────────────┐      ┌──────────────────────────┐
│  app.py (UI) │ ◄──► │ api.py (REST) │ ◄──► │ rag.py (Gemini 3.5 Flash │
└──────────────┘      └───────────────┘      │   Lite + Strict Prompts) │
                                             └──────────────────────────┘
```

- **`ingest.py`**: Extracts text using `PyMuPDFLoader`, splits documents into 650 chunks, generates dense embeddings (`gemini-embedding-001`) and sparse vectors (`Qdrant/bm25` via FastEmbed), and upserts them into **Qdrant Cloud** (`collection_name='sbp'`) using rate-limited batching with automatic retry handling.
- **`rag.py`**: Queries **Qdrant Cloud** in `RetrievalMode.HYBRID` to combine semantic similarity with exact lexical matching, passing top-k chunks (default `k=8`) to **`gemini-3.5-flash-lite`** with strict grounding prompts and page-level citations.
- **`api.py`**: FastAPI service exposing `/ask` and `/health` endpoints with Pydantic validation, deployed on Render.
- **`app.py`**: Streamlit frontend mapping raw filenames to official SBP framework titles, category tags, and page badges.
- **`dockerfile`**: Pre-caches the `Qdrant/bm25` FastEmbed model at build time to eliminate cold-start model download overhead.
- **`evaluate.py`**: Automated benchmark suite measuring retrieval hit rate, fact coverage, out-of-scope guardrail adherence, and latency.

---

## Evaluation & Benchmark Results

Evaluated against a 30-question benchmark (25 in-domain SBP compliance queries across indexed frameworks and 5 out-of-scope adversarial prompts) in `evaluate.py` / `eval_results.json`:

| Metric | Score | Description |
| :--- | :--- | :--- |
| **Source Retrieval Hit Rate@8** | **100.0%** | Expected SBP regulatory framework retrieved within Top-8 hybrid chunks |
| **Fact / Rule Coverage** | **96.0%** | Key statutory figures, thresholds, and limits accurately surfaced |
| **Out-of-Scope Guardrail** | **100.0%** | Out-of-scope queries strictly rejected without fabrication |
| **Average Latency** | **3.66s** | End-to-end API query and generation response time on Render |

---

## Local Setup & Installation

```bash
# Clone repository
git clone https://github.com/muhamedale39-creator/ReguLens-SBP.git
cd ReguLens-SBP

# Install dependencies
pip install -r requirements.txt

# Configure environment variables (.env)
# GOOGLE_API_KEY=...
# QDRANT_URL=...
# QDRANT_API_KEY=...

# Ingest SBP documents into Qdrant Cloud
python ingest.py

# Run FastAPI backend
uvicorn api:app --reload --port 8000

# Run Streamlit frontend (new terminal)
streamlit run app.py
```

### Docker Deployment

```bash
docker build -t regulens-sbp .
docker run -p 8000:8000 --env-file .env regulens-sbp
```

---

## Disclaimer

*This project is an AI research assistant built for informational purposes. Users should verify critical regulatory decisions against official circulars published on the [State Bank of Pakistan website](https://sbp.org.pk).*