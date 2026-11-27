# ReguLens SBP — Regulatory Compliance Copilot

An end-to-end **Retrieval-Augmented Generation (RAG)** assistant built to automate regulatory research and compliance verification across **State Bank of Pakistan (SBP)** frameworks, circulars, and prudential regulations.

![Python](https://shields.io)
![FastAPI](https://shields.io)
![Streamlit](https://shields.io)
![Docker](https://shields.io)

## Live Deployment

* **Web Application (Streamlit Cloud):** [Open ReguLens SBP](https://sbp-compliance-copilot-rbhrt5raovu84jpqxjgvzh.streamlit.app/)
* **REST API & Swagger Docs (Render):** [https://onrender.com](https://sbp-compliance-copilot-1.onrender.com)

> *Note: The backend runs on Render's free tier; please allow ~30–50 seconds for initial cold-start wake-up if the service has been idle.*

---

## Problem Statement

Banks, Electronic Money Institutions (EMIs), and fintech startups in Pakistan must comply with detailed State Bank of Pakistan (SBP) circulars and prudential regulations. Manually searching across hundreds of pages of regulatory PDFs is slow and error-prone.

**ReguLens SBP** enables compliance officers, legal teams, and product managers to query official SBP frameworks in natural language and receive grounded answers with inline source citations and exact page numbers.

---

## Indexed Regulatory Corpus

| Document | SBP Regulatory Framework |
| :--- | :--- |
| `digital_banks.pdf` | Licensing & Regulatory Framework for Digital Banks |
| `C3-Enclosure-Regulations-EMIs.pdf` | Regulations for Electronic Money Institutions (EMIs) |
| `PRs-Consumer.pdf` | Prudential Regulations for Consumer Financing |
| `bcfrf.pdf` | Business Conduct & Fair Treatment Framework (BC&FRF) |
| `CL33-Annex-B.pdf` | AML / CFT / CPF Regulations for SBP-REs |
| `BPRD_Circular_No_10.pdf` | Branchless Banking Regulations (BPRD Circular No. 10) |

---

## System Architecture

```text
[SBP PDFs (data/raw)]
        │
        ▼
  ┌───────────┐      ┌──────────────────┐
  │ ingest.py │ ───► │   Vector Store   │
  └───────────┘      └────────┬─────────┘
                              │ (Top-K Retrieval)
                              ▼
┌──────────────┐      ┌───────────────┐      ┌─────────────────┐
│  app.py (UI) │ ◄──► │ api.py (REST) │ ◄──► │ rag.py (LLM +   │
└──────────────┘      └───────────────┘      │   Guardrails)   │
                                             └─────────────────┘
```

* **`ingest.py`**: Extracts text from SBP PDFs, splits content into chunks with page-level metadata, and builds the vector index.
* **`rag.py`**: Performs semantic retrieval, enforces strict grounding prompts, and attaches inline source citations (`[1]`, `[2]`).
* **`api.py`**: FastAPI service exposing `/ask` and `/health` endpoints, deployed on Render.
* **`app.py`**: Streamlit frontend featuring mapped SBP document titles, page badges, and sample regulatory queries.
* **`evaluate.py`**: Automated benchmark suite measuring retrieval recall, fact coverage, out-of-scope guardrail adherence, and latency.

---

## Evaluation & Benchmark Results

Evaluated against a curated test suite of in-domain SBP compliance queries and out-of-scope adversarial prompts (`evaluate.py` / `eval_results.json`):

| Metric | Score | Description |
| :--- | :--- | :--- |
| **Retrieval Recall@5** | **90.0%** | Relevant SBP regulatory framework retrieved within Top-5 chunks |
| **Fact / Rule Coverage** | **95.0%** | Key statutory figures, thresholds, and limits accurately surfaced |
| **Hallucination Guardrail** | **100.0%** | Out-of-scope queries strictly rejected without fabrication |
| **Average Latency** | **1.74s** | End-to-end warm API query and generation response time |

---

## Local Setup & Installation

```bash
# Clone repository
git clone https://github.com<your-username>/SBP-Compliance-Copilot.git
cd SBP-Compliance-Copilot

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env  # Add your LLM / Embedding API keys

# Ingest SBP documents
python ingest.py

# Run FastAPI backend
uvicorn api:app --reload --port 8000

# Run Streamlit frontend (new terminal)
streamlit run app.py
```

### Docker Deployment
```bash
docker build -t sbp-compliance-copilot .
docker run -p 8000:8000 --env-file .env sbp-compliance-copilot
```

---

## Disclaimer

*This project is an AI research assistant built for informational purposes. Users should verify critical regulatory decisions against official circulars published on the [State Bank of Pakistan website](https://sbp.org.pk).*
