from django.test import TestCase
from rest_framework.test import APIClient

from crm.api.demo import ensure_demo_viewer
from crm.models import Scratchpad

SCRATCHPAD_URL = "/api/public/scratchpad/robert-2026-11-30/"


class PublicScratchpadTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_get_empty_without_auth(self):
        res = self.client.get(SCRATCHPAD_URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["slug"], "robert-2026-11-30")
        self.assertEqual(res.data["content"], "")
        self.assertIsNone(res.data["updated_at"])

    def test_put_and_get_persists_multiline_code_without_auth(self):
        sample = "def hello():\n    # привет\n    return 'world'\n"
        put_res = self.client.put(SCRATCHPAD_URL, {"content": sample}, format="json")
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.data["content"], sample)
        self.assertIsNotNone(put_res.data["updated_at"])
        self.assertTrue(put_res.data["updated_at"].endswith("+03:00"))

        get_res = self.client.get(SCRATCHPAD_URL)
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.data["content"], sample)
        self.assertEqual(Scratchpad.objects.count(), 1)

    def test_put_overwrites_single_document(self):
        self.client.put(SCRATCHPAD_URL, {"content": "first"}, format="json")
        res = self.client.put(SCRATCHPAD_URL, {"content": "second"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["content"], "second")
        self.assertEqual(Scratchpad.objects.count(), 1)

    def test_put_not_blocked_by_demo_readonly_token(self):
        _, demo_token = ensure_demo_viewer()
        res = self.client.put(
            SCRATCHPAD_URL,
            {"content": "ok with demo header"},
            format="json",
            HTTP_AUTHORIZATION=f"Token {demo_token.key}",
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["content"], "ok with demo header")

    def test_put_validation_errors(self):
        res_missing = self.client.put(SCRATCHPAD_URL, {}, format="json")
        self.assertEqual(res_missing.status_code, 400)

        res_non_string = self.client.put(SCRATCHPAD_URL, {"content": 123}, format="json")
        self.assertEqual(res_non_string.status_code, 400)
