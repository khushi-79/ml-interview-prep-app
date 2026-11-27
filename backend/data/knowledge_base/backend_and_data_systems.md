# Backend, APIs & Distributed Data Systems — Reference Notes

## High-Throughput API Design

### Concurrency Models for Python Backends
- **Synchronous WSGI (Flask/Gunicorn workers):** One request per thread/process. Limited by thread pool size. Suitable for <1,000 QPS with moderate latency.
- **Async ASGI (FastAPI/Uvicorn):** Event loop multiplexes thousands of concurrent I/O operations (DB queries, HTTP calls) on a single thread. I/O-bound workloads scale to 10,000+ QPS.
- **Critical rule:** Never block the async event loop with CPU/GPU-intensive work (model inference, data processing). Offload to thread pools (`asyncio.to_thread`) or dedicated inference servers.

### Connection Pooling
Opening a new TCP/TLS connection per request adds 1-10ms handshake latency and risks socket exhaustion under load.
- **Database pooling:** Use connection pools (pgpool, SQLAlchemy pool, asyncpg pool) with `min_connections`, `max_connections`, and `idle_timeout`
- **HTTP client pooling:** Reuse `requests.Session` or `httpx.AsyncClient` with persistent connections and keep-alive
- **Redis pooling:** Use `redis.ConnectionPool` with configurable `max_connections`

### Rate Limiting Algorithms

**Token Bucket:**
- Bucket holds up to `B` tokens (burst capacity)
- Tokens refill at rate `R` tokens/second
- Each request consumes one token; rejected if bucket is empty
- Allows controlled bursts up to `B` while enforcing average rate `R`

**Sliding Window Log:**
- Stores timestamps of all requests in a time window
- More memory-intensive but provides precise rate tracking
- Good for per-user API key quotas

**Distributed rate limiting:** Use Redis INCR + EXPIRE or Redis Cell (a Redis module implementing token bucket atomically) for multi-instance deployments.

### Backpressure & Load Shedding
When a service is overwhelmed, unbounded queuing leads to cascading OOM crashes and latency spikes.
- **Bounded work queues:** Set explicit queue depth limits. When full, reject immediately with HTTP 429 (Too Many Requests) or 503 (Service Unavailable).
- **Adaptive load shedding:** Monitor P99 latency; when it exceeds the SLO budget, begin rejecting a percentage of incoming requests.
- **Priority queues:** Distinguish premium vs. free-tier traffic; shed lower-priority requests first.

### Circuit Breakers
When a downstream dependency (database, model server) fails repeatedly:
1. **Closed state:** Requests pass through normally. Track failure count.
2. **Open state:** After N consecutive failures, stop sending requests entirely. Return cached/fallback responses immediately. Avoids wasting resources on a dead dependency.
3. **Half-open state:** After a timeout, allow a probe request through. If it succeeds, return to Closed. If it fails, stay Open.

---

## Distributed Systems & Idempotency

### At-Least-Once Delivery in Message Queues
Kafka, RabbitMQ, and SQS guarantee at-least-once delivery: consumers **will** receive duplicate messages during:
- Consumer crashes before commit/ack
- Network partitions and retransmissions
- Consumer group rebalances (Kafka)

### Achieving Idempotency
Idempotency ensures `f(f(x)) = f(x)` — processing the same event multiple times produces the same result as processing it once.

**Pattern: Idempotency Key + Database Transaction**
```sql
BEGIN TRANSACTION;
  INSERT INTO idempotency_records (event_id, status)
  VALUES ('evt_abc123', 'processing')
  ON CONFLICT (event_id) DO NOTHING;
  -- If insert succeeded (no conflict), proceed with business logic:
  UPDATE user_quotas SET tokens = tokens - 100 WHERE user_id = 42;
  UPDATE idempotency_records SET status = 'completed' WHERE event_id = 'evt_abc123';
COMMIT;
```
The UNIQUE constraint on `event_id` ensures duplicate processing is impossible within a single transactional boundary.

### Why Database Constraints > Distributed Locks
Distributed locks (like Redlock) are vulnerable to:
- **Clock skew:** Different nodes disagree on time, causing premature lock expiration
- **GC pauses:** A process holding a lock pauses for garbage collection; lock expires; another process acquires it; both operate concurrently
- **Network partitions:** Lock holder becomes isolated; cannot release lock; other processes wait indefinitely or assume lock expired

Database UNIQUE constraints with ACID transactions provide **true serializable correctness** without these failure modes.

### Transactional Outbox Pattern
Prevents dual-write inconsistencies between a database and a message broker:
1. Write business state change AND an outbox event record in the **same database transaction**
2. A separate process (CDC — Change Data Capture, or poller) reads committed outbox events and publishes them to Kafka/SQS
3. Mark outbox events as published after successful broker acknowledgment

This ensures events are published **if and only if** the database transaction committed.

---

## Serialization & Performance

### JSON vs Protocol Buffers vs FlatBuffers
- **JSON:** Human-readable, universally supported. Parsing overhead ~10-100x slower than binary formats. Variable-length field names waste bandwidth.
- **Protocol Buffers (protobuf):** Compact binary encoding with schema evolution. 3-10x smaller than JSON, 10-100x faster parsing. Requires `.proto` schema compilation.
- **FlatBuffers:** Zero-copy deserialization — access data directly from the serialized buffer without unpacking. Ideal for latency-critical serving paths.

### gRPC vs REST
- **gRPC:** HTTP/2 multiplexing, protobuf serialization, bidirectional streaming, built-in deadline propagation and cancellation. Preferred for internal microservice communication.
- **REST:** HTTP/1.1 or 2, JSON, broader tooling/debugging support. Preferred for external/public APIs.

### Observability: Distributed Tracing
In microservice architectures, a single user request may fan out across 10+ services. Distributed tracing (OpenTelemetry, Jaeger) propagates a trace ID across all services, enabling end-to-end latency breakdown and bottleneck identification.


---

## Python Fundamentals & Backend Basics

### Core Data Structures: Performance & Semantics
- **`list`:** Dynamic array with $O(1)$ amortized append and index lookup, but $O(n)$ insertion/deletion from the front or middle due to element shifting.
- **`deque` (`collections.deque`):** Doubly linked list blocks optimized for fast $O(1)$ appends and pops from both ends (`appendleft`, `popleft`). Ideal for queues, BFS traversals, and sliding window buffers.
- **`dict`:** Hash map implementation with $O(1)$ average-case key lookup, insert, and delete. Preserves insertion order (Python 3.7+). Uses open addressing with quadratic perturbation. Key requirement: must be hashable (`__hash__` and `__eq__`).
- **`set`:** Hash set with $O(1)$ average membership test (`in`), union, intersection, and difference. Duplicate elimination without key-value mapping.

### Generators, Iterators & Memory Optimization
- **Iterator Protocol:** Any object implementing `__iter__()` (returning an iterator) and `__next__()` (returning values until raising `StopIteration`).
- **Generators (`yield`):** Functions producing a lazy stream of values evaluated on demand. Reduces memory footprint from $O(n)$ to $O(1)$ when processing massive log files or database result cursors.
- **Generator Expressions:** `(x * 2 for x in large_stream)` generates elements lazily without materializing entire collections in RAM.

### Decorators & Context Managers
- **Decorators:** Functions taking another function and returning an enhanced function. Use `functools.wraps(fn)` to preserve function metadata (`__name__`, `__doc__`). Common backend uses: rate limiting, authentication checks, retry logic, and latency metrics.
- **Context Managers (`with` statement):** Ensures deterministic resource acquisition and cleanup via `__enter__()` and `__exit__(exc_type, exc_val, exc_tb)`. Handles exceptions cleanly even if errors occur inside the block. Implement via classes or `@contextlib.contextmanager`.

### Async vs. Synchronous I/O & The Python GIL
- **GIL (Global Interpreter Lock):** Mutex protecting CPython memory management. Only one native thread executes Python bytecode at a time.
- **CPU-bound tasks:** Neither threading nor asyncio provides speedup due to the GIL; require `multiprocessing` or native C/Rust extensions.
- **I/O-bound tasks:** Both threading and `asyncio` release the GIL while waiting on network/disk I/O. `asyncio` achieves massive concurrency (10,000+ open sockets) via a single-threaded cooperative event loop (`async`/`await`), eliminating thread context-switching overhead.

---

## Databases & Core DSA

### SQL Joins & Query Mechanics
- **`INNER JOIN`:** Returns rows having matching keys in both tables.
- **`LEFT (OUTER) JOIN`:** Returns all rows from the left table and matched rows from the right; unmatched right columns populate with `NULL`.
- **`RIGHT JOIN`:** Returns all rows from the right table and matched rows from the left.
- **`FULL OUTER JOIN`:** Returns all records when there is a match in either left or right table.
- **`CROSS JOIN`:** Cartesian product producing $M \times N$ rows; dangerous at scale without filtering predicates.

### Database Indexing & B-Trees
- **B-Tree Indexes:** Balanced multi-way search trees ($O(\log N)$ point lookups and range scans). Suitable for equality (`=`), range (`<`, `>`, `BETWEEN`), and sorting (`ORDER BY`).
- **Composite Indexes & Leftmost Prefix Rule:** Index on `(user_id, created_at)` accelerates queries filtering by `user_id` or `(user_id, created_at)`, but cannot be used for queries filtering solely by `created_at`.
- **Index Selectivity:** Ratio of distinct values to total rows. High selectivity columns (UUIDs, emails) make efficient indexes; low selectivity columns (status flags, booleans) frequently cause the query planner to fall back to sequential table scans.

### ACID Transactions & Isolation Levels
- **Atomicity:** All statements commit together or roll back completely.
- **Consistency:** Database transitions only between valid states enforcing constraints and foreign keys.
- **Isolation:** Concurrent transactions do not interfere with each other. Levels:
  - *Read Uncommitted:* Dirty reads possible.
  - *Read Committed:* Prevents dirty reads; non-repeatable reads possible.
  - *Repeatable Read:* Prevents non-repeatable reads; phantom reads possible (default in MySQL InnoDB).
  - *Serializable:* Strict serial execution; prevents phantoms at the cost of concurrency lock contention.
- **Durability:** Committed transactions persist to non-volatile storage (via write-ahead log / WAL) even across power failures.

### Normalization vs. Denormalization
- **Normalization (1NF to 3NF):** Eliminates data redundancy, prevents update anomalies, minimizes storage. Optimal for write-heavy OLTP databases.
- **Denormalization:** Pre-joins tables, duplicates reference data, or embeds JSON documents to eliminate expensive join operations on hot query paths. Optimal for read-heavy OLAP systems or high-scale microservices.

### Essential DSA Patterns & Complexity Analysis
- **Hash Maps:** $O(1)$ average time lookups; used for frequency counting, complement lookups (Two Sum), and memoization. Space complexity: $O(n)$.
- **Two Pointers:** Opposite-direction (sorted pair sums, palindrome checking) or same-direction (fast/slow runner for cycle detection). Reduces $O(n^2)$ nested loops to $O(n)$ linear time with $O(1)$ auxiliary space.
- **Sliding Window:** Dynamic or fixed-width window traversing an array to compute sub-array sums, maximums, or substring constraints in $O(n)$ time.
- **BFS (Breadth-First Search):** Level-order traversal using a queue (`deque`). Guarantees shortest path in unweighted graphs/grids. Time: $O(V + E)$, Space: $O(V)$.
- **DFS (Depth-First Search):** Recursive or stack-based exploration for connected components, topological sorting, backtracking, and tree traversals. Time: $O(V + E)$, Space: $O(H)$ recursion depth.
