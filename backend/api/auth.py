"""[EN] Supabase Auth verification. [PT] Verificação pelo Supabase Auth."""
import os
import httpx
from fastapi import Depends, Header, HTTPException
from database.session import get_db
from models.tables import User


# [EN] Resolves the bearer token to a user ID. [PT] Converte o token em ID de usuário.
async def current_user(authorization: str = Header(""), db=Depends(get_db)):
    url = os.getenv("SUPABASE_URL")
    if not url:
        raise HTTPException(503, "Accounts are not configured")
    async with httpx.AsyncClient() as http:
        reply = await http.get(f"{url}/auth/v1/user",
                               headers={"apikey": os.environ["SUPABASE_ANON_KEY"], "Authorization": authorization})
    if reply.status_code != 200:
        raise HTTPException(401, "Sign in again")
    user_id = reply.json()["id"]
    if not db.get(User, user_id):
        db.add(User(id=user_id))
        db.commit()
    return user_id
