"""Unit tests for query sentiment analysis, conversational wrapper removal, and pause-for-confirmation API."""
import unittest
from unittest import mock
from fastapi.testclient import TestClient

from backend import sentiment_analyzer
from backend.agents import build_17_part_academic_dossier
from backend.server import app


class SentimentAnalyzerTests(unittest.TestCase):
    def test_something_about_machine_learning_strips_wrapper_and_pauses(self):
        with mock.patch.object(sentiment_analyzer.llm_manager, "has_active_engine", return_value=False):
            res = sentiment_analyzer.analyze_query_sentiment("Something about Machine Learning")

        self.assertEqual(res["clean_topic"], "Machine Learning")
        self.assertTrue(res["has_valid_subject"])
        self.assertTrue(res["needs_confirmation"])
        self.assertEqual(res["polarity"], "neutral")
        self.assertIn("something about", [c.lower() for c in res["cues"]])
        self.assertNotIn("something", res["clean_topic"].lower())

    def test_frustrated_confused_query_clarifies_emotion_and_topic(self):
        res = sentiment_analyzer.analyze_query_sentiment(
            "I'm really frustrated and confused about Docker networking!"
        )
        self.assertEqual(res["clean_topic"], "Docker networking")
        self.assertTrue(res["has_valid_subject"])
        self.assertTrue(res["needs_confirmation"])
        self.assertEqual(res["polarity"], "negative")
        self.assertIn(res["primary_emotion"], ("frustration", "confusion"))

    def test_skeptical_evaluative_question_extracts_core_subject(self):
        res = sentiment_analyzer.analyze_query_sentiment(
            "Is Quantum Computing actually overhyped or useful?"
        )
        self.assertEqual(res["clean_topic"], "Quantum Computing")
        self.assertTrue(res["has_valid_subject"])
        self.assertTrue(res["needs_confirmation"])
        self.assertEqual(res["polarity"], "mixed")
        self.assertEqual(res["primary_emotion"], "skepticism")

    def test_pure_filler_without_subject_requires_clarification(self):
        res = sentiment_analyzer.analyze_query_sentiment("Tell me something good, I feel confused")
        self.assertEqual(res["clean_topic"], "")
        self.assertFalse(res["has_valid_subject"])
        self.assertTrue(res["needs_confirmation"])

    def test_direct_technical_topic_runs_without_unnecessary_pause(self):
        res = sentiment_analyzer.analyze_query_sentiment("Transformer Attention Mechanisms")
        self.assertEqual(res["clean_topic"], "Transformer Attention Mechanisms")
        self.assertTrue(res["has_valid_subject"])
        self.assertFalse(res["needs_confirmation"])
        self.assertEqual(res["primary_emotion"], "analytical")

    def test_dossier_part1_uses_clean_topic_without_wrapper(self):
        sa = sentiment_analyzer.analyze_query_sentiment("Something about Machine Learning")
        full_md, sections = build_17_part_academic_dossier(
            topic=sa["clean_topic"],
            acad_evidence=[],
            mkt_evidence=[],
            gaps=[],
            integrity_cards=[],
            audit_verdict={},
            reproducibility_cards=[],
            contradictions=[],
            claims=[],
            sentiment_analysis=sa,
        )
        first_line = sections[0]["markdown"].splitlines()[0]
        self.assertIn("Machine Learning", first_line)
        self.assertNotIn("Something about", first_line)
        self.assertIn("Clarified User Sentiment & Tone", sections[0]["markdown"])
        self.assertEqual(len(sections), 17)

    def test_analyze_and_pause_confirmation_endpoints(self):
        with TestClient(app) as client, mock.patch.object(
            sentiment_analyzer.llm_manager, "has_active_engine", return_value=False
        ):
            r_analyze = client.post(
                "/api/research/analyze",
                json={"query": "Something about Machine Learning"},
            )
            self.assertEqual(r_analyze.status_code, 200)
            payload = r_analyze.json()
            self.assertEqual(payload["clean_topic"], "Machine Learning")
            self.assertTrue(payload["needs_confirmation"])

            # Without confirmed=True, /api/research must pause instead of launching agents
            with mock.patch("backend.server.run_full_office_research") as mock_runner:
                r_pause = client.post(
                    "/api/research",
                    json={"query": "Something about Machine Learning", "confirmed": False},
                )
                self.assertEqual(r_pause.status_code, 200)
                pause_body = r_pause.json()
                self.assertEqual(pause_body["status"], "needs_confirmation")
                self.assertEqual(pause_body["sentiment_analysis"]["clean_topic"], "Machine Learning")
                mock_runner.assert_not_called()

            # Once user confirms, it dispatches with clean_topic ("Machine Learning")
            with mock.patch("backend.server.run_full_office_research") as mock_runner:
                r_go = client.post(
                    "/api/research",
                    json={
                        "query": "Something about Machine Learning",
                        "clean_topic": "Machine Learning",
                        "sentiment_analysis": payload,
                        "confirmed": True,
                    },
                )
                self.assertEqual(r_go.status_code, 200)
                go_body = r_go.json()
                self.assertEqual(go_body["status"], "started")
                self.assertEqual(go_body["query"], "Machine Learning")
                mock_runner.assert_called_once()
                self.assertEqual(mock_runner.call_args[0][0], "Machine Learning")


if __name__ == "__main__":
    unittest.main()
