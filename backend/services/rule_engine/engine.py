"""[EN] Deterministic rule engine, separate from any external detector so findings stay explainable.
[PT] Motor de regras determinístico, separado de detectores externos para manter os achados explicáveis."""
import re
from collections import Counter
from functools import lru_cache
import spacy
from rules.common.precedence import SUGGEST_DIRECT, resolve
from services.model_orchestrator.gate import validate_findings
from rules.common.library import BENCHMARKS, EXPLAIN, META, PATTERNS, RELAXED


# [EN] Loads each spaCy model once, because loading is slow.
# [PT] Carrega cada modelo do spaCy uma única vez, pois o carregamento é lento.
@lru_cache
def nlp(language):
    return spacy.load("pt_core_news_sm" if language == "pt-BR" else "en_core_web_sm")


# [EN] Converts a Python index to UTF-16 units so offsets match the browser editor.
# [PT] Converte um índice Python para unidades UTF-16 para coincidir com o editor no navegador.
def utf16(text, index):
    return len(text[:index].encode("utf-16-le")) // 2


# [EN] Finds raw matches and the denominators each rule scope is measured against.
# [PT] Encontra ocorrências brutas e os denominadores de cada escopo de regra.
def collect(blocks, language):
    hits, totals, openings = [], Counter(), {}
    for block in blocks:
        text = block["text"]
        if not text.strip():
            continue
        totals["paragraph"] += 1
        totals["words"] += len(text.split()) / 100
        for number, sent in enumerate(nlp(language)(text).sents):
            totals["sentence"] += 1
            base = {"block_id": block["block_id"], "sentence_id": f"{block['block_id']}:{number}",
                    "sentence": sent.text, "text": text}
            for rule, pattern in PATTERNS[language].items():
                for m in re.finditer(pattern, sent.text, re.I):
                    hits.append({**base, "rule_id": rule, "from": sent.start_char + m.start(), "to": sent.start_char + m.end()})
            words = [t for t in sent if t.is_alpha][:2]
            if len(words) == 2:
                key = " ".join(t.lower_ for t in words)
                technical = any(t.pos_ in ("NOUN", "PROPN") for t in words)
                openings.setdefault(key, []).append(
                    {**base, "rule_id": "L10", "technical": technical,
                     "from": words[0].idx, "to": words[1].idx + len(words[1])})
    for group in openings.values():
        if len(group) > 1:
            hits.extend(group)
    return hits, totals


# [EN] Applies thresholds, voice traits and user exceptions; user choices always win.
# [PT] Aplica limiares, traços de voz e exceções; as escolhas do usuário sempre prevalecem.
def analyze(blocks, language, document_type="personal", baseline="", exceptions=(), margin=1.0, locked=()):
    hits, totals = collect(blocks, language)
    own_hits, own_totals = collect([{"block_id": "b", "text": baseline}], language) if baseline.strip() else ([], {})
    counts, own = Counter(h["rule_id"] for h in hits), Counter(h["rule_id"] for h in own_hits)
    allowed = {(e["rule_id"], e["phrase"].casefold()) for e in exceptions}
    findings = []
    for hit in hits:
        rule = hit["rule_id"]
        name, severity, scope, repetition_only = META[rule]
        phrase = hit["text"][hit["from"]:hit["to"]]
        rate = own[rule] / own_totals[scope] if own_totals.get(scope) else BENCHMARKS[scope]
        expected = rate * totals[scope]
        if repetition_only and counts[rule] < 2 or counts[rule] <= expected + margin * expected ** 0.5:
            continue
        severity = resolve(rule, severity, language, hit["sentence"], hit.get("technical", False),
                           rule in RELAXED.get(document_type, ()),
                           hit["block_id"] in locked or (rule, phrase.casefold()) in allowed)
        if not severity:
            continue
        findings.append({
            "rule_id": rule, "name": name, "severity": severity, "block_id": hit["block_id"],
            "sentence_id": hit["sentence_id"], "sentence": hit["sentence"], "matched_text": phrase,
            "start": utf16(hit["text"], hit["from"]), "end": utf16(hit["text"], hit["to"]),
            "explanation": EXPLAIN[language].format(name=name) + (SUGGEST_DIRECT[language] if rule == "L02" else ""),
            "confidence": 0.6 if repetition_only else 0.85,
        })
    return validate_findings(blocks, findings)
