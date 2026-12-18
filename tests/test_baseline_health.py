import unittest
from fastapi.testclient import TestClient

from backend.server import app
from backend.rag_engine import rag_store


class BaselineHealthTests(unittest.TestCase):
    def test_index_and_agents_endpoints(self):
        with TestClient(app) as client:
            res_home = client.get("/")
            self.assertEqual(res_home.status_code, 200)
            self.assertIn("Munder Difflin", res_home.text)

            res_agents = client.get("/api/agents")
            self.assertEqual(res_agents.status_code, 200)
            agents = res_agents.json().get("agents", [])
            self.assertGreaterEqual(len(agents), 6)

    def test_hybrid_collection_dedup(self):
        papers = [
            {"title": "Sparse Graph Attention for Multi-Agent Systems", "doi": "10.1000/a"},
            {"title": "Sparse Graph Attention for Multi Agent Systems", "doi": ""},
            {"title": "Quantum Variational Eigensolver Noise Mitigation", "doi": "10.1000/b"},
        ]
        unique, removed = rag_store.deduplicate(papers)
        self.assertEqual(len(unique), 2)
        self.assertEqual(removed, 1)


if __name__ == "__main__":
    unittest.main()
