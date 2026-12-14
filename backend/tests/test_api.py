import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

# Isolasi database test sebelum modul app/database diimpor agar responsigap.db lokal tidak tercemar
_TMP_DIR = tempfile.TemporaryDirectory(prefix="responsigap_test_")
_TEST_DB_PATH = Path(_TMP_DIR.name) / "test_responsigap.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["WA_WEBHOOK_SECRET"] = "test-webhook-secret-123"

from fastapi.testclient import TestClient  # noqa: E402

from app.config import BASE_DIR, Settings  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.rate_limit import reset_rate_limits  # noqa: E402
from app.routers.management import _next_user_id  # noqa: E402
from app.services.cv_service import UPLOAD_INPUT_DIR  # noqa: E402


class ResponSIGAPApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.created_output_files = []
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()

        login_res = cls.client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert login_res.status_code == 200, login_res.text
        cls.admin_headers = {"Authorization": f"Bearer {login_res.json()['token']}"}

        rel_login = cls.client.post("/api/auth/login", json={"username": "relawan1", "password": "relawan123"})
        assert rel_login.status_code == 200, rel_login.text
        cls.relawan_headers = {"Authorization": f"Bearer {rel_login.json()['token']}"}

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)
        engine.dispose()
        for rel_url in cls.created_output_files:
            file_path = BASE_DIR / rel_url.lstrip("/")
            file_path.unlink(missing_ok=True)
        _TMP_DIR.cleanup()

    def test_01_health_check(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["db_reachable"])

    def test_02_protected_routes_require_jwt(self):
        res = self.client.get("/api/dashboard/overview")
        self.assertEqual(res.status_code, 401)

    def test_03_dashboard_overview_and_clustering_metrics(self):
        res = self.client.get("/api/dashboard/overview", headers=self.admin_headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["kpis"]["total_reports"], 20)
        self.assertGreater(data["kpis"]["redundancy_reduction_pct"], 0)
        self.assertGreaterEqual(data["kpis"]["hoax_filtered"], 1)
        self.assertGreater(len(data["map_points"]), 5)

    def test_04_whatsapp_webhook_auth_and_semantic_clustering(self):
        payload = {
            "sender": "6281200099901",
            "name": "Warga Uji",
            "message": "Pak tolong banjir lagi di kampung Ciburial Garut hujan deras air meluap setinggi pinggang warga mengungsi ke mushola",
            "simulate": True,
        }
        # Tanpa auth -> 401
        unauth = self.client.post("/api/webhook/whatsapp", json=payload)
        self.assertEqual(unauth.status_code, 401)

        # Secret salah -> 401
        bad_secret = self.client.post(
            "/api/webhook/whatsapp",
            headers={"X-Webhook-Secret": "wrong-secret"},
            json=payload,
        )
        self.assertEqual(bad_secret.status_code, 401)

        # Relawan JWT -> 403
        rel_res = self.client.post("/api/webhook/whatsapp", headers=self.relawan_headers, json=payload)
        self.assertEqual(rel_res.status_code, 403)

        # Secret valid -> 200 & tergabung ke klaster banjir Ciburial
        res = self.client.post(
            "/api/webhook/whatsapp",
            headers={"X-Webhook-Secret": "test-webhook-secret-123"},
            json=payload,
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "Diproses")
        self.assertIsNotNone(body["cluster"])
        self.assertFalse(body["cluster"]["is_new_cluster"])

    def test_05_whatsapp_hoax_filter(self):
        res = self.client.post(
            "/api/webhook/whatsapp",
            headers=self.admin_headers,
            json={
                "sender": "6281200099902",
                "name": "Anonim",
                "message": "Pohon tumbang di Bekasi karena ada dangdutan datengin mbah dukun sakti sebarkan ke 10 grup!",
                "simulate": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["analysis"]["is_hoax"])

    def test_06_chatbot_analytics_query(self):
        res = self.client.post(
            "/api/chatbot/query",
            headers=self.admin_headers,
            json={"question": "Bandingkan jumlah laporan antara Garut dan Sukabumi"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["sql_intent"], "compare_areas")
        self.assertGreater(len(body["highlights"]), 0)

    def test_07_cv_privacy_auto_blur_and_raw_input_deleted(self):
        before_inputs = set(UPLOAD_INPUT_DIR.iterdir())
        img = np.full((320, 480, 3), 220, dtype=np.uint8)
        ok, buf = cv2.imencode(".jpg", img)
        self.assertTrue(ok)
        res = self.client.post(
            "/api/cv/analyze-image",
            headers=self.admin_headers,
            files={"file": ("synthetic_test.jpg", io.BytesIO(buf.tobytes()), "image/jpeg")},
            data={"blur_faces": "true"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["original_url"], "")
        self.assertTrue(body["processed_url"].startswith("/uploads/cv_outputs/"))
        self.assertTrue(body["csv_url"].startswith("/uploads/cv_outputs/"))
        self.created_output_files.extend([body["processed_url"], body["csv_url"]])

        # Pastikan tidak ada foto mentah yang tertinggal di cv_inputs
        after_inputs = set(UPLOAD_INPUT_DIR.iterdir())
        self.assertEqual(before_inputs, after_inputs)

        # Pastikan /uploads/cv_inputs tidak di-mount secara publik
        raw_probe = self.client.get("/uploads/cv_inputs/.gitkeep")
        self.assertEqual(raw_probe.status_code, 404)

        # Pastikan output ter-blur tetap dapat diakses
        out_probe = self.client.get(body["processed_url"])
        self.assertEqual(out_probe.status_code, 200)

    def test_08_rbac_relawan_blocked_from_operator_endpoints(self):
        for path in ("/api/users", "/api/incidents", "/api/actions", "/api/cv/history", "/api/webhook/whatsapp/logs"):
            res = self.client.get(path, headers=self.relawan_headers)
            self.assertEqual(res.status_code, 403, f"Expected 403 on {path}, got {res.status_code}")

        # Relawan tetap boleh mengakses daftar laporannya sendiri
        rep_res = self.client.get("/api/reports", headers=self.relawan_headers)
        self.assertEqual(rep_res.status_code, 200)

    def test_09_hoax_toggle_deletes_empty_cluster(self):
        create_res = self.client.post(
            "/api/reports",
            headers=self.admin_headers,
            json={
                "what": "Pipa air bersih pecah di simpang utama",
                "where": "Makassar, Jalan Pettarani",
                "when": "Baru saja",
                "who": "Warga sekitar",
                "why": "Tekanan pompa tinggi",
                "how": "Air menyembur deras ke badan jalan",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        report = create_res.json()
        cluster_id = report["cluster_id"]
        self.assertIsNotNone(cluster_id)

        # Tandai sebagai hoax -> klaster tunggal yang menjadi kosong harus terhapus
        toggle_res = self.client.put(
            f"/api/reports/{report['id']}",
            headers=self.admin_headers,
            json={"is_hoax": True},
        )
        self.assertEqual(toggle_res.status_code, 200)
        self.assertIsNone(toggle_res.json()["cluster_id"])

        cluster_check = self.client.get(f"/api/incidents/{cluster_id}", headers=self.admin_headers)
        self.assertEqual(cluster_check.status_code, 404)

    def test_10_action_reopen_syncs_incident_status(self):
        create_res = self.client.post(
            "/api/reports",
            headers=self.admin_headers,
            json={
                "what": "Lampu jalan padam total sepanjang koridor",
                "where": "Medan, Jalan Gatot Subroto",
                "when": "Tadi malam",
                "who": "Pengendara malam",
                "why": "Panel listrik rusak",
                "how": "Jalanan sangat gelap dan rawan kecelakaan",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        cluster_id = create_res.json()["cluster_id"]

        act_res = self.client.post(
            "/api/actions",
            headers=self.admin_headers,
            json={
                "incident_id": cluster_id,
                "assigned_unit": "Tim PJU",
                "description": "Perbaikan panel lampu jalan selesai dilakukan",
                "status": "Selesai",
            },
        )
        self.assertEqual(act_res.status_code, 201)
        action_id = act_res.json()["id"]

        inc_done = self.client.get(f"/api/incidents/{cluster_id}", headers=self.admin_headers)
        self.assertEqual(inc_done.json()["status"], "Selesai")

        # Buka ulang status tindakan -> klaster insiden harus kembali ke Proses
        reopen_res = self.client.put(
            f"/api/actions/{action_id}",
            headers=self.admin_headers,
            json={"status": "Berjalan"},
        )
        self.assertEqual(reopen_res.status_code, 200)

        inc_reopened = self.client.get(f"/api/incidents/{cluster_id}", headers=self.admin_headers)
        self.assertEqual(inc_reopened.json()["status"], "Proses")

    def test_11_user_id_generation_past_99_and_duplicate_username_409(self):
        # Cek duplikasi username lintas tabel saat update
        dup_update = self.client.put(
            "/api/users/USR02",
            headers=self.admin_headers,
            json={"username": "admin"},
        )
        self.assertEqual(dup_update.status_code, 409)

        dup_cross_table = self.client.put(
            "/api/users/USR02",
            headers=self.admin_headers,
            json={"username": "relawan1"},
        )
        self.assertEqual(dup_cross_table.status_code, 409)

        # Cek generasi ID numerik melewati USR99 -> USR100 -> USR101
        db = SessionLocal()
        try:
            db.add(User(id="USR99", nama="Uji 99", level="Staf", username="uji99", password_hash="x"))
            db.commit()
            self.assertEqual(_next_user_id(db), "USR100")
            db.add(User(id="USR100", nama="Uji 100", level="Staf", username="uji100", password_hash="x"))
            db.commit()
            self.assertEqual(_next_user_id(db), "USR101")
        finally:
            db.close()

    def test_12_clustering_time_window_prevents_stale_merge(self):
        # Majalengka Longsor di dataset seed bertanggal 2025-08-22; dengan window 14 hari laporan baru tidak boleh bergabung ke klaster lama
        windowed_settings = Settings(
            database_url=os.environ["DATABASE_URL"],
            wa_webhook_secret="test-webhook-secret-123",
            cluster_time_window_days=14,
        )
        with patch("app.services.clustering_service.get_settings", return_value=windowed_settings):
            res = self.client.post(
                "/api/webhook/whatsapp",
                headers=self.admin_headers,
                json={
                    "sender": "6281200099912",
                    "name": "Warga Window",
                    "message": "Longsor besar menutup jalan kabupaten di Majalengka sore ini akses kendaraan putus total karena hujan deras",
                    "simulate": True,
                },
            )
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["cluster"]["is_new_cluster"])

    def test_13_webhook_idempotency_prevents_duplicate_reports(self):
        payload = {
            "sender": "6281200099913",
            "name": "Warga Idempoten",
            "message": "Jalan berlubang parah di Yogyakarta dekat simpang tugu sejak pagi ini sangat membahayakan pengendara",
            "message_id": "wa-msg-idem-001",
            "simulate": True,
        }
        first = self.client.post("/api/webhook/whatsapp", headers=self.admin_headers, json=payload)
        self.assertEqual(first.status_code, 200)
        first_body = first.json()
        self.assertFalse(first_body["idempotent_replay"])
        first_count = first_body["cluster"]["report_count"]

        second = self.client.post("/api/webhook/whatsapp", headers=self.admin_headers, json=payload)
        self.assertEqual(second.status_code, 200)
        second_body = second.json()
        self.assertTrue(second_body["idempotent_replay"])
        self.assertEqual(second_body["wa_log_id"], first_body["wa_log_id"])
        self.assertEqual(second_body["cluster"]["report_count"], first_count)

    def test_14_deactivated_account_jwt_immediately_rejected(self):
        create_res = self.client.post(
            "/api/users",
            headers=self.admin_headers,
            json={
                "nama": "Operator Sementara",
                "level": "Staf",
                "username": "temp_staf",
                "password": "password123",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        temp_id = create_res.json()["id"]

        login_res = self.client.post("/api/auth/login", json={"username": "temp_staf", "password": "password123"})
        self.assertEqual(login_res.status_code, 200)
        temp_headers = {"Authorization": f"Bearer {login_res.json()['token']}"}

        self.assertEqual(self.client.get("/api/auth/me", headers=temp_headers).status_code, 200)

        deact = self.client.put(
            f"/api/users/{temp_id}",
            headers=self.admin_headers,
            json={"status": "Nonaktif"},
        )
        self.assertEqual(deact.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me", headers=temp_headers).status_code, 401)

    def test_15_rate_limiting_returns_429(self):
        reset_rate_limits()
        try:
            statuses = []
            for _ in range(16):
                r = self.client.post("/api/auth/login", json={"username": "invalid", "password": "wrong"})
                statuses.append(r.status_code)
            self.assertIn(429, statuses)
        finally:
            reset_rate_limits()

    def test_16_cv_rejects_bad_mime_and_empty_file(self):
        bad_mime = self.client.post(
            "/api/cv/analyze-image",
            headers=self.admin_headers,
            files={"file": ("fake.jpg", io.BytesIO(b"not an image"), "text/plain")},
        )
        self.assertEqual(bad_mime.status_code, 400)

        empty_img = self.client.post(
            "/api/cv/analyze-image",
            headers=self.admin_headers,
            files={"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")},
        )
        self.assertEqual(empty_img.status_code, 400)

    def test_17_relawan_blocked_from_chatbot(self):
        sugg_res = self.client.get("/api/chatbot/suggestions", headers=self.relawan_headers)
        self.assertEqual(sugg_res.status_code, 403)

        query_res = self.client.post(
            "/api/chatbot/query",
            headers=self.relawan_headers,
            json={"question": "Tampilkan semua laporan hoax"},
        )
        self.assertEqual(query_res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
