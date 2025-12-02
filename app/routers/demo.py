from fastapi import APIRouter, Depends
from app.auth.dependencies import require_perm
from app.auth.jwt import JWTService

router = APIRouter(prefix="/demo", tags=["demo"])

@router.get("/public")
async def public_api():
    return {"message": "hello, world"}

@router.get("/secure", dependencies=[Depends(require_perm("demo:read"))])
async def secure_get():
    return {"message": "secure ok"}

@router.post("/secure", dependencies=[Depends(require_perm("demo:write"))])
async def secure_post(item: dict):
    return {"saved": True, "item": item}

@router.get("/issue-token")
async def issue():
    token = JWTService.create_token(sub="demo-user", role="admin")
    return {"token": token}
