import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.mag_material_cutting.schemas.schemas import OrderRequest, CuttingSolution, CuttingSolutions
from app.mag_material_cutting.reg.cutting_config import cutting_config
from app.mag_material_cutting.db.cnstur import (
    get_finished_goods_with_stock,
    get_green_blank_with_stock,
    get_green_blank_no_stock
)

# 新增：ComputeManager + GPU cutting 入口
from app.compute.compute_manager import compute_manager
from app.mag_material_cutting.services.cutting import cutting_entry

logger = logging.getLogger(__name__)


async def optimize_cutting_service(db: AsyncSession, request: OrderRequest) -> CuttingSolutions:
    """使用 GPU/CPU 并行加速切割计算（ComputeManager版）"""

    all_solutions = []

    try:
        top_n = min(request.top_n or cutting_config.DEFAULT_SOLUTION_COUNT,
                    cutting_config.MAX_SOLUTION_COUNT)
    except:
        top_n = cutting_config.DEFAULT_SOLUTION_COUNT

    # ========== 1. 成品 ==========
    try:
        finished_goods = await get_finished_goods_with_stock(db)
    except:
        finished_goods = []

    for mg in finished_goods:
        try:
            if mg.n_length <= 0 or mg.n_width <= 0 or mg.n_height <= 0:
                continue

            payload = {
                "material": [mg.n_length, mg.n_width, mg.n_height],
                "product": [
                    request.product_length,
                    request.product_width,
                    request.product_height
                ]
            }

            # 🚀 GPU 并行调用 cutting_entry
            result = await compute_manager.submit(
                cutting_entry,
                payload,
                timeout_sec=10
            )

            util = result["utilization"]
            loss = result["total_loss"]
            scheme = result["scheme"]

            if util >= request.finished_goods_threshold:
                all_solutions.append(
                    CuttingSolution(
                        optimal_material_code=mg.c_material_code,
                        optimal_erp_code=mg.c_erp_code,
                        utilization_rate=util,
                        total_loss=loss,
                        cutting_scheme=scheme,
                        material_type="成品"
                    )
                )
        except:
            logger.exception(f"处理成品物料 {mg.c_material_code} 出错")
            continue

    # ========== 2. 有库存光坯 ==========
    try:
        green_blank_with_stock = await get_green_blank_with_stock(db)
    except:
        green_blank_with_stock = []

    for gb in green_blank_with_stock:
        try:
            if gb.n_length <= 0 or gb.n_width <= 0 or gb.n_height <= 0:
                continue

            payload = {
                "material": [gb.n_length, gb.n_width, gb.n_height],
                "product": [
                    request.product_length,
                    request.product_width,
                    request.product_height
                ]
            }

            result = await compute_manager.submit(cutting_entry, payload, timeout_sec=10)

            util = result["utilization"]
            loss = result["total_loss"]
            scheme = result["scheme"]

            if util >= request.green_blank_threshold:
                all_solutions.append(
                    CuttingSolution(
                        optimal_material_code=gb.c_material_code,
                        optimal_erp_code=gb.c_erp_code,
                        utilization_rate=util,
                        total_loss=loss,
                        cutting_scheme=scheme,
                        material_type="有库存光坯"
                    )
                )
        except:
            logger.exception(f"处理光坯物料 {gb.c_material_code} 出错")
            continue

    # ========== 3. 无库存光坯 ==========
    try:
        green_blank_no_stock = await get_green_blank_no_stock(db)
    except:
        green_blank_no_stock = []

    for gb in green_blank_no_stock:
        try:
            if gb.n_length <= 0 or gb.n_width <= 0 or gb.n_height <= 0:
                continue

            payload = {
                "material": [gb.n_length, gb.n_width, gb.n_height],
                "product": [
                    request.product_length,
                    request.product_width,
                    request.product_height
                ]
            }

            result = await compute_manager.submit(cutting_entry, payload, timeout_sec=10)

            util = result["utilization"]
            loss = result["total_loss"]
            scheme = result["scheme"]

            all_solutions.append(
                CuttingSolution(
                    optimal_material_code=gb.c_material_code,
                    optimal_erp_code=gb.c_erp_code,
                    utilization_rate=util,
                    total_loss=loss,
                    cutting_scheme=scheme,
                    material_type="无库存光坯"
                )
            )
        except:
            logger.exception(f"处理无库存光坯物料 {gb.c_material_code} 出错")
            continue

    # ========== 排序 ==========
    if not all_solutions:
        return CuttingSolutions(solutions=[], total_count=0, best_solution_index=-1)

    all_solutions.sort(key=lambda x: x.utilization_rate, reverse=True)
    top_solutions = all_solutions[:top_n]

    return CuttingSolutions(
        solutions=top_solutions,
        total_count=len(top_solutions),
        best_solution_index=0,
    )
