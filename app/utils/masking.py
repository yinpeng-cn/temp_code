import re
REDACTED = "[REDACTED]"
SENSITIVE_BODY_KEYS = {"password", "new_password", "old_password", "token", "secret"}

def mask_dict(d: dict) -> dict:
    res = {}
    for k, v in d.items():
        if isinstance(v, dict):
            res[k] = mask_dict(v)
        elif isinstance(v, str) and (k.lower() in SENSITIVE_BODY_KEYS):
            res[k] = REDACTED
        else:
            if isinstance(v, str) and re.search(r"(eyJ|Bearer\s+)[A-Za-z0-9\-_.]+", v):
                res[k] = REDACTED
            else:
                res[k] = v
    return res
