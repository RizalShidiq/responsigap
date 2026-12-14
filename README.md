# ResponSIGAP

**Turning Public Service Noise into Actionable Intelligence.**

> **Language:** **English** | [Bahasa Indonesia](./README.id.md)

[![CI](https://github.com/RizalShidiq/responsigap/actions/workflows/ci.yml/badge.svg)](https://github.com/RizalShidiq/responsigap/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF_Clustering-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Privacy_Auto--Blur-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](./LICENSE)

**ResponSIGAP** is an AI-powered civic intelligence platform built to help local governments, public utilities (electricity, water), and emergency command centers transform high-volume, unstructured WhatsApp citizen reports into structured `5W+1H` data, semantically clustered incidents, real-time situational maps, and data-driven field actions.

Built for **Developerday.id / .idFest 2025** by **Tim Sinergi ISTN**.

🔗 **[Live Demo](https://responsigap.vercel.app)** *(Demo login: `admin` / `admin123`)*

![ResponSIGAP Real-Time Intelligence Dashboard](assets/preview-dashboard.png)

---

## Problem & Motivation

Public service agencies in Indonesia face a digital paradox: opening WhatsApp channels increases citizen participation, yet floods operators with **operational data noise**. Dozens of informal messages about the same flood or downed power line arrive as separate tickets, urgent emergencies risk being buried, hoax/spam messages drain triage time, and decision-makers lack a unified view of incident scale on the ground.

**ResponSIGAP** operates as an intelligence layer on top of existing communication habits (WhatsApp + Volunteer Web Portal), shifting public service workflows from **Ticket Management** to **Incident Intelligence**.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Ingestion["1. Ingestion Layer"]
        WA["WhatsApp Webhook<br/>(Fonnte / WABA / Simulator)"]
        WEB["Volunteer & Admin Portal"]
        IMG["Field Media (Photos)"]
    end

    subgraph Processing["2. AI & CV Processing Layer (FastAPI)"]
        NLP["Hybrid NLP Engine<br/>5W+1H · Taxonomy · Hoax Filter · Sentiment"]
        GEO["Geocoding Resolver<br/>Location Text → Lat/Lng"]
        CLU["Semantic Clustering<br/>TF-IDF Cosine + Geo Affinity + Escalation"]
        CV["Privacy-by-Design CV<br/>Anonymous Detection + Face Auto-Blur"]
        BOT["Analytics Chatbot<br/>NL-to-Metrics + Optional Gemini"]
    end

    subgraph Storage["3. Storage Layer (SQLAlchemy)"]
        DB[("SQLite (Local)<br/>PostgreSQL (Production)")]
        FS[("Blurred Media & CSV Exports")]
    end

    subgraph Presentation["4. Command Center (React + Vite)"]
        DASH["Real-Time Dashboard<br/>KPIs · Leaflet Map · Recharts Trends"]
        INC["Incident Clusters & Field Dispatch"]
        CHAT["AI Analytics Drawer"]
        CUI["Auto-Blur & Crowd Analytics UI"]
    end

    WA --> NLP
    WEB --> NLP
    NLP --> GEO --> CLU --> DB
    IMG --> CV --> FS
    CV --> DB
    DB --> BOT --> CHAT
    DB --> DASH
    DB --> INC
    FS --> CUI
```

---

## Core Capabilities

| Pillar | What It Does | Key Module |
| :--- | :--- | :--- |
| **Hybrid 5W+1H NLP Extraction** | Parses informal Indonesian WhatsApp messages into `What`, `Where`, `When`, `Who`, `Why`, `How`, standardized categories (10 classes), urgency score, and sentiment. Supports round-robin **Gemini API** keys (`.env`) with a deterministic local NLP fallback. | [`nlp_service.py`](backend/app/services/nlp_service.py) |
| **Semantic Clustering & Smart Escalation** | Groups semantically and geographically related reports (informal slang normalization + TF-IDF n-grams + cosine similarity + Haversine proximity) into a unified `IncidentCluster`, automatically escalating emergency surges or critical keywords. | [`clustering_service.py`](backend/app/services/clustering_service.py) |
| **Hoax & Noise Filtering** | Isolates non-report chatter (personal messages, commercial spam) and flags implausible/satirical hoax claims before they enter active response clusters. | [`nlp_service.py`](backend/app/services/nlp_service.py) |
| **Real-Time Intelligence Dashboard** | Displays operational KPIs, noise-reduction efficiency, an interactive **Leaflet** incident map (markers scaled by report count and colored by severity), **Recharts** trend/category charts, and regional hotspot rankings. | [`DashboardPage.jsx`](frontend/src/pages/DashboardPage.jsx) |
| **AI Analytics Chatbot ("Ask Your Data")** | Lets operators and agency leaders query live incident metrics in natural language (e.g., comparing report volumes across regions, listing escalated incidents, or auditing hoax detections). | [`chatbot_service.py`](backend/app/services/chatbot_service.py) |
| **Privacy-by-Design Auto-Blur (CV)** | Performs anonymous crowd detection (`Person 1..N`) with automatic **Gaussian face blur** (*never facial recognition*), extracts non-identifying attributes (face shape, head pose estimate, dominant shirt color), and exports blurred images + CSV summaries. | [`cv_service.py`](backend/app/services/cv_service.py) |
| **Field Dispatch & RBAC** | Links field response units (`ActionLog`) directly to `IncidentCluster` records with automatic status synchronization, **JWT** authentication, **PBKDF2-SHA256** password hashing, and role-based access control (`Admin`, `Staf`, `Pimpinan`, `Relawan`). | [`auth.py`](backend/app/auth.py), [`actions.py`](backend/app/routers/actions.py) |

---

## Project Structure

```text
responsigap/
├── .github/workflows/ci.yml         # Automated backend tests, frontend build, & npm audit
├── assets/
│   └── preview-dashboard.png        # Command Center dashboard preview screenshot
├── backend/
│   ├── alembic/                     # Versioned Alembic database migrations
│   ├── alembic.ini
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, deep health check, lifespan seeding
│   │   ├── config.py                # Environment configuration (Pydantic Settings)
│   │   ├── database.py              # SQLAlchemy engine, session rollback, & UTC timestamp helper
│   │   ├── models.py                # Relational schema (Users, Relawan, Clusters, Reports, Actions, WA, CV)
│   │   ├── schemas.py               # Pydantic v2 request/response schemas
│   │   ├── auth.py                  # PBKDF2-SHA256 hashing, JWT active-account verification, & RBAC
│   │   ├── rate_limit.py            # Sliding-window per-IP rate limiting dependency
│   │   ├── seed.py                  # Automated seeding & clustering for first boot
│   │   ├── sample_data.json         # Self-contained anonymized demo dataset
│   │   ├── routers/                 # REST routes (auth, webhook, dashboard, incidents, reports, actions, chatbot, cv, management)
│   │   └── services/                # AI & CV services (NLP, Clustering, Geocoding, Chatbot, OpenCV Auto-Blur)
│   ├── tests/
│   │   └── test_api.py              # 16 isolated API integration tests (unittest + TestClient)
│   ├── Dockerfile                   # Multi-stage non-root image with HEALTHCHECK
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.js                   # Fetch wrapper with Bearer JWT, safe JSON parsing, & 401 handling
│   │   ├── context/AuthContext.jsx  # Authentication context & token persistence
│   │   ├── components/              # Sidebar, IncidentMap, AnalyticsCharts, ChatbotDrawer, ModalDialog, ErrorBoundary
│   │   └── pages/                   # Lazy-loaded Login, Dashboard, Incidents, Reports, WhatsAppSim, CrowdVision, Actions, Team
│   ├── Dockerfile                   # Unprivileged non-root Nginx image with HEALTHCHECK
│   ├── nginx.conf                   # Hardened reverse proxy (16MB upload cap, CSP, security headers)
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml               # Hardened stack: PostgreSQL 16 + FastAPI + Nginx (isolated networks)
├── .env.example                     # Environment variable template
├── LICENSE
├── README.md                        # English documentation (default)
└── README.id.md                     # Indonesian documentation
```

---

## API Reference Overview

Interactive Swagger/OpenAPI documentation is automatically served at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Description | Access |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Service health, live DB connectivity probe (`SELECT 1`), active AI mode | Public |
| `POST` | `/api/auth/login` | User/volunteer login returning a signed JWT (rate-limited) | Public |
| `POST` | `/api/webhook/whatsapp` | Idempotent WhatsApp ingestion (`message_id` / `Idempotency-Key`), 5W+1H extraction, hoax filter, clustering | `X-Webhook-Secret` or Operator JWT |
| `GET` | `/api/dashboard/overview` | KPIs, escalation alerts, map markers, daily trends, category & area rankings | JWT |
| `GET/PATCH` | `/api/incidents` | List paginated semantic incident clusters & update status/severity | Operator (`Admin` / `Staf` / `Pimpinan`) |
| `GET/POST/PUT/DELETE` | `/api/reports` | Manage paginated 5W+1H reports, SQL search, & hoax verification (with cluster recalculation) | JWT / RBAC |
| `GET/POST/PUT/DELETE` | `/api/actions` | Dispatch & track field units with automatic cluster status sync & reopen support | Operator / Admin |
| `POST` | `/api/chatbot/query` | Natural-language analytics query over live incident data (rate-limited) | JWT |
| `POST/GET` | `/api/cv/analyze-image`, `/history` | Chunked-upload anonymous crowd detection, face auto-blur, & CSV export (rate-limited) | Operator (`Admin` / `Staf` / `Pimpinan`) |
| `GET/POST/PUT/DELETE` | `/api/users`, `/api/relawan` | Manage operator, leadership, and volunteer accounts | Operator (read) / Admin (write) |

---

## Getting Started (Local Development)

### Prerequisites
* **Python 3.10+**
* **Node.js 20+** and **npm**

### 1. Clone & Configure (Optional)
```bash
git clone https://github.com/RizalShidiq/responsigap.git
cd responsigap
cp .env.example .env
```
> **Hybrid AI Mode:** The platform runs **100% out of the box without any external API keys** using the local Indonesian NLP, TF-IDF Semantic Clustering, and OpenCV pipelines. Providing `GEMINI_API_KEYS` in `.env` automatically upgrades NLP extraction and Chatbot synthesis to Gemini with seamless local fallback.

### 2. Run the FastAPI Backend
```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On first startup, the backend initializes a local SQLite database and automatically seeds + clusters the anonymized public-service dataset from [`sample_data.json`](backend/app/sample_data.json).

### 3. Run the React Frontend
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:5173`** in your browser.

### Demo Accounts
| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Full access, user/volunteer CRUD, delete reports & actions |
| **Staff (`Staf`)** | `staf` | `staf123` | Command dashboard, cluster management, field dispatch |
| **Leadership (`Pimpinan`)** | `pimpinan` | `pimpinan123` | Executive dashboard, AI analytics chatbot, incident oversight |
| **Volunteer (`Relawan`)** | `relawan1` | `relawan123` | Submit 5W+1H reports & view personal report history |

---

## Production Deployment (Docker + PostgreSQL)

```bash
cp .env.example .env
# Set strong JWT_SECRET, POSTGRES_PASSWORD, WA_WEBHOOK_SECRET, and APP_ENV=production
# Optionally configure GEMINI_API_KEYS, WA_GATEWAY_TOKEN, and CLUSTER_TIME_WINDOW_DAYS (e.g. 14)
docker compose up --build -d

# Run versioned database migrations (when managing schema upgrades with Alembic)
docker compose exec backend alembic upgrade head
```
* **Frontend (Unprivileged Nginx + Security Headers)**: `http://localhost:3000`
* **Backend API & Docs (Non-Root FastAPI)**: `http://localhost:8000/docs`

> Docker Compose isolates PostgreSQL on an internal `backend-net` (bound only to `127.0.0.1:5432`), runs both app containers as non-root with `no-new-privileges:true` and healthchecks, and configures Nginx with `client_max_body_size 16m`, CSP, and security headers.

### Deploying on Vercel (Multi-Service Project)

The repository includes a root [`vercel.json`](vercel.json) configuring `backend` (`FastAPI`, `app.main:app`) and `frontend` (`Vite` SPA) as a single Vercel Services project:
* **Public routing:** `/api/(.*)` and `/uploads/cv_outputs/(.*)` route to `backend`; `/(.*)` routes to `frontend` (with SPA fallback in [`frontend/vercel.json`](frontend/vercel.json)).
* **Local preview:** Run `vercel dev` from the repository root to serve both services together.
* **Required Vercel env vars for production:** `DATABASE_URL` (hosted PostgreSQL), `JWT_SECRET`, `WA_WEBHOOK_SECRET`, and `APP_ENV=production`. Without `DATABASE_URL`, the serverless backend falls back to ephemeral `/tmp` storage.

---

## Running Automated Tests

```bash
cd backend
python -m unittest discover -s tests -v
```
The **16 isolated integration tests** run against a disposable temporary SQLite database (leaving local data untouched) and verify live DB health checks, JWT & active-account enforcement (`401`), RBAC enforcement (`403`), sliding-window rate limiting (`429`), webhook secret/JWT auth & idempotency, dashboard KPIs & redundancy reduction, WhatsApp semantic clustering & configurable time-window cutoffs, hoax filtering & empty-cluster cleanup, field-action reopen sync, analytics chatbot queries, and OpenCV privacy auto-blur (including raw upload deletion and MIME/empty-file rejection).

---

## Security & Engineering Practices
* **No Hardcoded Secrets**: All API keys, database credentials, webhook secrets, and JWT secrets are externalized via `.env`, with a fail-fast startup guard blocking weak default `JWT_SECRET` values when `APP_ENV=production`.
* **Authentication, Revocation & RBAC**: Passwords use **PBKDF2-HMAC-SHA256** (120,000 iterations with per-user salt), paired with **JWT Bearer** auth that re-verifies active account status against the database, strict backend & frontend role guards, and sliding-window rate limiting.
* **Webhook & AI Safety**: WhatsApp webhooks enforce `X-Webhook-Secret` (constant-time comparison) or Operator JWT, deduplicate retries via `message_id` / `Idempotency-Key`, and fence untrusted text in XML tags before optional Gemini calls.
* **True Privacy by Design (CV)**: Raw unblurred uploads are validated in bounded chunks (MIME + 15 MB cap), processed off the async event loop via `run_in_threadpool`, and immediately deleted after Gaussian face blurring; only `/uploads/cv_outputs` is statically served.
* **Frontend Hardening & Accessibility**: DOM-safe Leaflet popups (zero raw HTML interpolation), React `ErrorBoundary`, route-level `React.lazy` code splitting, `AbortController` effect cleanup, WCAG AA verified color contrast, and visible `:focus-visible` indicators.

---

## Authors
* **Rizal Nur Afifuddin Shidiq** — *System Architect & Full-Stack AI Engineer* ([@RizalShidiq](https://github.com/RizalShidiq))
* **Arvin Fawwaz Nasution** — *UI/UX & Business Process Specialist*

Institut Sains dan Teknologi Nasional (ISTN) · Licensed under the [MIT License](./LICENSE)
