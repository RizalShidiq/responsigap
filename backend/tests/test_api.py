import io
import unittest

import cv2
import numpy as np
from fastapi.testclient import TestClient

from app.main import app


class ResponSIGAPApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_cm = TestClient(app)
        cls.client = cls.client_cm.__enter__()
        login_res = cls.client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert login_res.status_code == 200, login_res.text
        cls.admin_headers = {"Authorization": f"Bearer {login_res.json()['token']}"}

    @classmethod
    def tearDownClass(cls):
        cls.client_cm.__exit__(None, None, None)

    def test_01_health_check(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "ok")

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

    def test_04_whatsapp_semantic_clustering(self):
        res = self.client.post(
            "/api/webhook/whatsapp",
            json={
                "sender": "6281200099901",
                "name": "Warga Uji",
                "message": "Pak tolong banjir lagi di kampung Ciburial Garut hujan deras air meluap setinggi pinggang warga mengungsi ke mushola",
                "simulate": True,
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "Diproses")
        self.assertIsNotNone(body["cluster"])
        self.assertFalse(body["cluster"]["is_new_cluster"])

    def test_05_whatsapp_hoax_filter(self):
        res = self.client.post(
            "/api/webhook/whatsapp",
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

    def test_07_cv_privacy_auto_blur(self):
        # Generate a synthetic valid image buffer for deterministic CI testing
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
        self.assertIn("processed_url", body)
        self.assertIn("csv_url", body)

    def test_08_rbac_relawan_blocked_from_users(self):
        login_res = self.client.post("/api/auth/login", json={"username": "relawan1", "password": "relawan123"})
        self.assertEqual(login_res.status_code, 200)
        rel_headers = {"Authorization": f"Bearer {login_res.json()['token']}"}
        res = self.client.get("/api/users", headers=rel_headers)
        self.assertEqual(res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
