# CoreCheck — Developer Interview Workspace

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Flask 3.0](https://img.shields.io/badge/framework-Flask%203.0-green.svg)](https://flask.palletsprojects.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tested with unittest](https://img.shields.io/badge/tests-36%20passed-brightgreen.svg)]()

**CoreCheck** is a clean, minimal developer workspace designed to prepare engineers for **Machine Learning**, **LLMs & Agentic AI**, **Backend Systems**, **Databases & Core DSA**, and **Forward Deployed / Applied AI Engineering** technical interviews.

Powered by a lightweight Flask backend, a hybrid RAG retrieval pipeline (BM25 + Google Gemini embeddings), and an offline-safe dark/light developer frontend.

---

## What is CoreCheck?

CoreCheck bridges the gap between passive memorization and production-grade engineering answers. Instead of multiple-choice trivia, CoreCheck tests your depth:
- **Practice Drills:** Work through 39+ curated foundational and applied questions across 5 technical tracks. Filter by exact level (`Basic`, `Mid`, `Senior`, `Staff`).
- **Structured Scoring Rubrics:** Submit technical responses and receive multi-dimensional rubric feedback evaluated against Technical Accuracy, Key Concepts, Trade-offs & Edge Cases, and Clarity.
- **Staged Mock Technical Interviews:** Take a 3-stage simulated interview (Warmup $\rightarrow$ Deep Dive $\rightarrow$ System/API Design) with cumulative score tracking and readiness tier calculation (*Foundation*, *Applied*, *Production-Ready*, *Staff-Caliber*).
- **Email & Export Reports:** Dispatch comprehensive HTML/Markdown scorecards via email, copy clean summaries to your clipboard, or download `.md` logs instantly.
- **AI Coach with Grounded RAG:** Chat directly with an interactive coach grounded in 97+ indexed knowledge chunks with verified reference citations.

---

## Technical Coverage & Topics

CoreCheck curates questions and reference guides across 5 comprehensive tracks:

1. **ML Fundamentals & Training Dynamics**
   - Optimization algorithms (SGD, Momentum, Adam vs. AdamW with decoupled weight decay).
   - Bias-Variance tradeoff, overfitting, validation strategies, and double descent.
   - Evaluation metrics: ROC-AUC vs. PR-AUC on imbalanced data, Precision, Recall, and F1 tradeoffs.
   - Feature scaling, data leakage prevention, and train/val/test hygiene.

2. **Deep Learning, NLP & Computer Vision**
   - Normalization layers: LayerNorm vs. BatchNorm, Pre-LN vs. Post-LN stability in deep transformers.
   - Attention mechanics: Multi-Head Attention (MHA), Scaled Dot-Product, and query-key bottlenecks.
   - Hardware-aware optimizations: FlashAttention tiling, on-chip SRAM usage, and $O(N)$ memory reduction.
   - Gradient flow: Vanishing/exploding gradients, residual connections, and activation functions (ReLU, Sigmoid, GELU).

3. **LLMs, RAG, LangGraph & Agentic AI**
   - KV Cache scaling: Memory footprint, Grouped-Query Attention (GQA), Multi-Query Attention (MQA), and PagedAttention (vLLM).
   - Production RAG: Header-aware chunking, hybrid retrieval (BM25 + Dense Bi-Encoders), Reciprocal Rank Fusion (RRF), and cross-encoder reranking.
   - LangChain vs. LangGraph: Linear DAGs vs. cyclic state machines, state schemas, nodes, conditional edges, and state reducers.
   - Agentic Systems & HITL: Tool calling protocol, human-in-the-loop approval gates, checkpointers (`MemorySaver`, `PostgresSaver`), and time-travel debugging.
   - GenAI & Workflow Automation: n8n-style event-driven webhooks, retries with exponential backoff, structured Pydantic outputs, and fallback branches.
   - Evaluation: LLM-as-a-Judge, the RAG Triad (Context Relevance, Groundedness, Answer Relevance), and mitigating judge bias.

4. **Backend, APIs, Python & Core DSA**
   - Concurrency & Async: `asyncio` event loop vs. `threading` vs. `multiprocessing`, and the CPython Global Interpreter Lock (GIL).
   - API Resilience: Connection pooling, Token Bucket rate limiting, circuit breakers, and backpressure.
   - Python Fundamentals: Core data structures (`list`, `dict`, `set`, `deque`), generators (`yield`), decorators, context managers, and error handling.
   - Relational Databases: SQL joins (`INNER`, `LEFT`, `RIGHT`, `FULL`, `CROSS`), B-Tree indexing, composite index leftmost prefix rule, selectivity, and ACID transactions.
   - Core DSA Patterns: Hash maps, Two Pointers, Sliding Window, BFS/DFS tree/graph traversals, and asymptotic Big-O analysis.

5. **System Design, MLOps & Forward Deployed Engineering (FDE)**
   - Recommendation Funnels: Retrieval $\rightarrow$ Filtering $\rightarrow$ Heavy Ranking $\rightarrow$ Re-ranking over 500M items under 100ms P99 SLAs.
   - 3D Distributed Training: Tensor Parallelism (Megatron-LM / NVLink), Pipeline Parallelism (1F1B schedule), and FSDP/ZeRO across 1,024 GPUs.
   - Serving Architectures: Real-time synchronous vs. asynchronous worker queues vs. batch pipelines.
   - MLOps & Monitoring: Data drift vs. concept drift, Population Stability Index (PSI), and automated retraining triggers.
   - Forward Deployed Engineering: Scoping ambiguous customer problems, rapid prototyping vs. production hardening, legacy API wrappers, and communicating technical trade-offs to business stakeholders.

---

## Architecture & System Design

```
                     ┌────────────────────────────────────────┐
                     │          CoreCheck Frontend            │
                     │  (HTML5 / Modern CSS / Vanilla JS)     │
                     │  - Home View & Interactive Board       │
                     │  - Dark / Light Mode Toggle            │
                     │  - Collapsible Mobile Drawer           │
                     │  - Practice, Mock, and AI Coach Views  │
                     └───────────────────┬────────────────────┘
                                         │ REST / JSON & SSE
                                         ▼
                     ┌────────────────────────────────────────┐
                     │          Flask Backend Gateway         │
                     │  (app.py / config.py / CORS)           │
                     └──────┬────────────┬─────────────┬──────┘
                            │            │             │
        ┌───────────────────┘            │             └───────────────────┐
        ▼                                ▼                                 ▼
┌───────────────────────┐    ┌───────────────────────┐    ┌───────────────────────┐
│   Question Service    │    │      RAG Service      │    │  Evaluation Service   │
│ - 39+ JSON questions  │    │ - 5 Curated Guides    │    │ - Multi-axis rubrics  │
│ - Multi-level filters │    │ - BM25 Lexical Index  │    │ - Scorecard & rank    │
│ - Mock interview generator │ - Dense Gemini Vector │    │ - Strengths & gaps    │
└───────────────────────┘    │ - RRF Hybrid Ranker   │    │ - Follow-up prompts   │
                             └───────────────────────┘    └───────────────────────┘
                                         │
                                         ▼
                             ┌───────────────────────┐
                             │  Gemini Fallback Chain │
                             │ 1. gemini-3-flash     │
                             │ 2. gemini-flash-lite  │
                             │ 3. gemini-flash       │
                             │ + Offline Fallback    │
                             └───────────────────────┘
```

---

## Local Development Setup

### 1. Prerequisites
- **Python 3.10+** installed on your system.
- A free **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/).

### 2. Clone and Setup Environment

```bash
# Clone the repository
git clone https://github.com/your-username/corecheck.git
cd corecheck

# Create a virtual environment
python -m venv venv

# Activate virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy the provided `.env.example` template:

```bash
# Windows (PowerShell):
Copy-Item .env.example backend/.env

# macOS / Linux:
cp .env.example backend/.env
```

Open `backend/.env` and insert your Gemini API Key:
```ini
GEMINI_API_KEY=AIzaSy...your_real_key_here
```

*(Optional)* Configure SMTP settings in `backend/.env` if you wish to test live email dispatches:
```ini
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_account@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=CoreCheck <no-reply@corecheck.dev>
```
*Note: If email credentials are not set, CoreCheck automatically offers instant Markdown clipboard copy and `.md` file download.*

### 4. Run the Backend

```bash
cd backend
python app.py
```
You should see:
```
Loaded 39 questions across 5 topics.
RAG: Ingested 97 chunks from 5 documents. Dense retrieval: enabled.
Health check: http://localhost:5000/health
```

### 5. Open the Frontend

Simply open `frontend/index.html` in your browser:
- Double-click `frontend/index.html` in File Explorer / Finder, or
- Serve locally with Python:
  ```bash
  cd frontend
  python -m http.server 8000
  ```
  Then navigate to `http://localhost:8000`.

---

## Running Automated Tests

Run the complete backend test suite (36 unit & integration tests covering routing, evaluation, RAG hybrid search, session isolation, and report generation):

```bash
python -m unittest discover -s backend/tests -v
```

All tests run in isolation with mock fallbacks, requiring no external network connectivity.

---

## Production Deployment Guide

CoreCheck is production-ready for deployment on **Render**, **Railway**, or any Docker / Linux container.

### Option A: Deploy on Render

1. **Create Web Service:**
   - Link your GitHub repository to [Render](https://render.com/).
   - Select **Web Service**.
2. **Settings:**
   - **Environment:** `Python 3`
   - **Root Directory:** `backend` (or root with path specified)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn -w 2 -b 0.0.0.0:$PORT app:app`
3. **Environment Variables:**
   - Add `GEMINI_API_KEY` = `your_gemini_api_key`
   - Add `FLASK_ENV` = `production`
   - *(Optional)* Add `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`
4. **Static Frontend:**
   - Host `frontend/` as a Render Static Site, updating `const API_BASE` in `frontend/script.js` to your deployed backend URL.

### Option B: Deploy on Railway

1. **New Project:**
   - Click **Deploy from GitHub repo** in [Railway](https://railway.app/).
2. **Service Configuration:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn -w 2 -b 0.0.0.0:$PORT backend.app:app`
3. **Variables:**
   - Set `GEMINI_API_KEY`, `PORT` = `5000`, `FLASK_ENV` = `production`.

---

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.
