from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import asyncio

from app.compute.compute_manager import compute_manager
from app.compute.tasks.cutting_task import cutting_compute

router = APIRouter(prefix="/compute", tags=["compute"])


class ComputeRequest(BaseModel):
    data: list
    timeout_sec: float = 10.0


@router.post("/cutting")
async def run_cutting(req: ComputeRequest):
    try:
        return await compute_manager.submit(
            cutting_compute,
            req.data,
            req.timeout_sec
        )
    except asyncio.TimeoutError:
        raise HTTPException(504, "Compute timeout")
    except Exception as e:
        raise HTTPException(500, str(e))
