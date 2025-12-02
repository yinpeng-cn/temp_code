from fastapi import APIRouter, Request
from app.utils.masking import mask_dict

router = APIRouter(prefix="/audit", tags=["audit"])

@router.post("/echo")
async def echo(req: Request):
    body = await req.json()
    return {"masked": mask_dict(body)}
