from app.inference.config_loader import load_accelerator_config


def load_compute_device():
    cfg = load_accelerator_config()
    for dev in cfg.devices:
        if getattr(dev, "compute_device", False):
            return dev
    raise RuntimeError("No compute_device found in accelerator_config.yaml")