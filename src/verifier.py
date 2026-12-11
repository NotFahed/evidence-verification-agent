import re
import sys
from enum import Enum
from pathlib import Path
from typing import List, Optional, Set
from pydantic import BaseModel

# Allow running both `py src/verifier.py` and `py -m src.verifier`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingest import load_and_chunk_corpus
from src.search import HeuristicEvidenceRetriever, ScoredEvidence, extract_keywords


class VerdictStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class VerificationResult(BaseModel):
    """Structured output produced by the Logic Verification Engine."""
    query: str
    status: VerdictStatus
    verified_answer: str
    primary_citation: Optional[str]
    confidence_score: float
    applied_rule: str
    uncertainty_flags: List[str] = []


NEGATION_TERMS: Set[str] = {
    "not", "no", "never", "banned", "prohibited", "rejected", "false", "denied", "cannot"
}

QUESTION_STARTERS: Set[str] = {
    "what", "how", "why", "when", "where", "who", "which", "does", "do", "is", "are", "can"
}


def extract_quantities(text: str) -> Set[str]:
    """
    Extracts numeric quantities and percentages (e.g., '42%', '30%', '500')
    while ignoring 4-digit calendar years (e.g., '2026') to prevent false conflicts.
    """
    matches = re.findall(r"\b\d+(?:\.\d+)?%?", text)
    quantities = set()
    for m in matches:
        # Exclude 4-digit years like 2024, 2025, 2026
        if re.fullmatch(r"20\d{2}", m):
            continue
        quantities.add(m)
    return quantities


def is_question(text: str) -> bool:
    """Determines whether the input is an open question or a declarative claim."""
    cleaned = text.strip().lower()
    if cleaned.endswith("?"):
        return True
    first_word = cleaned.split()[0] if cleaned.split() else ""
    return first_word in QUESTION_STARTERS


class LogicClaimVerifier:
    """
    Applies deterministic Logic & Knowledge Representation rules over retrieved
    evidence chunks to verify claims and flag contradictions or uncertainty.
    """

    def __init__(
        self,
        min_heuristic_threshold: float = 0.40,
        min_keyword_overlap: float = 0.25,
    ):
        self.min_heuristic_threshold = min_heuristic_threshold
        self.min_keyword_overlap = min_keyword_overlap

    def _has_negation_conflict(self, claim_text: str, evidence_text: str) -> bool:
        """Checks if one statement negates a predicate affirmed by the other."""
        claim_words = set(re.findall(r"\b[a-z]+\b", claim_text.lower()))
        ev_words = set(re.findall(r"\b[a-z]+\b", evidence_text.lower()))

        claim_neg = bool(claim_words.intersection(NEGATION_TERMS))
        ev_neg = bool(ev_words.intersection(NEGATION_TERMS))

        # Special domain antonym check (approved vs banned/prohibited)
        if ("approved" in ev_words and "banned" in claim_words) or (
            "banned" in ev_words and "approved" in claim_words
        ):
            return True

        return claim_neg != ev_neg

    def verify(self, query: str, evidence_list: List[ScoredEvidence]) -> VerificationResult:
        """Evaluates a query or claim against ranked evidence using logic rules."""
        flags: List[str] = []

        # RULE 1: Minimum Evidence Sufficiency Check
        if not evidence_list:
            return VerificationResult(
                query=query,
                status=VerdictStatus.INSUFFICIENT_EVIDENCE,
                verified_answer="No matching evidence found in approved sources.",
                primary_citation=None,
                confidence_score=0.0,
                applied_rule="RULE_1_EMPTY_EVIDENCE",
                uncertainty_flags=["No documents matched the query."],
            )

        top = evidence_list[0]
        if (
            top.heuristic_score < self.min_heuristic_threshold
            or top.keyword_overlap < self.min_keyword_overlap
        ):
            return VerificationResult(
                query=query,
                status=VerdictStatus.INSUFFICIENT_EVIDENCE,
                verified_answer="Insufficient reliable evidence in the approved corpus to verify this statement.",
                primary_citation=None,
                confidence_score=top.heuristic_score,
                applied_rule="RULE_1_BELOW_CONFIDENCE_THRESHOLD",
                uncertainty_flags=[
                    f"Top candidate score ({top.heuristic_score}) or keyword overlap ({top.keyword_overlap}) fell below safety threshold."
                ],
            )

        # RULE 2: Cross-Source Conflict Detection among retrieved chunks
        top_quantities = extract_quantities(top.chunk.text)
        top_keywords = extract_keywords(top.chunk.text)

        for secondary in evidence_list[1:]:
            sec_keywords = extract_keywords(secondary.chunk.text)
            shared_topic = len(top_keywords.intersection(sec_keywords)) >= 3
            sec_quantities = extract_quantities(secondary.chunk.text)

            if shared_topic and top_quantities and sec_quantities and top_quantities != sec_quantities:
                flags.append(
                    f"Source conflict detected with [{secondary.chunk.chunk_id}] "
                    f"(values {sec_quantities} vs {top_quantities}); resolved via higher source trust ({top.chunk.reliability_weight} > {secondary.chunk.reliability_weight})."
                )

        # If the user entered a declarative claim (not a question), verify its truth value
        if not is_question(query):
            claim_quantities = extract_quantities(query)

            # RULE 3A: Quantitative Contradiction Check
            if claim_quantities and top_quantities and not claim_quantities.issubset(top_quantities):
                return VerificationResult(
                    query=query,
                    status=VerdictStatus.CONTRADICTED,
                    verified_answer=(
                        f"CONTRADICTED: Claim specifies {sorted(claim_quantities)}, "
                        f"but verified source states: \"{top.chunk.text}\" [{top.chunk.chunk_id}]"
                    ),
                    primary_citation=top.chunk.chunk_id,
                    confidence_score=top.heuristic_score,
                    applied_rule="RULE_3A_QUANTITY_CONTRADICTION",
                    uncertainty_flags=flags,
                )

            # RULE 3B: Logical Negation / Antonym Contradiction Check
            if self._has_negation_conflict(query, top.chunk.text):
                return VerificationResult(
                    query=query,
                    status=VerdictStatus.CONTRADICTED,
                    verified_answer=(
                        f"CONTRADICTED: Claim polarity conflicts with verified source: "
                        f"\"{top.chunk.text}\" [{top.chunk.chunk_id}]"
                    ),
                    primary_citation=top.chunk.chunk_id,
                    confidence_score=top.heuristic_score,
                    applied_rule="RULE_3B_NEGATION_CONTRADICTION",
                    uncertainty_flags=flags,
                )

        # RULE 4: Verified Entailment / Grounded Support
        if top.chunk.reliability_weight < 0.8:
            flags.append(
                f"Grounded in a lower-reliability source ({top.chunk.source_file}, trust={top.chunk.reliability_weight})."
            )

        return VerificationResult(
            query=query,
            status=VerdictStatus.SUPPORTED,
            verified_answer=f"{top.chunk.text} [{top.chunk.chunk_id}]",
            primary_citation=top.chunk.chunk_id,
            confidence_score=top.heuristic_score,
            applied_rule="RULE_4_GROUNDED_ENTAILMENT",
            uncertainty_flags=flags,
        )


if __name__ == "__main__":
    chunks = load_and_chunk_corpus()
    retriever = HeuristicEvidenceRetriever(chunks)
    verifier = LogicClaimVerifier()

    sample_inputs = [
        "What percentage of renewable generation did solar power reach in 2026?",
        "Solar power capacity only reached 18% of total renewable generation in 2026.",
        "LFP batteries are banned for urban microgrids.",
        "What is the nuclear fusion reactor output in Antarctica?",
    ]

    for item in sample_inputs:
        evidence = retriever.search(item, top_k=3)
        verdict = verifier.verify(item, evidence)
        print(f"Input:  {verdict.query}")
        print(f"Status: {verdict.status.value} | Rule: {verdict.applied_rule} | Confidence: {verdict.confidence_score}")
        print(f"Output: {verdict.verified_answer}")
        if verdict.uncertainty_flags:
            print(f"Flags:  {verdict.uncertainty_flags}")
        print("-" * 75)