"""
Unified Multi-Provider AI & Smart Load-Balanced LLM Manager
Supports:
1. Automatic System File & Port Discovery for Local Ollama
2. Hardware-Aware Efficiency Scoring across Multiple Local Ollama Models
3. Multi-API Key Authentication & Live Verification (Google Gemini, Groq, OpenAI, OpenRouter)
4. Smart Manager Workload Balancer distributing concurrent multi-agent tasks across active providers
5. Circuit-Breaker Cooldowns & Transparent Cross-Provider Failover
"""
import asyncio
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False
    import urllib.request
    import urllib.error

try:
    from dotenv import dotenv_values
except ImportError:
    dotenv_values = None

try:
    from backend.paths import get_bundle_root, get_env_file, get_prefs_file
except ImportError:
    from paths import get_bundle_root, get_env_file, get_prefs_file


BASE_DIR = get_bundle_root()
_DEFAULT_ENV_FILE = get_env_file()
_DEFAULT_PREFS_FILE = get_prefs_file()
ENV_FILE = _DEFAULT_ENV_FILE
PREFS_FILE = _DEFAULT_PREFS_FILE


def _resolve_env_file() -> Path:
    return ENV_FILE if ENV_FILE != _DEFAULT_ENV_FILE else get_env_file()


def _resolve_prefs_file() -> Path:
    return PREFS_FILE if PREFS_FILE != _DEFAULT_PREFS_FILE else get_prefs_file()

EMBEDDING_HINTS = (
    "embed", "nomic", "bge", "mxbai", "minilm", "snowflake-arctic", "e5-", "gte-"
)

QUALITY_FAMILY_WEIGHTS = {
    "qwen3": 30,
    "qwen2.5": 30,
    "llama3.3": 30,
    "llama3.1": 29,
    "deepseek-r1": 29,
    "deepseek-v3": 29,
    "gemma3": 29,
    "command-r": 28,
    "llama3.2": 26,
    "llama3": 25,
    "gemma2": 26,
    "mistral": 25,
    "mixtral": 26,
    "phi4": 27,
    "phi3": 23,
    "qwen2": 24,
}


def get_system_ram_gb() -> float:
    """Cross-platform host RAM detection (Windows, macOS, Linux)."""
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            mem = MEMORYSTATUSEX()
            mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                return round(mem.ullTotalPhys / (1024 ** 3), 2)
        elif hasattr(os, "sysconf") and "SC_PAGE_SIZE" in os.sysconf_names and "SC_PHYS_PAGES" in os.sysconf_names:
            total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
            if total > 0:
                return round(total / (1024 ** 3), 2)
    except Exception:
        pass
    return 16.0


def mask_api_key(key: str) -> str:
    """Returns a non-recoverable masked key preview for UI display."""
    k = (key or "").strip()
    if not k:
        return ""
    if len(k) <= 8:
        return "*" * len(k)
    return f"{k[:4]}{'*' * 6}{k[-4:]}"


def _read_env_dict() -> Dict[str, str]:
    """Reads key/value pairs from project .env without polluting logs."""
    env_file = _resolve_env_file()
    if not env_file.exists():
        return {}
    if dotenv_values is not None:
        raw = dotenv_values(str(env_file))
        return {str(k): str(v) for k, v in raw.items() if v is not None}
    parsed: Dict[str, str] = {}
    for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        parsed[k.strip()] = v.strip().strip('"').strip("'")
    return parsed


def _upsert_env_var(var_name: str, value: str) -> None:
    """Safely updates or inserts a variable inside project .env."""
    env_file = _resolve_env_file()
    lines: List[str] = []
    if env_file.exists():
        lines = env_file.read_text(encoding="utf-8", errors="ignore").splitlines()
    clean_val = value.strip().replace("\n", "").replace("\r", "")
    new_line = f"{var_name}={clean_val}"
    replaced = False
    updated_lines: List[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k == var_name:
                updated_lines.append(new_line)
                replaced = True
                continue
        updated_lines.append(line)
    if not replaced:
        updated_lines.append(new_line)
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text("\n".join(updated_lines).rstrip() + "\n", encoding="utf-8")
    os.environ[var_name] = clean_val


def _remove_env_var(var_name: str) -> None:
    """Removes a variable from project .env and os.environ."""
    os.environ.pop(var_name, None)
    env_file = _resolve_env_file()
    if not env_file.exists():
        return
    lines = env_file.read_text(encoding="utf-8", errors="ignore").splitlines()
    kept = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k == var_name:
                continue
        kept.append(line)
    env_file.parent.mkdir(parents=True, exist_ok=True)
    env_file.write_text(("\n".join(kept).rstrip() + "\n") if kept else "", encoding="utf-8")


async def _http_request(
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    timeout: float = 35.0,
) -> Tuple[int, Dict[str, Any], str]:
    """Unified async HTTP request using httpx with stdlib urllib fallback."""
    hdrs = dict(headers or {})
    if json_body is not None and "Content-Type" not in hdrs:
        hdrs["Content-Type"] = "application/json"

    if HAS_HTTPX:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.request(method, url, headers=hdrs, json=json_body)
            raw_text = resp.text
            try:
                data = resp.json()
            except Exception:
                data = {}
            return resp.status_code, data if isinstance(data, dict) else {}, raw_text

    def _sync_req():
        body_bytes = json.dumps(json_body).encode("utf-8") if json_body is not None else None
        req = urllib.request.Request(url, data=body_bytes, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(raw)
                except Exception:
                    parsed = {}
                return r.status, parsed if isinstance(parsed, dict) else {}, raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace") if e.fp else str(e)
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {}
            return e.code, parsed if isinstance(parsed, dict) else {}, raw

    return await asyncio.to_thread(_sync_req)


@dataclass(frozen=True)
class CloudProviderSpec:
    id: str
    display_name: str
    env_var: str
    kind: str  # "gemini" | "openai_compat"
    base_url: str
    default_model: str
    curated_models: List[str]
    signup_url: str
    reasoning_score: int
    speed_score: int
    long_context_score: int
    max_concurrent: int


CLOUD_PROVIDER_SPECS: Dict[str, CloudProviderSpec] = {
    "google": CloudProviderSpec(
        id="google",
        display_name="Google Gemini",
        env_var="GEMINI_API_KEY",
        kind="gemini",
        base_url="https://generativelanguage.googleapis.com/v1beta",
        default_model="gemini-2.5-flash",
        curated_models=[
            "gemini-2.5-flash",
            "gemini-2.5-pro",
            "gemini-2.0-flash",
            "gemini-1.5-flash",
        ],
        signup_url="https://aistudio.google.com/apikey",
        reasoning_score=93,
        speed_score=90,
        long_context_score=99,
        max_concurrent=5,
    ),
    "groq": CloudProviderSpec(
        id="groq",
        display_name="Groq Cloud",
        env_var="GROQ_API_KEY",
        kind="openai_compat",
        base_url="https://api.groq.com/openai/v1",
        default_model="llama-3.3-70b-versatile",
        curated_models=[
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "deepseek-r1-distill-llama-70b",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ],
        signup_url="https://console.groq.com/keys",
        reasoning_score=89,
        speed_score=99,
        long_context_score=82,
        max_concurrent=4,
    ),
    "openai": CloudProviderSpec(
        id="openai",
        display_name="OpenAI",
        env_var="OPENAI_API_KEY",
        kind="openai_compat",
        base_url="https://api.openai.com/v1",
        default_model="gpt-4o-mini",
        curated_models=[
            "gpt-4o-mini",
            "gpt-4o",
            "gpt-4.1-mini",
            "o4-mini",
        ],
        signup_url="https://platform.openai.com/api-keys",
        reasoning_score=95,
        speed_score=86,
        long_context_score=92,
        max_concurrent=5,
    ),
    "openrouter": CloudProviderSpec(
        id="openrouter",
        display_name="OpenRouter",
        env_var="OPENROUTER_API_KEY",
        kind="openai_compat",
        base_url="https://openrouter.ai/api/v1",
        default_model="meta-llama/llama-3.3-70b-instruct",
        curated_models=[
            "meta-llama/llama-3.3-70b-instruct",
            "google/gemini-2.5-flash",
            "anthropic/claude-3.5-sonnet",
            "deepseek/deepseek-chat-v3-0324",
        ],
        signup_url="https://openrouter.ai/keys",
        reasoning_score=91,
        speed_score=83,
        long_context_score=91,
        max_concurrent=4,
    ),
}


@dataclass
class ProviderRuntimeState:
    provider_id: str
    enabled: bool = True
    authenticated: bool = False
    selected_model: str = ""
    available_models: List[str] = field(default_factory=list)
    custom_base_url: str = ""
    last_check_note: str = "Not configured"
    in_flight: int = 0
    total_requests: int = 0
    success_count: int = 0
    failure_count: int = 0
    ewma_latency_ms: float = 0.0
    cooldown_until: float = 0.0
    last_error: str = ""
    last_agent: str = ""


class SmartLLMManager:
    """
    Coordinates system discovery for local Ollama, authenticates multi-cloud APIs,
    selects efficient local models, and balances concurrent agent workloads.
    """

    def __init__(self):
        self.sys_ram_gb: float = get_system_ram_gb()
        self.strategy: str = "balanced"  # balanced | local_first | cloud_first
        self.ollama_enabled: bool = True
        self.ollama_mode: str = "auto_efficient"  # auto_efficient | manual model name
        self.ollama_state: Dict[str, Any] = {
            "installed": False,
            "binary_path": "",
            "daemon_online": False,
            "auto_started": False,
            "host_url": os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/"),
            "manifest_dirs": [],
            "disk_models": [],
            "live_models": [],
            "ranked_models": [],
            "embedding_models": [],
            "primary_model": "",
            "fast_model": "",
            "status_label": "Not scanned yet",
        }
        self.providers: Dict[str, ProviderRuntimeState] = {}
        self._semaphores: Dict[str, asyncio.Semaphore] = {}
        self._dispatch_log: List[Dict[str, Any]] = []
        self._auto_start_attempted: bool = False
        self._scan_lock = asyncio.Lock()

        self._init_providers()
        self._load_preferences()

    def _init_providers(self):
        env_file_vars = _read_env_dict()
        for k, v in env_file_vars.items():
            if k not in os.environ and v:
                os.environ[k] = v

        for pid, spec in CLOUD_PROVIDER_SPECS.items():
            has_key = bool(os.environ.get(spec.env_var, "").strip())
            self.providers[pid] = ProviderRuntimeState(
                provider_id=pid,
                enabled=has_key,
                authenticated=has_key,
                selected_model=spec.default_model,
                available_models=list(spec.curated_models),
                last_check_note="Key loaded from environment" if has_key else "Awaiting API key",
            )
            self._semaphores[pid] = asyncio.Semaphore(spec.max_concurrent)

        self._semaphores["ollama"] = asyncio.Semaphore(2)
        self.providers["ollama"] = ProviderRuntimeState(
            provider_id="ollama",
            enabled=False,
            authenticated=False,
            selected_model="",
            last_check_note="Awaiting local system scan",
        )

    def _load_preferences(self):
        prefs_file = _resolve_prefs_file()
        if not prefs_file.exists():
            return
        try:
            data = json.loads(prefs_file.read_text(encoding="utf-8"))
            if data.get("strategy") in ("balanced", "local_first", "cloud_first"):
                self.strategy = data["strategy"]
            if "ollama_enabled" in data:
                self.ollama_enabled = bool(data["ollama_enabled"])
            if data.get("ollama_mode"):
                self.ollama_mode = str(data["ollama_mode"])
            for pid, pdata in (data.get("providers") or {}).items():
                if pid in self.providers and pid != "ollama":
                    st = self.providers[pid]
                    if pdata.get("selected_model"):
                        st.selected_model = pdata["selected_model"]
                    if "enabled" in pdata and st.authenticated:
                        st.enabled = bool(pdata["enabled"])
                    if pdata.get("custom_base_url"):
                        st.custom_base_url = str(pdata["custom_base_url"]).rstrip("/")
        except Exception:
            pass

    def _save_preferences(self):
        try:
            prefs_file = _resolve_prefs_file()
            prefs_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "strategy": self.strategy,
                "ollama_enabled": self.ollama_enabled,
                "ollama_mode": self.ollama_mode,
                "providers": {
                    pid: {
                        "selected_model": st.selected_model,
                        "enabled": st.enabled,
                        "custom_base_url": st.custom_base_url,
                    }
                    for pid, st in self.providers.items()
                    if pid != "ollama"
                },
            }
            prefs_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    # ─────────────────────────────────────────────────────────────────────────
    # 1. Local Ollama System File Discovery & Efficiency Model Scorer
    # ─────────────────────────────────────────────────────────────────────────

    def _locate_ollama_binary(self) -> str:
        which_path = shutil.which("ollama")
        if which_path and os.path.exists(which_path):
            return which_path

        candidates: List[Path] = []
        if os.name == "nt":
            local_app = Path(os.environ.get("LOCALAPPDATA", ""))
            prog_files = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
            user_prof = Path(os.environ.get("USERPROFILE", str(Path.home())))
            candidates = [
                local_app / "Programs" / "Ollama" / "ollama.exe",
                user_prof / "AppData" / "Local" / "Programs" / "Ollama" / "ollama.exe",
                user_prof / "AppData" / "Local" / "Ollama" / "ollama.exe",
                prog_files / "Ollama" / "ollama.exe",
            ]
        elif sys.platform == "darwin":
            candidates = [
                Path("/Applications/Ollama.app/Contents/Resources/ollama"),
                Path("/Applications/Ollama.app/Contents/MacOS/Ollama"),
                Path("/opt/homebrew/bin/ollama"),
                Path("/usr/local/bin/ollama"),
            ]
        else:
            candidates = [
                Path("/usr/local/bin/ollama"),
                Path("/usr/bin/ollama"),
                Path.home() / ".local" / "bin" / "ollama",
            ]

        for p in candidates:
            if str(p) and p.exists() and p.is_file():
                return str(p)
        return ""

    def _scan_ollama_disk_manifests(self) -> Tuple[List[str], List[str]]:
        """Finds downloaded Ollama model names directly from local filesystem manifests."""
        dirs_to_check: List[Path] = []
        env_models = os.environ.get("OLLAMA_MODELS", "").strip()
        if env_models:
            dirs_to_check.append(Path(env_models) / "manifests")
        dirs_to_check.append(Path.home() / ".ollama" / "models" / "manifests")
        if os.name == "nt" and os.environ.get("USERPROFILE"):
            dirs_to_check.append(Path(os.environ["USERPROFILE"]) / ".ollama" / "models" / "manifests")
        else:
            dirs_to_check.append(Path("/usr/share/ollama/.ollama/models/manifests"))

        found_dirs: List[str] = []
        found_models: List[str] = []
        seen_dirs = set()

        for mdir in dirs_to_check:
            try:
                resolved = str(mdir.resolve())
            except Exception:
                resolved = str(mdir)
            if resolved in seen_dirs or not mdir.exists() or not mdir.is_dir():
                continue
            seen_dirs.add(resolved)
            found_dirs.append(resolved)
            for p in mdir.rglob("*"):
                if not p.is_file():
                    continue
                try:
                    rel = p.relative_to(mdir).parts
                    # Typical layout: registry.ollama.ai/library/<name>/<tag>
                    if len(rel) >= 3 and rel[1] == "library":
                        model_name = f"{rel[2]}:{rel[3]}" if len(rel) >= 4 else rel[2]
                        found_models.append(model_name)
                    elif len(rel) >= 3:
                        model_name = f"{rel[-3]}/{rel[-2]}:{rel[-1]}"
                        found_models.append(model_name)
                except Exception:
                    continue

        return found_dirs, sorted(list(set(found_models)))

    def _parse_param_billions(self, name: str, details: Dict[str, Any]) -> float:
        raw = str(details.get("parameter_size") or "")
        for text in (raw, name):
            m = re.search(r"(\d+(?:\.\d+)?)\s*[bB]\b", text)
            if m:
                return float(m.group(1))
            m2 = re.search(r":(\d+(?:\.\d+)?)[bB]\b", text)
            if m2:
                return float(m2.group(1))
            m3 = re.search(r"(\d+)\s*[mM]\b", text)
            if m3:
                return round(float(m3.group(1)) / 1000.0, 2)
        return 7.0

    def rank_ollama_models(self, raw_models: List[Dict[str, Any]], warm_names: set) -> Dict[str, Any]:
        """Scores and selects the most efficient local Ollama model(s) for host RAM & hardware."""
        ranked_chat: List[Dict[str, Any]] = []
        embedding_models: List[str] = []

        for m in raw_models:
            name = m.get("name") or m.get("model") or ""
            if not name:
                continue
            low = name.lower()
            details = m.get("details") or {}
            if any(hint in low for hint in EMBEDDING_HINTS):
                embedding_models.append(name)
                continue

            param_b = self._parse_param_billions(name, details)
            est_mem_gb = param_b * 0.72  # typical Q4_K_M memory footprint
            is_warm = name in warm_names

            # 1. Hardware fit & efficiency score (0-45 pts)
            if est_mem_gb > self.sys_ram_gb * 0.78:
                hw_score = 8  # Too heavy; will swap/thrash
                fit_note = f"Heavy for {self.sys_ram_gb:.0f}GB RAM (~{est_mem_gb:.1f}GB est)"
            elif self.sys_ram_gb >= 12.0:
                if 6.5 <= param_b <= 14.5:
                    hw_score = 45
                    fit_note = "Optimal quality-to-speed sweet spot"
                elif 2.5 <= param_b < 6.5:
                    hw_score = 40
                    fit_note = "Ultra-fast low-overhead worker"
                elif 14.5 < param_b <= 34.0 and self.sys_ram_gb >= 24.0:
                    hw_score = 39
                    fit_note = "High-capacity synthesis capable"
                elif param_b < 2.5:
                    hw_score = 30
                    fit_note = "Tiny fast model"
                else:
                    hw_score = 22
                    fit_note = "Large footprint; slower tok/s"
            else:
                if 2.0 <= param_b <= 4.5:
                    hw_score = 45
                    fit_note = f"Optimal fit for {self.sys_ram_gb:.0f}GB RAM"
                elif param_b <= 8.5:
                    hw_score = 38
                    fit_note = "Balanced mid-size model"
                else:
                    hw_score = 15
                    fit_note = "May exceed comfortable RAM headroom"

            # 2. Family reasoning quality score (0-30 pts)
            fam_score = 20
            for fam, pts in QUALITY_FAMILY_WEIGHTS.items():
                if fam in low or fam in str(details.get("family", "")).lower():
                    fam_score = pts
                    break

            # 3. Quantization balance (0-10 pts)
            quant = str(details.get("quantization_level") or "Q4_K_M").upper()
            quant_score = 10 if any(q in quant for q in ("Q4_K", "Q5_K", "Q6_K", "Q8_0")) else 7

            # 4. Already loaded in VRAM/RAM warm bonus (0-15 pts)
            warm_score = 15 if is_warm else 0

            total_score = hw_score + fam_score + quant_score + warm_score
            ranked_chat.append({
                "name": name,
                "param_b": param_b,
                "quantization": quant,
                "size_gb": round((m.get("size", 0) or 0) / (1024 ** 3), 2),
                "is_warm": is_warm,
                "efficiency_score": min(100, total_score),
                "fit_note": fit_note,
                "est_mem_gb": round(est_mem_gb, 1),
            })

        ranked_chat.sort(key=lambda x: (x["efficiency_score"], -abs(x["param_b"] - 7.5)), reverse=True)

        primary = ranked_chat[0]["name"] if ranked_chat else ""
        fast_companion = primary
        if len(ranked_chat) > 1:
            # Use a distinct fast worker model only if it is capable (>=2B, score>=70) and both fit cleanly in RAM
            primary_mem = ranked_chat[0]["est_mem_gb"]
            smaller_candidates = [
                c for c in ranked_chat[1:]
                if 2.0 <= c["param_b"] <= 4.5
                and c["efficiency_score"] >= 70
                and (c["is_warm"] or (primary_mem + c["est_mem_gb"]) <= self.sys_ram_gb * 0.55)
            ]
            if smaller_candidates:
                fast_companion = smaller_candidates[0]["name"]
                smaller_candidates[0]["assigned_role"] = "Fast Parallel Worker"
            ranked_chat[0]["assigned_role"] = "Primary Efficient Engine"
        elif ranked_chat:
            ranked_chat[0]["assigned_role"] = "Primary & Worker Engine"

        return {
            "ranked_chat": ranked_chat,
            "embedding_models": embedding_models,
            "primary_model": primary,
            "fast_model": fast_companion,
        }

    async def discover_ollama(self, auto_start: bool = True) -> Dict[str, Any]:
        """Scans system binaries, disk manifests, and HTTP daemon to connect Ollama automatically."""
        async with self._scan_lock:
            host_url = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").strip().rstrip("/")
            if not host_url.startswith("http"):
                host_url = f"http://{host_url}"

            binary_path = self._locate_ollama_binary()
            manifest_dirs, disk_models = self._scan_ollama_disk_manifests()

            async def _probe_daemon() -> Tuple[bool, List[Dict[str, Any]], set]:
                for candidate_host in dict.fromkeys([host_url, "http://127.0.0.1:11434", "http://localhost:11434"]):
                    try:
                        status, tags_data, _ = await _http_request("GET", f"{candidate_host}/api/tags", timeout=1.6)
                        if status == 200:
                            models = tags_data.get("models") or []
                            warm = set()
                            try:
                                p_status, ps_data, _ = await _http_request("GET", f"{candidate_host}/api/ps", timeout=1.2)
                                if p_status == 200:
                                    warm = {m.get("name") for m in (ps_data.get("models") or []) if m.get("name")}
                            except Exception:
                                pass
                            self.ollama_state["host_url"] = candidate_host
                            return True, models, warm
                    except Exception:
                        continue
                return False, [], set()

            online, live_models, warm_names = await _probe_daemon()
            auto_started = False

            # If binary exists on system and daemon isn't running yet, auto-start gently once
            if not online and binary_path and auto_start and not self._auto_start_attempted:
                self._auto_start_attempted = True
                try:
                    kwargs: Dict[str, Any] = {
                        "stdout": subprocess.DEVNULL,
                        "stderr": subprocess.DEVNULL,
                        "stdin": subprocess.DEVNULL,
                    }
                    if os.name == "nt":
                        kwargs["creationflags"] = 0x08000000 | 0x00000008  # CREATE_NO_WINDOW | DETACHED_PROCESS
                    else:
                        kwargs["start_new_session"] = True
                    subprocess.Popen([binary_path, "serve"], **kwargs)
                    for _ in range(6):
                        await asyncio.sleep(0.4)
                        online, live_models, warm_names = await _probe_daemon()
                        if online:
                            auto_started = True
                            break
                except Exception:
                    pass

            # Build model list from live API or disk manifest fallback
            if not live_models and disk_models:
                synthetic_raw = [{"name": n, "details": {}} for n in disk_models]
            else:
                synthetic_raw = live_models

            ranked_info = self.rank_ollama_models(synthetic_raw, warm_names)
            ranked_chat = ranked_info["ranked_chat"]

            # Determine active model considering manual override
            primary_model = ranked_info["primary_model"]
            if self.ollama_mode != "auto_efficient" and any(m["name"] == self.ollama_mode for m in ranked_chat):
                selected_model = self.ollama_mode
            else:
                selected_model = primary_model

            ollama_prov = self.providers["ollama"]
            if online and ranked_chat:
                ollama_prov.authenticated = True
                ollama_prov.enabled = self.ollama_enabled
                ollama_prov.selected_model = selected_model
                ollama_prov.available_models = [m["name"] for m in ranked_chat]
                ollama_prov.last_check_note = f"Auto-connected ({len(ranked_chat)} local models)"
                status_label = f"Connected • {len(ranked_chat)} model(s) ready ({selected_model})"
            elif binary_path and not online:
                ollama_prov.authenticated = False
                ollama_prov.enabled = False
                ollama_prov.last_check_note = "Installed in system files, daemon offline"
                status_label = "Installed on system (daemon offline)"
            elif online and not ranked_chat:
                ollama_prov.authenticated = False
                ollama_prov.enabled = False
                ollama_prov.last_check_note = "Daemon online, 0 local chat models pulled"
                status_label = "Daemon online (0 models pulled — add API key or pull a model)"
            else:
                ollama_prov.authenticated = False
                ollama_prov.enabled = False
                ollama_prov.last_check_note = "Ollama not found in system paths"
                status_label = "Not installed on system (use Cloud APIs below)"

            self.ollama_state.update({
                "installed": bool(binary_path) or online or bool(manifest_dirs),
                "binary_path": binary_path,
                "daemon_online": online,
                "auto_started": auto_started or self.ollama_state.get("auto_started", False),
                "manifest_dirs": manifest_dirs,
                "disk_models": disk_models,
                "live_models": [m.get("name") for m in live_models if m.get("name")],
                "ranked_models": ranked_chat,
                "embedding_models": ranked_info["embedding_models"],
                "primary_model": selected_model,
                "fast_model": ranked_info["fast_model"],
                "status_label": status_label,
            })
            return self.ollama_state

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Cloud API Key Authentication & Live Verification
    # ─────────────────────────────────────────────────────────────────────────

    async def authenticate_provider(
        self,
        provider_id: str,
        api_key: str,
        selected_model: Optional[str] = None,
        custom_base_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Verifies a Cloud API key live, persists it safely to .env, and activates it."""
        if provider_id not in CLOUD_PROVIDER_SPECS:
            return {"ok": False, "error": f"Unknown provider: {provider_id}"}

        spec = CLOUD_PROVIDER_SPECS[provider_id]
        clean_key = (api_key or "").strip()
        if not clean_key:
            return {"ok": False, "error": "API key cannot be empty"}

        st = self.providers[provider_id]
        base_url = (custom_base_url or st.custom_base_url or spec.base_url).rstrip("/")

        try:
            if spec.kind == "gemini":
                url = f"{base_url}/models?key={clean_key}"
                status, data, raw = await _http_request("GET", url, timeout=10.0)
                if status == 200:
                    live_models = [
                        m.get("name", "").replace("models/", "")
                        for m in (data.get("models") or [])
                        if "generateContent" in (m.get("supportedGenerationMethods") or [])
                    ]
                    merged = list(dict.fromkeys([m for m in spec.curated_models if m in live_models] + live_models + spec.curated_models))
                else:
                    err_msg = ((data.get("error") or {}).get("message")) or f"HTTP {status}"
                    return {"ok": False, "error": f"Gemini auth failed: {err_msg}"}
            else:
                headers = {"Authorization": f"Bearer {clean_key}"}
                status, data, raw = await _http_request("GET", f"{base_url}/models", headers=headers, timeout=10.0)
                if status == 200:
                    live_ids = [m.get("id") for m in (data.get("data") or []) if m.get("id")]
                    if provider_id == "openrouter":
                        merged = list(dict.fromkeys(spec.curated_models + live_ids[:25]))
                    else:
                        merged = list(dict.fromkeys([m for m in spec.curated_models if not live_ids or m in live_ids] + live_ids[:20] + spec.curated_models))
                elif status in (401, 403):
                    err_msg = ((data.get("error") or {}).get("message")) or f"Invalid API key (HTTP {status})"
                    return {"ok": False, "error": err_msg}
                else:
                    err_msg = ((data.get("error") or {}).get("message")) or f"Provider returned HTTP {status}"
                    return {"ok": False, "error": err_msg}
        except Exception as e:
            return {"ok": False, "error": f"Network verification error: {str(e)}"}

        # Auth passed — save key securely to .env & update runtime state
        _upsert_env_var(spec.env_var, clean_key)
        st.authenticated = True
        st.enabled = True
        st.cooldown_until = 0.0
        st.last_error = ""
        st.available_models = merged[:25]
        if selected_model and selected_model in st.available_models:
            st.selected_model = selected_model
        elif not st.selected_model:
            st.selected_model = spec.default_model
        if custom_base_url:
            st.custom_base_url = custom_base_url.rstrip("/")
        st.last_check_note = f"Authenticated & active ({st.selected_model})"
        self._save_preferences()

        return {
            "ok": True,
            "provider_id": provider_id,
            "selected_model": st.selected_model,
            "available_models": st.available_models,
            "masked_key": mask_api_key(clean_key),
        }

    def remove_provider(self, provider_id: str) -> Dict[str, Any]:
        if provider_id not in CLOUD_PROVIDER_SPECS:
            return {"ok": False, "error": "Invalid provider ID"}
        spec = CLOUD_PROVIDER_SPECS[provider_id]
        _remove_env_var(spec.env_var)
        st = self.providers[provider_id]
        st.authenticated = False
        st.enabled = False
        st.last_check_note = "Key removed"
        st.last_error = ""
        self._save_preferences()
        return {"ok": True}

    def configure_provider(self, provider_id: str, enabled: Optional[bool] = None, selected_model: Optional[str] = None) -> Dict[str, Any]:
        if provider_id == "ollama":
            if enabled is not None:
                self.ollama_enabled = bool(enabled)
                self.providers["ollama"].enabled = bool(enabled) and self.providers["ollama"].authenticated
            if selected_model:
                self.ollama_mode = selected_model
                if selected_model == "auto_efficient":
                    self.providers["ollama"].selected_model = self.ollama_state.get("primary_model", "")
                else:
                    self.providers["ollama"].selected_model = selected_model
                    self.ollama_state["primary_model"] = selected_model
            self._save_preferences()
            return {"ok": True}

        if provider_id not in self.providers:
            return {"ok": False, "error": "Unknown provider"}
        st = self.providers[provider_id]
        if enabled is not None:
            st.enabled = bool(enabled) and st.authenticated
        if selected_model:
            st.selected_model = selected_model
        self._save_preferences()
        return {"ok": True}

    def set_strategy(self, strategy: str) -> Dict[str, Any]:
        if strategy not in ("balanced", "local_first", "cloud_first"):
            return {"ok": False, "error": "Invalid strategy. Choose balanced, local_first, or cloud_first."}
        self.strategy = strategy
        self._save_preferences()
        return {"ok": True, "strategy": self.strategy}

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Smart Manager Workload Balancer & Execution Engine
    # ─────────────────────────────────────────────────────────────────────────

    def active_pool_ids(self) -> List[str]:
        now = time.time()
        return [
            pid for pid, st in self.providers.items()
            if st.enabled and st.authenticated and st.selected_model and st.cooldown_until <= now
        ]

    def has_active_engine(self) -> bool:
        return len(self.active_pool_ids()) > 0

    def _score_candidate(self, pid: str, task_type: str, total_reqs_pool: int) -> Tuple[float, str]:
        st = self.providers[pid]
        base = 50.0
        reason = "balanced"

        if pid == "ollama":
            # Fast single-node concurrency check: avoid queueing behind busy Ollama if cloud APIs are idle
            if self.strategy == "local_first":
                base += 45.0 if st.in_flight < 2 else -25.0
                reason = "local_first preference"
            elif self.strategy == "cloud_first":
                base -= 25.0
                reason = "cloud backup"
            else:
                base += 14.0 if st.in_flight == 0 else -30.0
                reason = "local zero-cost compute"
        else:
            spec = CLOUD_PROVIDER_SPECS[pid]
            if task_type == "fast_analysis":
                base += spec.speed_score * 0.28
                reason = "high-speed parallel worker"
            elif task_type in ("long_synthesis", "reasoning"):
                base += (spec.reasoning_score * 0.20) + (spec.long_context_score * 0.14)
                reason = "high-context reasoning fit"
            else:
                base += spec.speed_score * 0.18 + spec.reasoning_score * 0.12

            if self.strategy == "cloud_first":
                base += 20.0
            elif self.strategy == "local_first":
                base -= 10.0  # Ready overflow/failover if Ollama is busy

        # Active load balancing penalties (critical when multiple APIs + Ollama run concurrently)
        load_penalty = st.in_flight * 34.0
        fairness_share = (st.total_requests / max(total_reqs_pool, 1)) if total_reqs_pool >= 2 else 0.0
        fairness_penalty = fairness_share * 26.0
        latency_penalty = min(15.0, (st.ewma_latency_ms / 1000.0) * 2.5) if st.ewma_latency_ms > 0 else 0.0

        score = base - load_penalty - fairness_penalty - latency_penalty
        return score, reason

    def _choose_ollama_model_for_task(self, task_type: str) -> str:
        """Uses primary efficient model for synthesis/reasoning and optional fast companion for worker subtasks."""
        if self.ollama_mode != "auto_efficient" and self.ollama_mode:
            return self.ollama_mode
        primary = self.ollama_state.get("primary_model") or self.providers["ollama"].selected_model
        fast = self.ollama_state.get("fast_model") or primary
        if task_type == "fast_analysis" and fast:
            return fast
        return primary

    def _ordered_candidates(self, task_type: str) -> List[Tuple[str, str]]:
        now = time.time()
        candidates = [
            pid for pid, st in self.providers.items()
            if st.enabled and st.authenticated and st.selected_model and st.cooldown_until <= now
        ]
        if not candidates:
            # Even if all healthy nodes are in cooldown, try any configured enabled provider as last resort
            candidates = [
                pid for pid, st in self.providers.items()
                if st.enabled and st.authenticated and st.selected_model
            ]
        total_reqs = sum(self.providers[pid].total_requests for pid in candidates)
        scored = []
        for pid in candidates:
            sc, reason = self._score_candidate(pid, task_type, total_reqs)
            scored.append((sc, pid, reason))
        scored.sort(reverse=True)
        return [(pid, reason) for _, pid, reason in scored]

    async def _invoke_single(
        self,
        pid: str,
        model: str,
        prompt: str,
        system_prompt: str,
        max_tokens: int,
        temperature: float,
        json_mode: bool,
    ) -> Tuple[bool, str, str]:
        """Dispatches normalized prompt to Google Gemini, OpenAI-compat, or Ollama REST endpoints."""
        if pid == "ollama":
            host = self.ollama_state.get("host_url", "http://127.0.0.1:11434")
            body: Dict[str, Any] = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            }
            if json_mode:
                body["format"] = "json"
            status, data, raw = await _http_request("POST", f"{host}/api/chat", json_body=body, timeout=75.0)
            if status == 200:
                text = ((data.get("message") or {}).get("content") or "").strip()
                return (True, text, "") if text else (False, "", "Empty Ollama response")
            return False, "", f"Ollama HTTP {status}: {raw[:180]}"

        spec = CLOUD_PROVIDER_SPECS[pid]
        api_key = os.environ.get(spec.env_var, "").strip()
        if not api_key:
            return False, "", f"Missing {spec.env_var}"

        st = self.providers[pid]
        base_url = (st.custom_base_url or spec.base_url).rstrip("/")

        if spec.kind == "gemini":
            url = f"{base_url}/models/{model}:generateContent?key={api_key}"
            gen_cfg: Dict[str, Any] = {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            }
            if json_mode:
                gen_cfg["responseMimeType"] = "application/json"
            body = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": gen_cfg,
            }
            status, data, raw = await _http_request("POST", url, json_body=body, timeout=45.0)
            if status == 200:
                cands = data.get("candidates") or []
                if cands:
                    parts = ((cands[0].get("content") or {}).get("parts")) or []
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return True, text, ""
                return False, "", "Empty Gemini candidate"
            err = ((data.get("error") or {}).get("message")) or raw[:180]
            return False, "", f"HTTP {status}: {err}"

        # OpenAI-compatible: Groq, OpenAI, OpenRouter
        headers = {"Authorization": f"Bearer {api_key}"}
        if pid == "openrouter":
            headers["HTTP-Referer"] = "http://127.0.0.1:8000"
            headers["X-Title"] = "Munder Difflin Research Hive"

        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode and pid in ("openai", "groq"):
            body["response_format"] = {"type": "json_object"}

        status, data, raw = await _http_request("POST", f"{base_url}/chat/completions", headers=headers, json_body=body, timeout=45.0)
        if status == 200:
            choices = data.get("choices") or []
            if choices:
                text = ((choices[0].get("message") or {}).get("content") or "").strip()
                if text:
                    return True, text, ""
            return False, "", "Empty completion choice"
        err = ((data.get("error") or {}).get("message")) or raw[:180]
        return False, "", f"HTTP {status}: {err}"

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a rigorous scientific research analyst and systems architect.",
        agent_id: str = "The_Boss",
        task_type: str = "reasoning",
        max_tokens: int = 1600,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> Dict[str, Any]:
        """Executes a prompt via Smart Manager with concurrency control, load balancing, and automatic failover."""
        ordered = self._ordered_candidates(task_type)
        if not ordered:
            return {
                "ok": False,
                "text": "",
                "provider": "none",
                "model": "deterministic-fallback",
                "latency_ms": 0.0,
                "error": "No active Ollama models or Cloud APIs configured",
            }

        errors: List[str] = []
        for attempt_idx, (pid, reason) in enumerate(ordered):
            st = self.providers[pid]
            model = self._choose_ollama_model_for_task(task_type) if pid == "ollama" else st.selected_model
            sem = self._semaphores.get(pid, asyncio.Semaphore(2))

            t0 = time.perf_counter()
            async with sem:
                st.in_flight += 1
                st.total_requests += 1
                st.last_agent = agent_id
                try:
                    ok, text, err = await self._invoke_single(
                        pid=pid,
                        model=model,
                        prompt=prompt,
                        system_prompt=system_prompt,
                        max_tokens=max_tokens,
                        temperature=temperature,
                        json_mode=json_mode,
                    )
                    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                    if ok:
                        st.success_count += 1
                        st.last_error = ""
                        st.ewma_latency_ms = round(
                            elapsed_ms if st.ewma_latency_ms == 0 else (0.7 * st.ewma_latency_ms + 0.3 * elapsed_ms),
                            1,
                        )
                        self._record_dispatch(agent_id, pid, model, task_type, elapsed_ms, reason, attempt_idx > 0)
                        return {
                            "ok": True,
                            "text": text,
                            "provider": pid,
                            "model": model,
                            "latency_ms": elapsed_ms,
                            "fallback_used": attempt_idx > 0,
                            "routing_note": f"{pid}:{model} ({reason}, {elapsed_ms}ms)",
                        }
                    else:
                        st.failure_count += 1
                        st.last_error = err
                        cooldown_secs = 30.0 if "429" in err or "rate" in err.lower() else 12.0
                        st.cooldown_until = time.time() + cooldown_secs
                        errors.append(f"{pid}: {err}")
                except Exception as exc:
                    st.failure_count += 1
                    st.last_error = str(exc)
                    st.cooldown_until = time.time() + 12.0
                    errors.append(f"{pid}: {exc}")
                finally:
                    st.in_flight = max(0, st.in_flight - 1)

        return {
            "ok": False,
            "text": "",
            "provider": "none",
            "model": "deterministic-fallback",
            "latency_ms": 0.0,
            "error": "; ".join(errors),
        }

    async def generate_json(
        self,
        prompt: str,
        system_prompt: str = "Return strictly valid JSON only.",
        agent_id: str = "The_Boss",
        task_type: str = "fast_analysis",
        max_tokens: int = 1200,
    ) -> Tuple[Optional[Any], Dict[str, Any]]:
        res = await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            agent_id=agent_id,
            task_type=task_type,
            max_tokens=max_tokens,
            temperature=0.2,
            json_mode=True,
        )
        if not res["ok"]:
            return None, res

        raw = res["text"].strip()
        # Strip markdown fences if model wrapped output in ```json ... ```
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"\s*```$", "", raw).strip()

        try:
            return json.loads(raw), res
        except Exception:
            # Attempt substring extraction for outermost { ... } or [ ... ]
            m_obj = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", raw)
            if m_obj:
                try:
                    return json.loads(m_obj.group(1)), res
                except Exception:
                    pass
        return None, res

    def _record_dispatch(
        self,
        agent_id: str,
        provider: str,
        model: str,
        task_type: str,
        latency_ms: float,
        reason: str,
        failover: bool,
    ):
        self._dispatch_log.append({
            "agent_id": agent_id,
            "provider": provider,
            "model": model,
            "task_type": task_type,
            "latency_ms": latency_ms,
            "reason": reason,
            "failover": failover,
            "timestamp": round(time.time(), 2),
        })
        if len(self._dispatch_log) > 40:
            self._dispatch_log = self._dispatch_log[-40:]

    def get_status(self) -> Dict[str, Any]:
        """Returns sanitized live status of Ollama, Cloud APIs (masked keys), and Smart Manager stats."""
        now = time.time()
        cloud_list = []
        for pid, spec in CLOUD_PROVIDER_SPECS.items():
            st = self.providers[pid]
            raw_key = os.environ.get(spec.env_var, "").strip()
            in_cooldown = st.cooldown_until > now
            cloud_list.append({
                "id": pid,
                "display_name": spec.display_name,
                "env_var": spec.env_var,
                "signup_url": spec.signup_url,
                "configured": bool(raw_key),
                "authenticated": st.authenticated,
                "enabled": st.enabled,
                "masked_key": mask_api_key(raw_key),
                "selected_model": st.selected_model or spec.default_model,
                "available_models": st.available_models,
                "in_flight": st.in_flight,
                "total_requests": st.total_requests,
                "success_count": st.success_count,
                "failure_count": st.failure_count,
                "ewma_latency_ms": st.ewma_latency_ms,
                "cooldown_remaining_s": round(max(0.0, st.cooldown_until - now), 1),
                "in_cooldown": in_cooldown,
                "last_check_note": st.last_check_note,
                "last_error": st.last_error,
                "last_agent": st.last_agent,
            })

        oll_st = self.providers["ollama"]
        active_ids = self.active_pool_ids()

        return {
            "system_ram_gb": self.sys_ram_gb,
            "strategy": self.strategy,
            "has_active_engine": len(active_ids) > 0,
            "active_pool": active_ids,
            "load_balancing_active": len(active_ids) > 1 or (
                "ollama" in active_ids and self.ollama_state.get("fast_model") != self.ollama_state.get("primary_model")
            ),
            "ollama": {
                **self.ollama_state,
                "enabled": self.ollama_enabled and oll_st.authenticated,
                "user_enabled_pref": self.ollama_enabled,
                "mode": self.ollama_mode,
                "in_flight": oll_st.in_flight,
                "total_requests": oll_st.total_requests,
                "success_count": oll_st.success_count,
                "failure_count": oll_st.failure_count,
                "ewma_latency_ms": oll_st.ewma_latency_ms,
                "last_agent": oll_st.last_agent,
            },
            "cloud_providers": cloud_list,
            "recent_dispatches": list(reversed(self._dispatch_log[-15:])),
        }


llm_manager = SmartLLMManager()
