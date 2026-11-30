"""Setup Guide step 03/04 check: model provider reachable, embeddings load. Never prints the key."""
import os, sys, time, requests
from dotenv import load_dotenv
load_dotenv()
key = os.environ.get("OPENROUTER_API_KEY", "")
if not key or key == "your_key_here":
    sys.exit("OPENROUTER_API_KEY missing in .env")
model = os.getenv("MODEL_NAME", "google/gemma-4-31b-it:free")
t = time.time()
r = requests.post("https://openrouter.ai/api/v1/chat/completions",
                  headers={"Authorization": f"Bearer {key.strip()}"},
                  json={"model": model, "messages": [{"role": "user", "content": "Reply with the word ready."}]},
                  timeout=60)
print("model:", model, "status:", r.status_code, f"{time.time()-t:.1f}s")
if r.ok:
    print("reply:", r.json()["choices"][0]["message"]["content"].strip()[:60])
else:
    print("error:", r.text[:300])
from sentence_transformers import SentenceTransformer
emb = SentenceTransformer(os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"))
print("embedding dim:", len(emb.encode("my deployment keeps dying")))
import chromadb, langgraph, langchain, fastapi
print("chromadb", chromadb.__version__, "| langchain", langchain.__version__, "| fastapi", fastapi.__version__)
