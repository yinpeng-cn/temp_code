from typing import Dict, List
import structlog

from .config_loader import (
    load_accelerator_config,
    load_frameworks_config,
    load_tasks_config,
    AcceleratorConfig,
    FrameworksConfig,
    TasksConfig,
    DeviceConfig,
)

log = structlog.get_logger()


class InferenceRegistry:
    """设备 / 框架 / 任务 注册中心"""

    def __init__(self) -> None:
        self.accel: AcceleratorConfig = load_accelerator_config()
        self.frameworks: FrameworksConfig = load_frameworks_config()
        self.tasks: TasksConfig = load_tasks_config()

        self.dev_by_id: Dict[str, DeviceConfig] = {d.id: d for d in self.accel.devices}
        self.fw_by_name = {f.name: f for f in self.frameworks.frameworks}
        self.task_by_name = {t.name: t for t in self.tasks.tasks}

        log.info(
            "inference_registry_initialized",
            devices=len(self.dev_by_id),
            frameworks=len(self.fw_by_name),
            tasks=len(self.task_by_name),
        )

    def select_devices_for_task(self, task_name: str) -> List[DeviceConfig]:
        task = self.task_by_name.get(task_name)
        if not task:
            log.warning("task_not_found", task_name=task_name)
            return []

        required = set(task.required_capabilities)
        candidate_ids = set()

        for fw_name in task.preferred_frameworks:
            fw = self.fw_by_name.get(fw_name)
            if not fw:
                continue
            for dev in self.accel.devices:
                if dev.type in fw.can_run_on_types and (
                    not fw.preferred_vendors or dev.vendor in fw.preferred_vendors
                ):
                    candidate_ids.add(dev.id)

        if not candidate_ids:
            for dev in self.accel.devices:
                if dev.role in ("infer", "both"):
                    candidate_ids.add(dev.id)

        result: List[DeviceConfig] = []
        for dev_id in candidate_ids:
            dev = self.dev_by_id[dev_id]
            if required.issubset(set(dev.capabilities)):
                result.append(dev)

        return result


registry = InferenceRegistry()
