"""[EN] Database sessions; SQLite locally, Supabase PostgreSQL in production. [PT] Sessões do banco; SQLite local, PostgreSQL do Supabase em produção."""
import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from models.tables import Base

engine = create_engine(os.getenv("DATABASE_URL") or "sqlite:///local.db")
Session = sessionmaker(engine)

if engine.name == "sqlite":
    # [EN] SQLite needs this to cascade deletes. [PT] O SQLite precisa disto para apagar em cascata.
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")


# [EN] Creates tables for local SQLite; production applies schema.sql. [PT] Cria tabelas no SQLite; em produção use schema.sql.
def init_db():
    if engine.name == "sqlite":
        Base.metadata.create_all(engine)


# [EN] One session per request. [PT] Uma sessão por requisição.
def get_db():
    with Session() as db:
        yield db
