import math
from app.mag_material_cutting.reg.cutting_config import cutting_config

def calculate_2d_cutting(material_dim1, material_dim2, product_dim1, product_dim2):
    """计算二维切割的最优数量、损耗和顺序"""
    n_dim1 = math.floor((material_dim1 + cutting_config.CUT_LOSS) / (product_dim1 + cutting_config.CUT_LOSS))
    if n_dim1 <= 0:
        return (0, 0, "", 0, 0)
    n_dim2 = math.floor((material_dim2 + cutting_config.CUT_LOSS) / (product_dim2 + cutting_config.CUT_LOSS))
    if n_dim2 <= 0:
        return (0, 0, "", 0, 0)
    total_count = n_dim1 * n_dim2
    cut_dim1 = n_dim1 - 1
    cut_dim2 = n_dim2 - 1
    loss_dim1_first = (cut_dim1 + cut_dim2) * cutting_config.CUT_LOSS
    loss_dim2_first = (cut_dim2 + cut_dim1) * cutting_config.CUT_LOSS
    if loss_dim1_first <= loss_dim2_first:
        return (total_count, loss_dim1_first, f"先切dim1（{cut_dim1}刀），再切dim2（{cut_dim2}刀）", cut_dim1, cut_dim2)
    else:
        return (total_count, loss_dim2_first, f"先切dim2（{cut_dim2}刀），再切dim1（{cut_dim1}刀）", cut_dim1, cut_dim2)

def calculate_utilization(material_length, material_width, material_height, product_length, product_width, product_height):
    """计算切割利用率（含三维尺寸匹配逻辑）"""
    height_layers = math.floor((material_height + cutting_config.CUT_LOSS) / (product_height + cutting_config.CUT_LOSS))
    if height_layers == 0:
        return (0.0, 0.0, "", 0, 0, 0, "")
    # 两种二维匹配方式计算
    count1, loss1, order1, cuts_len1, cuts_wid1 = calculate_2d_cutting(material_length, material_width, product_length, product_width)
    count2, loss2, order2, cuts_len2, cuts_wid2 = calculate_2d_cutting(material_length, material_width, product_width, product_length)
    # 选择最优方案
    if count1 > count2 or (count1 == count2 and loss1 <= loss2):
        total_count = count1 * height_layers
        total_loss = loss1 + (height_layers - 1) * cutting_config.CUT_LOSS
        return (
            (product_length * product_width * product_height * total_count) / (material_length * material_width * material_height) if material_length * material_width * material_height > 0 else 0.0,
            total_loss, "物料length→产品length，物料width→产品width",
            height_layers, cuts_len1, cuts_wid1, order1
        )
    else:
        total_count = count2 * height_layers
        total_loss = loss2 + (height_layers - 1) * cutting_config.CUT_LOSS
        return (
            (product_length * product_width * product_height * total_count) / (material_length * material_width * material_height) if material_length * material_width * material_height > 0 else 0.0,
            total_loss, "物料length→产品width，物料width→产品length",
            height_layers, cuts_len2, cuts_wid2, order2
        )

def generate_cutting_scheme(material_length, material_width, material_height, product_length, product_width, product_height):
    """生成切割方案描述文本"""
    util, total_loss, dim_mapping, height_layers, cuts_len, cuts_wid, cut_order_2d = calculate_utilization(
        material_length, material_width, material_height, product_length, product_width, product_height
    )
    if height_layers == 0:
        return ("高度方向无法切割", total_loss)
    height_desc = f"先切height方向（充磁面），共切{height_layers - 1}刀（分成{height_layers}层）；"
    two_d_desc = f"二维切割采用{dim_mapping}，{cut_order_2d}；"
    total_count = height_layers * ((cuts_len + 1) * (cuts_wid + 1))
    total_desc = f"最终可切割{total_count}个产品"
    return (height_desc + two_d_desc + total_desc, total_loss)