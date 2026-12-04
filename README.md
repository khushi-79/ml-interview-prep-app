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

The current knowledge base contains 97+ indexed chunks from the project's reference material.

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
