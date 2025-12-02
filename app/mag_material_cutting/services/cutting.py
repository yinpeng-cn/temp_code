import torch
from app.mag_material_cutting.reg.cutting_config import cutting_config


# ============================================================
# 内部工具：在有 GPU 时使用 CUDA，没有时使用 CPU
# ============================================================
def get_device():
    return torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu")


# ============================================================
# 核心数学逻辑：通用切割计算逻辑（GPU 加速）
# ============================================================
def _compute_core(material, product, loss, device):
    """
    material: tensor([ml, mw, mh])
    product:  tensor([pl, pw, ph])
    return: (height_layers, count1, loss1, count2, loss2)
    """

    ml, mw, mh = material
    pl, pw, ph = product

    # height 层数计算
    height_layers = torch.floor((mh + loss) / (ph + loss))
    if height_layers <= 0:
        return 0, 0, float("inf"), 0, float("inf")

    # ---------- 模式 1（pl,pw） ----------
    n1_d1 = torch.floor((ml + loss) / (pl + loss))
    n1_d2 = torch.floor((mw + loss) / (pw + loss))

    if n1_d1 > 0 and n1_d2 > 0:
        count1 = int((n1_d1 * n1_d2).item())
        cut1_d1 = int((n1_d1 - 1).item())
        cut1_d2 = int((n1_d2 - 1).item())
        loss1 = float((cut1_d1 + cut1_d2) * loss)
    else:
        count1 = 0
        loss1 = float("inf")

    # ---------- 模式 2（pw,pl） ----------
    n2_d1 = torch.floor((ml + loss) / (pw + loss))
    n2_d2 = torch.floor((mw + loss) / (pl + loss))

    if n2_d1 > 0 and n2_d2 > 0:
        count2 = int((n2_d1 * n2_d2).item())
        cut2_d1 = int((n2_d1 - 1).item())
        cut2_d2 = int((n2_d2 - 1).item())
        loss2 = float((cut2_d1 + cut2_d2) * loss)
    else:
        count2 = 0
        loss2 = float("inf")

    return int(height_layers.item()), count1, loss1, count2, loss2


# ============================================================
# 1) calculate_utilization (供 cutting_service 调用)
# ============================================================
def calculate_utilization(
    ml, mw, mh,
    pl, pw, ph
):
    """
    返回：
    util, loss, cuts_len, cuts_wid, height_layers, count_per_layer, total_count
    """

    device = get_device()
    loss = float(cutting_config.CUT_LOSS)

    material = torch.tensor([ml, mw, mh], dtype=torch.float32, device=device)
    product  = torch.tensor([pl, pw, ph], dtype=torch.float32, device=device)

    height_layers, count1, loss1, count2, loss2 = _compute_core(material, product, loss, device)

    if height_layers <= 0:
        return 0.0, 0.0, 0, 0, 0, 0, 0

    # ---------- 模式选择 ----------
    if count1 > count2 or (count1 == count2 and loss1 <= loss2):
        count_per_layer = count1
        selected_loss = loss1
    else:
        count_per_layer = count2
        selected_loss = loss2

    total_count = count_per_layer * height_layers
    total_loss  = selected_loss + (height_layers - 1) * loss

    mat_vol = float((material[0] * material[1] * material[2]).item())
    prod_vol = float((product[0] * product[1] * product[2]).item())
    util = (prod_vol * total_count) / mat_vol if mat_vol > 0 else 0.0

    # 2D 切割数量（用于展示）
    if count1 >= count2:
        cuts_len = int(torch.floor((material[0] + loss) / (product[0] + loss)).item())
        cuts_wid = int(torch.floor((material[1] + loss) / (product[1] + loss)).item())
    else:
        cuts_len = int(torch.floor((material[0] + loss) / (product[1] + loss)).item())
        cuts_wid = int(torch.floor((material[1] + loss) / (product[0] + loss)).item())

    return (
        float(util),
        float(total_loss),
        int(cuts_len),
        int(cuts_wid),
        int(height_layers),
        int(count_per_layer),
        int(total_count)
    )


# ============================================================
# 2) generate_cutting_scheme (供 cutting_service 调用)
# ============================================================
def generate_cutting_scheme(
    ml, mw, mh,
    pl, pw, ph
):
    """
    返回：
    (scheme_string, scheme_info)
    """
    util, loss, cuts_len, cuts_wid, height_layers, count_per_layer, total_count = \
        calculate_utilization(ml, mw, mh, pl, pw, ph)

    if height_layers <= 0:
        return "高度方向无法切割", {}

    scheme = (
        f"高度切割 {height_layers} 层；"
        f"二维切割 长方向 {cuts_len} 次，宽方向 {cuts_wid} 次；"
        f"总数 {total_count}；利用率 {util:.3f}；损耗 {loss:.3f}"
    )

    info = {
        "height_layers": height_layers,
        "cuts_len": cuts_len,
        "cuts_wid": cuts_wid,
        "count_per_layer": count_per_layer,
        "total_count": total_count,
        "utilization": util,
        "loss": loss,
    }

    return scheme, info

def cutting_entry(payload, device):
    ml, mw, mh = payload["material"]
    pl, pw, ph = payload["product"]

    util, loss, cuts_len, cuts_wid, height_layers, count_per_layer, total_count = \
        calculate_utilization(ml, mw, mh, pl, pw, ph)

    scheme, info = generate_cutting_scheme(ml, mw, mh, pl, pw, ph)

    return {
        "utilization": util,
        "total_loss": loss,
        "cuts_len": cuts_len,
        "cuts_wid": cuts_wid,
        "height_layers": height_layers,
        "count_per_layer": count_per_layer,
        "total_count": total_count,
        "scheme": scheme,
        "info": info
    }
