import unittest

from backend.rag_engine import rag_store
from backend.agents import build_17_part_academic_dossier


class AgentAndReproducibilityTests(unittest.TestCase):
    def test_dynamic_reproducibility_scoring_varies_with_artifacts(self):
        high_doc = {
            "doc_id": "TEST-GH-01",
            "title": "Distributed Graph Benchmark Suite on GitHub",
            "platform": "GitHub Open Source",
            "url": "https://github.com/example/repo",
            "text": "Includes benchmark dataset splits, PyTorch Docker requirements, algorithm hyperparameters, and GPU latency profiling.",
        }
        minimal_doc = {
            "doc_id": "TEST-MIN-02",
            "title": "Short Position Essay",
            "platform": "Commentary",
            "url": "https://example.org/essay",
            "text": "Brief commentary without code links or compute benchmarks.",
        }
        high_res = rag_store.inspect_reproducibility("TEST-GH-01", chunk=high_doc)
        min_res = rag_store.inspect_reproducibility("TEST-MIN-02", chunk=minimal_doc)
        self.assertGreater(high_res["total_score"], min_res["total_score"])

    def test_17_part_dossier_structure(self):
        full_md, sections = build_17_part_academic_dossier(
            topic="Autonomous Multi-Agent Coordination",
            acad_evidence=[],
            mkt_evidence=[],
            gaps=[],
            integrity_cards=[],
            audit_verdict={},
            reproducibility_cards=[],
            contradictions=[],
            claims=[],
        )
        self.assertEqual(len(sections), 17)
        self.assertGreater(len(full_md.split()), 9000)


if __name__ == "__main__":
    unittest.main()
