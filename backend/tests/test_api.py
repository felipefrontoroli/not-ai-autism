"""[EN] End-to-end flow for a signed-in user. [PT] Fluxo completo de um usuário autenticado."""
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient
from api.auth import current_user
from api.main import app
from database.session import Session
from models.tables import User


# [EN] Create, analyze, dismiss, re-analyze, export and delete. [PT] Criar, analisar, dispensar, reanalisar, exportar e apagar.
def test_document_flow():
    with Session() as db:
        db.add(User(id="u1"))
        db.commit()
    app.dependency_overrides[current_user] = lambda: "u1"
    api = TestClient(app)
    key = api.post("/api/documents", json={"text": "Moreover, it rained."}).json()["id"]

    # [EN] Runs one job and returns its rule IDs. [PT] Executa uma tarefa e retorna os IDs de regra.
    def scan():
        job = api.post(f"/api/documents/{key}/analyze").json()["job_id"]
        run = api.get(f"/api/jobs/{job}").json()["result"]["analysis_id"]
        return [f["data"]["rule_id"] for f in api.get(f"/api/analyses/{run}").json()["findings"]]

    assert scan() == ["L05"]
    api.post("/api/profile/exceptions", json={"rule_id": "L05", "phrase": "Moreover"})
    assert scan() == []
    assert len(api.post(f"/api/documents/{key}/audit-export").json()["analyses"]) == 2
    app.dependency_overrides[current_user] = lambda: "someone-else"
    assert api.get(f"/api/documents/{key}").status_code == 404
    app.dependency_overrides[current_user] = lambda: "u1"
    assert api.delete(f"/api/documents/{key}").status_code == 204
