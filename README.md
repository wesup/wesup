<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/banner-light.svg">
  <img alt="Gleb Volobuev — Applied AI & Agentic Systems Engineer" src="./assets/banner-dark.svg" width="100%">
</picture>

<br/>

I build **production AI & agentic systems** where LLM reasoning is backed by deterministic software engineering — strict contracts, state machines, blind evaluation harnesses, shadow rollouts, and fail-closed verification instead of fragile prompt wrappers.

Most of my commercial work lives in private enterprise repositories under NDA; this profile highlights the architectures, production scale, and personal open-source R&D I focus on.

---

### Selected Production Systems (End-to-End)

| System | Scale & Outcome | Architecture & Engineering |
|---|---|---|
| **Omnichannel Sales & Booking AI Agent** | **~75K** conversations & **~25K** users/mo · **~8.3K** transactional ops/mo · **25–30%** autonomous resolution | Tool-calling LLM agent with deterministic state machines, transactional guardrails, shadow releases on 100% live traffic, **3,300+ automated tests**, and FinOps model routing & prompt caching |
| **GPU Speech & Call Intelligence Platform** | **480K+** AI evaluations across **330K+** contact-center calls · blind expert calibration | Self-hosted **vLLM** (open-weights Qwen), FastAPI, PostgreSQL + `pgvector`, Celery/Redis, Next.js/React, encrypted S3 backups, multi-model accuracy benchmarks |
| **Multimodal VLM + OCR Field QA** | **70+** distributed locations · **88%** automated acceptance | Dual-contour VLM + local OCR pipeline for equipment inspection photos & meter verification, automated escalation workflows |
| **AI Meeting Assistant & Enterprise RAG** | **840+** meetings (**450+ hrs** audio) · **~8K** indexed knowledge chunks | Automated conferencing bot (Playwright + FFmpeg + local STT / diarization), hybrid `pgvector` + SQLite FTS5 RAG with automatic fact-staleness tracking |
| **Multi-Site Operations & RBAC AI Hub** | **100+** active sites · **700+** automated tests | Real-time operational monitoring, role-based AI assistant, audit logging, OWASP Agentic Top 10 controls & PII masking |
| **High-Load Web & Media Platforms** | **500** concurrent users (load-tested) · **0** `5xx` errors in live events | Custom LMS with FastAPI + multi-bitrate HLS (`1080p/720p/480p`) transcoding; Node.js competition platform |

---

### Core Technical Stack

| Layer | Technologies |
|---|---|
| **LLM, Agents & Evals** | Tool-calling agents, deterministic guardrails, MCP (Model Context Protocol) servers, self-hosted **vLLM** (Qwen / open-weights), OpenAI / Anthropic / Gemini APIs, custom model relays, blind evals, shadow testing, FinOps |
| **RAG & Memory** | `pgvector`, SQLite (`WAL` + `FTS5`), hybrid retrieval, automated memory consolidation & staleness tracking |
| **Speech & Vision** | `faster-whisper`, speaker diarization, `FFmpeg` / HLS, Playwright automation, VLM + local OCR, `MediaPipe`, `OpenCV` |
| **Backend & Data** | **Python 3.11–3.14**, FastAPI, Pydantic v2, SQLAlchemy 2.0 async, `asyncpg`/`psycopg3`, Celery/RQ + Redis, PostgreSQL, DuckDB, Polars, Pandas, `pytest`, `mypy`/`pyright` strict, `ruff` |
| **Frontend & Bots** | TypeScript, React 19, Next.js, Tailwind CSS, ECharts, CSP-hardened vanilla JS SPAs, `aiogram 3`, Telegram Mini Apps |
| **Infra & Security** | Linux, Docker Compose, `systemd`, Caddy/Nginx, CI/CD with atomic rollback, encrypted S3 backups, HMAC-SHA256, PII redaction, 24/7 synthetic probes |

---

### Engineering Principles

- **Semantics to LLMs, invariants to code:** never hack natural language with brittle regexes; enforce schemas, ownership, idempotency, permissions, and math strictly in code.
- **Shadow first, blind evals always:** calibrate prompts and models against human-labeled ground truth and 100% shadowed production traffic before flipping live switches.
- **Fail-closed verification:** automated test suites, AST/lint integrity gates, and real-data smoke checks — no silent fallbacks or weakened assertions.
- **Local-first & cost-aware:** self-hosted open-weights GPUs, prompt caching, and zero-bloat stdlib CLIs wherever latency, privacy, or unit economics matter.

---

### Personal R&D & Open-Source Focus

- **Developer Tooling for AI Coding Agents** *(building in public)* — local-first, zero-dependency Python CLIs for Claude Code, Codex CLI & Gemini CLI:
  - cumulative context & token cost flamegraphs (`turn-by-turn` re-billing attribution),
  - AST-based anti-cheat verification gates (catching weakened assertions, skipped tests & lint bypasses),
  - cross-agent local SQLite memory (`FTS5` + hybrid search) with auditable consolidation diffs.
- **Multi-Agent Developer OS** — custom Python MCP servers with read/write policies & audit logs, sandboxed worker/reviewer roles, and persistent memory pipelines.
- **Quantitative Research & Multi-Agent Arena** — vectorized backtesting engine (`Polars` + `DuckDB` + Deflated Sharpe Ratio) and live LLM-driven crypto trading experiments.
- **Local Audio & Computer Vision** — offline `faster-whisper` desktop transcriber and `MediaPipe` / `OpenCV` virtual camera tooling.

---

<p align="center">
  <sub>Open to Senior / Staff / Founding Applied AI &amp; Agentic Systems roles (Global Remote / B2B) and technical collaborations.</sub>
</p>
