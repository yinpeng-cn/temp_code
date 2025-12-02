from typing import Dict
import asyncio
from app.scheduler.unified_manager import unified_scheduler


class GraphNode:
    def __init__(self, node_id, kind, task_name=None, func=None, payload=None, deps=None):
        self.node_id = node_id
        self.kind = kind  # "math_task" / "math_func" / "infer"
        self.task_name = task_name
        self.func = func
        self.payload = payload
        self.deps = deps or []
        self.result = None


class GraphScheduler:
    def __init__(self):
        pass

    async def run(self, nodes: Dict[str, GraphNode]):
        # 拓扑排序 + 并行执行节点
        indegree = {nid: len(n.deps) for nid, n in nodes.items()}
        ready = [nid for nid, deg in indegree.items() if deg == 0]

        results = {}

        while ready:
            parallel = ready[:]  # 并行节点
            ready.clear()

            tasks = []
            for nid in parallel:
                node = nodes[nid]
                tasks.append(self._run_node(node))

            outs = await asyncio.gather(*tasks)

            # 收集结果
            for nid, out in outs:
                results[nid] = out
                nodes[nid].result = out

            # 更新 indegree
            for nid in parallel:
                for next_id, node in nodes.items():
                    if nid in node.deps:
                        indegree[next_id] -= 1
                        if indegree[next_id] == 0:
                            ready.append(next_id)

        return results

    async def _run_node(self, node: GraphNode):
        if node.kind == "math_task":
            out = await unified_scheduler.submit_math_task(node.task_name, node.payload)
        elif node.kind == "math_func":
            out = await unified_scheduler.submit_math_func(node.func, node.payload)
        elif node.kind == "infer":
            out = await unified_scheduler.submit_inference(node.task_name, node.payload)
        else:
            raise ValueError("Invalid node kind")
        return node.node_id, out
