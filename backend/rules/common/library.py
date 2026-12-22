"""[EN] Versioned rule library; each language has its own patterns, never translations of one another.
[PT] Biblioteca de regras versionada; cada idioma tem padrões próprios, nunca traduções do outro."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent

VERSION = "2026.12.1"
# id: (name, severity, scope, repetition_only)
META = {
    "C01": ("Exaggerated significance", "high", "words", False),
    "C03": ("Superficial analysis", "high", "paragraph", False),
    "C04": ("Vague associations", "high", "words", False),
    "C06": ("Unsupported generalizations", "high", "words", False),
    "C08": ("Repetitive argument structure", "high", "paragraph", True),
    "L01": ("Concentrated AI-associated vocabulary", "high", "words", True),
    "L02": ("Avoidance of copulatives", "medium", "sentence", False),
    "L03": ("Negative parallelism", "medium", "sentence", False),
    "L04": ("Repetitive rule of three", "medium", "sentence", True),
    "L05": ("Formulaic transitions", "medium", "words", False),
    "L06": ("Excessive participial explanations", "medium", "sentence", True),
    "L10": ("Repetitive sentence openings", "medium", "sentence", True),
}
FOLDERS = {"en": "english", "pt-BR": "portuguese"}
PATTERNS = {lang: {rule: cfg["pattern"] for rule, cfg in json.loads((ROOT / folder / "rules.json").read_text("utf-8")).items() if cfg["pattern"]}
            for lang, folder in FOLDERS.items()}
EXPLAIN = {
    "en": "{name}: detectors often read this as formulaic. It is not evidence of AI authorship; keep it if it is how you write.",
    "pt-BR": "{name}: detectores costumam ler isso como fórmula. Não prova autoria por IA; mantenha se é assim que você escreve.",
}
QUALIFIERS = {
    "en": re.compile(r"\b(may|might|likely|perhaps|possibly|I think)\b", re.I),
    "pt-BR": re.compile(r"\b(pode|talvez|provavelmente|possivelmente|acho que)\b", re.I),
}
# Expected matches per sentence, paragraph or 100 words when no personal sample exists.
BENCHMARKS = {"words": 0.3, "sentence": 0.15, "paragraph": 0.3}
RELAXED = {"academic": {"L05"}, "technical": {"L10"}, "creative": {"L04", "L06", "L10"}}
