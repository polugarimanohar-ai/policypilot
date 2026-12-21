# Evaluation results

- Embedding backend: `tfidf`
- Chunks indexed: 19
- Answerable questions: 20

## Retrieval

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| dense | 0.80 | 0.95 | 0.87 |
| sparse | 0.85 | 0.95 | 0.89 |
| hybrid | 0.80 | 0.90 | 0.85 |

## End-to-end agent (`mock`)

- Answerable questions answered from the right evidence: 14/20
- Out-of-scope questions correctly refused: 4/4
