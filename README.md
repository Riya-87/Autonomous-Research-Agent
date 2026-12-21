# Autonomous Multi-Agent Research and Scientific Intelligence Hive

[![CI Validation Pipeline](https://github.com/codexboy0417/Autonomous-Research-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/codexboy0417/Autonomous-Research-Agent/actions/workflows/ci.yml)
[![Release v1.2.0](https://img.shields.io/badge/release-v1.2.0-blue)](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/tag/v1.2.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](#13-citation-and-license)

An autonomous, multi-agent research intelligence platform designed to replace ungrounded, hallucinating monolithic AI systems with a deterministic, verified multi-agent collaborative hive. The system conducts automated discovery across academic preprints, peer-reviewed journals, open-source repositories, and official technical documentation, enforcing real-time retraction screening, 5-factor explainable reproducibility auditing, empirical contradiction mapping, and EU AI Act Article 13 cryptographic provenance.

### Release v1.2.0 Quick Downloads

| Platform / Format | Artifact / Command | Notes |
| :--- | :--- | :--- |
| **Windows (Desktop)** | [ResearchHive-Windows-x64.zip](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/download/v1.2.0/ResearchHive-Windows-x64.zip) | Extract folder and launch `ResearchHive.exe` |
| **macOS (Desktop)** | [ResearchHive-macOS.dmg](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/download/v1.2.0/ResearchHive-macOS.dmg) | Open DMG and move `ResearchHive.app` to Applications |
| **Python CLI (`pipx`)** | `pipx install git+https://github.com/codexboy0417/Autonomous-Research-Agent.git` | Installs global `research-hive` command |
| **Python Wheel** | [autonomous_research_hive-1.2.0-py3-none-any.whl](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/download/v1.2.0/autonomous_research_hive-1.2.0-py3-none-any.whl) | Install with `pip install <wheel>` |
| **Docker** | `docker compose up --build` | Persistent `/app/data` volume + host Ollama bridge |

---

## Table of Contents

1. Executive Overview and Problem Statement
2. System Architecture and the 6-Agent Collaborative Hive
   - End-to-End Request Lifecycle (How It Works)
3. Multi-Platform Knowledge Ingestion Pipeline
4. Algorithmic Formulations and Retrieval Methodology
   - Dual-Channel Dense and Lexical Retrieval
   - Reciprocal Rank Fusion (RRF) Formulation
   - Two-Tier Deduplication and Jaccard Token Overlap Pruning
   - Retraction Watch and Scientific Integrity Screening
   - 5-Factor Explainable Reproducibility Rubric
   - Empirical Contradiction and Consensus Polarity Mapping
   - EU AI Act Article 13 Cryptographic Provenance Ledger
5. The 17-Part Academic Intelligence Dossier Specification
6. Visual 2D Office Floor and Interactive Interface
7. Hybrid AI Engine and Smart Load-Balanced Manager (`llm_manager.py`)
8. Installation, Setup, and Execution Guide
   - How Installable Startup and Storage Resolution Work
9. API Endpoints and Real-Time Event Protocols
10. Repository Directory Structure
11. Hardware Sizing and Total Cost of Ownership (TCO) Analysis
12. Verification and Testing
13. Citation and License

---

## 1. Executive Overview and Problem Statement

### The Critical Deficiencies of Monolithic AI in Scientific Research

Contemporary implementations of Large Language Models (LLMs) applied to scientific literature and technical research suffer from five fundamental architectural failure modes:

1. **Uncalibrated Hallucination and Fabricated Citations:** Generative models frequently hallucinate non-existent authors, fraudulent paper titles, and fabricated Digital Object Identifiers (DOIs), presenting untruthful synthesis with high statistical confidence.
2. **Retraction Blindness:** Academic publishers retract thousands of papers annually due to data falsification, fraudulent peer review, or unreproducible experimental claims (over 10,000 papers in 2023 alone). Standard retrieval-augmented generation (RAG) pipelines ingest literature indiscriminately, inadvertently citing discredited research.
3. **Absence of Official Technical Documentation:** Mainstream research assistants retrieve general academic abstracts while completely omitting authoritative engineering manuals, architecture specifications, and software documentation from production foundations (e.g., PyTorch Distributed, Ray Core, Hugging Face, Linux Kernel, RFC Editor, W3C, NIST).
4. **Superficial and Fragmented Output:** Conventional AI research tools produce 200 to 400-word summaries lacking mathematical derivations, microarchitectural analysis, hardware profiling, and formal evaluation frameworks.
5. **Zero Regulatory Auditability:** Traditional pipelines operate as ungrounded black boxes that fail to satisfy emerging regulatory mandates, such as the European Union AI Act Article 13 transparency standard.

### The Multi-Agent Hive Solution

This platform resolves these systemic failures by decomposing research synthesis into an autonomous collective of six specialized agents. Guided by an executive director and operating across isolated workstations, the hive performs parallel multi-platform ingestion, dual-channel rank fusion, automated retraction screening, 5-factor reproducibility evaluation, empirical divergence mapping, and cryptographic provenance binding. 

The resulting output is not an unstructured summary, but an exhaustive, 17-part academic intelligence dossier exceeding 13,000 words, with every major analytical section maintaining between 850 and 1,300+ words of rigorous domain analysis.

---

## 2. System Architecture and the 6-Agent Collaborative Hive

The architecture is implemented as an asynchronous event-driven hive orchestrated via Python decorators and non-blocking message queues.

```
                              [ WEB BROWSER INTERFACE ]
                    http://127.0.0.1:8000 (Retro Pixel Canvas + PTY)
                                       |
                                       | Server-Sent Events (SSE) Stream
                                       v
                           [ FASTAPI BACKEND SERVER ]
                                       |
               +-----------------------+-----------------------+
               |                                               |
        [ THE BOSS ] (Desk 0)                           [ WORKER POOL ]
    Task Decomposer & Plan Lead                 Parallel Specialized Workers
               |                                               |
               |                               +---------------+---------------+
               |                               |                               |
               v                               v                               v
        [ DR. ARXIV ]                   [ DATA DEX ]                    [ VERA AUDIT ]
           (Desk 1)                        (Desk 3)                        (Desk 2)
      Academic Literature             Market & Tech Intel             Retraction Watch
     arXiv + Crossref RRF            GitHub + Official Docs          Integrity Screening
               |                               |                               |
               +-----------------------+-------+-------------------------------+
                                       |
                                       v
                              [ RYAN CONSENSUS ] (Desk 5)
                                Contradiction Engine &
                             Claim-to-Evidence Matrix
                                       |
                                       v
                               [ PAM REPRODUCE ] (Desk 4)
                               5-Factor Reproducibility
                                  Rubric Evaluator
                                       |
                                       v
                              [ THE BOSS ] (Desk 0)
                            Final 17-Part Academic
                          Intelligence Synthesis Dossier
```

### Specialized Agent Employee Profiles

| Agent Name | Decorator Handle | Desk ID | Primary Responsibility | Target Knowledge Domain |
| :--- | :--- | :---: | :--- | :--- |
| **The Boss** | `@boss` | Desk 0 | Executive Director & Synthesizer | Task decomposition, resource allocation, and synthesis of the 17-part dossier. |
| **Dr. Arxiv** | `@discovery_agent` | Desk 1 | Academic Literature Discovery | Peer-reviewed preprints and journal articles via arXiv and Crossref registries. |
| **Vera Audit** | `@integrity_guardian` | Desk 2 | Scientific Ethics & Integrity | Real-time screening against Retraction Watch databases and publisher errata feeds. |
| **Data Dex** | `@gap_analyst` | Desk 3 | Market & Tech Manual Gap Radar | Open-source GitHub production codebases, architecture specifications, and official SDK manuals. |
| **Pam Reproduce** | `@reproducibility_inspector` | Desk 4 | Reproducibility Scoring | 5-factor objective rubric evaluation scoring dataset, code, method, environment, and compute transparency. |
| **Ryan Consensus** | `@contradiction_engine` | Desk 5 | Contradiction & Claim Matrix | Detection of empirical polarity, divergence root causes, and Article 13 citation binding. |

### End-to-End Request Lifecycle (How It Works)

1. **Background Dispatch + Real-Time SSE Streaming:** Submitting a query hits `POST /api/research` (`trigger_research`), which starts `run_full_office_research` as a FastAPI background task. Simultaneously, `GET /api/office/events` (`stream_office_events`) streams live `AgentEvent` updates over Server-Sent Events (SSE) to drive the 2D retro office floor canvas and terminal PTY log without blocking the UI.
2. **Task Decomposition & Dual-Channel Hybrid Retrieval:** `boss_decompose_and_plan` assigns specialized queries across the desk agents. `academic_discovery_worker` (`Dr_Arxiv`) and `market_gap_worker` (`Data_Dex`) execute concurrently via `asyncio.gather` and retrieve evidence through `HybridRAGCollection.hybrid_retrieve`, combining FAISS dense vectors (`IndexFlatIP`) and `BM25Okapi` lexical scoring with Reciprocal Rank Fusion (RRF).
3. **Parallel Integrity, Reproducibility & Contradiction Auditing:** Using the retrieved citations and document IDs, `integrity_guardian_worker` (`Vera_Audit`), `reproducibility_worker` (`Pam_Reproduce`), and `contradiction_worker` (`Ryan_Consensus`) run concurrently to screen retractions, compute rubric scores, and construct the claim-to-evidence and divergence matrices.
4. **Load-Balanced 17-Part Synthesis with Deterministic Fallback:** `build_17_part_academic_dossier_async` first guarantees the complete 17-part baseline structure (verified links, provenance hashes, tables, and audit cards). Whenever local Ollama or cloud API engines are active (`llm_manager.has_active_engine()`), four concurrent synthesis batches (`BatchA` through `BatchD`) are load-balanced across `SmartLLMManager` (factoring strategy, task type, active `in_flight` load, fairness share, and EWMA latency with automatic cooldown failover).

---

## 3. Multi-Platform Knowledge Ingestion Pipeline

To eliminate single-source bias, the ingestion engine queries five distinct global knowledge repositories:

1. **Platform A - Academic Preprints (arXiv API):** Queries live preprint literature using smart keyword extraction to isolate core technical nouns and remove conversational stopwords.
2. **Platform B - Peer-Reviewed Journal Registries (Crossref API):** Resolves verified Digital Object Identifiers (DOIs), publisher metadata, author lists, and container titles.
3. **Platform C - Open-Source Software Repositories (GitHub API):** Indexes production repositories, license metadata, commit histories, star counts, and automated test coverage.
4. **Platform D - Global Technical Specifications (Wikipedia API):** Extracts canonical definitions, governance standards, and formal taxonomies.
5. **Platform E - Authoritative Official Technical Documentation:** Domain-aware ingestion mapping user inquiries to official architecture manuals:
   - *AI and Multi-Agent Systems:* Hugging Face Autonomous Agent contracts, Ray Core Distributed Architecture, PyTorch Collective Communications (NCCL/Gloo), Papers With Code SOTA Leaderboards.
   - *Quantum Computing:* IBM Qiskit SDK Architecture, PennyLane Differentiable Programming Manual.
   - *Distributed Systems and Systems Engineering:* Linux Kernel Memory Management Architecture, Kubernetes Container Orchestration Manual.
   - *Standards and Governance:* RFC Editor Internet Standards, W3C Web Standards, NIST Cybersecurity Framework.

---

## 4. Algorithmic Formulations and Retrieval Methodology

### 4.1 Dual-Channel Dense and Lexical Retrieval

Candidate chunks are retrieved across two orthogonal index spaces to balance semantic conceptual recall with strict lexical precision:

- **Dense Semantic Retrieval:** Embeddings are mapped into an in-memory FAISS `IndexFlatIP` vector index using normalized representations:

```
sim_dense(q, d) = (e_q . e_d) / (||e_q|| ||e_d||) = e_hat_q . e_hat_d
```

- **Lexical Precision Retrieval:** Document tokens are indexed via an inverted BM25Okapi scoring structure:

```
score_BM25(q, d) = SUM_(t in q) IDF(t) * [ f(t, d) * (k_1 + 1) ] / [ f(t, d) + k_1 * (1 - b + b * (|d| / avgdl)) ]
```

Where `k_1 = 1.5`, `b = 0.75`, `f(t, d)` is the term frequency of token `t` in chunk `d`, and `|d| / avgdl` normalizes for document chunk length variance.

### 4.2 Reciprocal Rank Fusion (RRF) Formulation

To fuse candidate rankings without requiring uncalibrated neural probability normalization, scores are combined via Reciprocal Rank Fusion:

```
RRF(d) = SUM_(m in {Dense, Lexical}) ( 1 / ( k + rank_m(d) ) )
```

Where `rank_m(d)` is the 1-based ordinal rank of document chunk `d` in retrieval channel `m`, and `k = 60` is the smoothing constant that prevents high-ranking outliers from dominating the fused distribution.

### 4.3 Two-Tier Deduplication and Jaccard Token Overlap Pruning

Retrieved candidates undergo two verification gates to maximize information density:
1. **Identifier Deduplication:** Merging candidate chunks sharing identical DOIs, URLs, or repository commit hashes into single unified records.
2. **Jaccard Token Overlap Pruning:** Candidate pairs exhibiting token similarity exceeding threshold `theta = 0.85` are pruned:

```
J(A, B) = |A INTERSECT B| / |A UNION B| > 0.85  ==>  Prune Candidate Chunk B
```

### 4.4 Retraction Watch and Scientific Integrity Screening

Every retrieved document identifier is checked against global retraction registers:
- **Status Clear:** Verified publication, safe for inclusion.
- **Retraction Alert:** Document quarantined from synthesis pipeline with zero false negatives.
- **Editorial Errata Check:** Publisher corrections and expressions of concern flagged for transparency.

### 4.5 5-Factor Explainable Reproducibility Rubric

Papers and codebases are evaluated against a standardized 100-point rubric across five orthogonal criteria:

```
+----+----------------------------------+-----------+------------------------------------+
| #  | Evaluation Factor                | Max Pts   | Scoring Criteria                   |
+----+----------------------------------+-----------+------------------------------------+
| F1 | Benchmark Dataset Availability   | 20 pts    | Public DOI = 20; Request = 10; 0   |
| F2 | Open-Source Codebase & Tests     | 20 pts    | Public Repo + Tests = 20; Code = 10|
| F3 | Method & Hyperparameter Disclose | 20 pts    | Full Disclosure = 20; Partial = 10 |
| F4 | Containerized Runtime Manifest   | 20 pts    | Dockerfile + Lock = 20; Partial=10 |
| F5 | Compute Hardware & FLOP Profile  | 20 pts    | HW + FLOPs = 20; HW only = 10      |
+----+----------------------------------+-----------+------------------------------------+
```

The composite score is classified into:
- **HIGH (80-100 pts):** Enterprise-grade reproducibility.
- **MODERATE (50-79 pts):** Partial reproducibility requiring environment reconstruction.
- **LOW (<50 pts):** Severe risk to experimental verification.

### 4.6 Empirical Contradiction and Consensus Polarity Mapping

The contradiction engine parses empirical metrics across independent benchmark studies to categorize consensus states:
- **CONSENSUS:** Studies agree within experimental confidence intervals.
- **MIXED_EVIDENCE:** Findings diverge based on quantifiable operational variables (e.g., dynamic JIT vs. static AOT compilation performance varying by task lifespan).
- **CONTRADICTORY:** Direct methodological conflict requiring root-cause diagnosis.

### 4.7 EU AI Act Article 13 Cryptographic Provenance Ledger

Every synthesized empirical claim in the research report is bound to an immutable provenance record:
- Claim ID (e.g., `CLM-001`)
- Support State (`STRONGLY_SUPPORTED` / `SUPPORTED`)
- Primary Document ID and Section
- Direct Digital Object Identifier (DOI) or Technical Manual URL
- Exact Quoted Context Span
- Cryptographic SHA-256 Digest of the Primary Source Chunk

---

## 5. The 17-Part Academic Intelligence Dossier Specification

The final synthesis is compiled into an exhaustive 17-part academic dossier. Every major analytical section meets or exceeds the required threshold of 850 to 1,300+ words, resulting in an end-to-end monograph of over 13,500 words:

| Part # | Section Title | Word Count Benchmark | Analytical Scope |
| :---: | :--- | :---: | :--- |
| **Part 1** | Title & Document Classification | ~150 words | Metadata, agents, jurisdiction, Article 13 standards. |
| **Part 2** | Executive Summary | 1,046 words | Complete synthesis, microarchitectural benchmarks, TCO impact. |
| **Part 3** | Research Questions & Scope | 859 words | Formal problem statement, hypotheses H1-H5, evaluation metrics. |
| **Part 4** | Background & Scientific Context | 841 words | Historical evolution, graph attention math, memory hierarchy. |
| **Part 5** | Objectives & Evaluation Scope | 879 words | Formal charter, acceptance criteria, NFR baselines, edge cases. |
| **Part 6** | Research Methodology | 853 words | RRF proofs, FAISS/BM25 formulations, deduplication math. |
| **Part 7** | Sources & Evidence Inventory | 896 words | Primary source ledger, platform distribution, clickable links. |
| **Part 8** | Findings, Contradictions & Audit | 1,317 words | Deep-dive empirical findings, polarity mapping, retraction audit. |
| **Part 9** | Research Gaps & White Spaces | 1,000 words | 7 prioritized gaps (Hardware, Telemetry, Faults, Formal, TCO). |
| **Part 10** | System Implications | 818 words | Microarchitectures, memory bus limits, cache lines, RDMA. |
| **Part 11** | Actionable Recommendations | 888 words | Phased 16-week enterprise roadmap, code blueprints, HA setup. |
| **Part 12** | Limitations | 858 words | 9 analytical constraints (Sampling, hardware, float rounding). |
| **Part 13** | Future Research Directions | 830 words | 3-year TRL roadmap, neuromorphic search, quantum consensus. |
| **Part 14** | Conclusion & Synthesis | 890 words | Paradigm comparison, multi-agent imperative, definitive thesis. |
| **Part 15** | References & Directory | ~440 words | Full multi-platform bibliography with verified DOIs and links. |
| **Part 16** | Technical Appendices | 991 words | Formal RRF pseudocode, rubric specs, cluster sizing, FSM specs. |
| **Part 17** | Report Metadata & Governance | ~120 words | Document hash, deterministic seed, Article 13 sign-off. |
| **TOTAL** | **Full Academic Monograph** | **13,647 words** | **Comprehensive, Publishable-Grade Research Dossier** |

---

## 6. Visual 2D Office Floor and Interactive Interface

The frontend provides a dual-view interface:

1. **Retro 2D Office Floor Canvas (`office-canvas.js` & `sprite-engine.js`):**
   - Renders a 6-desk virtual workspace using HTML5 canvas and pixel-art assets.
   - Real-time sprite pathfinding and animation: agents transition between Idle, Walking, Retrieving, Auditing, and Synthesizing states as events stream from the backend.
   - Non-blocking render loop with automatic fallback if assets are delayed.
2. **Real-Time Terminal PTY:**
   - Displays live execution logs streamed via Server-Sent Events (SSE).
   - Zoom controls and live status indicators.
3. **Multi-Part Dossier Reader (`app.js`):**
   - Split-screen navigation and outline jumper across all 17 parts.
   - Token placeholder architecture ensuring all external links, DOIs, and documentation manuals are 100% clickable with `target="_blank"`.
   - Complete Markdown table formatting with pipe sanitization.
4. **Specialized Intelligence Tabs & Engine Manager:**
   - *Evidence & Provenance Tab:* Article 13 claim-to-evidence cards with quoted spans, RRF scores, and direct platform links.
   - *Integrity & Audit Tab:* Retraction Watch certification cards.
   - *Gaps Radar Tab:* Prioritized empirical gap cards with scarcity metrics.
   - *Contradictions Tab:* Polarity comparison views contrasting supporting vs. contrasting literature.
   - *AI Engines & Smart Load Manager Modal:* Auto-discovers local Ollama installations/models, authenticates cloud APIs (Google Gemini, Groq, OpenAI, OpenRouter), and displays live load-balanced task routing across agents.

---

## 7. Hybrid AI Engine & Smart Load-Balanced Manager (`llm_manager.py`)

The platform automatically discovers and orchestrates local and cloud AI inference backends without manual configuration files:

1. **Local Ollama Auto-Discovery (`discover_ollama`):**
   - Scans `PATH`, Windows/macOS/Linux installation directories, and model manifest folders.
   - Probes `http://127.0.0.1:11434` and auto-starts `ollama serve` gently when installed on the host.
   - **Efficiency Model Scorer (`rank_ollama_models`):** Filters out embedding-only models, measures host RAM, evaluates parameter counts and quantization (`Q4_K_M`/`Q5_K_M`) plus warm status (`/api/ps`), and automatically activates the highest-scoring primary model alongside a qualified fast companion worker.
2. **Multi-API Authentication Hub:**
   - Supports **Google Gemini** (`GEMINI_API_KEY`), **Groq Cloud** (`GROQ_API_KEY`), **OpenAI** (`OPENAI_API_KEY`), and **OpenRouter** (`OPENROUTER_API_KEY`).
   - Keys are verified live against provider model endpoints, persisted safely in `.env` (gitignored), and returned to the UI strictly in masked form.
3. **Smart Manager Workload Balancer:**
   - Strategies: `balanced` (default), `local_first`, and `cloud_first`.
   - Distributes concurrent worker agents (`Dr_Arxiv`, `Data_Dex`, `Vera_Audit`, `Pam_Reproduce`, `Ryan_Consensus`) and parallel 17-part synthesis batches (`The_Boss`) across all healthy backends using in-flight concurrency tracking, EWMA latency, and automatic cooldown failover on HTTP 429 or transient errors.

---

## 8. Installation, Setup, and Execution Guide

### Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14 (or Docker Desktop)
- Operating System: Windows, Linux, or macOS
- Modern web browser (Chrome, Edge, Firefox, Safari) or optional native window (`pywebview`)

### Option A: Installable CLI Package (`pipx` / `pip`)
Install `research-hive` globally using `pipx` (recommended for isolated CLI installation) or `pip`:

```bash
# Isolated global CLI installation
pipx install git+https://github.com/codexboy0417/Autonomous-Research-Agent.git

# Or install into an active Python virtual environment
pip install ".[desktop]"
```

Run from any directory:
```bash
research-hive                 # Starts server and opens default browser (auto port fallback)
research-hive --desktop       # Launches inside a native desktop window (requires desktop extra)
research-hive --no-browser --host 0.0.0.0 --port 8000
```

Installed and frozen builds automatically store `.env` credentials and `llm_preferences.json` outside read-only package folders:
- Windows: `%APPDATA%\ResearchHive`
- macOS: `~/Library/Application Support/ResearchHive`
- Linux: `~/.local/share/research-hive` (or `$XDG_DATA_HOME/research-hive`)
- Custom override: set `RESEARCH_HIVE_HOME=/custom/data/path`

### Option B: Standalone Desktop Application (Windows / macOS)
Download the latest pre-built desktop bundles from **[GitHub Release v1.2.0](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/tag/v1.2.0)** (automatically built by `.github/workflows/release.yml`):
- Windows: download [ResearchHive-Windows-x64.zip](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/download/v1.2.0/ResearchHive-Windows-x64.zip), extract the `ResearchHive/` folder, and run `ResearchHive.exe`
- macOS: download [ResearchHive-macOS.dmg](https://github.com/codexboy0417/Autonomous-Research-Agent/releases/download/v1.2.0/ResearchHive-macOS.dmg) and drag `ResearchHive.app` to Applications

To build a standalone bundle locally:
```bash
pip install ".[packaging]"
python packaging/build_desktop.py --mode onedir --windowed --name ResearchHive
```

### Option C: Docker and Docker Compose
Run cleanly inside a container with persistent `/app/data` storage and automatic host Ollama bridging:

```bash
docker compose up --build
```
Then open `http://127.0.0.1:8000`. API keys saved through the UI persist inside the `research_hive_data` volume, and host Ollama is reachable via `OLLAMA_HOST=http://host.docker.internal:11434`.

### Option D: Local Source Development

#### Step 1: Clone the Repository
```bash
git clone https://github.com/codexboy0417/Autonomous-Research-Agent.git
cd Autonomous-Research-Agent
```

#### Step 2: Install Python Dependencies
```bash
pip install -r requirements.txt
```

#### Step 3: Run the Development Server
```bash
python run.py
```
*(Or use `npm run dev`, or double-click `start.bat` on Windows)*

#### Step 4: Access the Interface
Open your web browser and navigate to:
```
http://127.0.0.1:8000
```
Click **`AI: Setup API / Ollama`** in the top-right titlebar at any time to review auto-discovered Ollama models or add Google Gemini / Groq / OpenAI / OpenRouter keys.

### How Installable Startup and Storage Resolution Work

1. **Read-Only Asset Lookup (`backend/paths.py`):** `get_frontend_dir()` resolves static UI files across PyInstaller bundles (`sys._MEIPASS/frontend`), PEP 621 wheels (`backend/frontend` mapped in `pyproject.toml`), and local git checkouts (`../frontend`).
2. **Writable User Configuration Isolation:** `get_env_file()` and `get_prefs_file()` never write secrets or JSON preferences into read-only `site-packages` or frozen bundles. Precedence follows: (1) `RESEARCH_HIVE_HOME` override (Docker `/app/data`), (2) local git checkout root when running unfrozen in dev mode, or (3) OS user-data directories (`%APPDATA%\ResearchHive`, `~/Library/Application Support/ResearchHive`, `~/.local/share/research-hive`).
3. **Unified Startup & Port Safety (`backend/launcher.py`):** `research-hive`, `python run.py`, and `packaging/desktop_entry.py` share `launcher.main()`, which guards detached stdio in `--windowed` builds, selects an available TCP port via `find_free_port()`, waits until the server socket accepts connections, and opens either the default browser or a native `pywebview` window (`--desktop`).

---

## 9. API Endpoints and Real-Time Event Protocols

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/research/analyze` | Pre-flight query sentiment, feeling, and core subject decomposition before search dispatch. |
| `POST` | `/api/research` | Dispatches an autonomous research inquiry (pauses with `needs_confirmation` unless confirmed). |
| `GET` | `/api/office/events` | Real-time Server-Sent Events (SSE) stream broadcasting live agent progress and routing updates. |
| `GET` | `/api/research/latest` | Retrieves the cached payload of the most recently synthesized research dossier. |
| `POST` | `/api/ingest` | Ingests custom user-provided documents into the vector index. Accepts `doc_id`, `title`, and `content`. |
| `GET` | `/api/llm/status` | Returns local Ollama detection, efficiency scores, masked cloud API status, and routing telemetry. |
| `POST` | `/api/llm/ollama/scan` | Rescans host system files and daemon for Ollama installations and downloaded models. |
| `POST` | `/api/llm/ollama/select` | Selects `"auto_efficient"` or a specific local Ollama model and toggles local usage. |
| `POST` | `/api/llm/provider` | Verifies and saves a cloud API key (`google`, `groq`, `openai`, `openrouter`) safely into `.env`. |
| `PATCH` | `/api/llm/provider/{id}` | Enables/pauses an authenticated provider or changes its selected model. |
| `DELETE` | `/api/llm/provider/{id}` | Removes a stored provider key from `.env` and deactivates it. |
| `POST` | `/api/llm/strategy` | Switches Smart Manager routing strategy (`balanced`, `local_first`, `cloud_first`). |
| `GET` | `/` | Serves the single-page application interface. |

---

## 10. Repository Directory Structure

```
Autonomous-Research-Agent/
|-- .github/
|   |-- workflows/
|   |   |-- ci.yml             # Automated GitHub Actions validation pipeline
|   |   `-- release.yml        # Cross-platform wheel, Windows zip & macOS DMG release pipeline
|   |-- PULL_REQUEST_TEMPLATE.md
|   `-- ISSUE_TEMPLATE/
|-- backend/
|   |-- __init__.py            # Package marker and canonical version metadata
|   |-- agents.py              # The Boss, 5 specialized workers & distributed 17-part synthesis
|   |-- decorators.py          # Python decorator definitions (@boss, @discovery_agent, event_bus)
|   |-- launcher.py            # CLI entrypoint (`research-hive`), port fallback & desktop mode
|   |-- llm_manager.py         # Ollama auto-discovery, multi-API auth & Smart Load Balancer
|   |-- paths.py               # Install/bundle-safe OS data dir, .env & asset path resolution
|   |-- rag_engine.py          # Multi-platform ingestion, FAISS, BM25, RRF, Retraction & Gap engines
|   |-- sentiment_analyzer.py  # Query sentiment, intent clarification & wrapper removal
|   `-- server.py              # FastAPI server, REST routes, startup discovery & SSE stream
|-- frontend/
|   |-- index.html             # Single-page UI with AI Engines & Sentiment modals + PTY terminal
|   |-- style.css              # Typography, layout, split-view dossier & modal styles
|   |-- app.js                 # SSE consumer, sentiment confirmation flow & UI controller
|   |-- office-canvas.js       # HTML5 canvas 2D office floor manager
|   |-- sprite-engine.js       # Sprite pathfinding, animations, and desk coordinates
|   `-- assets/                # Tileset textures, floor maps, and icon fonts
|-- packaging/
|   |-- build_desktop.py       # Cross-platform PyInstaller bundle builder
|   `-- desktop_entry.py       # Frozen application launcher script
|-- tests/
|   |-- test_agent_pipeline.py     # 17-part dossier synthesis & reproducibility scoring checks
|   |-- test_baseline_health.py    # Hybrid RAG dedup & core FastAPI endpoint checks
|   |-- test_llm_manager.py        # Ollama ranker, secret masking & 429 failover checks
|   |-- test_packaging_paths.py    # Path isolation, port fallback, launcher & build_desktop checks
|   |-- test_sentiment_analyzer.py # Query sentiment stripping, confirmation & dossier title checks
|   `-- test_server_llm_api.py     # /api/llm/* REST route checks
|-- Dockerfile                 # Containerized production build with /app/data volume
|-- docker-compose.yml         # Compose stack bridging host Ollama & persistent volume
|-- .dockerignore              # Container build context exclusions
|-- pyproject.toml             # PEP 621 package configuration & `research-hive` script
|-- package.json               # npm run dev / start scripts
|-- requirements.txt           # Python dependency definitions
|-- run.py                     # Root development execution script
|-- start.bat                  # One-click Windows execution batch script
`-- README.md                  # Comprehensive architectural and technical documentation
```

---

## 11. Hardware Sizing and Total Cost of Ownership (TCO) Analysis

### Hardware Cluster Profiles

```
+---------------------+-------------------+-------------------+-------------------+
| Resource Dimension  | Tier 1: Dev / PoC | Tier 2: Mid-Scale | Tier 3: Enterprise|
+---------------------+-------------------+-------------------+-------------------+
| Target Concurrency  | 1-5 Queries / sec | 10-25 Queries/sec | 50+ Queries / sec |
| Host CPU Cores      | 16 Cores (x86_64) | 32 Cores (EPYC)   | 64 Cores Dual EPYC|
| System Memory (RAM) | 64 GB DDR4        | 256 GB DDR5       | 512 GB DDR5       |
| Hardware Intercon   | PCIe Gen 4        | PCIe Gen 5        | NVLink 900 GB/s   |
| Estimated 3-Yr TCO  | $8,500 USD        | $32,000 USD       | $98,000 USD       |
+---------------------+-------------------+-------------------+-------------------+
```

### Total Cost of Ownership (TCO) Comparison
Transitioning from proprietary cloud-hosted API services to self-hosted, quantized local execution via Ollama yields an estimated **50% to 65% reduction in 3-year Total Cost of Ownership** while keeping sensitive queries inside private network perimeters.

---

## 12. Verification and Testing

Run the 23-test cross-platform unittest suite locally:
```bash
python -m unittest discover -s tests -v
```

Validate backend and packaging bytecode compilation and frontend syntax:
```bash
python -m compileall -q backend packaging
node --check frontend/app.js
```

To run the full multi-platform integration check:
```bash
python test_full_research.py
```

---

## 13. Citation and License

### Citation
If you use this autonomous research architecture in academic work or enterprise systems, please cite:

```bibtex
@software{munder_difflin_research_hive_2026,
  author = {Ashit Upadhyay},
  title = {Autonomous Multi-Agent Research and Scientific Intelligence Hive},
  year = {2026},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/codexboy0417/Autonomous-Research-Agent}}
}
```

### License
This project is open-source software licensed under the MIT License.
