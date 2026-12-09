# ResponSIGAP

**Turning Public Service Noise into Actionable Intelligence.**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF_Clustering-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Privacy_Auto--Blur-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](./LICENSE)

**ResponSIGAP** (*Platform Intelijen Laporan Warga Berbasis AI untuk Tata Kelola Publik yang Responsif*) adalah platform *civic intelligence* yang dirancang untuk membantu pemerintah daerah, BUMN/BUMD layanan publik (PLN, PDAM), dan pusat komando darurat (112/BPBD) mengubah banjir laporan warga yang tidak terstruktur di WhatsApp menjadi insiden teragregasi, peta sebaran *real-time*, dan keputusan taktis berbasis data.

Proyek ini dikembangkan untuk **Developerday.id / .idFest 2025** oleh **Tim Sinergi ISTN**.

---

## Mengapa ResponSIGAP Dibangun?

Instansi layanan publik di Indonesia menghadapi paradoks digital: membuka kanal WhatsApp meningkatkan partisipasi warga, tetapi juga memicu **"kebisingan data" (*data noise*)**. Puluhan pesan informal tentang kejadian yang sama menumpuk sebagai tiket terpisah, laporan darurat berisiko tenggelam, pesan hoax/spam menguras waktu verifikasi, dan pimpinan tidak melihat gambaran skala masalah di lapangan.

**ResponSIGAP** beroperasi sebagai lapisan intelijen di atas kanal yang sudah akrab bagi masyarakat (WhatsApp + Portal Relawan) dengan pendekatan **"Incident Intelligence, Not Tickets"**.

---

## Arsitektur Sistem

```mermaid
flowchart LR
    subgraph Ingestion["1. Ingestion Layer"]
        WA["WhatsApp Webhook<br/>(Fonnte / WABA / Simulator)"]
        WEB["Portal Relawan & Admin"]
        IMG["Media Lapangan (Foto)"]
    end

    subgraph Processing["2. AI & CV Processing Layer (FastAPI)"]
        NLP["Hybrid NLP Engine<br/>5W+1H · Kategori · Hoax Filter · Sentimen"]
        GEO["Geocoding Resolver<br/>Wilayah → Lat/Lng"]
        CLU["Semantic Clustering<br/>TF-IDF Cosine + Geo Affinity + Eskalasi"]
        CV["Privacy-by-Design CV<br/>Deteksi Anonim + Auto-Blur Wajah"]
        BOT["Analytics Chatbot<br/>NL-to-Metrics + Gemini Opsional"]
    end

    subgraph Storage["3. Storage Layer (SQLAlchemy)"]
        DB[("SQLite (Lokal)<br/>PostgreSQL (Produksi)")]
        FS[("Media & CSV Outputs")]
    end

    subgraph Presentation["4. Command Center (React + Vite)"]
        DASH["Dasbor Real-Time<br/>KPI · Peta Leaflet · Tren Recharts"]
        INC["Klaster Insiden & Dispatch"]
        CHAT["Drawer Asisten AI"]
        CUI["Panel Auto-Blur & CSV"]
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

## Fitur Utama & Pemetaan Modul

| Pilar | Deskripsi Kemampuan | Implementasi Utama |
| :--- | :--- | :--- |
| **Ekstraksi 5W+1H Hybrid** | Mengurai pesan WhatsApp bahasa Indonesia informal menjadi `What`, `Where`, `When`, `Who`, `Why`, `How`, kategori baku (10 kelas), skor urgensi, dan sentimen. Mendukung rotasi **Gemini API** (`.env`) dengan fallback NLP lokal offline. | [`nlp_service.py`](backend/app/services/nlp_service.py) |
| **Semantic Clustering & Eskalasi** | Menggabungkan laporan serupa secara makna (*slang normalization* + TF-IDF n-gram + *cosine similarity* + jarak Haversine) ke dalam satu `IncidentCluster`, serta memicu **Notifikasi Eskalasi Cerdas** saat terjadi lonjakan laporan atau kata kunci darurat. | [`clustering_service.py`](backend/app/services/clustering_service.py) |
| **Filter Hoax & Noise** | Mendeteksi dan mengisolasi pesan non-laporan (chat pribadi/spam komersial) serta laporan bermuatan hoax/satire sebelum masuk ke klaster prioritas tim lapangan. | [`nlp_service.py`](backend/app/services/nlp_service.py) |
| **Dasbor Intelijen Real-Time** | Visualisasi KPI operasional, rasio reduksi kebisingan, peta sebaran insiden interaktif (**Leaflet**), grafik tren & kategori (**Recharts**), serta papan peringkat hotspot wilayah. | [`DashboardPage.jsx`](frontend/src/pages/DashboardPage.jsx) |
| **Chatbot AI Analitik** | Memungkinkan operator dan pimpinan *"bertanya kepada data"* dalam bahasa alami (contoh: *"Bandingkan jumlah laporan antara Garut dan Sukabumi"*, *"Ringkasan eskalasi kritis"*). | [`chatbot_service.py`](backend/app/services/chatbot_service.py) |
| **Privacy-by-Design Auto-Blur** | Deteksi kerumunan anonim (`Person 1..N`) dengan **Gaussian blur wajah otomatis** (*bukan face recognition*), estimasi bentuk wajah, pose kepala, warna pakaian, serta ekspor gambar & CSV. | [`cv_service.py`](backend/app/services/cv_service.py) |
| **Manajemen Aksi & RBAC** | Penugasan tindakan lapangan (`ActionLog`) yang tersinkronisasi langsung dengan status `IncidentCluster`, autentikasi **JWT**, hashing **PBKDF2-SHA256**, dan kontrol akses berbasis peran (`Admin`, `Staf`, `Pimpinan`, `Relawan`). | [`auth.py`](backend/app/auth.py), [`actions.py`](backend/app/routers/actions.py) |

---

## Struktur Proyek

```text
responsigap/
├── backend/
│   ├── app/
│   │   ├── main.py                  # Entry point FastAPI, CORS, lifespan seeding
│   │   ├── config.py                # Konfigurasi environment (Pydantic Settings)
│   │   ├── database.py              # SQLAlchemy engine (SQLite lokal / PostgreSQL)
│   │   ├── models.py                # Skema relasional (Users, Relawan, Clusters, Reports, Actions, WA, CV)
│   │   ├── schemas.py               # Skema validasi request/response Pydantic v2
│   │   ├── auth.py                  # Hashing PBKDF2-SHA256, JWT, & RBAC guards
│   │   ├── seed.py                  # Seeder otomatis dataset demo anonim
│   │   ├── sample_data.json         # Dataset laporan publik anonim siap demo
│   │   ├── routers/                 # Endpoint REST (auth, webhook, dashboard, incidents, reports, actions, chatbot, cv, management)
│   │   └── services/                # Logika AI & CV (NLP, Clustering, Geocoding, Chatbot, OpenCV Auto-Blur)
│   ├── tests/
│   │   └── test_api.py              # Automated integration tests (unittest + TestClient)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.js                   # Fetch client dengan Bearer JWT & 401 handler
│   │   ├── context/AuthContext.jsx  # State autentikasi & sesi pengguna
│   │   ├── components/              # Sidebar, IncidentMap, AnalyticsCharts, ChatbotDrawer, ModalDialog
│   │   └── pages/                   # Login, Dashboard, Incidents, Reports, WhatsAppSim, CrowdVision, Actions, Team
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml               # Stack produksi: PostgreSQL 16 + FastAPI + React/Nginx
├── .env.example                     # Template konfigurasi environment
├── LICENSE
└── README.md
```

---

## Ringkasan API Endpoint

Dokumentasi OpenAPI interaktif tersedia otomatis di `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Deskripsi | Akses |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Status layanan, mode AI aktif, & engine database | Publik |
| `POST` | `/api/auth/login` | Autentikasi user/relawan & penerbitan JWT | Publik |
| `POST` | `/api/webhook/whatsapp` | Ingestion laporan WhatsApp (5W+1H, hoax filter, clustering, auto-reply) | Webhook |
| `GET` | `/api/dashboard/overview` | KPI, alert eskalasi, titik peta, tren harian, peringkat kategori & area | JWT |
| `GET/PATCH` | `/api/incidents` | Daftar klaster insiden semantik & pembaruan status/eskalasi | JWT / Operator |
| `GET/POST/PUT/DELETE` | `/api/reports` | Manajemen laporan 5W+1H & verifikasi status hoax | JWT / RBAC |
| `GET/POST/PUT/DELETE` | `/api/actions` | Penugasan & pelacakan tindakan unit lapangan per klaster | JWT / Operator |
| `POST` | `/api/chatbot/query` | Tanya jawab analitik data insiden dalam bahasa alami | JWT |
| `POST/GET` | `/api/cv/analyze-image`, `/history` | Analisis kerumunan anonim, auto-blur wajah, & ekspor CSV | JWT |
| `GET/POST/PUT/DELETE` | `/api/users`, `/api/relawan` | Manajemen akun operator, pimpinan, dan relawan | Admin / Operator |

---

## Menjalankan Proyek Secara Lokal

### Prasyarat
* **Python 3.10+**
* **Node.js 20+** & **npm**

### 1. Clone & Konfigurasi (Opsional)
```bash
git clone https://github.com/RizalShidiq/responsigap.git
cd responsigap
cp .env.example .env
```
> **Mode Hybrid:** Aplikasi dapat langsung berjalan **100% tanpa API key** menggunakan mesin NLP, TF-IDF Semantic Clustering, dan OpenCV lokal. Jika Anda mengisi `GEMINI_API_KEYS` di `.env`, mesin NLP dan Chatbot otomatis memanfaatkan Gemini API dengan fallback lokal yang tangguh.

### 2. Jalankan Backend FastAPI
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
Saat pertama kali dijalankan, database SQLite otomatis dibuat dan diisi dataset laporan publik anonim ([`sample_data.json`](backend/app/sample_data.json)) yang langsung diproses melalui pipeline *semantic clustering*, *geocoding*, dan *hoax filtering*.

### 3. Jalankan Frontend React
Buka terminal baru:
```bash
cd frontend
npm install
npm run dev
```
Akses aplikasi di **`http://localhost:5173`**.

### Akun Demo Bawaan
| Peran | Username | Password | Hak Akses |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Akses penuh, CRUD user/relawan, hapus laporan & tindakan |
| **Staf** | `staf` | `staf123` | Pemantauan dasbor, kelola klaster, penugasan tindakan |
| **Pimpinan** | `pimpinan` | `pimpinan123` | Dasbor eksekutif, chatbot analitik, eskalasi insiden |
| **Relawan** | `relawan1` | `relawan123` | Input laporan 5W+1H & pantau riwayat laporan pribadi |

---

## Menjalankan dengan Docker (Mode Produksi PostgreSQL)

```bash
cp .env.example .env
# Edit JWT_SECRET (dan GEMINI_API_KEYS jika ingin mengaktifkan LLM cloud)
docker compose up --build -d
```
* Frontend: `http://localhost:3000`
* Backend API & Swagger: `http://localhost:8000/docs`

---

## Menjalankan Pengujian Otomatis

```bash
cd backend
python -m unittest discover -s tests -v
```
Cakupan pengujian meliputi health check, proteksi JWT (`401`), RBAC (`403`), metrik dasbor & reduksi redundansi klaster, deduplikasi semantik WhatsApp, filter hoax, analitik chatbot, serta pipeline CV auto-blur.

---

## Praktik Keamanan & Rekayasa
* **Zero Hardcoded Secrets**: Seluruh kunci API, token gateway, dan secret JWT dimuat melalui environment variables (`.env`).
* **Keamanan Autentikasi**: Password disimpan menggunakan **PBKDF2-HMAC-SHA256** (120.000 iterasi + salt acak) dan autentikasi sesi menggunakan **JWT Bearer** + **RBAC**.
* **Anti SQL Injection**: Seluruh interaksi database menggunakan query terparameterisasi melalui **SQLAlchemy ORM**.
* **Privacy by Design**: Modul *computer vision* tidak melakukan *face recognition* biometrik dan menerapkan *Gaussian blur* wajah secara default.

---

## Pengembang
* **Rizal Nur Afifuddin Shidiq** — *System Architect & Full-Stack AI Engineer* ([@RizalShidiq](https://github.com/RizalShidiq))
* **Arvin Fawwaz Nasution** — *UI/UX & Business Process Specialist*

Institut Sains dan Teknologi Nasional (ISTN) · Lisensi [MIT](./LICENSE)
