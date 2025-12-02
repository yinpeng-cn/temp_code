
# 异构计算 + 推理统一平台（最终工程结构文档与编程指南 · 完整版）

本文件为企业级交付版本，涵盖平台架构、目录结构、Compute/Inference/Scheduler 的使用方式、API 手册、部署与运维、平台适配与未来扩展。

---

# A. 平台概览与总体架构

本平台旨在统一管理 **数学计算（Compute）** 与 **模型推理（Inference）**，并可运行在三类异构硬件平台上：

- **x86_64 + NVIDIA（多 GPU 可扩展）**
- **x86_64 + Ascend 310（可混挂 NVIDIA）**
- **RK SoC（RK3399Pro / RK3576 / RK3588 等）**

系统自动识别当前平台，根据配置文件选择：

- 数值计算后端：`torch_cuda → numba → numpy`
- 推理框架：`pytorch → ascend → rknn → openvino → cpu`

统一调度入口：

```
UnifiedScheduler → ComputeManager / InferenceManager
```

业务调用方式：

```
routers → services → unified_scheduler
```

---

# B. 工程目录结构（最终版）

```
app/
├── main.py
│
├── core/
│   ├── settings.py
│   ├── middleware.py
│   ├── dependencies.py
│   ├── exceptions.py
│   └── security.py
│
├── configs/
│   ├── runtime_tasks.yaml
│   ├── accelerator_config.yaml
│   ├── framework_config.yaml
│   └── __init__.py
│
├── compute/
│   ├── backend_base.py
│   ├── backend_numpy.py
│   ├── backend_numba.py
│   ├── backend_torch.py
│   ├── backend_factory.py
│   ├── compute_manager.py
│   ├── compute_registry.py
│   ├── task_registry.py
│   └── __init__.py
│
├── inference/
│   ├── runtime_config.py
│   ├── config_loader.py
│   ├── engine_factory.py
│   ├── manager.py
│   ├── engines/
│   │   ├── pytorch_engine.py
│   │   ├── rknn_engine.py
│   │   ├── mindspore_ascend_engine.py
│   │   ├── openvino_cpu_engine.py
│   │   └── __init__.py
│   └── __init__.py
│
├── scheduler/
│   ├── unified_manager.py
│   ├── graph_scheduler.py
│   └── __init__.py
│
├── routers/
│   ├── compute.py
│   ├── infer.py
│   ├── health.py
│   └── __init__.py
│
├── services/
│   ├── cutting_service.py
│   ├── infer_service.py
│   └── __init__.py
│
├── cutting/
│   ├── cutting.py
│   └── __init__.py
│
└── utils/
    ├── logging.py
    ├── types.py
    └── __init__.py
```

---

# C. 配置体系（统一管理 Compute + Inference）

## 1. runtime_tasks.yaml（关键配置）

```yaml
current_platform: x86_nvidia

platforms:
  x86_nvidia:
    compute_backend:
      default_type: "torch"
      use_cuda: true
    tasks:
      cutting:
        kind: compute
        preferred_backends: ["torch_cuda","numba","numpy"]
      co_predict:
        kind: inference
        preferred_frameworks: ["pytorch","openvino_cpu"]

  x86_ascend:
    compute_backend:
      default_type: "numba"
    tasks:
      co_predict:
        kind: inference
        preferred_frameworks: ["ascend","pytorch","openvino_cpu"]

  rk_soc:
    compute_backend:
      default_type: "numba"
    tasks:
      co_predict:
        kind: inference
        preferred_frameworks: ["rknn","cpu"]
```

---

## 2. accelerator_config.yaml

```yaml
devices:
  - id: nvidia_4060
    type: gpu
    capabilities: ["cuda","fp16"]
    max_concurrency: 4

  - id: ascend_310
    type: npu
    capabilities: ["ascend","mindspore"]
    max_concurrency: 2

  - id: rk3588_npu
    type: npu
    capabilities: ["rknn"]
    max_concurrency: 1
```

---

# D. Compute 子系统编程指南

## 1. 注册新的计算任务

```python
from app.compute.task_registry import register_task

@register_task("cutting")
def cutting_entry(payload, backend):
    x = backend.tensor(payload["values"])
    return (x * 2).sum()
```

## 2. 调用计算任务（服务层）

```python
from app.scheduler.unified_manager import unified_scheduler

async def cutting_service(req):
    return await unified_scheduler.submit_math_task("cutting", req.dict())
```

## 3. 后端自动选择逻辑

```
torch_cuda 可用 → 用 torch
否则 numba 可用 → 用 numba
否则 numpy fallback
```

---

# E. Inference 子系统编程指南

## 1. 注册推理引擎

每个平台对应一个 Engine 类：

```
pytorch_engine.py
rknn_engine.py
mindspore_ascend_engine.py
```

## 2. 调用推理任务

```python
res = await unified_scheduler.submit_inference("co_predict", payload)
```

## 3. 自动选择顺序

例如 x86_nvidia：

```
pytorch → openvino → cpu
```

RK：

```
rknn → cpu
```

Ascend：

```
ascend → pytorch → cpu
```

---

# F. Scheduler（统一调度 + DAG）

## 1. 统一调度入口

```python
from app.scheduler.unified_manager import unified_scheduler

await unified_scheduler.submit_math_task("cutting", data)
await unified_scheduler.submit_inference("co_predict", data)
```

## 2. DAG 调度示例

```python
from app.scheduler.graph_scheduler import GraphNode, GraphScheduler

nodeA = GraphNode("A","math_task","cutting",payload)
nodeB = GraphNode("B","infer","co_predict",payload,deps=["A"])
result = await GraphScheduler().run({"A":nodeA,"B":nodeB})
```

---

# G. API 使用手册（FastAPI）

## 1. `/compute/run` — 通用计算接口

```
POST /compute/run
```

### Request
```json
{
  "task": "cutting",
  "payload": {"values":[1,2,3]}
}
```

### Response
```json
{
  "backend": "torch_cuda",
  "output": ...
}
```

---

## 2. `/infer/run` — 推理接口

```
POST /infer/run
```

### Request
```json
{
  "task": "co_predict",
  "data": {...}
}
```

### Response
```json
{
  "framework": "pytorch",
  "output": ...
}
```

---

## 3. `/scheduler/run_graph`

```
POST /scheduler/run_graph
```

用于执行 DAG 工作流。

---

# H. 部署与运维（结合 FastAPI 最佳实践）

## 1. 生产部署（Gunicorn + Uvicorn）

```bash
gunicorn app.main:app -k uvicorn.workers.UvicornWorker   --workers 8 --bind 0.0.0.0:8000
```

## 2. GPU 专用进程绑定

```bash
CUDA_VISIBLE_DEVICES=0 taskset -c 8-15 gunicorn ...
```

## 3. 健康检查

```
/health/live
/health/ready
/health/device
```

## 4. 追踪与日志（structlog）

- 请求 ID
- 设备选择
- backend/framework
- compute/infer latency

## 5. Prometheus

- compute_queue_length
- inference_queue_length
- device_utilization

---

# I. 平台适配总结

平台 | 计算后端 | 推理后端
---|---|---
x86+nvidia | torch_cuda | pytorch
x86+ascend | numba | ascend
RK SoC | numba+numpy | rknn

均由配置自动选择。

---

# J. 扩展指南

- 增加 TensorRT 后端
- 增加 OpenCL（RK Mali GPU）
- 增加多模型流水线
- 模型热更新（engine reload）
- 分布式调度（K8S + Ray）

---

# 完整文档结束
