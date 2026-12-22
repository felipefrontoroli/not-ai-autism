"""[EN] Writing profile, voice exceptions and account deletion. [PT] Perfil, exceções de voz e exclusão de conta."""
import os
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from api.auth import current_user
from api.documents import children, owned, view
from database.session import get_db
from models.tables import ProfileException, User, WritingProfile
from schemas.requests import NewException, Profile

router = APIRouter(prefix="/api")


# [EN] Reads the profile. [PT] Lê o perfil.
@router.get("/profile")
def read(user=Depends(current_user), db=Depends(get_db)):
    row = db.scalar(select(WritingProfile).where(WritingProfile.user_id == user))
    return view(row) if row else Profile().model_dump()


# [EN] Creates or updates the profile. [PT] Cria ou atualiza o perfil.
@router.patch("/profile")
def update(body: Profile, user=Depends(current_user), db=Depends(get_db)):
    row = db.scalar(select(WritingProfile).where(WritingProfile.user_id == user)) or WritingProfile(user_id=user)
    for name, value in body.model_dump(exclude_unset=True).items():
        setattr(row, name, value)
    db.add(row)
    db.commit()
    return view(row)


# [EN] Lists exceptions. [PT] Lista as exceções.
@router.get("/profile/exceptions")
def exceptions(user=Depends(current_user), db=Depends(get_db)):
    return children(db, ProfileException, ProfileException.user_id, user)


# [EN] Remembers a phrase. [PT] Memoriza uma expressão.
@router.post("/profile/exceptions", status_code=201)
def add(body: NewException, user=Depends(current_user), db=Depends(get_db)):
    row = ProfileException(user_id=user, **body.model_dump())
    db.add(row)
    db.commit()
    return view(row)


# [EN] Forgets a phrase. [PT] Esquece uma expressão.
@router.delete("/profile/exceptions/{key}", status_code=204)
def remove(key: str, user=Depends(current_user), db=Depends(get_db)):
    db.delete(owned(db, ProfileException, key, user))
    db.commit()


# [EN] Removes the sign-in account, then all data. [PT] Remove a conta de acesso e depois todos os dados.
@router.delete("/account", status_code=204)
async def delete_account(user=Depends(current_user), db=Depends(get_db)):
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not key:
        raise HTTPException(503, "Account deletion is not configured")
    async with httpx.AsyncClient() as http:
        reply = await http.delete(f"{os.environ['SUPABASE_URL']}/auth/v1/admin/users/{user}",
                                  headers={"apikey": key, "Authorization": f"Bearer {key}"})
        reply.raise_for_status()
    db.delete(db.get(User, user))
    db.commit()
