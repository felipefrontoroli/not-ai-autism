"""[EN] Human-writing traits and rule precedence, so authentic style outranks heuristics.
[PT] Traços de escrita humana e precedência, para o estilo autêntico prevalecer sobre heurísticas."""
from rules.common.library import QUALIFIERS

TRAITS = dict(zip((f"H{n:02}" for n in range(1, 11)), (
    "Direct copulatives", "Qualifiers", "Intensifiers", "Euphemisms", "Superlatives", "Asymmetrical syntax",
    "Wordy constructions", "Sentence-length variation", "Intentional repetition", "Individual vocabulary")))
SUGGEST_DIRECT = {"en": " A plain “is” or “has” is enough.", "pt-BR": " Um “é” ou “tem” direto basta."}


# [EN] Returns the final severity, or None to suppress, following the PRD order.
# [PT] Retorna a severidade final, ou None para suprimir, seguindo a ordem do PRD.
def resolve(rule, severity, language, sentence, technical, relaxed, overridden):
    hedged = bool(QUALIFIERS[language].search(sentence))
    if overridden or (rule == "L09" and hedged):
        return None
    if (technical and rule in {"L07", "L10", "S03"}) or hedged or relaxed:
        return "low"
    return severity
