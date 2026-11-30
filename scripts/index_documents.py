# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Index every person's PDFs into the local Chroma store (run once after build_dataset)."""
import config
from src.rag.store import PassageStore


def main():
    store = PassageStore()
    people = sorted(p.stem for p in (config.DATA_DIR / "ground_truth").glob("P*.json"))
    total = sum(store.add_person(pid) for pid in people)
    print(f"Indexed {total} passages for {len(people)} people into {config.CHROMA_DIR.name}/")


if __name__ == "__main__":
    main()
