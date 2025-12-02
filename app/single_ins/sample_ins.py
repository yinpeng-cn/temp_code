##本文件定义全局量的使用方法
##1.文件中注册了一个线程安全的全局类，并生成一个实例store
##2.main中已经启用了lifespan，因此在lifespan中将store注册到全局app中；
## 2.1 *****注意，一旦使用全局量，则是整个fastapi生命周期的影响，一般不建议使用；
## 2.2 *****如果是请求的局部变量，则只需要在每次请求前进行初始化，请求完后自动释放；
##3.任意服务接口需要使用，针对2有两种用法，请回到main中的lifespan部分参考：
## 3.1 全局量，会修改main的lifespan
## 3.2 请求级轻量变量，请参考router目录下的user.py


import threading


class sample_ins:
    def __init__(self):
        # 内部累计值
        self._summ_num = 0
        # 用锁保证多线程下读写安全
        self._lock = threading.Lock()

    def calcu(self, value: int):
        """
        每次路由被调用时执行一次，用来更新 summ_num。
        这里以简单的累加为例，你可以换成自己的计算逻辑。
        """
        with self._lock:  # 加锁，保证多线程下不会乱
            self._summ_num += value

    def get_summ_num(self) -> int:
        """
        对外提供获取当前 summ_num 的方法。
        """
        with self._lock:
            return self._summ_num


# # 模块级单例：整个进程中只有这一份实例
# # 全局量才会使用这个实例化操作
# SAMPLE_INS = sample_ins()
#
# # 给每个请求创建一个“独立的 Store 实例”
# def get_store() -> Store:
#     # FastAPI 的 Depends 会在“每个请求”调用一次这个函数
#     # 所以每个请求都会拿到自己的 Store 对象
#     return SAMPLE_INS
