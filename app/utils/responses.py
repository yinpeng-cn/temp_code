from fastapi.responses import JSONResponse
def unified_error_response(status_code: int, code: str, detail: str):
    return JSONResponse(status_code=status_code, content={"code": code, "detail": detail})
