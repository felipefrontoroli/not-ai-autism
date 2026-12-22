"""[EN] Deterministic anti-hallucination gate. [PT] Filtro determinístico contra alucinações."""
from rules.common.library import META


# [EN] Keeps findings whose rule is active and whose quote sits exactly at the declared UTF-16 offsets.
# [PT] Mantém achados com regra ativa e trecho exatamente nas posições UTF-16 declaradas.
def validate_findings(blocks, findings):
    sources = {b["block_id"]: b["text"].encode("utf-16-le") for b in blocks}
    return [f for f in findings
            if f.get("rule_id") in META and f.get("matched_text")
            and isinstance(f.get("start"), int) and isinstance(f.get("end"), int) and 0 <= f["start"] < f["end"]
            and sources.get(f.get("block_id"), b"")[f["start"] * 2:f["end"] * 2] == f["matched_text"].encode("utf-16-le")]
