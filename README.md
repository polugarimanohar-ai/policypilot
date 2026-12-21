<div align="center">

# PolicyPilot

### An AI assistant that answers from your documents, shows its evidence, and abstains rather than guessing.

**Agentic RAG** · **Hybrid retrieval** · **Self-correcting LangGraph agent** · **Built-in evaluation**

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-agentic%20workflow-1C3C3C)](https://www.langchain.com/langgraph)
[![License: MIT](https://img.shields.io/badge/License-MIT-7C8CFF.svg)](LICENSE)

Ask questions in plain language. PolicyPilot searches company policy documents, answers with numbered citations, and lets you inspect the supporting evidence.

</div>

<p align="center">
  <img src="Screenshot%202026-12-21%20073543.png" alt="PolicyPilot home screen with example policy questions and the question composer" width="49%">
  <img src="Screenshot%202026-12-21%20073602.png" alt="PolicyPilot answer with a citation and See evidence action" width="49%">
</p>

<p align="center"><em>The start screen offers policy-specific prompts; the answer view keeps the cited response and evidence action easy to scan.</em></p>

## The problem

For HR, finance, and compliance questions, a confident answer unsupported by policy is worse than no answer. PolicyPilot is a compact example of a retrieval-augmented assistant designed to keep responses tied to a small, inspectable document collection.

## What it does

- **Answers from policy documents:** the supplied examples cover leave, remote work, expenses, and IT security.
- **Hybrid retrieval:** dense vector search and BM25 keyword search are combined with Reciprocal Rank Fusion (RRF).
- **Checks retrieval before answering:** a LangGraph flow grades retrieved passages and can rewrite the search query when evidence is insufficient.
- **Abstains when evidence is missing:** after the configured rewrite attempts, the app returns a not-found response rather than inventing policy.
- **Runs offline:** the mock LLM provides extractive answers; TF-IDF is available as an offline dense-retrieval backend.
- **Keeps the UI lightweight:** plain HTML, CSS, and JavaScript are served by FastAPI, with no frontend build step.

## Interface design

The interface uses a restrained, reading-first visual system visible in the screenshots:

| Area | Design |
|---|---|
| **Color** | Deep navy page and header, subtle blue-gray dividers, and periwinkle accents for links, citations, and focus states. |
| **Typography** | Sans-serif controls and labels paired with an editorial serif treatment for the welcome heading and answer text. |
| **Start screen** | A clear prompt, four policy-specific example questions, and a composer anchored near the bottom of the page. |
| **Answer screen** | The question and response sit in a compact block marked by a slim accent rule, with citation and answer actions below. |
| **Status** | Small header pills show the indexed passage/document count and app status without competing with the conversation. |

## How it works

```mermaid
flowchart TD
    D[Policy files] --> I[Load and split into heading-aware chunks]
    I --> E[Dense retrieval<br/>SBERT or TF-IDF]
    I --> B[BM25 keyword retrieval]
    Q[User question] --> E
    Q --> B
    E --> F[Reciprocal Rank Fusion]
    B --> F
    F --> G[Grade retrieved passages]
    G -->|Enough evidence| A[Answer with numbered citations]
    G -->|Insufficient, retries remain| R[Rewrite search query]
    R --> E
    R --> B
    G -->|Retries exhausted| X[Abstain]
```

1. **Ingest:** Markdown, text, and PDF files are split into heading-aware, overlapping chunks.
2. **Retrieve:** dense and BM25 rankers find candidate passages; RRF combines their rankings.
3. **Grade:** the selected LLM checks whether the retrieved passages can answer the question.
4. **Retry or abstain:** if evidence is insufficient, the query is rewritten and retrieval is retried up to the configured limit. If evidence remains insufficient, the agent abstains.
5. **Answer:** supported answers are generated from the numbered passages and cite them inline.

## Tech stack

| Layer | Tools |
|---|---|
| Agent orchestration | LangGraph |
| Retrieval | NumPy cosine similarity, `rank-bm25`, Reciprocal Rank Fusion |
| Embeddings | Sentence Transformers (MiniLM) or TF-IDF |
| LLMs | Anthropic, OpenAI-compatible endpoints, or offline mock |
| Backend | FastAPI, Pydantic |
| Frontend | HTML, CSS, and vanilla JavaScript |
| Evaluation and tests | pytest, retrieval metrics (hit@k and MRR) |
| Container | Docker |

## Quick start

### Windows PowerShell (offline mode)

```powershell
git clone https://github.com/polugarimanohar-ai/policypilot.git
Set-Location policypilot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:EMBEDDING_BACKEND = "tfidf"
python -m uvicorn app.api:app --reload
```

Open [http://localhost:8000](http://localhost:8000). These commands use offline TF-IDF retrieval and the mock LLM, so no model download or API key is needed.

For semantic embeddings, install the optional dependencies with `pip install -r requirements-sbert.txt` and use `EMBEDDING_BACKEND=sbert` (the default). The MiniLM model downloads on first use. To use a hosted LLM, set `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`; the provider is detected from the configured key unless `LLM_PROVIDER` is set explicitly.

### Docker

The Docker image installs the semantic embedding dependencies and downloads the default model during the build:

```powershell
docker build -t policypilot .
docker run --rm -p 8000:8000 policypilot
```

Then open [http://localhost:8000](http://localhost:8000). Use `--env-file .env` to provide an LLM key or override settings.

## Ask a question

```powershell
$body = @{ question = "How many days of annual leave do I get?" } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/ask -Method Post `
  -ContentType "application/json" -Body $body
```

The API response includes the answer, grounding status, source passages, and a trace of the agent steps:

```json
{
  "answer": "Full-time employees receive 24 days of paid annual leave per year. [1]",
  "grounded": true,
  "sources": [
    {
      "id": 1,
      "source": "leave_policy.md",
      "section": "Annual Leave",
      "snippet": "Full-time employees receive 24 days of paid annual leave per year..."
    }
  ],
  "trace": [
    "retrieve: 'How many days of annual leave do I get?' -> 4 chunks",
    "grade: passages sufficient",
    "generate: answered from retrieved passages"
  ]
}
```

## Use your own documents

Add `.md`, `.txt`, or `.pdf` files to `data/docs/`, then restart the app. Set `DOCS_DIR` to use another directory. The document collection is loaded when the service starts.

## Evaluation

```powershell
python -m eval.run_eval
python -m eval.run_eval --e2e
```

The bundled dataset includes answerable policy questions and out-of-scope questions. The recorded offline baseline uses TF-IDF embeddings over 19 chunks:

| Retrieval mode | hit@1 | hit@3 | MRR |
|---|---:|---:|---:|
| Dense (TF-IDF) | 0.80 | 0.95 | 0.87 |
| Sparse (BM25) | 0.85 | 0.95 | 0.89 |
| Hybrid (RRF) | 0.80 | 0.90 | 0.85 |

TF-IDF is lexical rather than semantic, so it does not resolve every paraphrase. SBERT is available as the semantic embedding backend.

## Project structure

```text
policypilot/
├── app/
│   ├── ingest.py       # loading and heading-aware chunking
│   ├── embeddings.py   # SBERT / TF-IDF backends
│   ├── retrieval.py    # dense + BM25 + RRF
│   ├── graph.py        # LangGraph retrieval and answer workflow
│   ├── llm.py          # Anthropic / OpenAI-compatible / mock providers
│   ├── service.py      # wires the application together
│   └── api.py          # FastAPI API and UI hosting
├── static/             # frontend assets
├── data/docs/          # sample policy documents
├── eval/               # dataset and evaluation script
└── tests/              # offline tests
```

## Engineering decisions

- **Hybrid over vector-only search:** embeddings can match related wording; BM25 helps with exact terms, names, and numbers. RRF combines rankings without comparing unlike score scales.
- **Grade before generating:** retrieved passages may be plausible but irrelevant, so the agent checks them before answering.
- **Abstain by design:** in policy settings, "not found" is better than an unsupported guess.
- **Provider-agnostic LLM layer:** grading, rewriting, and answering use a shared interface, allowing different supported providers.
- **Offline test mode:** the mock LLM and TF-IDF backend allow local runs without credentials or model downloads.
- **Small-corpus search:** dense search uses NumPy similarity, suitable for a small policy library; larger collections may need a dedicated vector index.

## Skills demonstrated

| Skill | Where to look |
|---|---|
| Retrieval-Augmented Generation and document chunking | `app/ingest.py`, `app/retrieval.py` |
| Hybrid search, BM25, and Reciprocal Rank Fusion | `app/retrieval.py` |
| Agent workflows with LangGraph | `app/graph.py` |
| Prompting for grading, rewriting, and cited answers | `app/llm.py` |
| LLM provider abstraction | `app/llm.py` |
| Grounding and abstention | `app/graph.py` |
| Retrieval evaluation (hit@k, MRR) | `eval/` |
| API design with FastAPI and Pydantic | `app/api.py` |
| Frontend engineering without a framework | `static/` |
| Testing and containerization | `tests/`, `Dockerfile` |

## Roadmap

- [ ] Cross-encoder reranking after fusion
- [ ] Document upload endpoint with incremental indexing
- [ ] Streaming responses
- [ ] LLM-judged faithfulness metric in the evaluation script

## About the author

I'm **Polugari Manohar**, an AI/ML engineer focused on Generative AI and LLM applications. My background includes OCR and document AI work at Aventior and a RAG chatbot internship at ASVIX. I built PolicyPilot to practice the parts of production RAG that matter most: retrieval quality, reliability, and measurement.

**I'm open to Generative AI Engineer, LLM Engineer, and Agentic AI roles.**

| | |
|---|---|
| Portfolio | [polugarimanohar-ai.github.io](https://polugarimanohar-ai.github.io/) |
| LinkedIn | [linkedin.com/in/YOUR_LINKEDIN](https://www.linkedin.com/in/YOUR_LINKEDIN) |
| Email | your.email@example.com |

## License

[MIT](LICENSE)
