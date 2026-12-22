"""[EN] Database tables from the PRD. [PT] Tabelas do banco definidas no PRD."""
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# [EN] Timezone-aware current time. [PT] Hora atual com fuso.
def now():
    return datetime.now(timezone.utc)


# [EN] Declarative registry. [PT] Registro declarativo.
class Base(DeclarativeBase):
    pass


# [EN] Shared key and timestamp. [PT] Chave e data comuns.
class Row:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: uuid4().hex)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


# [EN] Foreign key that deletes children with the parent. [PT] Chave estrangeira que apaga filhos junto com o pai.
def ref(table):
    return mapped_column(ForeignKey(f"{table}.id", ondelete="CASCADE"), index=True)


# [EN] Auth account reference. [PT] Referência à conta autenticada.
class User(Row, Base):
    __tablename__ = "users"


# [EN] Document; the original text is never updated. [PT] Documento; o texto original nunca é alterado.
class Document(Row, Base):
    __tablename__ = "documents"
    user_id: Mapped[str] = ref("users")
    title: Mapped[str] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(8))
    document_type: Mapped[str] = mapped_column(String(30))
    original_text: Mapped[str] = mapped_column(Text)
    current_text: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


# [EN] Immutable revision. [PT] Revisão imutável.
class DocumentVersion(Row, Base):
    __tablename__ = "document_versions"
    document_id: Mapped[str] = ref("documents")
    text: Mapped[str] = mapped_column(Text)
    accepted_edits: Mapped[list] = mapped_column(JSON, default=list)


# [EN] One analysis run. [PT] Uma execução de análise.
class Analysis(Row, Base):
    __tablename__ = "analyses"
    document_id: Mapped[str] = ref("documents")
    rule_library_version: Mapped[str] = mapped_column(String(20))


# [EN] A rule match. [PT] Uma ocorrência de regra.
class Finding(Row, Base):
    __tablename__ = "findings"
    analysis_id: Mapped[str] = ref("analyses")
    data: Mapped[dict] = mapped_column(JSON)


# [EN] Generated alternatives. [PT] Alternativas geradas.
class Suggestion(Row, Base):
    __tablename__ = "suggestions"
    analysis_id: Mapped[str] = ref("analyses")
    data: Mapped[dict] = mapped_column(JSON)


# [EN] Writing preferences and baseline. [PT] Preferências e amostra de escrita.
class WritingProfile(Row, Base):
    __tablename__ = "writing_profiles"
    user_id: Mapped[str] = ref("users")
    baseline: Mapped[str] = mapped_column(Text, default="")
    preferences: Mapped[dict] = mapped_column(JSON, default=dict)


# [EN] Rule definition. [PT] Definição de regra.
class Rule(Row, Base):
    __tablename__ = "rules"
    language: Mapped[str] = mapped_column(String(8))


# [EN] Rule history per library version. [PT] Histórico da regra por versão.
class RuleVersion(Row, Base):
    __tablename__ = "rule_versions"
    rule_id: Mapped[str] = ref("rules")
    definition: Mapped[dict] = mapped_column(JSON)


# [EN] External result. [PT] Resultado externo.
class Validation(Row, Base):
    __tablename__ = "validations"
    analysis_id: Mapped[str] = ref("analyses")
    result: Mapped[dict] = mapped_column(JSON)


# [EN] Per-user provider switch. [PT] Ativação de fornecedor por usuário.
class ProviderConfig(Row, Base):
    __tablename__ = "provider_configs"
    user_id: Mapped[str] = ref("users")
    provider: Mapped[str] = mapped_column(String(30))
    enabled: Mapped[bool] = mapped_column(default=True)


# [EN] Cost tracking. [PT] Controle de consumo.
class UsageRecord(Row, Base):
    __tablename__ = "usage_records"
    user_id: Mapped[str] = ref("users")
    provider: Mapped[str] = mapped_column(String(30))
    characters: Mapped[int]


# [EN] Proof of per-call consent. [PT] Prova de consentimento por chamada.
class ConsentRecord(Row, Base):
    __tablename__ = "consent_records"
    user_id: Mapped[str] = ref("users")
    provider: Mapped[str] = mapped_column(String(30))


# [EN] "Don't Flag My Voice" allowance. [PT] Permissão "Não sinalize minha voz".
class ProfileException(Row, Base):
    __tablename__ = "profile_exceptions"
    user_id: Mapped[str] = ref("users")
    rule_id: Mapped[str] = mapped_column(String(3))
    phrase: Mapped[str] = mapped_column(Text)


# [EN] Background job status. [PT] Estado de tarefa em segundo plano.
class Job(Row, Base):
    __tablename__ = "jobs"
    user_id: Mapped[str] = ref("users")
    status: Mapped[str] = mapped_column(String(10), default="queued")
    result: Mapped[dict] = mapped_column(JSON, default=dict)
