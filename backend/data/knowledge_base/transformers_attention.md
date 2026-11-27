# Transformers, Attention & Normalization — Reference Notes

## Scaled Dot-Product Attention

The core attention mechanism computes:
```
Attention(Q, K, V) = softmax(Q * K^T / sqrt(d_k)) * V
```
Where Q (queries), K (keys), V (values) are linear projections of input embeddings, and `d_k` is the key dimension. The `1/sqrt(d_k)` scaling prevents the dot products from growing large in magnitude, which would push softmax into saturated regions with near-zero gradients.

### Multi-Head Attention (MHA)
Instead of a single attention function, MHA runs `h` parallel attention heads with separate learned projections:
```
head_i = Attention(X * W_Q_i, X * W_K_i, X * W_V_i)
MultiHead(X) = Concat(head_1, ..., head_h) * W_O
```
Each head attends to different representation subspaces. Total cost: `O(n^2 * d)` where `n` is sequence length.

---

## Normalization in Transformers

### Batch Normalization (BN) — Why It Fails for Sequences
BN computes mean and variance across the **batch dimension** for each channel: `mu = mean(x, dim=batch)`. Problems in NLP/sequence models:
- **Variable sequence lengths** require padding; padded zeros corrupt batch statistics
- **Small batch sizes** (common in GPU-limited LLM training) cause noisy and unstable statistics
- **Inference with batch_size=1** uses running averages that may mismatch training distributions

### Layer Normalization (LN)
LN computes statistics across the **feature/embedding dimension** for each individual token:
```
mu_i = mean(x_i, dim=features)
sigma_i = std(x_i, dim=features)
LN(x_i) = gamma * (x_i - mu_i) / (sigma_i + eps) + beta
```
This is completely independent of batch size and sequence length, making it the standard for Transformers.

### RMSNorm
RMSNorm simplifies LayerNorm by dropping the mean-centering step:
```
RMSNorm(x) = x / sqrt(mean(x^2) + eps) * gamma
```
Saves ~10-15% memory bandwidth per normalization layer with negligible accuracy loss. Used in LLaMA, Gemma, and most modern LLMs.

### Post-LN vs Pre-LN Architectures

**Post-LN (Original Transformer):**
```
x_{l+1} = LN(x_l + Sublayer(x_l))
```
The residual connection passes through LayerNorm. Gradients flowing through the residual stream are scaled by LN Jacobians at each layer, causing gradient vanishing/explosion in deep networks. Requires careful learning rate warmup.

**Pre-LN (GPT, LLaMA, Modern Transformers):**
```
x_{l+1} = x_l + Sublayer(LN(x_l))
```
LayerNorm is applied inside the sublayer branch. The residual stream remains a clean identity highway: `x_L = x_0 + sum(sublayer_outputs)`. Gradients flow unimpeded through the residual connections, enabling stable training without warmup for very deep networks.

---

## FlashAttention — IO-Aware Exact Attention

### The Memory Bottleneck
Standard attention materializes the full `N x N` attention matrix `S = Q * K^T` in GPU High Bandwidth Memory (HBM). For long sequences (N=8192+), this costs `O(N^2)` memory and becomes **memory-bandwidth bound** — GPU compute units idle while waiting for HBM read/write.

**GPU Memory Hierarchy:**
- **SRAM (on-chip):** ~20 MB, ~19 TB/s bandwidth — extremely fast
- **HBM (off-chip):** ~40-80 GB, ~2 TB/s bandwidth — 10x slower

### FlashAttention Algorithm
FlashAttention never writes the `N x N` matrix to HBM. Instead:

1. **Tiling:** Divide Q, K, V into blocks sized to fit entirely in SRAM
2. **Block-wise computation:** For each Q block, iterate over all K,V blocks, computing partial attention outputs in SRAM
3. **Online softmax:** Maintains running maximum and exponential sum accumulators to compute exact softmax incrementally across blocks, without needing the full row
4. **No materialization:** Only final output `O` is written to HBM; intermediate `S` and `P` matrices never touch HBM

**Key property:** FlashAttention produces **exact** (not approximate) attention, unlike Linformer, Performer, or other linear attention approximations.

### FlashAttention Backward Pass
During backpropagation, FlashAttention **recomputes** intermediate attention values from stored Q, K, V on SRAM rather than reading cached `N x N` matrices from HBM. This trades modest extra FLOPs for massive memory savings.

### FlashAttention-2 Improvements
- Better work partitioning across GPU thread warps (reduces non-matmul FLOPs)
- Improved parallelism along the sequence length dimension
- Up to 2x speedup over FlashAttention-1

### Practical Impact
- Enables 4-16x longer context lengths without increasing GPU memory
- 2-4x end-to-end wall-clock speedup for Transformer training
- Standard in PyTorch 2.0+ via `torch.nn.functional.scaled_dot_product_attention`
