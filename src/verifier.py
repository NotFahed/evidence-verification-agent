import re
import sys
from enum import Enum
from pathlib import Path
from typing import List, Optional, Set
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingest import load_and_chunk_corpus
from src.search import HeuristicEvidenceRetriever, ScoredEvidence, extract_keywords


class VerdictStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class VerificationResult(BaseModel):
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
    "what", "how", "why", "when", "where", "who", "which", "does", "do",
    "is", "are", "can", "could", "would", "should", "explain", "describe",
    "define", "list", "name", "tell", "summarize", "compare", "give",
    "mention", "state", "outline", "discuss", "identify", "show", "find",
    "provide",
}


def extract_quantities(text: str) -> Set[str]:
    cleaned = re.sub(
        r"\b(?:week|chapter|page|slide|section|part|unit|lecture|lec|fig|figure|table|step|vol)\s+\d+\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    matches = re.findall(r"\b\d+(?:\.\d+)?%?", cleaned)
    quantities = set()
    for m in matches:
        if re.fullmatch(r"20\d{2}", m):
            continue
        quantities.add(m)
    return quantities


def is_question(text: str) -> bool:
    cleaned = text.strip().lower()
    if cleaned.endswith("?"):
        return True
    first_word = cleaned.split()[0] if cleaned.split() else ""
    return first_word in QUESTION_STARTERS


class LogicClaimVerifier:
    def __init__(
        self,
        min_heuristic_threshold: float = 0.28,
        min_keyword_overlap: float = 0.18,
    ):
        self.min_heuristic_threshold = min_heuristic_threshold
        self.min_keyword_overlap = min_keyword_overlap

    def _has_negation_conflict(self, claim_text: str, evidence_text: str) -> bool:
        claim_words = set(re.findall(r"\b[a-z]+\b", claim_text.lower()))
        ev_words = set(re.findall(r"\b[a-z]+\b", evidence_text.lower()))

        claim_neg = bool(claim_words.intersection(NEGATION_TERMS))
        ev_neg = bool(ev_words.intersection(NEGATION_TERMS))

        if ("approved" in ev_words and "banned" in claim_words) or (
            "banned" in ev_words and "approved" in claim_words
        ):
            return True

        return claim_neg != ev_neg

    def verify(
        self,
        query: str,
        evidence_list: List[ScoredEvidence],
        force_question: bool = False,
    ) -> VerificationResult:
        flags: List[str] = []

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

        valid_candidates = [
            ev for ev in evidence_list
            if ev.heuristic_score >= self.min_heuristic_threshold
            and ev.keyword_overlap >= self.min_keyword_overlap
        ]
        top = (
            max(valid_candidates, key=lambda ev: (ev.chunk.reliability_weight, ev.heuristic_score))
            if valid_candidates
            else evidence_list[0]
        )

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

        top_quantities = extract_quantities(top.chunk.text)
        top_keywords = extract_keywords(top.chunk.text)

        for other in evidence_list:
            if (
                other.chunk.chunk_id == top.chunk.chunk_id
                or other.chunk.source_file == top.chunk.source_file
            ):
                continue
            sec_keywords = extract_keywords(other.chunk.text)
            shared_topic = len(top_keywords.intersection(sec_keywords)) >= 3
            sec_quantities = extract_quantities(other.chunk.text)

            if shared_topic and top_quantities and sec_quantities and top_quantities != sec_quantities:
                resolution = (
                    f"resolved via higher source trust ({top.chunk.reliability_weight} > {other.chunk.reliability_weight})."
                    if top.chunk.reliability_weight > other.chunk.reliability_weight
                    else f"flagged across equal-trust sources ({top.chunk.reliability_weight} = {other.chunk.reliability_weight})."
                )
                flags.append(
                    f"Source conflict detected with [{other.chunk.chunk_id}] "
                    f"(values {sec_quantities} vs {top_quantities}); {resolution}"
                )

        if not force_question and not is_question(query):
            claim_quantities = extract_quantities(query)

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