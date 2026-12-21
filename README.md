# PolicyPilot: Agentic RAG with Hybrid Retrieval and Built-in Evaluation

[![CI](https://github.com/YOUR_USERNAME/policypilot/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/policypilot/actions)
![Python](https://img.shields.io/badge/python-3.11-blue) ![License](https://img.shields.io/badge/license-MIT-green)

A question-answering agent over company documents (HR leave, remote work, expenses, IT security).
It is built to show the parts of a production RAG system that tutorials usually skip:
**hybrid retrieval, a self-correcting agent loop, refusal instead of hallucination, and measurable evaluation.**

## How it works

```mermaid
flowchart LR
    Q[Question] --> R[Retrieve<br/>dense + BM25 + RRF]
    R --> G{Grade<br/>enough evidence?}
    G -- yes --> A[Generate answer<br/>with citations]
    G -- no, retries left --> W[Rewrite query] --> R
    G -- no, retries exhausted --> X[Abstain<br/>'not in documents']
```

| Component | What it does |
|---|---|
| `app/ingest.py` | Loads `.md`, `.txt` and `.pdf` files and splits them into heading-aware, overlapping chunks |
| `app/retrieval.py` | Dense vector search + BM25 keyword search, merged with **Reciprocal Rank Fusion** |
| `app/graph.py` | **LangGraph** agent: retrieve, grade, rewrite, generate or abstain |
| `app/llm.py` | Provider-agnostic LLM layer (Anthropic, any OpenAI-compatible API, or offline mock) |
| `app/api.py` | **FastAPI** service with `/ask`, `/health` and the web UI at `/` |
| `static/` | The frontend: plain HTML, CSS and JavaScript with no build step |
| `eval/` | Labeled question set and a script that reports hit@k and MRR for dense vs. sparse vs. hybrid |
| `tests/`, `.github/` | 13 offline unit tests and a CI workflow |

## The interface

The answer and its evidence sit side by side:

- **Answers with clickable citations.** Click `[1]` in an answer and the matching source scrolls into view with the cited sentence highlighted.
- **A visible agent trace.** The right panel shows each step the agent took: search, check, rewrite, answer or stop.
- **Honest failures.** If the documents don't contain the answer, the UI says so instead of showing a guess.
- **Works everywhere.** Responsive layout (evidence becomes a slide-up sheet on phones), light and dark themes, keyboard friendly and respects reduced motion.
- **No build step.** It is plain HTML, CSS and JavaScript in `static/`, so you can edit it and refresh.

> Add a screenshot or GIF here: `docs/screenshot.png`

## Quick start

```bash
git clone https://github.com/YOUR_USERNAME/policypilot && cd policypilot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-sbert.txt   # sbert = semantic embeddings
cp .env.example .env                                        # add ANTHROPIC_API_KEY or OPENAI_API_KEY
export $(grep -v '^#' .env | xargs)
uvicorn app.api:app --reload
```

Open http://localhost:8000 for the chat page or http://localhost:8000/docs for the API.
With **no API key**, the app runs in offline extractive mode so you can try it immediately.

```bash
curl -s localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "How many days of annual leave do I get?"}'
```

```json
{
  "answer": "Full-time employees receive 24 days of paid annual leave per year [1].",
  "grounded": true,
  "sources": [{"id": 1, "source": "leave_policy.md", "section": "Annual Leave", "snippet": "..."}],
  "trace": ["retrieve: '...' -> 4 chunks", "grade: passages sufficient", "generate: answered from retrieved passages"]
}
```

*(Example response shape. Your exact answer text will depend on the LLM you use.)*

Or with Docker: `docker build -t policypilot . && docker run -p 8000:8000 --env-file .env policypilot`

## Use your own documents

Drop `.md`, `.txt` or `.pdf` files into `data/docs/` (or set `DOCS_DIR`) and restart the server.

## Evaluation

```bash
python -m eval.run_eval          # retrieval metrics (hit@1, hit@3, MRR)
python -m eval.run_eval --e2e    # also runs the full agent, best with a real LLM key
```

The dataset in `eval/dataset.json` has 20 answerable questions (many deliberately paraphrased, e.g.
"vacation days" for "annual leave") and 4 out-of-scope questions the agent should refuse.

**Offline baseline (TF-IDF embeddings, 19 chunks)**

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| dense (TF-IDF) | 0.80 | 0.95 | 0.87 |
| sparse (BM25) | 0.85 | 0.95 | 0.89 |
| hybrid (RRF) | 0.80 | 0.90 | 0.85 |

With TF-IDF, the "dense" ranker is purely lexical, so hybrid has little to add. Failures are exactly the
paraphrased questions ("vacation" vs. "annual leave"), which is what semantic embeddings should fix.

**Semantic embeddings (`EMBEDDING_BACKEND=sbert`)**: run `python -m eval.run_eval` and paste your table here.

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| dense (MiniLM) | | | |
| sparse (BM25) | | | |
| hybrid (RRF) | | | |

## Design decisions

- **Why hybrid retrieval?** Dense search handles paraphrases; BM25 handles exact terms like numbers and names. RRF merges the two rankings without needing to tune score scales.
- **Why a grading step?** Retrieval can return plausible but irrelevant chunks. Grading catches that before generation.
- **Why abstain?** For policy and compliance questions, a confident wrong answer is worse than "not found".
- **Why an offline mock LLM and TF-IDF backend?** Tests and CI run in about a second with no network or API keys.
- **Brute-force vector search:** NumPy cosine similarity is fine for thousands of chunks. For millions, swap `HybridRetriever._dense` for FAISS, Pinecone or pgvector.

## Roadmap

- [ ] Cross-encoder reranking after fusion
- [ ] Document upload endpoint and incremental indexing
- [ ] Streaming responses
- [ ] LLM-judged faithfulness metric (RAGAS) in the eval script

## License

MIT
