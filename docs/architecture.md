# Architecture

The picture is `architecture.jpeg` in the main folder. It was redrawn on 6 December 2026 from the code on `develop`, by `docs/diagram/draw_architecture.py`. The same design is in `docs/architecture.mmd` as a Mermaid diagram, which GitHub shows as a picture.

| Project Brief, figures 3 and 4 | In this project |
|---|---|
| FastAPI endpoint /tickets | `src/api.py` |
| LangGraph state machine | `src/pipeline.py` |
| Guardrail checks | `src/guardrails.py` |
| Response formatter | `final_reply` in `src/generate.py` |
| Classifier chain (few-shot) | **Different:** a trained classifier in `src/classify.py` (D-01, D-20) |
| MiniLM-L6-v2 embeddings | LangChain embeddings in `src/retrieve.py` |
| Chroma with hybrid search | LangChain Chroma and BM25 in `src/retrieve.py` |
| Generator chain with citations | LangChain chain in `src/prompts.py`, used by `src/generate.py` |
| Decision log | SQLite, which section 09 allows; the picture shows PostgreSQL |
| Prometheus and Grafana | `src/monitoring.py`, `monitoring/` |
| GitHub Actions | `.github/workflows/` |
| Feedback loop | `POST /corrections`, read by a person before any retraining |
