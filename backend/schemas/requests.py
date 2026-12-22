"""[EN] Bodies for signed-in endpoints. [PT] Corpos dos endpoints autenticados."""
from typing import Literal
from pydantic import BaseModel, Field

Language = Literal["auto", "en", "pt-BR"]


# [EN] New document. [PT] Novo documento.
class NewDocument(BaseModel):
    title: str = Field("Untitled", max_length=200)
    language: Language = "auto"
    document_type: str = "personal"
    text: str = Field(max_length=100_000)


# [EN] Metadata only. [PT] Apenas metadados.
class DocumentPatch(BaseModel):
    title: str | None = Field(None, max_length=200)
    language: Language | None = None
    document_type: str | None = None


# [EN] Approved revision. [PT] Revisão aprovada.
class NewVersion(BaseModel):
    text: str = Field(max_length=100_000)
    accepted_edits: list[dict] = []


# [EN] Which finding to rewrite. [PT] Qual achado reescrever.
class RewriteChoice(BaseModel):
    finding_id: str


# [EN] Explicit consent for one scan. [PT] Consentimento explícito para uma análise.
class Consent(BaseModel):
    consent: bool = False


# [EN] Writing profile. [PT] Perfil de escrita.
class Profile(BaseModel):
    baseline: str = Field("", max_length=20_000)
    preferences: dict = {}


# [EN] Voice exception. [PT] Exceção de voz.
class NewException(BaseModel):
    rule_id: str = Field(max_length=3)
    phrase: str = Field(min_length=1, max_length=500)
