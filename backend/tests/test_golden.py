"""[EN] Golden set of should-flag / should-not-flag pairs to catch regressions against authentic writing.
[PT] Conjunto de referência com pares sinalizar / não sinalizar para evitar regressões contra escrita autêntica."""
import pytest
import asyncio
from rules.common.precedence import resolve
from services.detector_adapters.copyleaks import CopyleaksAdapter
from services.language_detector.detector import detect
from services.model_orchestrator.gate import validate_findings
from services.rule_engine.engine import analyze, collect
from services.semantic_validator.validator import validate_meaning

PAIRS = [
    ("en", "C01", "This is a testament to our work.", "This shows our work."),
    ("en", "C03", "The delay speaks volumes.", "The delay was two days."),
    ("en", "C04", "Experts say it works.", "Dr. Lee measured a 4% gain."),
    ("en", "C06", "Everyone knows cats sleep.", "My cat sleeps a lot."),
    ("en", "C08", "A rose. This shows that it grew.\nA fern. This shows that it grew.", "A rose. This shows that it grew."),
    ("en", "L01", "We leverage a robust tool.", "We use a strong tool."),
    ("en", "L02", "The hall serves as a library.", "The hall is a library."),
    ("en", "L03", "It is not only fast but also cheap.", "It is fast and cheap."),
    ("en", "L04", "I like red, green, and blue. We ate rice, beans, and eggs.", "I like red, green, and blue."),
    ("en", "L05", "Moreover, it rained.", "Then it rained."),
    ("en", "L06", "It grew, highlighting demand. It fell, underscoring risk.", "It grew. Demand was high."),
    ("en", "L10", "I really like trains. I really like maps.", "I like trains. Maps are good too."),
    ("pt-BR", "C01", "Isso foi um divisor de águas.", "Isso mudou a rotina."),
    ("pt-BR", "C03", "O atraso diz muito sobre a equipe.", "O atraso foi de dois dias."),
    ("pt-BR", "C04", "Especialistas dizem que funciona.", "A Dra. Lima mediu o ganho."),
    ("pt-BR", "C06", "Todo mundo sabe disso.", "Eu sei disso."),
    ("pt-BR", "C08", "Há uma rosa. Isso mostra que cresceu.\nHá uma samambaia. Isso mostra que cresceu.", "Isso mostra que cresceu."),
    ("pt-BR", "L01", "Vamos alavancar uma solução robusta.", "Vamos usar uma solução forte."),
    ("pt-BR", "L02", "O salão serve como biblioteca.", "O salão é uma biblioteca."),
    ("pt-BR", "L03", "Não apenas rápido, mas também barato.", "É rápido e barato."),
    ("pt-BR", "L04", "Gosto de azul, verde e roxo. Comi arroz, feijão e ovo.", "Gosto de azul, verde e roxo."),
    ("pt-BR", "L05", "Além disso, choveu.", "Depois choveu."),
    ("pt-BR", "L06", "Cresceu, destacando a procura. Caiu, evidenciando o risco.", "Cresceu. A procura era alta."),
    ("pt-BR", "L10", "Eu gosto de trens. Eu gosto de mapas.", "Gosto de trens. Mapas são bons."),
]


# [EN] Splits test text into editor-like blocks.
# [PT] Divide o texto de teste em blocos como os do editor.
def blocks(text):
    return [{"block_id": str(i), "text": t} for i, t in enumerate(text.split("\n"))]


# [EN] Lists the rule IDs found in a passage.
# [PT] Lista os IDs de regra encontrados em um trecho.
def rules(text, language, **options):
    return {f["rule_id"] for f in analyze(blocks(text), language, **options)}


# [EN] Each rule fires on its positive case only.
# [PT] Cada regra dispara apenas no caso positivo.
@pytest.mark.parametrize("language,rule,flag,clean", PAIRS)
def test_pairs(language, rule, flag, clean):
    assert rule in rules(flag, language)
    assert rule not in rules(clean, language)


# [EN] User exceptions, emoji offsets and invented quotes behave correctly.
# [PT] Exceções, posições com emoji e trechos inventados se comportam corretamente.
def test_guardrails():
    assert "L05" not in rules("Moreover, it rained.", "en", exceptions=[{"rule_id": "L05", "phrase": "moreover"}])
    found = analyze(blocks("🙂 Moreover, it rained."), "en")[0]
    assert found["start"] == 3
    assert validate_findings(blocks("Other text"), [found]) == []


# [EN] Precedence follows the PRD order. [PT] A precedência segue a ordem do PRD.
@pytest.mark.parametrize("rule,sentence,technical,overridden,expected", [
    ("L05", "x", False, True, None), ("L09", "It may rain", False, False, None),
    ("L10", "x", True, False, "low"), ("L02", "It may serve as one", False, False, "low"), ("L02", "x", False, False, "medium")])
def test_precedence(rule, sentence, technical, overridden, expected):
    assert resolve(rule, "medium", "en", sentence, technical, False, overridden) == expected


# [EN] Each scope counts its own denominator. [PT] Cada escopo conta seu próprio denominador.
def test_denominators():
    totals = collect(blocks("One two. Three four.\nFive six."), "en")[1]
    assert (totals["paragraph"], totals["sentence"], totals["words"]) == (2, 3, pytest.approx(0.06))


# [EN] A lost hedge fails even if the model approves. [PT] Perder a incerteza reprova mesmo com aprovação do modelo.
def test_certainty_gate():
    class Approves:
        async def verify_meaning(self, original, revised):
            return dict.fromkeys(("facts_preserved", "certainty_preserved", "claims_unchanged"), True)

    result = asyncio.run(validate_meaning(Approves(), "It may fail.", "It will fail.", "en"))
    assert not result["passed"]


# [EN] Empty vendor output is never a pass. [PT] Resposta vazia nunca conta como aprovação.
def test_detection_helpers():
    assert CopyleaksAdapter().normalize_result({}, "en")["classification"] == "inconclusive"
    assert detect("Isso não é uma regra") == "pt-BR"
    assert detect("Isso não é uma regra", "en") == "en"
