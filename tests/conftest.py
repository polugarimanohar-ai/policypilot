import os

# Tests must run offline and without API keys.
os.environ["EMBEDDING_BACKEND"] = "tfidf"
os.environ["LLM_PROVIDER"] = "mock"
