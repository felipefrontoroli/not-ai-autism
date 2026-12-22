"""[EN] Job runner behind one function, so Celery can replace it. [PT] Execução de tarefas numa só função, para o Celery poder substituí-la."""
from database.session import Session
from models.tables import Job


# [EN] Queues a task and returns its job. [PT] Enfileira a tarefa e devolve o registro.
def submit(db, background, user_id, task, *args):
    job = Job(user_id=user_id)
    db.add(job)
    db.commit()
    background.add_task(run, job.id, task, *args)
    return job


# [EN] Records success or failure without logging user text. [PT] Registra sucesso ou falha sem gravar texto no log.
def run(job_id, task, *args):
    with Session() as db:
        try:
            result, status = task(db, *args), "done"
            db.commit()
        except Exception:
            db.rollback()
            result, status = {"error": "Analysis failed"}, "failed"
        job = db.get(Job, job_id)
        job.result, job.status = result, status
        db.commit()
