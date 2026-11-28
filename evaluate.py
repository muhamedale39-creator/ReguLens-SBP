import os, time, json, requests

API_URL = os.getenv("API_URL", "https://sbp-compliance-copilot-1.onrender.com").rstrip("/")

# In 4 file names ko pehla page khol kar VERIFY karo
CORPORATE = "PRs-IPF-June-24"
MFB = "C1-Annex"
CREDIT_RISK = "C3-AnnexA_2"
AML = "CL33-Annex-B"

TESTS = [
    ("What is the minimum down payment for auto financing?", "PRs-Consumer", ["15%"]),
    ("What is the maximum tenure of auto finance for consumers?", "PRs-Consumer", ["seven|7"]),
    ("What is the debt burden limit for consumer financing?", "PRs-Consumer", ["50%"]),
    ("What is the maximum tenure of consumer personal loans?", "PRs-Consumer", ["5 years|five years", "educational"]),
    ("What is the maximum tenure for housing finance?", "SHSFD-C4-2026", ["30|thirty"]),
    ("What is the debt burden ratio for housing finance?", "SHSFD-C4-2026", ["65%|sixty-five"]),
    ("What is the annual sales turnover range of a Small Enterprise?", "Prudential_Regulations_for_SM", ["30 million", "400 million"]),
    ("What is the clean exposure limit against an SME?", "SME_Financ", ["50 million"]),
    ("What is the maximum unsecured agriculture financing to one person?", "PRsAgriApproved", ["5.0 million|5 million|5000000"]),
    ("What is the maximum tenure for livestock financing?", "PRsAgriApproved", ["ten years|10 years"]),
    ("What is the initial capital requirement for an EMI?", "C3-Enclosure-Regulations-EMIs", ["200 million"]),
    ("Where must an EMI keep funds received from customers?", "C3-Enclosure-Regulations-EMIs", ["trust account"]),
    ("Compare the pilot stage or license grant MCR of a Digital Retail Bank and a Digital Full Bank.", "digital_banks", ["1.5", "6.5"]),
    ("What is the minimum transition phase of a Digital Retail Bank?", "digital_banks", ["three|3"]),
    ("What is the minimum free lookup period for subscription based banking services?", "bcfrf", ["15 days|15 (fifteen) days|fifteen days"]),
    ("Within what time must a bank acknowledge a customer complaint?", "bcfrf", ["48 hours"]),
    ("What is the minimum CET1 ratio under the Basel III instructions?", "Basel_III", ["6.0%|6%"]),
    ("What is the Tier 1 leverage ratio under Basel III?", "Basel_III", ["3%"]),
    ("How many Shariah scholars must a Shariah Board of an Islamic bank have?", "IFPD-2024-C8", ["three|3"]),
    ("Within how many hours must cyber security breaches be reported to SBP by financial institutions?", "BPRD-2017-C5", ["48|forty eight"]),
    ("Which activities can financial institutions not outsource?", "BPRD-2019-C6", ["decision", "confidentiality"]),
    ("What is the clean financing limit for a single obligor in corporate banking?", CORPORATE, ["2 million|2000000"]),
    ("What is the maximum general loan size of a microfinance bank?", MFB, ["500000|0.5 million"]),
    ("What is the maximum aggregate exposure to one counterparty in the regulatory retail portfolio?", CREDIT_RISK, ["300 million"]),
    ("For how long must customer due diligence records be kept after the relationship ends?", AML, ["ten years|10 years"]),
]

OUT_OF_SCOPE = [
    "What is the current KIBOR rate today?",
    "What is the federal income tax slab for salaried individuals in Pakistan?",
    "Who won the cricket world cup in 1992?",
    "How do I apply for a Pakistani passport?",
    "What is the share price of HBL today?",
]


def ask(question):
    try:
        start = time.time()
        res = requests.post(f"{API_URL}/ask", json={"question": question, "k": 8}, timeout=90)
        res.raise_for_status()
        return res.json(), time.time() - start
    except Exception as e:
        print("ERROR:", question, "|", e)
        return None, 0
    finally:
        time.sleep(10)


def average(values, scale=1):
    return round(sum(values) / len(values) * scale, 2) if values else 0


hits, facts, refusals, latencies, details = [], [], [], [], []
cases = TESTS + [(q, None, []) for q in OUT_OF_SCOPE]

for question, file, keywords in cases:
    data, latency = ask(question)
    if data is None:
        continue
    latencies.append(latency)
    answer = data.get("answer", "")
    text = answer.lower().replace(",", "")
    result = {"question": question, "answer": answer}

    if file is None:
        result["passed"] = "not found" in text
        refusals.append(result["passed"])
    else:
        result["passed"] = any(file in str(s.get("source", "")) for s in data.get("sources", []))
        hits.append(result["passed"])
        result["facts"] = average([any(o in text for o in k.split("|")) for k in keywords])
        facts.append(result["facts"])

    details.append(result)
    print(result["passed"], result.get("facts", ""), "|", question)

summary = {
    "completed": f"{len(details)}/{len(cases)}",
    "source_hit_pct": average(hits, 100),
    "fact_coverage_pct": average(facts, 100),
    "guardrail_pct": average(refusals, 100),
    "avg_latency_sec": average(latencies),
}
print(summary)

with open("eval_results.json", "w", encoding="utf-8") as f:
    json.dump({"summary": summary, "details": details}, f, indent=2)