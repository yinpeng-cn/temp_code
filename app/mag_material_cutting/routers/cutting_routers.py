import os
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from typing import Optional
import structlog
from app.db.session import get_db
from app.db.db_context import get_db_conn
from app.mag_material_cutting.schemas.schemas import ImportResponse, CuttingSolutions, OrderRequest  # 补充缺失的导入
from app.mag_material_cutting.services.import_service import import_inventory_data
from app.mag_material_cutting.services.cutting_service import optimize_cutting_service  # 补充缺失的导入
from app.mag_material_cutting.reg.cutting_config import cutting_config  # 导入配置实例

logger = structlog.getLogger()

router = APIRouter(prefix="/cutting", tags=["cutting_opt"],
                   dependencies=[Depends(get_db)])


@router.post("/import-inventory", response_model=ImportResponse)
async def import_inventory(
        file: UploadFile = File(..., description="支持的文件类型：{}".format(", ".join(cutting_config.ALLOWED_FILE_TYPES))),
        x_file_sha256: Optional[str] = Header(None, alias="X-File-SHA256")
):
    """
    导入物料库存数据（支持SHA256文件完整性校验）
    """
    db = get_db_conn()
    # 1. 校验文件类型（使用配置中的允许类型）
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in cutting_config.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型，仅支持{cutting_config.ALLOWED_FILE_TYPES}"
        )

    try:
        # 2. 校验文件大小（使用配置中的最大限制）
        file_size = os.fstat(file.file.fileno()).st_size
        if file_size > cutting_config.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"文件大小超过限制（最大{cutting_config.MAX_FILE_SIZE//1024//1024}MB），当前文件{file_size//1024//1024}MB"
            )

        # 3. 读取文件内容（异步读取，避免阻塞）
        content = await file.read()

        # 4. 调用导入服务
        result = await import_inventory_data(db, content, x_file_sha256)

        if not result.success:
            raise HTTPException(status_code=400, detail=result.message)

        return result

    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="文件编码错误，请使用UTF-8编码的文件")
    except SQLAlchemyError as e:
        logger.error(f"数据库错误: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"数据库操作失败: {str(e)}")
    except HTTPException as e:
        raise e  # 直接抛出已定义的HTTP异常
    except Exception as e:
        logger.error(f"文件处理失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"文件处理失败: {str(e)}")
    finally:
        # 关闭文件句柄（推荐做法，避免资源泄漏）
        await file.close()


@router.post("/optimization", response_model=CuttingSolutions)
async def optimize_cutting(
        request: OrderRequest
):
    try:
        db = get_db_conn()
        # 校验请求参数有效性
        if request.product_length <= 0 or request.product_width <= 0 or request.product_height <= 0:
            raise HTTPException(status_code=400, detail="产品尺寸必须为正数")

        result = await optimize_cutting_service(db, request)
        if not result.solutions:
            raise HTTPException(status_code=404, detail="未找到可用于切割的物料")
        return result
    except SQLAlchemyError as e:
        logger.error(f"数据库错误: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"数据库操作失败: {str(e)}")
    except HTTPException as e:
        # 重新抛出已定义的HTTP异常
        raise e
    except Exception as e:
        logger.error(f"切割优化计算失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"切割优化计算失败: {str(e)}")