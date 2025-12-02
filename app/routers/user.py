import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import List
from app.auth.dependencies import require_perm
from app.db.db_context import get_db_conn
from app.db.session import get_db
from app.auth import crud_user
from app.single_ins.sample_ins import sample_ins
from app.single_ins.sample_req_cv_var import set_samp_req_cv_var,get_samp_req_cv_var


## get_db进行数据库链接的两种写法：
## 1.如果是局部接口需要使用数据库链接，可以单独在接口中显示调用，如：
## @router.post("", response_model=UserOut, dependencies=[Depends(require_perm("user:write"))])
## async def create_user_endpoint(data: UserIn， _=Depends(get_db)):
## 2.如果是当前Router的所有接口都需要使用到链接，则可以直接加载到route初始化中，如本文件头的写法：
## router = APIRouter(prefix="/users", tags=["users"],dependencies=[Depends(get_db)])
## ****后续的数据库获取，可以引入from app.db.db_context import get_db_conn ，使用get_db_conn获取session****
## crud_user.list_users(get_db_conn())

## 为了使用局部实例，也就是每次请求时初始化局部变量，只要这个接口有局部请求量的调用，可以在单个接口中初始化
## 否则，如果所有接口都使用，则可以在路由实例中初始化，例如：
## router = APIRouter(prefix="/users", tags=["users"],dependencies=[Depends(get_db),Depends(get_store)])
router = APIRouter(prefix="/users", tags=["users"],
                   dependencies=[
                       Depends(get_db),
                       Depends(set_samp_req_cv_var)
                   ])


## 接口鉴权
## @router.post("", response_model=UserOut, dependencies=[Depends(require_perm("user:write"))])
## require_perm用于接口鉴权，如果不需要鉴权，则去掉 dependencies



class UserIn(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    class Config:
        from_attributes = True

@router.post("", response_model=UserOut)
async def create_user_endpoint(data: UserIn):
    u = await crud_user.create_user(get_db_conn(), data.username, data.email, data.password)
    return u

@router.get("", response_model=List[UserOut])
async def list_users_endpoint():
## 如果是全局量，那我们需要改为如下定义
# async def list_users_endpoint():
    si_loc :sample_ins = get_samp_req_cv_var()
    si_loc.calcu(10)
    result = si_loc.get_summ_num()

# 如果是全局量，可以使用下行方式
#     app.state.store.calcu(100)
    structlog.get_logger().info(f"store FINISHED : {result}")
    return await crud_user.list_users(get_db_conn())

@router.get("/{user_id}", response_model=UserOut)
async def get_user_endpoint(user_id: int):
    u = await crud_user.get_user_by_id(get_db_conn(), user_id)
    if not u:
        raise HTTPException(status_code=404, detail="Not found")
    return u

@router.delete("/{user_id}", dependencies=[Depends(require_perm("user:write"))])
async def delete_user_endpoint(user_id: int):
    await crud_user.delete_user(get_db_conn(), user_id)
    return {"deleted": True}
