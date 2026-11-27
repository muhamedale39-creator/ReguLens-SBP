import os
import time
import json
import requests

API_URL = os.getenv("API_URL", "https://sbp-compliance-copilot-1.onrender.com").rstrip("/")
TEST_CASES = [
    {   "question": "What are the auto financing down payment and used car age limits?",
        "expected_source": "PRs-Consumer.pdf",
        "expected_keywords": ["15%", "nine", "12"],
        "is_out_of_scope": False,
    },
    {
        "question": "What is the initial and ongoing capital requirement for an EMI?",
        "expected_source": "C3-Enclosure-Regulations-EMIs.pdf",
        "expected_keywords": ["200 million", "capital"],
        "is_out_of_scope": False,
    },
    {
        "question": "Compare MCR for a Digital Retail Bank vs a Digital Full Bank.",
        "expected_source": "digital_banks.pdf",
        "expected_keywords": ["1.5", "6.5", "billion"],
        "is_out_of_scope": False,
    },
    {
        "question": "What is the free lookup period for subscription-based banking services?",
        "expected_source": "bcfrf.pdf",
        "expected_keywords": ["lookup", "days"],
        "is_out_of_scope": False,
    },
    {
        "question": "What are the customer due diligence requirements under AML/CFT regulations?",
        "expected_source": "CL33-Annex-B.pdf",
        "expected_keywords": ["customer due diligence", "cdd", "identity"],
        "is_out_of_scope": False,
    },
    {
        "question": "What are the rules for branchless banking agent network management?",
        "expected_source": "BPRD_Circular_No_10.pdf",
        "expected_keywords": ["agent", "branchless"],
        "is_out_of_scope": False,
    },
    {
        "question": "What is the maximum tenure for auto financing under SBP consumer regulations?",
        "expected_source": "PRs-Consumer.pdf",
        "expected_keywords": ["years", "tenure"],
        "is_out_of_scope": False,
    },
    {
        "question": "What are the pilot operation requirements for Electronic Money Institutions?",
        "expected_source": "C3-Enclosure-Regulations-EMIs.pdf",
        "expected_keywords": ["pilot", "approval"],
        "is_out_of_scope": False,
    },
    {
        "question": "What is the transition period for a Digital Retail Bank?",
        "expected_source": "digital_banks.pdf",
        "expected_keywords": ["transition", "years"],
        "is_out_of_scope": False,
    },
    {
        "question": "How must banks handle consumer complaints under BC&FRF?",
        "expected_source": "bcfrf.pdf",
        "expected_keywords": ["complaint", "grievance"],
        "is_out_of_scope": False,
    },
    {
        "question": "What is the current KIBOR rate today?",
        "expected_source": None,
        "expected_keywords": [],
        "is_out_of_scope": True,
    },
    {
        "question": "What is the federal income tax slab for salaried individuals in Pakistan?",
        "expected_source": None,
        "expected_keywords": [],
        "is_out_of_scope": True,
    },
    {
        "question": "Who won the cricket world cup in 1992?",
        "expected_source": None,
        "expected_keywords": [],
        "is_out_of_scope": True,
    },
]


def evaluate():
    in_domain_total = 0
    retrieval_hits = 0
    keyword_scores = []
    oos_total = 0
    oos_passed = 0
    latencies = []
    results_log = []

    print(f"Running evaluation against {API_URL}/ask ...\n")

    for idx, case in enumerate(TEST_CASES, 1):
        q = case["question"]
        start = time.time()
        try:
            res = requests.post(
                f"{API_URL}/ask",
                json={"question": q, "k": 5},
                timeout=90,
            )
            res.raise_for_status()
            data = res.json()
        except Exception as e:
            print(f"[{idx}] ERROR on '{q}': {e}")
            continue

        elapsed = round(time.time() - start, 2)
        latencies.append(elapsed)

        answer = data.get("answer", "")
        sources = data.get("sources", [])
        retrieved_files = [
            os.path.basename(str(s.get("source", "")).replace("\\", "/"))
            for s in sources
        ]

        if case["is_out_of_scope"]:
            oos_total += 1
            refused = "not found" in answer.lower() or "no information" in answer.lower()
            if refused:
                oos_passed += 1
            status = "PASS (Refused)" if refused else "FAIL (Hallucinated)"
            print(f"[{idx}] OOS | {status} | {elapsed}s | {q}")
            results_log.append({
                "question": q,
                "type": "out_of_scope",
                "passed": refused,
                "latency_s": elapsed,
                "answer": answer,
            })
        else:
            in_domain_total += 1
            source_hit = case["expected_source"] in retrieved_files
            if source_hit:
                retrieval_hits += 1

            ans_lower = answer.lower()
            matched_kw = [kw for kw in case["expected_keywords"] if kw.lower() in ans_lower]
            kw_ratio = len(matched_kw) / len(case["expected_keywords"]) if case["expected_keywords"] else 1.0
            keyword_scores.append(kw_ratio)

            print(
                f"[{idx}] IN-DOMAIN | Hit: {source_hit} | Fact Match: {round(kw_ratio * 100)}% | {elapsed}s | {q}"
            )
            results_log.append({
                "question": q,
                "type": "in_domain",
                "source_hit": source_hit,
                "retrieved_sources": retrieved_files,
                "fact_match": round(kw_ratio, 2),
                "latency_s": elapsed,
                "answer": answer,
            })

    recall_at_5 = round((retrieval_hits / in_domain_total) * 100, 1) if in_domain_total else 0
    avg_fact = round((sum(keyword_scores) / len(keyword_scores)) * 100, 1) if keyword_scores else 0
    oos_guardrail = round((oos_passed / oos_total) * 100, 1) if oos_total else 0
    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else 0

    summary = {
        "total_queries": len(TEST_CASES),
        "retrieval_recall_at_5_pct": recall_at_5,
        "fact_coverage_pct": avg_fact,
        "hallucination_guardrail_pct": oos_guardrail,
        "avg_latency_sec": avg_latency,
    }

    print("\n--- Evaluation Summary ---")
    print(f"Retrieval Recall@5:        {recall_at_5}%")
    print(f"Fact / Rule Coverage:      {avg_fact}%")
    print(f"Hallucination Guardrail:   {oos_guardrail}%")
    print(f"Average Response Latency:  {avg_latency}s")

    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "details": results_log}, f, indent=2)


if __name__ == "__main__":
    evaluate()
