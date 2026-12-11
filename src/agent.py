import re
import sys
import time
from pathlib import Path
from typing import List
from pydantic import BaseModel

# Allow running both `py src/agent.py` and `py -m src.agent`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingest import DocumentChunk, load_and_chunk_corpus
from src.search import HeuristicEvidenceRetriever, ScoredEvidence
from src.verifier import LogicClaimVerifier, VerdictStatus, VerificationResult


class PEASDefinition(BaseModel):
    """Explicit PEAS specification for the Research & Verification Agent."""
    performance_measure: str
    environment: str
    actuators: str
    sensors: str


class AgentReport(BaseModel):
    """Complete cited verification report produced by the agent."""
    original_query: str
    sub_queries: List[str]
    verifications: List[VerificationResult]
    overall_status: str
    all_citations: List[str]
    latency_ms: float


class ResearchVerificationAgent:
    """
    Autonomous PEAS Agent that decomposes complex research queries,
    perceives evidence via Heuristic Search, verifies claims via Logic Rules,
    and synthesizes a cited report with uncertainty flags.
    """

    def __init__(
        self,
        chunks: List[DocumentChunk],
        min_heuristic_threshold: float = 0.28,
        top_k: int = 3,
    ):
        self.peas = PEASDefinition(
            performance_measure="Maximize citation precision & contradiction detection; minimize unsupported claims (0% hallucination).",
            environment="Approved local knowledge corpus (static text/PDF documents with varying source reliability).",
            actuators="Query decomposer, structured verification verdicts, inline [doc#chunk] citations, and uncertainty warnings.",
            sensors="User query input interface and FAISS-backed HeuristicEvidenceRetriever.",
        )
        self.retriever = HeuristicEvidenceRetriever(chunks)
        self.verifier = LogicClaimVerifier(min_heuristic_threshold=min_heuristic_threshold)
        self.top_k = top_k

    def decompose_query(self, query: str) -> List[str]:
        """
        Breaks a compound research prompt into atomic, independently verifiable sub-queries.
        """
        cleaned = query.strip()
        if not cleaned:
            return []

        # Split on semicolons, explicit transition words, or compound question clauses
        parts = re.split(
            r";|\.\s+(?=[A-Z])|,\s+and\s+|\s+also\s+|\s+and\s+(?=(?:what|how|why|when|where|who|which|is|are|does|do|can)\b)",
            cleaned,
            flags=re.IGNORECASE,
        )

        sub_queries = [p.strip(" .") for p in parts if len(p.strip(" .")) > 3]
        return sub_queries if sub_queries else [cleaned]

    def perceive(self, sub_query: str) -> List[ScoredEvidence]:
        """Sensor step: retrieves ranked evidence nodes from the environment."""
        return self.retriever.search(sub_query, top_k=self.top_k)

    def act(self, query: str) -> AgentReport:
        """Full Perceive -> Reason -> Act cycle producing a grounded report."""
        start_time = time.perf_counter()

        sub_queries = self.decompose_query(query)
        verifications: List[VerificationResult] = []
        citations: List[str] = []

        for sq in sub_queries:
            evidence = self.perceive(sq)
            result = self.verifier.verify(sq, evidence)
            verifications.append(result)
            if result.primary_citation and result.primary_citation not in citations:
                citations.append(result.primary_citation)

        # Determine overall report status
        statuses = {v.status for v in verifications}
        if VerdictStatus.CONTRADICTED in statuses:
            overall = "CONTAINS_CONTRADICTIONS"
        elif VerdictStatus.INSUFFICIENT_EVIDENCE in statuses and VerdictStatus.SUPPORTED in statuses:
            overall = "PARTIALLY_SUPPORTED"
        elif statuses == {VerdictStatus.SUPPORTED}:
            overall = "FULLY_SUPPORTED"
        else:
            overall = "INSUFFICIENT_EVIDENCE"

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return AgentReport(
            original_query=query,
            sub_queries=sub_queries,
            verifications=verifications,
            overall_status=overall,
            all_citations=citations,
            latency_ms=elapsed_ms,
        )


def format_report(report: AgentReport) -> str:
    """Formats an AgentReport into a clean, readable CLI output."""
    lines = [
        "=" * 80,
        f"QUERY:          {report.original_query}",
        f"OVERALL STATUS: {report.overall_status}  |  LATENCY: {report.latency_ms} ms",
        f"DECOMPOSED INTO {len(report.sub_queries)} SUB-QUERY(IES):",
        "-" * 80,
    ]

    for idx, v in enumerate(report.verifications, start=1):
        lines.append(f"[{idx}] Sub-Query:  {v.query}")
        lines.append(f"    Verdict:    {v.status.value} (Rule: {v.applied_rule}, Confidence: {v.confidence_score})")
        lines.append(f"    Finding:    {v.verified_answer}")
        if v.uncertainty_flags:
            for flag in v.uncertainty_flags:
                lines.append(f"    [!] Warning: {flag}")
        lines.append("")

    cite_str = ", ".join(report.all_citations) if report.all_citations else "None"
    lines.append(f"VERIFIED CITATIONS: {cite_str}")
    lines.append("=" * 80)
    return "\n".join(lines)


if __name__ == "__main__":
    corpus_chunks = load_and_chunk_corpus()
    agent = ResearchVerificationAgent(corpus_chunks)

    compound_query = (
        "What percentage of renewable generation did solar power reach in 2026, "
        "and how much do HVDC transmission lines reduce power losses?"
    )
    report = agent.act(compound_query)
    print(format_report(report))