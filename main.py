import sys
from src.agent import ResearchVerificationAgent, format_report
from src.ingest import load_and_chunk_corpus


def run_cli():
    print("\nLoading approved corpus and building FAISS heuristic index...")
    chunks = load_and_chunk_corpus("data/corpus")
    agent = ResearchVerificationAgent(chunks)
    print(f"Ready! Indexed {len(chunks)} chunks from approved sources.")
    print("Type any research question or factual claim to verify (or 'exit' to quit).\n")

    # If a query was passed via command line arguments, run once and exit
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        report = agent.act(query)
        print(format_report(report))
        return

    # Otherwise start interactive live demo loop
    while True:
        try:
            user_input = input("Research Query > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting Verification Agent.")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "q"}:
            print("Exiting Verification Agent.")
            break

        report = agent.act(user_input)
        print("\n" + format_report(report) + "\n")


if __name__ == "__main__":
    run_cli()