"""Build the search index for the help articles in DOCS_PATH, saved in CHROMA_PATH. Used by the control page."""
from src.config import CHROMA_PATH
from src.retrieve import Retriever

if __name__ == "__main__":
    r = Retriever()
    print(f"Search index ready: {r.size} articles indexed in {CHROMA_PATH}")
    hits = r.search("my deployment keeps failing")
    print("Test search 'my deployment keeps failing':", ", ".join(f"{p.doc_id} ({p.score:.2f})" for p in hits) or "nothing found")
