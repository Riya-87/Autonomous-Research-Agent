import asyncio
import unittest

from backend.llm_manager import SmartLLMManager, mask_api_key


class SmartLLMManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_ollama_efficiency_ranking_and_companion_filtering(self):
        mgr = SmartLLMManager()
        mgr.sys_ram_gb = 16.0

        sample_models = [
            {"name": "nomic-embed-text:latest", "size": 274_000_000, "details": {"parameter_size": "137M"}},
            {"name": "llama3.1:70b", "size": 42_000_000_000, "details": {"parameter_size": "70B", "quantization_level": "Q4_K_M"}},
            {"name": "llama3.2:3b", "size": 2_000_000_000, "details": {"parameter_size": "3B", "quantization_level": "Q4_K_M"}},
            {"name": "qwen2.5:7b", "size": 4_700_000_000, "details": {"parameter_size": "7.6B", "quantization_level": "Q4_K_M"}},
            {"name": "tinyllama:1.1b", "size": 637_000_000, "details": {"parameter_size": "1.1B", "quantization_level": "Q4_0"}},
        ]
        ranked = mgr.rank_ollama_models(sample_models, warm_names={"qwen2.5:7b"})

        self.assertEqual(ranked["embedding_models"], ["nomic-embed-text:latest"])
        self.assertEqual(ranked["primary_model"], "qwen2.5:7b")
        # Companion worker must satisfy quality threshold (>=2.0B, efficiency>=70) instead of downgrading to 1.1B
        self.assertEqual(ranked["fast_model"], "llama3.2:3b")

    async def test_concurrent_load_balancing_and_429_failover(self):
        mgr = SmartLLMManager()
        mgr.ollama_enabled = True
        mgr.providers["ollama"].authenticated = True
        mgr.providers["ollama"].enabled = True
        mgr.providers["ollama"].selected_model = "qwen2.5:7b"
        mgr.ollama_state["primary_model"] = "qwen2.5:7b"
        mgr.ollama_state["fast_model"] = "llama3.2:3b"

        for pid, model in [("google", "gemini-2.5-flash"), ("groq", "llama-3.3-70b-versatile")]:
            mgr.providers[pid].authenticated = True
            mgr.providers[pid].enabled = True
            mgr.providers[pid].selected_model = model

        async def mock_invoke(pid, model, prompt, system_prompt, max_tokens, temperature, json_mode):
            await asyncio.sleep(0.03)
            if pid == "groq" and "TRIGGER_429" in prompt:
                return False, "", "HTTP 429: Rate limit exceeded"
            return True, f"Handled by {pid}:{model}", ""

        mgr._invoke_single = mock_invoke
        mgr.set_strategy("balanced")

        tasks = [
            mgr.generate("Task A", agent_id="Dr_Arxiv", task_type="fast_analysis"),
            mgr.generate("Task B", agent_id="Data_Dex", task_type="reasoning"),
            mgr.generate("Task C", agent_id="Vera_Audit", task_type="fast_analysis"),
            mgr.generate("Task D", agent_id="Pam_Reproduce", task_type="fast_analysis"),
            mgr.generate("Task E", agent_id="Ryan_Consensus", task_type="reasoning"),
            mgr.generate("Task F", agent_id="The_Boss_BatchA", task_type="long_synthesis"),
        ]
        results = await asyncio.gather(*tasks)
        used_providers = {r["provider"] for r in results}
        self.assertTrue(all(r["ok"] for r in results))
        self.assertGreaterEqual(len(used_providers), 2)

        # Force groq selection via zero request count, verify 429 puts groq in cooldown and fails over cleanly
        mgr.providers["groq"].total_requests = 0
        mgr.providers["google"].total_requests = 10
        mgr.providers["ollama"].total_requests = 10
        fail_res = await mgr.generate("TRIGGER_429 test", agent_id="Data_Dex", task_type="fast_analysis")
        self.assertTrue(fail_res["ok"])
        self.assertNotEqual(fail_res["provider"], "groq")
        self.assertGreater(mgr.providers["groq"].cooldown_until, 0.0)

    def test_mask_api_key_redacts_secrets(self):
        masked = mask_api_key("AIzaSyDUMMY1234567890SECRET9f2Q")
        self.assertTrue(masked.startswith("AIza"))
        self.assertTrue(masked.endswith("9f2Q"))
        self.assertNotIn("DUMMY1234567890SECRET", masked)


if __name__ == "__main__":
    unittest.main()
