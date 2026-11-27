# LLM Inference, KV Cache & RAG Architectures — Reference Notes

## Autoregressive Decoding & The KV Cache

### Why Caching is Necessary
In autoregressive generation, producing token `t` requires computing attention between `Q_t` (query for the new token) and Keys/Values from all previous tokens `K_{0..t-1}`, `V_{0..t-1}`. Without caching, we would recompute K and V projections for every past token at every step — `O(t^2)` total work across a sequence.

### What Gets Cached (and Why Not Queries)
- **Keys and Values** are cached because they remain constant for already-generated tokens. Each new decoding step appends one new K,V pair.
- **Queries are NOT cached** because attention at step `t` only uses `Q_t` (the current token's query). Past queries play no role in computing attention for future tokens.

### KV Cache Memory Formula
```
KV_cache_bytes = 2 * num_layers * num_kv_heads * head_dim * seq_len * batch_size * bytes_per_element
```
The factor of 2 accounts for both K and V tensors. For a 70B-parameter model with 80 layers, 8 KV heads (GQA), head_dim=128, seq_len=4096, batch_size=32, in FP16:
```
2 * 80 * 8 * 128 * 4096 * 32 * 2 bytes ≈ 34 GB
```
This can exceed the model weights themselves at large batch sizes or long sequences.

### Prefill vs Decode Phases
- **Prefill (prompt processing):** All prompt tokens are processed in parallel. This phase is **compute-bound** — GPU tensor cores are fully utilized.
- **Decode (token generation):** Each new token requires loading model weights + entire KV cache from HBM. This phase is **memory-bandwidth bound** — GPU compute is underutilized while waiting for memory reads.

---

## KV Cache Optimization Techniques

### Multi-Query Attention (MQA)
All query heads share a single Key head and single Value head. Reduces KV cache by factor of `num_heads` (e.g., 32x for a 32-head model). Slight quality degradation.

### Grouped-Query Attention (GQA)
Compromise between MHA and MQA: query heads are divided into `G` groups, each sharing one K,V head. Example: 32 query heads with 8 KV groups (4:1 ratio) reduces KV cache by 4x with negligible quality loss. Used in LLaMA 2/3, Gemini, Mistral.

### PagedAttention (vLLM)
Traditional KV cache allocates contiguous memory per sequence, causing fragmentation (internal waste from pre-allocation, external waste from non-reusable gaps). PagedAttention uses virtual memory paging:
- KV cache stored in fixed-size non-contiguous physical blocks
- A page table maps logical token positions to physical blocks
- Enables dynamic memory sharing (e.g., beam search candidates share common prefix blocks)
- Achieves near-zero memory waste, increasing serving throughput by 2-4x

### KV Cache Quantization
Storing KV cache in FP8 or INT4 instead of FP16 reduces memory by 2-4x. Combined with GQA, enables serving very long contexts (100K+ tokens) on single GPUs.

---

## Retrieval-Augmented Generation (RAG)

### Core RAG Pipeline
1. **Document Ingestion:** Chunk source documents into retrievable segments
2. **Indexing:** Embed chunks into dense vectors; optionally build sparse (BM25) index
3. **Query:** At inference time, embed the user query and retrieve top-k relevant chunks
4. **Augmented Generation:** Inject retrieved chunks into the LLM prompt as grounding context

### Chunking Strategies
- **Fixed-size:** Split every N characters/tokens. Simple but breaks mid-sentence.
- **Recursive/Semantic:** Split on paragraph → sentence → word boundaries. Preserves semantic coherence.
- **Hierarchical (Parent-Child):** Small child chunks for precise retrieval, linked to larger parent chunks for contextual synthesis.
- **Header-aware:** Split on markdown headers, preserving section structure and metadata.

### Hybrid Retrieval (Dense + Sparse)
- **Dense retrieval** (bi-encoder embeddings): Captures semantic similarity. Misses exact terms, acronyms, IDs.
- **Sparse retrieval** (BM25/SPLADE): Captures exact lexical matches. Misses semantic paraphrases.
- **Reciprocal Rank Fusion (RRF):** Combines rankings from both systems:
```
RRF_score(d) = sum(1 / (k + rank_i(d))) for each system i
```
Where `k` is a constant (typically 60). RRF is robust and doesn't require score calibration.

### Cross-Encoder Reranking
After retrieving top-50 candidates with bi-encoders, a cross-encoder (e.g., BGE-Reranker, Cohere Rerank) scores each query-document pair with full cross-attention:
```
score = CrossEncoder(query, document)
```
Cross-encoders are 10-100x more accurate than bi-encoders but too slow for first-stage retrieval. They trim top-50 → top-5 with high precision.

### Lost-in-the-Middle Problem
LLMs attend more strongly to the beginning and end of their context window, underweighting information in the middle. Mitigation: place highest-relevance chunks at the start and end of the retrieved context block.

### Grounding & Citation
To prevent hallucination with RAG:
- Instruct the model to cite specific source segments: `[Source: document_name, Section: X]`
- Enforce structured output requiring quotes from context before generating explanations
- If no relevant context found, output "Information not present in provided context" rather than guessing


---

## LangChain, LangGraph & Agentic AI

### Chains vs. Stateful Graphs
- **Linear Chains (LCEL / LangChain):** Directed Acyclic Graphs (DAGs) where step $A \to B \to C$ flows deterministically without loops. Great for fixed prompt-retrieve-generate tasks, but fragile when decisions require reflection, retries, or branching loops.
- **Stateful Graphs (LangGraph):** Cyclic computational graphs with explicit state management:
  - **State Schema:** Shared typed dictionary or Pydantic model (`AgentState`) tracking conversation history, scratchpad, tool results, and execution flags.
  - **Nodes:** Python functions or runnable components taking state and returning state updates.
  - **Edges:** Conditional routing functions (`should_continue`) that inspect state to determine the next node or terminate at `END`.
  - **State Reducers (`Annotated[list, add_messages]`):** Define how new node outputs merge into existing state (e.g. append messages rather than overwriting).

### Checkpointing & Human-in-the-Loop (HITL)
- **Checkpointers (`MemorySaver`, `SqliteSaver`, `PostgresSaver`):** Persist graph state at every step under a `thread_id`.
- **Interrupts & Resumption:** Enables freezing execution before irreversible tool calls (e.g., executing a database write or sending an external email). The system pauses, surfaces pending tool inputs to an operator for approval or modification, and resumes with `graph.invoke(Command(resume=...))`.
- **Time Travel & Forking:** Checkpointing allows replaying past states, editing user messages, or inspecting alternative execution branches for debugging.

### Multi-Agent Architectures & Tool Calling
- **Tool Calling Protocol:** Modern LLMs output structured JSON function arguments (`name`, `arguments`) matching OpenAPI schemas. The runtime executes the local Python function and returns tool output back into model context as a `tool` role message.
- **Supervisor Pattern:** A central coordinator LLM evaluates user intent, delegates work to specialized sub-agents (e.g. Researcher, Coder, Reviewer), and aggregates results into a final response.
- **Hierarchical / Peer-to-Peer Routing:** Agents pass control directly to peers via handoff tools (`transfer_to_support`, `transfer_to_billing`) updating active router state.
- **Agent Memory:**
  - *Short-term / Working Memory:* Current conversation thread and tool scratchpad in graph state.
  - *Long-term / Episodic Memory:* Semantic search over past user sessions stored in a vector database to recall user preferences across separate conversations.

### Guardrails & LLM-as-a-Judge Evaluation
- **Input/Output Guardrails (NeMo Guardrails, Llama Guard):** Pre-execution filtering against prompt injection, toxic content, and PII leakage; post-execution checks against hallucinations and out-of-domain answers.
- **LLM-as-a-Judge:** Automated evaluation pipelines using an advanced evaluator model to grade candidate model outputs:
  - *RAG Triad:* Context Relevance, Groundedness (Faithfulness), and Answer Relevance (RAGAS framework).
  - *Rubric Scoring:* Structured prompts with clear Likert criteria and few-shot calibration examples to prevent evaluator drift.
  - *Pairwise Ranking:* Presenting candidate responses $A$ and $B$ in randomized order to mitigate position bias.

---

## GenAI & Workflow Automation (n8n & Integrations)

### Event-Driven AI Workflows & Orchestration
- **Triggers:** Webhooks, cron schedules, Kafka message ingestion, or SaaS event emitters (Slack, GitHub, Stripe) triggering automated pipelines.
- **Workflow Engines (n8n, Temporal, Airflow):** Low-code or code-defined nodes orchestrating multi-step business logic combining deterministic API requests with non-deterministic LLM reasoning.
- **Idempotent Webhook Handling:** Using unique event IDs and deduplication caches to guarantee actions (like sending notifications or updating CRMs) execute exactly once even on retry spikes.

### Robust AI Integration Patterns
- **Structured Outputs with Pydantic & JSON Schemas:** Bypassing fragile regex parsing by instructing models through native structured decoding (constrained grammar sampling) to enforce guaranteed JSON schemas.
- **Error Handling & Retry Strategies:**
  - *Rate Limit Throttling (429):* Exponential backoff with jitter (`wait_time = min(max_backoff, base * 2^attempt + uniform_jitter)`).
  - *Fallback Model Cascading:* If high-tier model times out or returns 503, fallback to a faster lighter model (`gemini-flash` or local endpoint).
  - *Error Branches & Dead Letter Queues (DLQ):* Failed steps route to human review queues rather than crashing the automated pipeline.
- **Human Approval Gates:** Automated webhooks pause execution and send interactive Slack/Email approval cards. Upon human approval webhook callback, the workflow resumes side-effect executions.
