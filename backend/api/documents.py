"""[EN] Saved documents, analyses, versions and audit export. [PT] Documentos salvos, análises, versões e exportação de auditoria."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from api.auth import current_user
from database.session import get_db
from models.tables import *
from rules.common.library import VERSION
from schemas.requests import Consent, DocumentPatch, NewDocument, NewVersion, RewriteChoice
from services.detector_adapters.copyleaks import CopyleaksAdapter
from services.language_detector.detector import detect
from services.model_orchestrator.provider import OpenAIProvider
from services.rule_engine.engine import analyze
from services.semantic_validator.validator import validate_meaning
from workers.jobs import submit

router = APIRouter(prefix="/api")


# [EN] Serializes a row. [PT] Serializa um registro.
def view(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


# [EN] All children of one parent. [PT] Todos os filhos de um registro.
def children(db, model, column, value):
    return [view(r) for r in db.scalars(select(model).where(column == value).order_by(model.created_at))]


# [EN] Loads a record only for its owner. [PT] Carrega o registro apenas para o dono.
def owned(db, model, key, user):
    row = db.get(model, key)
    parent = row
    if isinstance(row, Validation):
        parent = db.get(Analysis, row.analysis_id)
    if isinstance(parent, Analysis):
        parent = db.get(Document, parent.document_id)
    if not parent or parent.user_id != user:
        raise HTTPException(404, "Not found")
    return row


# [EN] Background analysis using the saved profile. [PT] Análise em segundo plano com o perfil salvo.
def run_analysis(db, document_id):
    doc = db.get(Document, document_id)
    profile = db.scalar(select(WritingProfile).where(WritingProfile.user_id == doc.user_id))
    allowed = children(db, ProfileException, ProfileException.user_id, doc.user_id)
    blocks = [{"block_id": str(i), "text": t} for i, t in enumerate(doc.current_text.split("\n"))]
    analysis = Analysis(document_id=doc.id, rule_library_version=VERSION)
    db.add(analysis)
    db.flush()
    found = analyze(blocks, detect(doc.current_text, doc.language), doc.document_type,
                    profile.baseline if profile else "", allowed)
    db.add_all(Finding(analysis_id=analysis.id, data=f) for f in found)
    return {"analysis_id": analysis.id}


# [EN] Creates a document. [PT] Cria um documento.
@router.post("/documents", status_code=201)
def create(body: NewDocument, user=Depends(current_user), db=Depends(get_db)):
    doc = Document(user_id=user, title=body.title, language=body.language, document_type=body.document_type,
                   original_text=body.text, current_text=body.text)
    db.add(doc)
    db.commit()
    return view(doc)


# [EN] Lists the user's documents. [PT] Lista os documentos do usuário.
@router.get("/documents")
def index(user=Depends(current_user), db=Depends(get_db)):
    return children(db, Document, Document.user_id, user)


# [EN] Reads one document. [PT] Lê um documento.
@router.get("/documents/{key}")
def show(key: str, user=Depends(current_user), db=Depends(get_db)):
    return view(owned(db, Document, key, user))


# [EN] Edits metadata, never text. [PT] Altera metadados, nunca o texto.
@router.patch("/documents/{key}")
def patch(key: str, body: DocumentPatch, user=Depends(current_user), db=Depends(get_db)):
    doc = owned(db, Document, key, user)
    for name, value in body.model_dump(exclude_none=True).items():
        setattr(doc, name, value)
    db.commit()
    return view(doc)


# [EN] Deletes a document and its history. [PT] Apaga o documento e o histórico.
@router.delete("/documents/{key}", status_code=204)
def destroy(key: str, user=Depends(current_user), db=Depends(get_db)):
    db.delete(owned(db, Document, key, user))
    db.commit()


# [EN] Saves an approved revision. [PT] Salva uma revisão aprovada.
@router.post("/documents/{key}/versions", status_code=201)
def save_version(key: str, body: NewVersion, user=Depends(current_user), db=Depends(get_db)):
    doc = owned(db, Document, key, user)
    doc.current_text = body.text
    version = DocumentVersion(document_id=key, text=body.text, accepted_edits=body.accepted_edits)
    db.add(version)
    db.commit()
    return view(version)


# [EN] Revision history. [PT] Histórico de revisões.
@router.get("/documents/{key}/versions")
def versions(key: str, user=Depends(current_user), db=Depends(get_db)):
    owned(db, Document, key, user)
    return children(db, DocumentVersion, DocumentVersion.document_id, key)


# [EN] Starts an analysis job. [PT] Inicia uma tarefa de análise.
@router.post("/documents/{key}/analyze", status_code=202)
def start(key: str, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db)):
    owned(db, Document, key, user)
    return {"job_id": submit(db, background, user, run_analysis, key).id}


# [EN] Job status. [PT] Estado da tarefa.
@router.get("/jobs/{key}")
def job(key: str, user=Depends(current_user), db=Depends(get_db)):
    return view(owned(db, Job, key, user))


# [EN] Findings of an analysis. [PT] Achados de uma análise.
@router.get("/analyses/{key}")
def findings(key: str, user=Depends(current_user), db=Depends(get_db)):
    analysis = owned(db, Analysis, key, user)
    return {**view(analysis), "findings": children(db, Finding, Finding.analysis_id, key)}


# [EN] Rewrites one finding's sentence and verifies each option. [PT] Reescreve a frase de um achado e verifica cada opção.
@router.post("/analyses/{key}/rewrite")
async def rewrite(key: str, body: RewriteChoice, user=Depends(current_user), db=Depends(get_db)):
    analysis = owned(db, Analysis, key, user)
    finding = db.get(Finding, body.finding_id)
    if not finding or finding.analysis_id != key:
        raise HTTPException(404, "Not found")
    doc = db.get(Document, analysis.document_id)
    language, passage = detect(doc.current_text, doc.language), finding.data["sentence"]
    provider = OpenAIProvider()
    result = await provider.rewrite(passage, [finding.data["rule_id"]], {}, language)
    options = result["alternatives"][:3]
    for option in options:
        option["meaning"] = await validate_meaning(provider, passage, option["text"], language)
        option["remaining"] = analyze([{"block_id": "p", "text": option["text"]}], language)
    db.add(Suggestion(analysis_id=key, data={"original": passage, "alternatives": options}))
    db.commit()
    return {"original": passage, "alternatives": options}


# [EN] External scan with a consent and usage record. [PT] Análise externa com registro de consentimento e consumo.
@router.post("/analyses/{key}/validate")
async def validate(key: str, body: Consent, user=Depends(current_user), db=Depends(get_db)):
    analysis = owned(db, Analysis, key, user)
    if not body.consent:
        raise HTTPException(403, "Consent is required for each external scan")
    doc = db.get(Document, analysis.document_id)
    if len(doc.current_text) < 255:
        raise HTTPException(422, "Copyleaks needs at least 255 characters")
    db.add(ConsentRecord(user_id=user, provider="copyleaks"))
    db.commit()
    result = await CopyleaksAdapter().scan(doc.current_text, detect(doc.current_text, doc.language))
    record = Validation(analysis_id=key, result=result)
    db.add_all([record, UsageRecord(user_id=user, provider="copyleaks", characters=len(doc.current_text))])
    db.commit()
    return view(record)


# [EN] One stored external result. [PT] Um resultado externo salvo.
@router.get("/validations/{key}")
def validation(key: str, user=Depends(current_user), db=Depends(get_db)):
    return view(owned(db, Validation, key, user))


# [EN] Disclosure record: original, revisions, explanations and checks. [PT] Registro de transparência: original, revisões, explicações e verificações.
@router.post("/documents/{key}/audit-export")
def audit(key: str, user=Depends(current_user), db=Depends(get_db)):
    doc = owned(db, Document, key, user)
    runs = children(db, Analysis, Analysis.document_id, key)
    for run in runs:
        run["findings"] = children(db, Finding, Finding.analysis_id, run["id"])
        run["validations"] = children(db, Validation, Validation.analysis_id, run["id"])
    return {"exported_at": now(), "document": view(doc), "analyses": runs,
            "versions": children(db, DocumentVersion, DocumentVersion.document_id, key)}
