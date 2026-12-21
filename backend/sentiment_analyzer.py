"""
Query Sentiment, Emotional Intent & Core Topic Extractor.
Separates conversational hedging, filler phrasing (e.g. 'Something about ...'), and emotional cues
from the pure research subject so searches, agent briefs, and dossier titles stay clean while the
user's sentiment and intent are transparently clarified before execution.
"""
import re
from typing import Any, Dict, List, Optional

try:
    from backend.llm_manager import llm_manager
except ImportError:
    from llm_manager import llm_manager


_LEADING_WRAPPER_PATTERNS = [
    # Politeness & conversational openers
    re.compile(r"^(?:hey|hi|hello|dear|please|kindly|honestly|basically|actually|seriously|just|well|so)\b[\s,:-]*", re.I),
    # Modal assistant requests
    re.compile(
        r"^(?:can|could|would|will)\s+you\s+(?:please\s+)?"
        r"(?:help\s+me\s+(?:understand|learn|find|research)|tell\s+me|explain(?:\s+to\s+me)?|"
        r"share|give\s+me|search(?:\s+for|\s+about)?|find|talk(?:\s+to\s+me)?\s+about)\b[\s,:-]*",
        re.I,
    ),
    # First-person / chained feeling, desire, or uncertainty openers
    re.compile(
        r"^(?:(?:and|or|but|also|still|yet)\s+)?"
        r"(?:(?:i(?:'m|\s+am|\s+was|\s+feel|\s+really\s+feel)?\s+)?)"
        r"(?:really\s+|very\s+|so\s+|pretty\s+|quite\s+|kind\s+of\s+|kinda\s+|a\s+bit\s+|a\s+little\s+|honestly\s+)?"
        r"(?:want(?:ed)?\s+to\s+know|would\s+like\s+to\s+know|need\s+to\s+know|"
        r"trying\s+to\s+understand|looking\s+(?:for|into)|curious(?:\s+about)?|"
        r"confused(?:\s+about|\s+by|\s+with)?|stuck(?:\s+on|\s+with)?|"
        r"worried(?:\s+about)?|anxious(?:\s+about)?|concerned(?:\s+about)?|"
        r"frustrated(?:\s+about|\s+by|\s+with)?|annoyed(?:\s+by|\s+with)?|"
        r"excited(?:\s+about|\s+for)?|skeptical(?:\s+about|\s+of)?|"
        r"doubtful(?:\s+about)?|unsure(?:\s+about)?|interested\s+in|wondering(?:\s+about)?)\b[\s,:-]*",
        re.I,
    ),
    # Imperative verbs
    re.compile(
        r"^(?:please\s+)?(?:tell\s+me|give\s+me|show\s+me|teach\s+me|"
        r"explain(?:\s+to\s+me)?|describe|summarize|research|investigate|"
        r"search(?:\s+for|\s+about)?|find\s+out|talk(?:\s+to\s+me)?)\b[\s,:-]*",
        re.I,
    ),
    # Vague placeholder nouns + linking prepositions ("Something about Machine Learning", "anything on RAG")
    re.compile(
        r"^(?:some\s+things?|something|anything|everything|stuff|"
        r"some\s+info(?:rmation)?|info(?:rmation)?|details|facts|more|"
        r"basics|overview|thoughts|feelings?|ideas|opinion)"
        r"\s+(?:about|on|regarding|related\s+to|around|of|in|for)\b[\s,:-]*",
        re.I,
    ),
    # Question framing words
    re.compile(r"^(?:what(?:'s|\s+is|\s+are)|why\s+(?:is|are|does|do)|how\s+(?:does|do|is|are))\b[\s,:-]*", re.I),
]

_EVALUATIVE_QUESTION_PATTERN = re.compile(
    r"^(?:is|are|can|does|do)\s+(.+?)\s+"
    r"(?:actually\s+|really\s+|truly\s+)?"
    r"(?:worth\s+it|overhyped|hyped|good|bad|useful|practical|better|worse|"
    r"terrible|broken|useless|dead|dying|safe|dangerous)(?:\s+or\s+[\w\s'-]+)?\?*$",
    re.I,
)

_TRAILING_WRAPPER_PATTERNS = [
    re.compile(
        r"[\s,:-]+(?:please|thanks|thank\s+you|right\s+now|for\s+me|in\s+detail|"
        r"honestly|basically|or\s+not|keeps?\s+breaking|makes?\s+no\s+sense|"
        r"work|works|fail|fails|matter|matters)\s*[.?!]*$",
        re.I,
    ),
    re.compile(
        r"[\s,:-]+is\s+(?:so\s+)?(?:confusing|frustrating|amazing|overhyped|useless|great|hard)\s*[.?!]*$",
        re.I,
    ),
]

_PURE_FILLER_OR_SENTIMENT = {
    "something", "anything", "everything", "nothing", "some", "thing", "things", "stuff",
    "about", "on", "regarding", "for", "of", "in", "to", "with", "me", "my", "i", "im",
    "am", "was", "feel", "feeling", "feelings", "felt", "good", "bad", "nice", "great",
    "fine", "okay", "ok", "happy", "sad", "angry", "confused", "frustrated", "worried",
    "excited", "curious", "skeptical", "unsure", "annoyed", "stuck", "scared", "anxious",
    "tell", "explain", "give", "show", "please", "thanks", "know", "want", "wanted",
    "like", "need", "help", "understand", "info", "information", "details", "today", "now",
    "hi", "hello", "hey", "really", "very", "so", "just", "honestly", "basically",
}

_PRESERVED_CASE_TOKENS = {
    "ai": "AI",
    "ml": "ML",
    "llm": "LLM",
    "llms": "LLMs",
    "nlp": "NLP",
    "rag": "RAG",
    "api": "API",
    "apis": "APIs",
    "sql": "SQL",
    "gpu": "GPU",
    "gpus": "GPUs",
    "cpu": "CPU",
    "cpus": "CPUs",
    "ram": "RAM",
    "tco": "TCO",
    "iot": "IoT",
    "nlu": "NLU",
    "rrf": "RRF",
    "bm25": "BM25",
    "faiss": "FAISS",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "fastapi": "FastAPI",
    "openai": "OpenAI",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "rust": "Rust",
    "python": "Python",
    "java": "Java",
}

_SENTIMENT_LEXICONS = {
    "frustration": {
        "polarity": "negative",
        "label": "Frustrated / Troubleshooting",
        "keywords": (
            "frustrated", "frustrating", "annoyed", "annoying", "stuck", "breaking",
            "broken", "fail", "fails", "failing", "terrible", "hate", "useless",
            "nightmare", "struggling", "painful", "sucks", "buggy", "crash", "crashes",
        ),
        "feeling_template": (
            "You sound frustrated or stuck trying to resolve recurring issues, "
            "and want clear root-cause diagnosis and dependable engineering fixes around {topic}."
        ),
        "lens": "Prioritize failure modes, architectural bottlenecks, debugging steps, and verified mitigations.",
    },
    "confusion": {
        "polarity": "negative",
        "label": "Uncertain / Clarification-Seeking",
        "keywords": (
            "confused", "confusing", "unsure", "lost", "makes no sense", "unclear",
            "complicated", "overwhelmed", "hard to understand", "don't understand",
            "dont understand", "what is", "how does", "why does",
        ),
        "feeling_template": (
            "You feel uncertain about how the core mechanics fit together "
            "and want clear conceptual foundations and intuition for {topic}."
        ),
        "lens": "Lead with intuitive mental models, step-by-step definitions, and concrete examples before dense math.",
    },
    "concern": {
        "polarity": "negative",
        "label": "Concerned / Risk-Focused",
        "keywords": (
            "worried", "anxious", "concerned", "risk", "risks", "dangerous",
            "danger", "safe", "safety", "bias", "hallucinate", "hallucination",
            "fear", "scared", "privacy", "threat",
        ),
        "feeling_template": (
            "You have cautious concerns around safety, reliability, or real-world risks "
            "and want verified safeguards and empirical evidence on {topic}."
        ),
        "lens": "Highlight security/bias risk factors, audit verdicts, reproducibility limits, and risk-mitigation controls.",
    },
    "skepticism": {
        "polarity": "mixed",
        "label": "Skeptical / Evaluative",
        "keywords": (
            "overhyped", "hyped", "worth it", "actually useful", "genuinely",
            "skeptical", "doubtful", "pros and cons", "criticism", "or not",
            "versus", "vs", "really work", "hype",
        ),
        "feeling_template": (
            "You are weighing hype against empirical reality "
            "and want unbiased benchmarks, trade-offs, and contradiction analysis for {topic}."
        ),
        "lens": "Emphasize peer-reviewed benchmarks, empirical contradictions, practical TCO trade-offs, and limitations.",
    },
    "enthusiasm": {
        "polarity": "positive",
        "label": "Enthusiastic / Opportunity-Seeking",
        "keywords": (
            "excited", "love", "amazing", "awesome", "great", "best",
            "breakthrough", "fascinated", "impressed", "advantages", "wonderful", "powerful",
        ),
        "feeling_template": (
            "You are approaching with strong positive curiosity "
            "and want state-of-the-art breakthroughs, capabilities, and balanced real-world trade-offs for {topic}."
        ),
        "lens": "Highlight cutting-edge breakthroughs, high-impact benchmarks, and practical adoption architecture with honest caveats.",
    },
    "exploratory": {
        "polarity": "neutral",
        "label": "Exploratory Curiosity",
        "keywords": (
            "something about", "something", "anything about", "tell me", "curious",
            "wondering", "wanted to know", "want to know", "overview", "basics",
            "intro", "introduction", "learn", "about",
        ),
        "feeling_template": (
            "You are expressing open-ended exploratory curiosity ('something about ...') "
            "— separating the conversational framing so search and output focus purely on {topic}."
        ),
        "lens": "Provide a structured, authoritative entry-to-advanced survey covering theory, tools, and verified benchmarks.",
    },
}


def _smart_title_case(topic: str) -> str:
    """Normalizes casing when extracted topics lost capitalization while preserving technical acronyms."""
    words = topic.split()
    if not words:
        return ""
    minor_words = {"and", "or", "for", "of", "in", "on", "to", "with", "vs", "via"}
    needs_case_fix = topic.islower() or (len(words[0]) > 1 and words[0][0].islower())
    formatted: List[str] = []
    for idx, w in enumerate(words):
        low = w.lower()
        if low in _PRESERVED_CASE_TOKENS:
            formatted.append(_PRESERVED_CASE_TOKENS[low])
        elif needs_case_fix:
            if idx > 0 and low in minor_words:
                formatted.append(low)
            else:
                formatted.append(w[0].upper() + w[1:])
        else:
            formatted.append(w)
    return " ".join(formatted)


def strip_conversational_wrappers(raw_query: str) -> Dict[str, Any]:
    """Deterministically strips conversational hedges and sentiment wrappers to isolate core topic."""
    original = (raw_query or "").strip()
    if not original:
        return {"clean_topic": "", "removed_phrases": [], "had_wrappers": False}

    working = original.strip(" \t\r\n?!.,;:\"'")
    removed: List[str] = []

    eval_match = _EVALUATIVE_QUESTION_PATTERN.match(working)
    if eval_match:
        inner = eval_match.group(1).strip()
        if inner and inner.lower() != working.lower():
            removed.append("evaluative question framing")
            working = inner

    for _ in range(6):
        before = working
        for pat in _LEADING_WRAPPER_PATTERNS:
            m = pat.match(working)
            if m:
                frag = m.group(0).strip(" ,:-")
                if frag:
                    removed.append(frag)
                working = working[m.end():].strip()
        for pat in _TRAILING_WRAPPER_PATTERNS:
            m = pat.search(working)
            if m:
                frag = m.group(0).strip(" ,:-?.!")
                if frag:
                    removed.append(frag)
                working = working[:m.start()].strip()
        if working == before:
            break

    # Remove bare leading preposition left over after wrapper stripping (e.g., "about Machine Learning")
    if removed:
        prep_match = re.match(r"^(?:about|on|regarding|for|into|around)\s+", working, re.I)
        if prep_match:
            removed.append(prep_match.group(0).strip())
            working = working[prep_match.end():].strip()

    working = working.strip(" \t\r\n?!.,;:\"'")
    tokens = re.findall(r"[A-Za-z0-9_+#.-]+", working)
    non_filler = [t for t in tokens if t.lower() not in _PURE_FILLER_OR_SENTIMENT]

    if not non_filler:
        return {
            "clean_topic": "",
            "removed_phrases": removed or ([original] if original else []),
            "had_wrappers": True,
            "has_valid_subject": False,
        }

    # Trim pure-sentiment leading/trailing adjectives/nouns if filler left attached
    while len(tokens) > 1 and tokens[0].lower() in _PURE_FILLER_OR_SENTIMENT:
        removed.append(tokens.pop(0))
    while len(tokens) > 1 and tokens[-1].lower() in _PURE_FILLER_OR_SENTIMENT:
        removed.append(tokens.pop())

    cleaned = _smart_title_case(" ".join(tokens))
    return {
        "clean_topic": cleaned,
        "removed_phrases": list(dict.fromkeys(removed)),
        "had_wrappers": len(removed) > 0 or cleaned.lower() != original.lower(),
        "has_valid_subject": bool(cleaned),
    }


def analyze_query_sentiment(raw_query: str) -> Dict[str, Any]:
    """
    Deterministic sentiment, emotion, intent, and topic extraction analysis.
    Guarantees that wrapper words ('something about', 'confused about') never leak into clean_topic.
    """
    original = (raw_query or "").strip()
    lowered = original.lower()
    stripped = strip_conversational_wrappers(original)
    clean_topic = stripped["clean_topic"]
    has_valid_subject = stripped["has_valid_subject"]
    removed_phrases = stripped["removed_phrases"]

    matched_scores: Dict[str, int] = {}
    detected_cues: List[str] = list(removed_phrases)

    for emotion, cfg in _SENTIMENT_LEXICONS.items():
        hits = 0
        for kw in cfg["keywords"]:
            if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", lowered):
                hits += 2 if " " in kw else 1
                if kw not in detected_cues:
                    detected_cues.append(kw)
        if hits > 0:
            matched_scores[emotion] = hits

    # Select strongest primary emotion (prefer concrete affective states over broad exploratory)
    priority_order = ("frustration", "confusion", "concern", "skepticism", "enthusiasm", "exploratory")
    primary_emotion = "analytical"
    if matched_scores:
        best_score = max(matched_scores.values())
        for candidate in priority_order:
            if matched_scores.get(candidate) == best_score and candidate != "exploratory":
                primary_emotion = candidate
                break
        if primary_emotion == "analytical" and matched_scores.get("exploratory", 0) > 0:
            primary_emotion = "exploratory"

    if primary_emotion == "analytical" and stripped["had_wrappers"]:
        primary_emotion = "exploratory"

    if primary_emotion in _SENTIMENT_LEXICONS:
        cfg = _SENTIMENT_LEXICONS[primary_emotion]
        polarity = cfg["polarity"]
        sentiment_label = cfg["label"]
        lens = cfg["lens"]
        if has_valid_subject:
            clarified_feeling = cfg["feeling_template"].format(topic=clean_topic)
        else:
            clarified_feeling = (
                f"You expressed {cfg['label'].lower()}, but no concrete research subject was specified yet. "
                "Please enter the topic you want investigated."
            )
        confidence = min(0.96, round(0.76 + 0.05 * len(detected_cues), 2))
    else:
        polarity = "neutral"
        sentiment_label = "Analytical / Direct Inquiry"
        lens = "Standard comprehensive multi-platform academic and engineering investigation."
        clarified_feeling = (
            f"Direct technical inquiry targeting '{clean_topic}' with no emotional bias or conversational hedging."
            if has_valid_subject
            else "No clear technical subject detected in the prompt."
        )
        confidence = 0.88 if has_valid_subject else 0.7

    # Also treat explicit '?' on multi-word conversational phrases as pausing if sentiment wasn't purely neutral topic
    needs_confirmation = (
        not has_valid_subject
        or stripped["had_wrappers"]
        or primary_emotion != "analytical"
    )

    return {
        "raw_query": original,
        "clean_topic": clean_topic,
        "has_valid_subject": has_valid_subject,
        "sentiment_label": sentiment_label,
        "polarity": polarity,
        "primary_emotion": primary_emotion,
        "confidence": confidence,
        "cues": detected_cues[:8],
        "removed_phrases": removed_phrases,
        "clarified_feeling": clarified_feeling,
        "research_lens": lens,
        "needs_confirmation": needs_confirmation,
        "source": "deterministic_lexicon",
    }


async def analyze_query_sentiment_async(raw_query: str) -> Dict[str, Any]:
    """
    Runs deterministic sentiment/topic extraction first, then refines clarified_feeling & clean_topic
    with SmartLLMManager if an AI engine is active and conversational/emotional cues were present.
    """
    baseline = analyze_query_sentiment(raw_query)
    if not llm_manager.has_active_engine():
        return baseline

    # Only spend an LLM call if the prompt has wrappers, sentiment, or >= 4 words
    if not baseline["needs_confirmation"] and len(raw_query.split()) < 4:
        return baseline

    prompt = (
        f'Analyze this user research prompt for sentiment, emotional intent, and core technical subject:\n'
        f'Raw Prompt: "{raw_query}"\n\n'
        'Rules:\n'
        '1. "clean_topic": Extract ONLY the core technical/research subject (e.g. "Something about Machine Learning" -> "Machine Learning"). '
        'NEVER include filler words like "something", "anything", "tell me", "confused", or emotion words inside "clean_topic". Return "" if NO subject exists.\n'
        '2. "sentiment_label": Concise label of the user\'s feeling/stance (e.g. "Exploratory Curiosity", "Frustrated / Troubleshooting", "Uncertain / Clarification-Seeking", "Skeptical / Evaluative", "Enthusiastic / Opportunity-Seeking", "Analytical / Direct Inquiry").\n'
        '3. "polarity": One of "positive", "negative", "mixed", "neutral".\n'
        '4. "clarified_feeling": 1-2 clear sentences explaining the user\'s feeling/goal and confirming that conversational filler was removed.\n'
        '5. "research_lens": 1 concise sentence on what evidence angle should be emphasized.\n'
        'Return strictly valid JSON with those 5 keys.'
    )

    parsed, meta = await llm_manager.generate_json(
        prompt=prompt,
        system_prompt="You are a precise NLP Sentiment & Query Intent Analyzer. Output strictly valid JSON.",
        agent_id="The_Boss",
        task_type="fast_analysis",
        max_tokens=320,
        temperature=0.1,
    )

    if not isinstance(parsed, dict) or not meta.get("ok"):
        return baseline

    llm_topic = str(parsed.get("clean_topic") or "").strip()
    if llm_topic:
        # Guardrail: always pass LLM output back through wrapper stripper so filler cannot leak back in
        recleaned = strip_conversational_wrappers(llm_topic)
        if recleaned["has_valid_subject"] and recleaned["clean_topic"]:
            baseline["clean_topic"] = recleaned["clean_topic"]
            baseline["has_valid_subject"] = True

    if parsed.get("polarity") in ("positive", "negative", "mixed", "neutral"):
        baseline["polarity"] = parsed["polarity"]
    if isinstance(parsed.get("sentiment_label"), str) and len(parsed["sentiment_label"].strip()) > 3:
        baseline["sentiment_label"] = parsed["sentiment_label"].strip()[:80]
    if isinstance(parsed.get("clarified_feeling"), str) and len(parsed["clarified_feeling"].strip()) > 10:
        baseline["clarified_feeling"] = parsed["clarified_feeling"].strip()[:360]
    if isinstance(parsed.get("research_lens"), str) and len(parsed["research_lens"].strip()) > 10:
        baseline["research_lens"] = parsed["research_lens"].strip()[:240]

    baseline["needs_confirmation"] = (
        not baseline["has_valid_subject"]
        or baseline["clean_topic"].lower() != baseline["raw_query"].lower()
        or baseline["primary_emotion"] != "analytical"
        or baseline["polarity"] != "neutral"
    )
    baseline["source"] = f"llm_refined ({meta.get('provider')}:{meta.get('model')})"
    return baseline
