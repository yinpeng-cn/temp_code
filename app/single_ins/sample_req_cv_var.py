from contextvars import ContextVar
from app.single_ins.sample_ins import sample_ins

# 用 ContextVar 存储每个上下文中的 ppo_req_ins_loc 实例
samp_req_cv_var: ContextVar[sample_ins | None] = ContextVar(
    "req_cv_var_ctx",
    default=None,
)


def get_samp_req_cv_var() -> ContextVar[sample_ins | None]:
    """返回全局的 ContextVar 对象本身（一般很少直接用）"""
    return samp_req_cv_var

#FastApi 是多线程处理 初始化函数必须异步
async def set_samp_req_cv_var() -> None:
    """为当前请求/上下文创建并设置一个新的 ppo_req_ins_loc 实例"""
    ppo_loc = sample_ins()
    samp_req_cv_var.set(ppo_loc)


def get_samp_req_cv_var() -> sample_ins:
    """
    从当前上下文中获取 ppo_req_ins_loc 实例。
    如果还没设置，抛出异常。
    """
    ppo_loc = samp_req_cv_var.get()
    if ppo_loc is None:
        raise RuntimeError("ppo_req_ins_loc not set in context")
    return ppo_loc
