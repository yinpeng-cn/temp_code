from typing import Dict, Set
PERMISSIONS: Dict[str, Set[str]] = {
    "admin": {"demo:read", "demo:write", "audit:read", "user:read", "user:write"},
    "user": {"demo:read", "user:read"},
}
def role_has(permission: str, role: str) -> bool:
    return permission in PERMISSIONS.get(role, set())
