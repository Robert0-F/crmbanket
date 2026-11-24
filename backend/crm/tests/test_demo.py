from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from crm.api.demo import ensure_demo_viewer
from crm.models import Event


class DemoShowcaseApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_demo_session_returns_readonly_token(self):
        res = self.client.get("/api/demo/session/")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertTrue(body["readonly"])
        self.assertEqual(body["mode"], "showcase")
        self.assertIn("token", body)
        self.assertTrue(body["user"]["is_demo_readonly"])
        self.assertIn("Демо-витрина", body["banner"])

    def test_demo_viewer_cannot_create_event(self):
        _, token = ensure_demo_viewer()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        res = self.client.post(
            "/api/events/",
            {
                "client": 1,
                "starts_at": "2026-12-01T18:00:00+03:00",
                "ends_at": "2026-12-01T23:00:00+03:00",
                "status": "draft",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json().get("code"), "demo_readonly")

    def test_demo_viewer_can_read_calendar(self):
        from django.core.management import call_command

        call_command("seed_demo_showcase", verbosity=0)
        _, token = ensure_demo_viewer()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        res = self.client.get("/api/calendar/", {"from": "2026-11-01", "to": "2026-12-31"})
        self.assertEqual(res.status_code, 200)
        days = res.json().get("days") or []
        busy = [d for d in days if d.get("busy")]
        self.assertGreaterEqual(len(busy), 20)
        self.assertGreaterEqual(Event.objects.count(), 35)


class DemoSandboxApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        from django.core.management import call_command

        call_command("seed_demo_showcase", verbosity=0)

    def test_mint_sandbox_with_secret(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            with override_settings(
                DEMO_SANDBOX_SECRET="test-secret",
                DEMO_SANDBOX_MAX=5,
                DEMO_SANDBOX_DIR=str(Path(tmp) / "sandboxes"),
            ):
                res = self.client.post(
                    "/api/demo/sandbox/",
                    {"label": "lead-acme"},
                    format="json",
                    HTTP_X_DEMO_SANDBOX_SECRET="test-secret",
                )
                self.assertEqual(res.status_code, 201, res.content)
                body = res.json()
                self.assertIn("token", body)
                self.assertIn("auth_token", body)
                self.assertTrue(body["url_path"].startswith("/sandbox/"))
                self.assertTrue(
                    (Path(tmp) / "sandboxes" / f"sandbox_{body['token']}.sqlite").exists()
                )

                info = self.client.get(f"/api/demo/sandbox/{body['token']}/")
                self.assertEqual(info.status_code, 200)
                self.assertEqual(info.json()["auth_token"], body["auth_token"])
