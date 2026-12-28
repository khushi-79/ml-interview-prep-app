# CoreCheck — Developer Interview Workspace

CoreCheck is a web app for practicing technical interviews and getting AI-based feedback on answers.

It currently covers Machine Learning, Deep Learning, LLMs, RAG, Backend, Databases, DSA, and System Design.

## Features

- Practice technical questions by topic and difficulty.
- Take mock interviews with multiple stages.
- Get AI-based feedback on answers, including technical accuracy, key concepts, trade-offs, and clarity.
- Use the AI Coach to ask questions and get answers based on the project's reference material.
- Generate interview reports with scores, strengths, and areas to improve.
- Supports both online Gemini responses and offline fallback responses.

## Tech Stack

**Backend:** Python, Flask, REST APIs  
**AI/ML:** Google Gemini, RAG, BM25, embeddings  
**Frontend:** HTML, CSS, Vanilla JavaScript  
**Testing:** Python `unittest`

## RAG Pipeline

The AI Coach uses a hybrid retrieval approach:

- **BM25** for keyword-based search
- **Gemini embeddings** for semantic search
- Results are combined using **Reciprocal Rank Fusion (RRF)**
- Retrieved content is passed to Gemini to generate the response
- In PostgreSQL deployments, persisted Gemini embeddings are queried through `pgvector`
  and fused with BM25; if the vector index is unavailable, BM25 remains the fallback.

The current knowledge base contains 97+ indexed chunks from the project's reference material.

### PostgreSQL embedding indexing

After configuring `STORAGE_BACKEND=postgres` and `DATABASE_URL` in `backend/.env`,
initialize and seed the database, then run the controlled embedding job:

```powershell
python backend/scripts/init_postgres.py
python backend/scripts/seed_database.py
python backend/scripts/index_embeddings.py
```

Embedding generation is intentionally separate from web startup so deployments do
not unexpectedly spend time or API quota rebuilding the vector index.

### Retrieval evaluation

Run the deterministic benchmark against the curated query set:

```powershell
python backend/scripts/evaluate_rag.py --mode bm25 --top-k 5
python backend/scripts/evaluate_rag.py --mode hybrid --top-k 5
```

The report includes Hit Rate, MRR, and NDCG. The evaluation labels are source
documents or chunk IDs, so the benchmark is reproducible without an LLM judge.

## Project Structure

```text
corecheck/
├── backend/
│   ├── app.py
│   ├── services/
│   └── tests/
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── requirements.txt
└── README.md
```

## Status

Currently available as a local project. Deployment is not done yet.

## Vercel beta deployment

CoreCheck can be deployed as a Flask Python Function on Vercel. Import this
repository from GitHub, select the repository root, and add the runtime secrets
in Vercel project settings. Required values include `GEMINI_API_KEY`,
`STORAGE_BACKEND=postgres`, and the Supabase `DATABASE_URL`. Keep
`RAG_BUILD_EMBEDDINGS_ON_STARTUP=False`; embeddings are indexed separately with
`backend/scripts/index_embeddings.py`.
