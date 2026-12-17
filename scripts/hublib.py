"""Shared helpers for the hub scripts. Standard library only."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFESSORS = ROOT / "professors"
REGIONS = ROOT / "pipeline" / "regions"
sys.path.insert(0, str(ROOT / "pipeline"))
import prompts  # noqa: E402  (pipeline/prompts.py, standard library only)

REPO = "mahbubhimel/cs-phd-professor-search"
SITE_URL = "https://mahbubhimel.github.io/cs-phd-professor-search/"

# Folder name -> (display name, flag). The folder name matches pipeline/regions/<name>.
COUNTRIES = {
    "usa": ("United States", "🇺🇸"),
    "canada": ("Canada", "🇨🇦"),
    "australia": ("Australia", "🇦🇺"),
    "new-zealand": ("New Zealand", "🇳🇿"),
    "finland": ("Finland", "🇫🇮"),
    "uae": ("United Arab Emirates", "🇦🇪"),
}

# slug -> (title, pattern matched against a professor's research focus)
TOPICS = {
    "llm": ("Large language models", r"large language|\bllms?\b|foundation model|(?<!vision[- ])language model|\brag\b|prompt|rlhf|instruction tuning|\bgpt"),
    "nlp": ("Natural language processing", r"natural language|\bnlp\b|computational linguistic|text mining|text classif|text analy|summari[sz]|question answering|information extraction|language technolog|named entity|parsing|semantics"),
    "vision-language": ("Vision-language and multimodal", r"vision[- ]?(and[- ]|\+ ?)?language|\bvlms?\b|multi-?modal|captioning|\bvqa\b|visual question|\bclip\b|video[- ]text"),
    "computer-vision": ("Computer vision and video", r"computer vision|image|visual|video|\b3d\b|point cloud|object detection|\bocr\b"),
    "generative-ai": ("Generative AI", r"generative|diffusion|text-to-image|deepfake|\bgans?\b|image generation"),
    "machine-learning": ("Machine learning and deep learning", r"machine learning|deep learning|reinforcement learning|representation learning|neural network|\bgnns?\b|optimi[sz]ation|federated"),
    "agents-dialogue": ("AI agents and dialogue", r"\bagents?\b|agentic|multi-agent|dialog|conversation|chatbot|tool use"),
    "safety-fairness": ("Safety, fairness and interpretability", r"safety|fairness|\bbias|trustworth|interpretab|explainab|explainable|adversarial|red-?team|hallucinat|responsible|ethic|alignment|\bxai\b"),
    "health-medical": ("Medical and health AI", r"medical|clinical|health|biomedical|bionlp|bioinformatic|radiolog|\behrs?\b|medicine"),
    "code-software": ("Code generation and software engineering", r"\bcode\b|software engineering|program synthesis|program repair|\bbug|programming"),
    "retrieval-knowledge": ("Information retrieval and knowledge graphs", r"information retrieval|retrieval|knowledge graph|knowledge base|recommend|semantic web|\bsearch\b"),
    "robotics": ("Robotics and embodied AI", r"robot|embodied|autonomous (driving|vehicle)|vision-language-action"),
    "speech-audio": ("Speech and audio", r"speech|audio|spoken|speaker|\basr\b|music"),
    "multilingual": ("Multilingual and low-resource languages", r"multi-?lingual|cross-?lingual|low-resource|machine translation|code-switching|indigenous|arabic|te reo"),
    "affective-sentiment": ("Sentiment and affective computing", r"sentiment|emotion|affective|opinion mining|mental health"),
    "education": ("AI for education", r"education|tutoring|learning analytics|essay scoring|pedagog"),
    "security-privacy": ("Security and privacy", r"security|privacy|malware|phishing|misinformation|disinformation|fake news"),
    "legal-finance-science": ("Legal, financial and scientific NLP", r"legal|\blaw\b|financ|scientific|scholarly|materials science|chemistry"),
}
_TOPIC_RE = {slug: re.compile(pattern, re.I) for slug, (_, pattern) in TOPICS.items()}

WEBMAIL_RE = re.compile(r"@(gmail|googlemail|yahoo|hotmail|outlook|live|icloud|me|aol|proton|protonmail|qq|163|126|foxmail)\.[a-z.]+$", re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# Shapes of credentials that must never be committed.
SECRET_RE = re.compile(
    r"AIza[0-9A-Za-z_\-]{35}|\bsk-[A-Za-z0-9_\-]{32,}|\bgh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50,}"
    r"|\bAKIA[0-9A-Z]{16}\b|\bxox[abp]-[0-9A-Za-z\-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)

# Notes that a reader should see before writing to someone.
HEADS_UP_RE = re.compile(
    r"\bon leave\b|\bsabbatical|\bretired?\b|\bemerit|no longer (being )?(current|taking|accepting|at )|not (currently )?(taking|accepting|recruiting)"
    r"|\bmoved to\b|\bdeparted\b|\bincoming\b|adjunct|visiting|verify supervision", re.I)


def slugify(name: str) -> str:
    """'Université de Montréal' -> 'universite-de-montreal'"""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower().replace("'", "").replace("’", "")).strip("-")


def topics_for(professor: dict) -> list[str]:
    text = professor.get("research_focus") or ""
    return [slug for slug, rx in _TOPIC_RE.items() if rx.search(text)]


def needs_heads_up(professor: dict) -> bool:
    return professor.get("phd_openings") == "not-taking" or bool(HEADS_UP_RE.search(professor.get("notes") or ""))


def load_hub() -> dict[str, list[dict]]:
    """{country: [university, ...]}, in rank order where ranks exist, otherwise A to Z."""
    hub: dict[str, list[dict]] = {}
    for country in COUNTRIES:
        unis = []
        for path in sorted((PROFESSORS / country).glob("*/faculty.json")):
            uni = json.loads(path.read_text(encoding="utf-8"))
            uni["slug"] = path.parent.name
            unis.append(uni)
        if unis:
            hub[country] = sorted(unis, key=lambda u: (u.get("us_news_cs_rank") or 10**6, u["university"]))
    return hub
