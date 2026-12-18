import unittest
from fastapi.testclient import TestClient

from backend.server import app


class ServerLLMEndpointsTests(unittest.TestCase):
    def test_llm_status_and_strategy_endpoints(self):
        with TestClient(app) as client:
            res = client.get("/api/llm/status")
            self.assertEqual(res.status_code, 200)
            payload = res.json()
            self.assertIn("ollama", payload)
            self.assertIn("cloud_providers", payload)
            self.assertIn("strategy", payload)

            # Verify raw keys are never exposed via status endpoint
            for prov in payload["cloud_providers"]:
                self.assertNotIn("api_key", prov)

            s_res = client.post("/api/llm/strategy", json={"strategy": "local_first"})
            self.assertEqual(s_res.status_code, 200)
            self.assertEqual(s_res.json().get("strategy"), "local_first")

            # Restore default strategy
            r_res = client.post("/api/llm/strategy", json={"strategy": "balanced"})
            self.assertEqual(r_res.status_code, 200)
            self.assertEqual(r_res.json().get("strategy"), "balanced")


if __name__ == "__main__":
    unittest.main()
