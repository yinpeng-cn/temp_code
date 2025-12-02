import csv
import hashlib
import logging
from io import StringIO
from sqlalchemy.ext.asyncio import AsyncSession
# 新增：导入模型基类（所有模型的父类，用于创建表）
from app.db.base import Base  # 请确保该路径正确（通常在db/base.py，所有模型继承自这个Base）
from app.mag_material_cutting.db.models import MaterialInventory
from app.mag_material_cutting.schemas.schemas import ImportResponse
from app.mag_material_cutting.db.cnstur import clear_all, add_batch

logger = logging.getLogger(__name__)

class DataImportService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.engine = db_session.bind  # 获取异步数据库引擎（用于创建表）

    def calculate_file_sha256(self, file_content: bytes) -> str:
        """计算文件内容的SHA256值"""
        try:
            return hashlib.sha256(file_content).hexdigest()
        except Exception as e:
            logger.error(f"SHA256计算失败: {str(e)}")
            raise

    def validate_file_integrity(self, file_content: bytes, expected_sha256: str = None) -> bool:
        """验证文件完整性：当传入预期SHA256时必须严格对比，否则不校验"""
        try:
            if expected_sha256 is None:
                return True  # 未传入预期值时不进行校验

            actual_sha256 = self.calculate_file_sha256(file_content)
            return actual_sha256.lower() == expected_sha256.lower()
        except Exception as e:
            logger.error(f"文件完整性校验失败: {str(e)}")
            return False  # 校验过程出错视为校验失败

    async def init_tables(self):
        """初始化数据库表：仅创建不存在的表（幂等操作）"""
        try:
            logger.info("开始检查并创建数据库表...")
            # 异步执行表创建（run_sync将同步的create_all适配到异步环境）
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)  # 创建所有模型对应的表
            logger.info("表检查/创建完成（已存在的表不会重复创建）")
        except Exception as e:
            logger.error(f"初始化表失败: {str(e)}", exc_info=True)
            raise Exception(f"数据库表创建失败: {str(e)}")

    async def clear_existing_data(self) -> None:
        """清空现有物料库存数据"""
        try:
            await clear_all(self.db_session)
            await self.db_session.flush()
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"清空现有数据失败: {str(e)}", exc_info=True)
            raise Exception(f"清空现有数据失败: {str(e)}")

    async def import_from_csv(self, file_content: bytes, expected_sha256: str = None) -> ImportResponse:
        """从CSV文件导入数据"""
        imported_count = 0
        error_count = 0
        errors = []
        items_to_add = []

        try:
            # 第一步：初始化表（首次执行创建表，后续执行仅检查，无副作用）
            await self.init_tables()

            # 第二步：计算实际SHA256并校验
            actual_sha256 = self.calculate_file_sha256(file_content)
            if expected_sha256 is not None and not self.validate_file_integrity(file_content, expected_sha256):
                return ImportResponse(
                    success=False,
                    message=f"文件完整性校验失败：SHA256值不匹配，程序检测到的SHA256值为{actual_sha256}，文件可能损坏或被篡改，请重新上传",
                    imported_count=0,
                    error_count=0
                )

            # 第三步：清空现有数据（表已创建，不会再报“no such table”）
            await self.clear_existing_data()

            # 解码文件内容（后续逻辑不变）
            try:
                file_content_str = file_content.decode('utf-8')
            except UnicodeDecodeError:
                return ImportResponse(
                    success=False,
                    message="文件编码错误，请使用UTF-8编码的CSV文件",
                    imported_count=0,
                    error_count=0
                )

            # 处理BOM（后续逻辑不变）
            if file_content_str.startswith('\ufeff'):
                file_content_str = file_content_str[1:]
            elif file_content_str.startswith('\ufffe'):
                file_content_str = file_content_str[1:]

            # 解析CSV文件（后续逻辑不变）
            csv_file = StringIO(file_content_str)
            try:
                sample = csv_file.read(1024)
                csv_file.seek(0)
                dialect = csv.Sniffer().sniff(sample)
                has_header = csv.Sniffer().has_header(sample)
            except Exception as e:
                logger.warning(f"CSV格式探测失败，使用默认格式: {str(e)}")
                dialect = csv.excel
                has_header = True

            reader = csv.DictReader(csv_file, dialect=dialect)
            actual_columns = reader.fieldnames or []

            # 列名映射配置（后续逻辑不变）
            required_columns = [
                'c_material_code', 'c_erp_code',
                'n_length', 'n_width', 'n_height', 'n_quantity'
            ]

            column_variants = {
                'c_material_code': ['c_material_code', 'material_code', '物料编码', '编码'],
                'c_erp_code': ['c_erp_code', 'erp_code', 'ERP_code', 'ERP编码', 'erp编码'],
                'n_length': ['n_length', 'length', '长度'],
                'n_width': ['n_width', 'width', '宽度'],
                'n_height': ['n_height', 'height', '高度'],
                'n_quantity': ['n_quantity', 'quantity', '数量', '库存']
            }

            # 构建列映射（后续逻辑不变）
            column_mapping = {}
            for required_col in required_columns:
                found = False
                for actual_col in actual_columns:
                    clean_actual = actual_col.strip().lower().replace('_', '').replace('-', '')
                    clean_required = required_col.strip().lower().replace('_', '').replace('-', '')
                    if clean_actual == clean_required:
                        column_mapping[required_col] = actual_col
                        found = True
                        break

                if not found:
                    for variant in column_variants[required_col]:
                        for actual_col in actual_columns:
                            if actual_col.strip().lower() == variant.lower():
                                column_mapping[required_col] = actual_col
                                found = True
                                break
                        if found:
                            break

                if not found:
                    return ImportResponse(
                        success=False,
                        message=f"CSV文件缺少必需的列 '{required_col}'。实际列: {', '.join(actual_columns)}",
                        imported_count=0,
                        error_count=0
                    )

            # 逐行处理数据（后续逻辑不变）
            for row_num, row in enumerate(reader, start=2):
                try:
                    c_material_code = row[column_mapping['c_material_code']].strip()
                    if not c_material_code:
                        raise ValueError("物料编码不能为空")

                    c_erp_code = row[column_mapping['c_erp_code']].strip()

                    n_length_str = row[column_mapping['n_length']].strip()
                    n_width_str = row[column_mapping['n_width']].strip()
                    n_height_str = row[column_mapping['n_height']].strip()
                    n_quantity_str = row[column_mapping['n_quantity']].strip()

                    n_length = float(n_length_str) if n_length_str else 0.0
                    if n_length <= 0:
                        raise ValueError(f"长度必须为正数，当前值: {n_length_str}")

                    n_width = float(n_width_str) if n_width_str else 0.0
                    if n_width <= 0:
                        raise ValueError(f"宽度必须为正数，当前值: {n_width_str}")

                    n_height = float(n_height_str) if n_height_str else 0.0
                    if n_height <= 0:
                        raise ValueError(f"高度必须为正数，当前值: {n_height_str}")

                    n_quantity = int(float(n_quantity_str)) if n_quantity_str else 0
                    if n_quantity < 0:
                        raise ValueError(f"数量不能为负数，当前值: {n_quantity_str}")

                    inventory_item = MaterialInventory(
                        c_material_code=c_material_code,
                        c_erp_code=c_erp_code,
                        n_length=n_length,
                        n_width=n_width,
                        n_height=n_height,
                        n_quantity=n_quantity
                    )

                    items_to_add.append(inventory_item)
                    imported_count += 1

                    if imported_count % 100 == 0:
                        try:
                            await add_batch(self.db_session, items_to_add)
                            await self.db_session.commit()
                            items_to_add = []
                            logger.info(f"已批量导入{imported_count}条数据")
                        except Exception as e:
                            await self.db_session.rollback()
                            logger.error(f"批量提交第{row_num}行附近数据失败: {str(e)}", exc_info=True)
                            raise Exception(f"批量导入数据失败: {str(e)}")

                except Exception as e:
                    error_count += 1
                    err_msg = f"第{row_num}行错误: {str(e)}"
                    errors.append(err_msg)
                    logger.warning(err_msg)
                    continue

            # 提交剩余数据（后续逻辑不变）
            if items_to_add:
                try:
                    await add_batch(self.db_session, items_to_add)
                    await self.db_session.commit()
                    logger.info(f"最终提交剩余{len(items_to_add)}条数据，总导入{imported_count}条")
                except Exception as e:
                    await self.db_session.rollback()
                    logger.error(f"提交剩余数据失败: {str(e)}", exc_info=True)
                    raise Exception(f"提交剩余数据失败: {str(e)}")

            message = f"成功导入 {imported_count} 条记录"
            if error_count > 0:
                message += f"，失败 {error_count} 条记录。错误详情: {'; '.join(errors[:5])}{'...' if len(errors) >5 else ''}"

            return ImportResponse(
                success=True,
                message=message,
                imported_count=imported_count,
                error_count=error_count
            )

        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"导入过程中发生错误: {str(e)}", exc_info=True)
            return ImportResponse(
                success=False,
                message=f"导入过程中发生错误: {str(e)}",
                imported_count=imported_count,
                error_count=error_count
            )


async def import_inventory_data(db: AsyncSession, file_content: bytes, expected_sha256: str = None) -> ImportResponse:
    try:
        service = DataImportService(db)
        return await service.import_from_csv(file_content, expected_sha256)
    except Exception as e:
        logger.error(f"调用导入服务失败: {str(e)}", exc_info=True)
        return ImportResponse(
            success=False,
            message=f"导入服务调用失败: {str(e)}",
            imported_count=0,
            error_count=0
        )