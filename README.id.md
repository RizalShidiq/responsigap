# ResponSIGAP

**Turning Public Service Noise into Actionable Intelligence.**

> **Bahasa:** [English](./README.md) | **Bahasa Indonesia**

[![CI](https://github.com/RizalShidiq/responsigap/actions/workflows/ci.yml/badge.svg)](https://github.com/RizalShidiq/responsigap/actions/workflows/ci.yml)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF_Clustering-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Privacy_Auto--Blur-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](./LICENSE)

**ResponSIGAP** (*Platform Intelijen Laporan Warga Berbasis AI untuk Tata Kelola Publik yang Responsif*) adalah platform *civic intelligence* yang dirancang untuk membantu pemerintah daerah, BUMN/BUMD layanan publik (PLN, PDAM), dan pusat komando darurat (112/BPBD) mengubah banjir laporan warga yang tidak terstruktur di WhatsApp menjadi insiden teragregasi, peta sebaran *real-time*, dan keputusan taktis berbasis data.

Proyek ini dikembangkan untuk **Developerday.id / .idFest 2025** oleh **Tim Sinergi ISTN**.

🔗 **[Demo Langsung Aplikasi](https://responsigap.vercel.app)** *(Akun demo: `admin` / `admin123`)*

![Pratinjau Dasbor Intelijen Real-Time ResponSIGAP](assets/preview-dashboard.png)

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

## Menjalankan Proyek Secara Lokal

### 1. Clone & Konfigurasi (Opsional)
```bash
git clone https://github.com/RizalShidiq/responsigap.git
cd responsigap
cp .env.example .env
```

### 2. Jalankan Backend FastAPI
```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Jalankan Frontend React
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
| **Staf** | `staf` | `staf123` | Dasbor komando, manajemen klaster, tindakan lapangan, WA & CV |
| **Pimpinan** | `pimpinan` | `pimpinan123` | Dasbor eksekutif, chatbot analitik AI, pemantauan insiden |
| **Relawan** | `relawan1` | `relawan123` | Input & pantau laporan 5W+1H pribadi |

---

## Deployment Produksi (Docker + PostgreSQL)

```bash
cp .env.example .env
# Isi JWT_SECRET, POSTGRES_PASSWORD, WA_WEBHOOK_SECRET yang kuat, dan APP_ENV=production
# Opsional: GEMINI_API_KEYS, WA_GATEWAY_TOKEN, dan CLUSTER_TIME_WINDOW_DAYS (mis. 14)
docker compose up --build -d

# Jalankan migrasi skema database terversi (Alembic)
docker compose exec backend alembic upgrade head
```
* **Frontend (Nginx Non-Root + Security Headers):** `http://localhost:3000`
* **Backend API & Swagger Docs:** `http://localhost:8000/docs`

### Deployment di Vercel (Multi-Service Project)

Repositori ini menyediakan [`vercel.json`](vercel.json) di root untuk menjalankan `backend` (`FastAPI`, `app.main:app`) dan `frontend` (`Vite` SPA) sebagai satu proyek Vercel Services:
* **Routing publik:** `/api/(.*)` dan `/uploads/cv_outputs/(.*)` diarahkan ke `backend`; `/(.*)` diarahkan ke `frontend` (dengan fallback SPA di [`frontend/vercel.json`](frontend/vercel.json)).
* **Uji lokal:** Jalankan `vercel dev` dari direktori root.
* **Environment variables produksi Vercel:** Isi `DATABASE_URL` (PostgreSQL eksternal), `JWT_SECRET`, `WA_WEBHOOK_SECRET`, dan `APP_ENV=production` (tanpa `DATABASE_URL`, backend otomatis fallback ke `/tmp` yang bersifat sementara).

---

## Pengujian Otomatis & Keamanan

```bash
cd backend
python -m unittest discover -s tests -v
```
* **16 Integration Tests Terisolasi:** Menggunakan database SQLite sementara untuk menguji health check DB, autentikasi JWT & revokasi akun nonaktif (`401`), RBAC (`403`), rate limiting (`429`), autentikasi & idempotensi webhook WhatsApp, semantic clustering + *time window*, filter hoax + pembersihan klaster kosong, sinkronisasi buka-ulang tindakan, chatbot analitik, dan auto-blur CV (termasuk penghapusan foto mentah & validasi MIME).
* **Keamanan & Aksesibilitas:** Hashing PBKDF2-SHA256, rate limiter sliding-window, isolasi static mount hanya di `/uploads/cv_outputs`, popup peta Leaflet berbasis DOM (anti-XSS), container Docker non-root dengan network terisolasi, header keamanan/CSP Nginx (limit upload `16 MB`), kontras warna WCAG AA, serta CI GitHub Actions (`.github/workflows/ci.yml`).

---

## Pengembang
* **Rizal Nur Afifuddin Shidiq** — *System Architect & Full-Stack AI Engineer* ([@RizalShidiq](https://github.com/RizalShidiq))
* **Arvin Fawwaz Nasution** — *UI/UX & Business Process Specialist*

Institut Sains dan Teknologi Nasional (ISTN) · Lisensi [MIT](./LICENSE)
