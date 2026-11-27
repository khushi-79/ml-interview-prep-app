# ML System Design & Distributed Training — Reference Notes

## Real-Time Recommendation Systems

### Multi-Stage Funnel Architecture
Serving hundreds of millions of items within 50ms P99 requires a cascading funnel:

**Stage 1 — Candidate Generation (~10ms, 500M → 1,000):**
- Two-tower embedding model: separate user encoder and item encoder trained with contrastive loss
- Approximate Nearest Neighbor (ANN) search using HNSW (Hierarchical Navigable Small World) or ScaNN indexes
- Blended with collaborative filtering candidates, trending items, and category-based heuristics

**Stage 2 — Feature Enrichment (~5ms):**
- Online Feature Store query (Redis, Feast, or Aerospike) for real-time user signals: recent clicks, dwell time, cart contents
- Item metadata: stock levels, freshness, regional availability
- Batch MGET for <5ms P99

**Stage 3 — Deep Ranking (~25ms, 1,000 → 50):**
- Multi-task neural ranker (DLRM, DCN-V2, or Transformer Ranker) predicting P(Click), P(Add-to-Cart), P(Purchase)
- Cross-features between user history and candidate item attributes
- TensorRT or ONNX Runtime optimized GPU inference with dynamic batching

**Stage 4 — Re-ranking & Diversity (~5ms, 50 → 20):**
- Determinantal Point Processes (DPP) or category interleaving for diversity
- Business filters: out-of-stock removal, regional restrictions, advertiser boosts
- Epsilon-greedy exploration for new/cold items

### Cold Start Handling
- **New users:** Use contextual features (device, location, time), trending items, and contextual bandits
- **New items:** Content-based features (title/description embeddings, image embeddings), bootstrapped with explore-exploit strategies

### Position Bias
Training data reflects what users clicked given specific display positions. Models trained naively learn position bias, not true relevance. Mitigation: inverse propensity scoring (IPS) or position-as-feature debiasing during training.

---

## Distributed Training Parallelism

### Data Parallelism (DDP)
Each GPU holds a complete model replica. Mini-batch is split across GPUs. After backward pass, gradients are synchronized via AllReduce.
- **Communication:** One AllReduce per training step (can overlap with backward computation)
- **Memory:** Each GPU stores full model weights + optimizer states + gradients
- **Limitation:** Cannot train models that exceed single-GPU memory

### ZeRO (Zero Redundancy Optimizer) / FSDP
ZeRO partitions redundant state across data-parallel ranks:
- **ZeRO-1:** Partitions optimizer states (e.g., Adam m_t, v_t, fp32 master weights) → ~4x memory reduction
- **ZeRO-2:** + Partitions gradients → further reduction
- **ZeRO-3 / FSDP:** + Partitions model parameters. Parameters are gathered (AllGather) just-in-time before each layer's forward/backward, then discarded immediately after.

**Communication overhead:** ~1.5x vs standard DDP (extra AllGather for parameters), but enables training models that far exceed single-GPU memory.

### Tensor Parallelism (TP) — Megatron-LM
Splits individual weight matrices within a single layer across GPUs:
- MLP: Column-parallel first linear, row-parallel second linear
- Attention: Split Q, K, V projections across heads

**Critical constraint:** Requires AllGather or ReduceScatter **at every layer** in both forward and backward passes. This high-frequency communication demands ultra-fast interconnect — only feasible within a single node via **NVLink** (~900 GB/s per GPU pair).

### Pipeline Parallelism (PP)
Assigns consecutive groups of layers to different GPUs/nodes:
- GPU 0: Layers 0-9, GPU 1: Layers 10-19, etc.
- Communication limited to activation transfers at layer boundaries between micro-batches

**1F1B Schedule (One Forward, One Backward):**
Interleaves forward and backward passes across micro-batches to minimize the pipeline bubble (idle time). The bubble fraction approaches `(pp_stages - 1) / total_microbatches`.

**Network requirement:** Inter-node InfiniBand/RoCE (200-400 Gbps) is sufficient since only boundary activations are communicated.

### 3D Parallelism (The Standard at Scale)
For training LLMs across 1,000+ GPUs, combine all three:
```
TP (intra-node, NVLink) × PP (inter-node, InfiniBand) × DP/FSDP (cluster-wide)
```
Example for 1024 GPUs: TP=8 (within 8-GPU node) × PP=4 (across 4 nodes) × DP=32 (remaining ranks).

### Activation Checkpointing (Gradient Checkpointing)
Instead of storing all intermediate activations for backprop, only store activations at selected layer boundaries. During backward pass, recompute intermediate activations on-the-fly.
- Trades compute (recomputation FLOPs, ~33% overhead) for memory savings (~10x reduction in activation memory)
- Critical enabler for training with long sequences or large batch sizes


---

## Forward Deployed Engineer (FDE) & Applied AI

### Scoping Ambiguous Customer Problems
- **Problem Discovery:** Translating vague stakeholder requests ("We need GenAI for our support team") into concrete technical architectures, measurable ROI targets, and latency/cost constraints.
- **Feasibility & Baseline Analysis:** Establishing non-AI heuristics and simple baseline models before introducing complex LLM workflows. If a SQL regex or BM25 index solves 80% of the customer's problem with 5ms latency, start there.
- **Success Metrics & SLAs:**
  - *Business KPIs:* Resolution rate, deflection percentage, manual review hours saved.
  - *Engineering SLAs:* P95/P99 latency budget (<2s), availability (99.9%), cost per transaction ($<0.01$).

### Rapid Prototyping vs. Production Hardening
- **Phase 1: Rapid Prototyping (Days 1–7):**
  - Use high-level frameworks (LangChain, n8n, Streamlit) and frontier cloud models (Gemini, Claude) to validate proof-of-concept feasibility with customer stakeholders.
  - Gather realistic customer edge-case datasets and failure modes.
- **Phase 2: Production Hardening (Weeks 2–6):**
  - Replace prompt hacks with deterministic schemas (Pydantic / constrained decoding).
  - Add comprehensive observability: structured tracing (OpenTelemetry), token consumption telemetry, and error classification.
  - Establish automated regression test suites and offline golden datasets evaluated by LLM-as-a-judge pipelines.
  - Implement fallback cascades and graceful degradation when upstream APIs encounter outages.

### Legacy API & Data Integration
- **Brownfield Reality:** Enterprise customers rarely have clean vector stores; data lives in siloed legacy systems (Oracle SQL, SAP, SOAP/XML endpoints, unstructured SharePoint PDFs).
- **Integration Patterns:**
  - *Data Cleansing Pipelines:* Extract, clean, deduplicate, and chunk unstructured legacy documents with metadata enrichment (department, timestamp, ACL security tags).
  - *Access Control & Security:* Ensuring the RAG pipeline enforces customer permissions so users only retrieve documents they are authorized to read in the underlying system.
  - *API Façade / Wrapper Services:* Building clean REST/gRPC wrappers around legacy endpoints with connection pooling and validation before exposing them as LLM tools.

### Latency, Cost & Quality Trade-Offs
- **Model Tiering & Routing:** Route simple conversational intents to ultra-fast, cheap models (`gemini-flash-lite`, small fine-tuned models) and escalate ambiguous, multi-step analytical reasoning to frontier models (`gemini-pro`, reasoning models).
- **Prompt & Response Caching:** Cache semantic query embeddings and exact prompt prefixes to slash repeat token generation costs by 40–70%.
- **Speculative Decoding & Batching:** Accelerate inference throughput for customer customer-facing workloads.

### Communicating Technical Trade-Offs to Non-Technical Stakeholders
- **Explaining Hallucination & Probabilistic Behavior:** Framing AI outputs as probabilistic suggestions requiring validation, not deterministic software guarantees.
- **Presenting Risk vs. Speed:** Outlining why human-in-the-loop review is vital during early rollouts before allowing full automated actions.
- **Cost Forecasting:** Modeling monthly operational costs based on peak QPS, input context lengths, and token pricing to avoid surprise bill shocks.
