import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.agent import ResearchVerificationAgent
from src.ingest import load_and_chunk_corpus
from src.search import HeuristicEvidenceRetriever


def setup_agent() -> ResearchVerificationAgent:
    chunks = load_and_chunk_corpus("data/corpus")
    return ResearchVerificationAgent(chunks)


def test_supported_fact_with_citation():
    agent = setup_agent()
    report = agent.act("What percentage of renewable generation did solar power reach in 2026?")
    assert report.overall_status == "FULLY_SUPPORTED"
    assert "official_energy_report_2026.txt#chunk_0" in report.all_citations


def test_source_reliability_ranking():
    chunks = load_and_chunk_corpus("data/corpus")
    retriever = HeuristicEvidenceRetriever(chunks)
    results = retriever.search("solar power capacity renewable generation 2026", top_k=2)
    # Official report (trust=1.0) must rank above community blog (trust=0.6)
    assert results[0].chunk.source_file == "official_energy_report_2026.txt"


def test_quantity_contradiction_detected():
    agent = setup_agent()
    report = agent.act("Solar power capacity only reached 18% of total renewable generation in 2026.")
    assert report.overall_status == "CONTAINS_CONTRADICTIONS"


def test_negation_contradiction_detected():
    agent = setup_agent()
    report = agent.act("Lithium-iron-phosphate (LFP) batteries are banned for urban microgrids.")
    assert report.overall_status == "CONTAINS_CONTRADICTIONS"


def test_out_of_corpus_prevents_hallucination():
    agent = setup_agent()
    report = agent.act("What is the nuclear fusion reactor power output in Antarctica?")
    assert report.overall_status == "INSUFFICIENT_EVIDENCE"
    assert report.all_citations == []


def test_compound_query_decomposition():
    agent = setup_agent()
    query = (
        "What percentage of renewable generation did solar power reach in 2026, "
        "and how much do HVDC transmission lines reduce power losses?"
    )
    report = agent.act(query)
    assert len(report.sub_queries) == 2
    assert report.overall_status == "FULLY_SUPPORTED"
    assert len(report.all_citations) == 2