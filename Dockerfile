FROM python:3.11-slim
WORKDIR /srv
COPY requirements.txt requirements-sbert.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-sbert.txt
COPY . .
# Pre-download the embedding model so the container starts fast
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
