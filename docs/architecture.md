# Architecture

```mermaid
flowchart LR
  Browser[React Student UI] -->|JWT REST| API[FastAPI]
  API --> DB[(SQLite demo / PostgreSQL pgvector production)]
  API --> PDF[PyMuPDF extraction]
  API --> RAG[Keyword retrieval + citations]
  API --> Gemini[Gemini SDK]
  API --> Redis[Redis cache/queues]
```

Core ownership relationships: User → Documents → Chunks, User → Topics, Quiz, Attempts and Revision Plans.
