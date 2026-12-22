"""[EN] External detector adapters, reported apart from internal findings. [PT] Adaptadores de detectores externos, exibidos à parte dos achados internos."""
import os
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
import httpx


# [EN] Common detector contract. [PT] Contrato comum dos detectores.
class DetectorProvider(ABC):
    # [EN] Sends text for scanning. [PT] Envia o texto para análise.
    @abstractmethod
    async def scan(self, text, language): ...

    # [EN] Maps vendor output to the shared format. [PT] Converte a resposta para o formato comum.
    @abstractmethod
    def normalize_result(self, raw, language): ...


# [EN] Copyleaks AI detector; sandbox outside production. [PT] Detector do Copyleaks; sandbox fora de produção.
class CopyleaksAdapter(DetectorProvider):
    # [EN] Logs in and scans once. [PT] Autentica e analisa uma vez.
    async def scan(self, text, language):
        async with httpx.AsyncClient(timeout=30) as http:
            login = await http.post("https://id.copyleaks.com/v3/account/login/api",
                                    json={"email": os.environ["COPYLEAKS_EMAIL"], "key": os.environ["COPYLEAKS_API_KEY"]})
            login.raise_for_status()
            reply = await http.post(f"https://api.copyleaks.com/v2/writer-detector/{uuid.uuid4().hex}/check",
                                    headers={"Authorization": f"Bearer {login.json()['access_token']}"},
                                    json={"text": text, "sandbox": os.getenv("APP_ENV") != "production"})
            reply.raise_for_status()
        return self.normalize_result(reply.json(), language)

    # [EN] Keeps the original response beside the normalized one. [PT] Guarda a resposta original junto da normalizada.
    def normalize_result(self, raw, language):
        segments = []
        for result in raw.get("results", []):
            label = {1: "human", 2: "ai"}.get(result.get("classification"), "unknown")
            for match in result.get("matches", []):
                chars = match.get("text", {}).get("chars", {})
                segments += [{"start": s, "end": s + n, "classification": label, "score": result.get("probability")}
                             for s, n in zip(chars.get("starts", []), chars.get("lengths", []))]
        status = "inconclusive" if not segments else "flagged" if any(s["classification"] == "ai" for s in segments) else "no_flags"
        return {"provider": "copyleaks", "language": language, "classification": status, "segments": segments,
                "model_version": raw.get("modelVersion"), "timestamp": datetime.now(timezone.utc).isoformat(), "original": raw}
