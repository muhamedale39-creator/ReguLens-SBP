import os
import html
import requests
import streamlit as st

st.set_page_config(
    page_title="ReguLens SBP | Compliance Copilot",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Substring-based metadata mapping for all 16 indexed SBP PDFs
DOCUMENT_META = [
    ("bcfrf", "Business Conduct & Fair Treatment Framework (BC&FRF)", "Consumer Protection"),
    ("C3-Enclosure-Regulations-EMIs", "Regulations for Electronic Money Institutions (EMIs)", "EMI Regulations"),
    ("digital_banks", "Licensing & Regulatory Framework for Digital Banks", "Digital Banking"),
    ("CL33-Annex-B", "AML / CFT / CPF Regulations for SBP-REs", "AML / CFT"),
    ("PRs-Consumer", "Prudential Regulations for Consumer Financing", "Consumer Finance"),
    ("BPRD_Circular_No_10", "Branchless Banking Regulations (BPRD Circular No. 10)", "Branchless Banking"),
    ("Basel_III", "Instructions for Basel III Implementation in Pakistan", "Basel III / Capital"),
    ("BPRD-2017-C5", "Enterprise Technology Governance & Risk Management", "Cyber Security"),
    ("BPRD-2019-C6", "Framework for Enterprise Risk Management & Outsourcing", "Outsourcing"),
    ("C1-Annex", "Prudential Regulations for Microfinance Banks (MFBs)", "Microfinance"),
    ("C3-AnnexA_2", "Credit Risk Management & Regulatory Retail Portfolio", "Credit Risk"),
    ("IFPD-2024-C8", "Shariah Governance Framework for Islamic Banking", "Islamic Banking"),
    ("PRsAgriApproved", "Prudential Regulations for Agriculture Financing", "Agri Finance"),
    ("PRs-IPF-June-24", "Prudential Regulations for Corporate / Commercial Banking", "Corporate Banking"),
    ("SHSFD-C4-2026", "Prudential Regulations for Housing Finance", "Housing Finance"),
    ("Prudential_Regulations_for_SM", "Prudential Regulations for SME Financing", "SME Finance"),
]


def format_source_meta(raw_path: str) -> dict:
    filename = os.path.basename(str(raw_path).replace("\\", "/"))
    lower_name = filename.lower()
    for key, title, tag in DOCUMENT_META:
        if key.lower() in lower_name:
            return {"title": title, "tag": tag}
    return {"title": filename, "tag": "SBP Circular"}


st.markdown(
    """
    <style>
    .main-header {
        background: linear-gradient(135deg, #064e3b 0%, #047857 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        color: #ffffff;
        margin-bottom: 1.25rem;
        box-shadow: 0 4px 12px rgba(6, 78, 59, 0.15);
    }
    .main-header h1 {
        margin: 0;
        font-size: 1.9rem;
        font-weight: 700;
        letter-spacing: -0.5px;
        color: #ffffff;
    }
    .main-header p {
        margin: 0.4rem 0 0 0;
        opacity: 0.9;
        font-size: 0.98rem;
        color: #ecfdf5;
    }
    .source-card {
        background-color: rgba(4, 120, 87, 0.06);
        border: 1px solid rgba(4, 120, 87, 0.2);
        border-left: 4px solid #047857;
        padding: 0.8rem 1rem;
        border-radius: 6px;
        margin-bottom: 0.6rem;
        font-size: 0.9rem;
    }
    .source-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.4rem;
        margin-bottom: 0.3rem;
    }
    .source-title {
        font-weight: 600;
        color: #059669;
    }
    .source-badges {
        display: flex;
        gap: 0.4rem;
        align-items: center;
    }
    .badge-tag {
        background-color: rgba(4, 120, 87, 0.12);
        color: #059669;
        padding: 0.12rem 0.5rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-page {
        background-color: rgba(100, 116, 139, 0.15);
        padding: 0.12rem 0.5rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .source-snippet {
        opacity: 0.85;
        font-style: italic;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_sources(sources: list):
    if not sources:
        return
    with st.expander(f"Sources ({len(sources)})"):
        for src in sources:
            meta = format_source_meta(src.get("source", ""))
            safe_title = html.escape(meta["title"])
            safe_tag = html.escape(meta["tag"])
            safe_page = html.escape(str(src.get("page", "")))
            safe_idx = html.escape(str(src.get("index", "")))
            safe_snippet = html.escape(str(src.get("snippet", "")).strip())

            st.markdown(
                f"""
                <div class="source-card">
                    <div class="source-header">
                        <div class="source-title">[{safe_idx}] {safe_title}</div>
                        <div class="source-badges">
                            <span class="badge-tag">{safe_tag}</span>
                            <span class="badge-page">Page {safe_page}</span>
                        </div>
                    </div>
                    <div class="source-snippet">"{safe_snippet}"</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


try:
    default_api = st.secrets["API_URL"]
except Exception:
    default_api = os.getenv("API_URL", "https://sbp-compliance-copilot-1.onrender.com")

WELCOME_MESSAGE = {
    "role": "assistant",
    "content": "Ask any regulatory question across 16 indexed State Bank of Pakistan circulars and frameworks.",
    "sources": [],
}

with st.sidebar:
    st.subheader("Settings")
    api_url = st.text_input("Backend API URL", value=default_api).rstrip("/")
    top_k = st.slider("Top K Chunks", min_value=2, max_value=12, value=8)

    if st.button("Check API Status", use_container_width=True):
        try:
            res = requests.get(f"{api_url}/health", timeout=15)
            if res.status_code == 200:
                st.success("API Online")
            else:
                st.warning(f"Status: {res.status_code}")
        except Exception:
            st.error("API Unreachable")

    st.divider()
    with st.expander(f"Indexed Frameworks ({len(DOCUMENT_META)})", expanded=False):
        for _, title, _ in DOCUMENT_META:
            st.markdown(f"- {title}")

    st.divider()
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = [WELCOME_MESSAGE]
        st.session_state.last_pill = None
        st.rerun()

st.markdown(
    """
    <div class="main-header">
        <h1>ReguLens SBP</h1>
        <p>Regulatory Compliance Assistant across 16 State Bank of Pakistan Frameworks</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = [WELCOME_MESSAGE]

if "last_pill" not in st.session_state:
    st.session_state.last_pill = None

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        render_sources(msg.get("sources", []))


def ask_api(question: str):
    st.session_state.messages.append({"role": "user", "content": question, "sources": []})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching SBP frameworks..."):
            try:
                res = requests.post(
                    f"{api_url}/ask",
                    json={"question": question, "k": top_k},
                    timeout=90,
                )
                res.raise_for_status()
                data = res.json()

                answer = data.get("answer", "Not Found")
                sources = data.get("sources", [])

                st.markdown(answer)
                render_sources(sources)

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer, "sources": sources}
                )

            except requests.exceptions.Timeout:
                st.error("Request timed out. The server may be waking up, please retry.")
            except requests.exceptions.RequestException as e:
                st.error(f"Connection error: {e}")


samples = [
    "Compare MCR for a Digital Retail Bank vs a Digital Full Bank.",
    "What is the minimum CET1 ratio and Tier 1 leverage ratio under Basel III?",
    "What is the annual sales turnover range of a Small Enterprise?",
    "Within how many hours must cyber security breaches be reported to SBP?",
]

picked = st.pills("Suggested questions", samples, label_visibility="collapsed")
user_input = st.chat_input("Ask a question about SBP regulations...")

if picked and picked != st.session_state.last_pill:
    st.session_state.last_pill = picked
    ask_api(picked)
    st.rerun()
elif user_input:
    ask_api(user_input)