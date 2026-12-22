"""[EN] Independent meaning check for rewrites. [PT] Verificação independente de sentido das reescritas."""
from rules.common.library import QUALIFIERS


# [EN] Fails closed, and flags any change in hedging words such as may/will.
# [PT] Reprova na dúvida e sinaliza mudança em palavras de incerteza, como pode/vai.
async def validate_meaning(provider, original, revised, language):
    result = await provider.verify_meaning(original, revised)
    gates = {k: result.get(k) is True for k in ("facts_preserved", "certainty_preserved", "claims_unchanged")}
    hedges = lambda text: sorted(w.lower() for w in QUALIFIERS[language].findall(text))
    if hedges(original) != hedges(revised):
        gates["certainty_preserved"] = False
    return {**gates, "passed": all(gates.values())}
