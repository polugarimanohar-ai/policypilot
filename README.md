<div align="center">

# PolicyPilot

### An AI assistant that answers from your documents, shows its evidence, and says "I don't know" instead of guessing.

**Agentic RAG** · **Hybrid retrieval** · **Self-correcting LangGraph agent** · **Built-in evaluation**

[![CI](https://github.com/YOUR_USERNAME/policypilot/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/policypilot/actions)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)
![Claude](https://img.shields.io/badge/Claude%20%7C%20OpenAI-LLM%20agnostic-5A67D8)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

[The problem](#the-problem) ·
[What makes it different](#what-makes-it-different) ·
[How it works](#how-it-works) ·
[Quick start](#quick-start) ·
[Evaluation](#evaluation) ·
[Skills demonstrated](#skills-demonstrated) ·
[About the author](#about-the-author)

</div>

<table>
  <tr>
    <td width="50%"><img src="docs/screenshot-home.png" alt="PolicyPilot home screen with suggested questions"></td>
    <td width="50%"><img src="docs/screenshot-answer.png" alt="PolicyPilot answering a question with a citation"></td>
  </tr>
</table>

---

## The problem

Most RAG demos retrieve some text and let the model write whatever sounds right. For HR, finance or compliance questions, a confident wrong answer is worse than no answer.

PolicyPilot is built around three rules:

1. **Answer only from the documents.** Every claim carries a citation.
2. **Show the evidence.** The UI puts the source passage next to the answer, with the cited sentence highlighted.
3. **Refuse when unsure.** If the documents don't contain the answer, the agent says so.

## What makes it different

| | Typical tutorial RAG | PolicyPilot |
|---|---|---|
| **Retrieval** | One vector search | Dense vectors **and** BM25, merged with Reciprocal Rank Fusion |
| **Bad retrieval** | Passes it to the LLM anyway | A grading step checks the passages, rewrites the query and retries |
| **Unanswerable questions** | Hallucinates | Abstains and explains what happened |
| **Trust** | "Trust me" | Clickable citations, highlighted evidence and a visible agent trace |
| **Quality** | "Looks good" | Labeled dataset, hit@k and MRR for each retrieval mode |
| **Setup** | Needs an API key | Runs fully offline for tests and demos |

## How it works

```mermaid
flowchart LR
    Q([Question]) --> R["Retrieve<br/>dense + BM25 + RRF"]
    R --> G{"Grade<br/>enough evidence?"}
    G -- yes --> A["Generate answer<br/>with citations"]
    G -- "no, retries left" --> W["Rewrite query"] --> R
    G -- "no, retries exhausted" --> X["Abstain<br/>'not in the documents'"]
    A --> UI(["UI: answer + highlighted evidence + agent trace"])
    X --> UI
```

1. **Ingest.** Markdown, text and PDF files are split by heading into overlapping chunks, so each chunk keeps its section title.
2. **Retrieve.** A semantic ranker and a keyword ranker each return candidates, and RRF merges them. Semantic search handles paraphrases and BM25 handles exact numbers and names.
3. **Grade.** The LLM judges whether the passages can answer the question.
4. **Rewrite or abstain.** If not, the agent rewrites the search and tries again, up to a limit, then refuses.
5. **Answer.** The LLM writes a short answer using only the numbered passages, with inline citations like `[1]`.

## The interface

The conversation sits on the left and the evidence on the right:

- **Clickable citations.** Click `[1]` and the matching source scrolls into view with the cited sentence highlighted.
- **Visible agent trace.** Each step is shown: searched, checked, rewrote, answered or stopped.
- **Honest failures.** "Not found in the documents" is a first-class state, not an error.
- **Everywhere.** Responsive layout (evidence becomes a slide-up sheet on phones), light and dark themes, keyboard friendly and reduced-motion aware.
- **No build step.** Plain HTML, CSS and JavaScript in `static/`.

## Tech stack

| Layer | Tools |
|---|---|
| **Agent orchestration** | LangGraph (state graph with conditional edges and a retry loop) |
| **Retrieval** | NumPy cosine search, `rank-bm25`, Reciprocal Rank Fusion |
| **Embeddings** | `sentence-transformers` (MiniLM) or TF-IDF for offline use |
| **LLMs** | Anthropic Claude, any OpenAI-compatible API (OpenAI, Groq, Ollama) or an offline mock |
| **Backend** | FastAPI, Pydantic |
| **Frontend** | Vanilla HTML, CSS and JavaScript |
| **Quality** | pytest (14 tests), GitHub Actions CI, retrieval evaluation script |
| **Deployment** | Docker |

## Quick start

```bash
git clone https://github.com/YOUR_USERNAME/policypilot && cd policypilot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-sbert.txt   # sbert = semantic embeddings
cp .env.example .env                                        # add ANTHROPIC_API_KEY or OPENAI_API_KEY
export $(grep -v '^#' .env | xargs)
uvicorn app.api:app --reload
```

Open **http://localhost:8000** for the interface or **http://localhost:8000/docs** for the API.
With **no API key**, the app runs in offline extractive mode, so you can try it immediately.

<details>
<summary><b>Docker, API example and your own documents</b></summary>

```bash
docker build -t policypilot . && docker run -p 8000:8000 --env-file .env policypilot
```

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

*(Example response shape. Your exact answer text depends on the LLM you use.)*

**Use your own documents:** drop `.md`, `.txt` or `.pdf` files into `data/docs/` (or set `DOCS_DIR`) and restart the server.

</details>

### Try these

| Ask | What you should see |
|---|---|
| *How many days of annual leave do I get?* | A cited answer with the sentence highlighted in `leave_policy.md` |
| *Can I work from another country?* | An answer with conditions, citing `remote_work.md` |
| *Can I expense alcohol?* | A short answer from `expense_policy.md` |
| *What is the capital of France?* | **No answer.** The agent rewrites its search twice, then refuses |

## Evaluation

Retrieval quality is measured, not assumed.

```bash
python -m eval.run_eval          # hit@1, hit@3 and MRR for dense vs. sparse vs. hybrid
python -m eval.run_eval --e2e    # also runs the full agent, best with a real LLM key
```

`eval/dataset.json` holds 20 answerable questions (many paraphrased on purpose, such as "vacation days" for "annual leave") and 4 out-of-scope questions the agent must refuse.

**Offline baseline (TF-IDF embeddings, 19 chunks)**

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| Dense (TF-IDF) | 0.80 | 0.95 | 0.87 |
| Sparse (BM25) | 0.85 | 0.95 | 0.89 |
| Hybrid (RRF) | 0.80 | 0.90 | 0.85 |

> **How to read this:** with TF-IDF, the "dense" ranker is purely lexical, so hybrid has little to add. The misses are the paraphrased questions, which is what semantic embeddings should fix. Results with MiniLM embeddings are below.

**Semantic embeddings (`EMBEDDING_BACKEND=sbert`)**

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| Dense (MiniLM) | | | |
| Sparse (BM25) | | | |
| Hybrid (RRF) | | | |

## Engineering decisions

- **Hybrid over pure vector search.** Embeddings blur exact values like "$400" or "14 characters", and BM25 misses paraphrases. RRF combines the two rankings without tuning score scales.
- **Grade before generating.** Retrieval can return plausible but irrelevant chunks. A grading step catches that before the model writes anything.
- **Abstain by design.** In policy and compliance settings, "not found" is the correct answer to an unanswerable question.
- **Provider-agnostic LLM layer.** The agent depends on three methods (`grade`, `rewrite`, `answer`), so swapping Claude, OpenAI or a local model is a one-line change.
- **Offline test mode.** A deterministic mock LLM and a TF-IDF backend let tests and CI run in about a second with no network or keys.
- **Brute-force vector search.** NumPy cosine similarity is fine for thousands of chunks. For millions, swap `HybridRetriever._dense` for FAISS, Pinecone or pgvector.

## Project structure

```text
policypilot/
├── app/
│   ├── ingest.py       # loading and heading-aware chunking
│   ├── embeddings.py   # sbert / tfidf backends
│   ├── retrieval.py    # dense + BM25 + RRF
│   ├── graph.py        # LangGraph agent: retrieve, grade, rewrite, generate, abstain
│   ├── llm.py          # Anthropic / OpenAI-compatible / mock providers
│   ├── service.py      # wires everything together
│   └── api.py          # FastAPI app + serves the UI
├── static/             # frontend (HTML, CSS, JS)
├── data/docs/          # sample policy documents
├── eval/               # dataset + evaluation script
├── tests/              # 14 offline tests
└── .github/workflows/  # CI
```

## Skills demonstrated

| Skill | Where to look |
|---|---|
| Retrieval-Augmented Generation | `app/ingest.py`, `app/retrieval.py` |
| Hybrid search, BM25 and Reciprocal Rank Fusion | `app/retrieval.py` |
| Agentic workflows with LangGraph | `app/graph.py` |
| Prompt design for grading, query rewriting and cited answers | `app/llm.py` |
| LLM provider abstraction (Claude, OpenAI-compatible) | `app/llm.py` |
| Reducing hallucination through grounding and abstention | `app/graph.py`, UI trace |
| Evaluating retrieval systems (hit@k, MRR) | `eval/` |
| API design with FastAPI and Pydantic | `app/api.py` |
| Frontend engineering without a framework | `static/` |
| Testing, CI and containerization | `tests/`, `.github/`, `Dockerfile` |

## Roadmap

- [ ] Cross-encoder reranking after fusion
- [ ] Document upload endpoint with incremental indexing
- [ ] Streaming responses
- [ ] LLM-judged faithfulness metric (RAGAS) in the eval script

## About the author

I'm **Polugari Manohar**, an AI/ML engineer focused on Generative AI and LLM applications. My background includes OCR and document AI work at Aventior and a RAG chatbot internship at ASVIX. I built PolicyPilot to practice the parts of production RAG that matter most: retrieval quality, reliability and measurement.

**I'm open to Generative AI Engineer, LLM Engineer and Agentic AI roles.**

| | |
|---|---|
| Portfolio | [polugarimanohar-ai.github.io](https://polugarimanohar-ai.github.io/) |
| LinkedIn | [linkedin.com/in/YOUR_LINKEDIN](https://www.linkedin.com/in/YOUR_LINKEDIN) |
| Email | your.email@example.com |

If you're hiring and want a walkthrough of the code or the evaluation, get in touch.

## License

[MIT](LICENSE)
