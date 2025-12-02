from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import asyncio

from app.inference.manager import inference_manager


router = APIRouter(prefix="/infer", tags=["inference"])


class InferRequest(BaseModel):
    task: str
    data: list
    timeout_sec: float = 10.0


@router.post("/run")
async def run_infer(req: InferRequest):
    try:
        res = await inference_manager.submit(
            task_name=req.task,
            payload=req.data,
            timeout_sec=req.timeout_sec,
        )
        return res
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Inference timeout")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
