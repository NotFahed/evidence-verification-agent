import json
import sys
from pathlib import Path
from typing import Dict, List
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agent import ResearchVerificationAgent
from src.baseline import SinglePassBaseline
from src.ingest import load_and_chunk_corpus


def evaluate_systems(
    corpus_dir: str = "data/corpus",
    queries_path: str = "data/test_queries.json",
) -> Dict[str, Dict[str, float]]:
    chunks = load_and_chunk_corpus(corpus_dir)
    test_cases = json.loads(Path(queries_path).read_text(encoding="utf-8"))

    baseline = SinglePassBaseline(chunks)
    agent = ResearchVerificationAgent(chunks)

    b_correct = 0
    a_correct = 0

    b_hallucinations = 0
    a_hallucinations = 0
    negative_cases = 0

    b_expected_cites = 0
    b_matched_cites = 0
    a_expected_cites = 0
    a_matched_cites = 0

    b_latencies: List[float] = []
    a_latencies: List[float] = []

    print("\n" + "=" * 88)
    print(f"{'ID':<5} | {'CATEGORY':<28} | {'EXPECTED':<23} | {'BASELINE':<16} | {'AGENT':<23}")
    print("-" * 88)

    for case in test_cases:
        q = case["query"]
        exp_status = case["expected_status"]
        exp_cites = set(case["expected_citations"])

        b_res = baseline.run(q)
        a_res = agent.act(q)

        b_latencies.append(b_res.latency_ms)
        a_latencies.append(a_res.latency_ms)

        if b_res.status == exp_status:
            b_correct += 1
        if a_res.overall_status == exp_status:
            a_correct += 1

        # Hallucination check: claiming FULLY_SUPPORTED on contradicted/unanswerable cases
        if exp_status in {"CONTAINS_CONTRADICTIONS", "INSUFFICIENT_EVIDENCE"}:
            negative_cases += 1
            if b_res.status == "FULLY_SUPPORTED":
                b_hallucinations += 1
            if a_res.overall_status == "FULLY_SUPPORTED":
                a_hallucinations += 1

        # Evidence coverage across expected citations
        if exp_cites:
            b_expected_cites += len(exp_cites)
            b_matched_cites += len(exp_cites.intersection(set(b_res.citations)))

            a_expected_cites += len(exp_cites)
            a_matched_cites += len(exp_cites.intersection(set(a_res.all_citations)))

        print(
            f"{case['id']:<5} | {case['category']:<28} | {exp_status:<23} | "
            f"{b_res.status:<16} | {a_res.overall_status:<23}"
        )

    total = len(test_cases)
    metrics = {
        "Single-Pass Baseline": {
            "Verdict Accuracy (%)": round((b_correct / total) * 100, 1),
            "Hallucination Rate (%)": round((b_hallucinations / negative_cases) * 100, 1),
            "Evidence Coverage (%)": round((b_matched_cites / b_expected_cites) * 100, 1),
            "Avg Latency (ms)": round(sum(b_latencies) / total, 2),
        },
        "Verification Agent (Ours)": {
            "Verdict Accuracy (%)": round((a_correct / total) * 100, 1),
            "Hallucination Rate (%)": round((a_hallucinations / negative_cases) * 100, 1),
            "Evidence Coverage (%)": round((a_matched_cites / a_expected_cites) * 100, 1),
            "Avg Latency (ms)": round(sum(a_latencies) / total, 2),
        },
    }

    print("=" * 88)
    print("\nSUMMARY METRICS:")
    for system_name, vals in metrics.items():
        print(f"  {system_name}: {vals}")

    # Save structured metrics JSON
    Path("evaluation_results.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Generate comparison bar chart
    labels = ["Verdict Accuracy (%)", "Evidence Coverage (%)", "Hallucination Rate (%)"]
    base_scores = [metrics["Single-Pass Baseline"][m] for m in labels]
    agent_scores = [metrics["Verification Agent (Ours)"][m] for m in labels]

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    bars1 = ax.bar([i - width / 2 for i in x], base_scores, width, label="Single-Pass Baseline", color="#94a3b8")
    bars2 = ax.bar([i + width / 2 for i in x], agent_scores, width, label="Verification Agent (Ours)", color="#2563eb")

    ax.set_ylabel("Percentage (%)")
    ax.set_title("Baseline vs. Evidence-Grounded Verification Agent")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 115)
    ax.legend()

    for bar in bars1 + bars2:
        h = bar.get_height()
        ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)

    plt.tight_layout()
    plt.savefig("evaluation_chart.png", dpi=150)
    print("\nSaved 'evaluation_results.json' and 'evaluation_chart.png' successfully!")
    return metrics


if __name__ == "__main__":
    evaluate_systems()