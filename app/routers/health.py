from fastapi import APIRouter
router = APIRouter(tags=["health"])

@router.get("/healthz")
async def liveness():
    return {"status": "ok"}

@router.get("/readyz")
async def readiness():
    return {"status": "ready"}
