"""[EN] HTTP API for guest analysis; nothing is stored or logged, so text stays in memory only.
[PT] API HTTP de análise para visitantes; nada é salvo nem registrado, o texto fica só na memória."""
import os
from typing import Literal
import httpx
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from openai import OpenAIError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from api import documents, profile
from database.session import init_db
from rules.common.library import VERSION
from services.rule_engine.engine import analyze
from services.detector_adapters.copyleaks import CopyleaksAdapter
from services.document_processor.processor import extract
from services.language_detector.detector import detect
from services.model_orchestrator.provider import OpenAIProvider
from services.semantic_validator.validator import validate_meaning

app = FastAPI(title="Not AI, Autism API")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(","),
                   allow_methods=["*"], allow_headers=["*"])


# [EN] One editor block; its ID anchors highlight offsets.
# [PT] Um bloco do editor; o ID ancora as posições dos destaques.
class Block(BaseModel):
    block_id: str
    text: str = Field(max_length=20_000)


# [EN] A "Don't Flag My Voice" allowance sent with each scan.
# [PT] Uma permissão "Não sinalize minha voz" enviada a cada análise.
class VoiceException(BaseModel):
    rule_id: str
    phrase: str


# [EN] Validated input, size-limited to protect the server.
# [PT] Entrada validada, com limite de tamanho para proteger o servidor.
class GuestRequest(BaseModel):
    language: Literal["auto", "en", "pt-BR"] = "auto"
    document_type: str = "personal"
    blocks: list[Block] = Field(max_length=500)
    baseline: str = Field("", max_length=20_000)
    exceptions: list[VoiceException] = []
    locked: list[str] = []


# [EN] Runs a zero-retention audit for visitors.
# [PT] Executa uma auditoria sem retenção para visitantes.
@app.post("/api/guest/analyze")
def guest_analyze(request: GuestRequest):
    data = request.model_dump()
    data["language"] = detect(" ".join(b.text for b in request.blocks), request.language)
    return {"rule_library_version": VERSION, "language": data["language"], "findings": analyze(**data)}


# [EN] A passage to rewrite. [PT] Um trecho para reescrever.
class RewriteRequest(BaseModel):
    language: Literal["en", "pt-BR"]
    passage: str = Field(min_length=1, max_length=5_000)
    rule_ids: list[str]
    profile: dict = {}


# [EN] An external scan request; consent is given per call. [PT] Pedido de análise externa; consentimento a cada chamada.
class ScanRequest(BaseModel):
    language: Literal["en", "pt-BR"]
    text: str = Field(min_length=255, max_length=20_000)
    consent: bool = False


# [EN] Reports vendor failures without leaking details. [PT] Informa falhas de fornecedores sem expor detalhes.
@app.exception_handler(httpx.HTTPError)
@app.exception_handler(OpenAIError)
async def vendor_error(request, error):
    return JSONResponse({"detail": "External service unavailable"}, status_code=502)


# [EN] Generates alternatives, then checks each one independently. [PT] Gera alternativas e verifica cada uma à parte.
@app.post("/api/guest/rewrite")
async def rewrite(request: RewriteRequest):
    provider = OpenAIProvider()
    result = await provider.rewrite(request.passage, request.rule_ids, request.profile, request.language)
    for option in result["alternatives"][:3]:
        option["meaning"] = await validate_meaning(provider, request.passage, option["text"], request.language)
        option["remaining"] = analyze([{"block_id": "p", "text": option["text"]}], request.language)
    return {"original": request.passage, "alternatives": result["alternatives"][:3]}


# [EN] Sends text to Copyleaks only with explicit consent. [PT] Envia ao Copyleaks apenas com consentimento explícito.
@app.post("/api/guest/validate")
async def external_scan(request: ScanRequest):
    if not request.consent:
        raise HTTPException(403, "Consent is required for each external scan")
    return await CopyleaksAdapter().scan(request.text, request.language)


# [EN] Reads an upload and closes it at once, which removes any temporary copy.
# [PT] Lê o envio e o fecha em seguida, removendo qualquer cópia temporária.
@app.post("/api/guest/extract")
async def extract_file(file: UploadFile):
    data = await file.read(5_000_001)
    await file.close()
    if len(data) > 5_000_000:
        raise HTTPException(413, "File is larger than 5 MB")
    try:
        return extract(file.filename or "", data)
    except ValueError:
        raise HTTPException(415, "Use a readable .txt, .docx or .pdf file")


init_db()
app.include_router(documents.router)
app.include_router(profile.router)
