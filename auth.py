"""Roles por correo. La autorización se verifica también en el servidor (require_admin)."""
from dataclasses import dataclass
from typing import Optional
from config import Settings


@dataclass
class User:
    email: str
    name: str
    role: str  # "admin" | "viewer"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class NotAuthorized(Exception):
    pass


def role_for(email: str, s: Settings) -> Optional[str]:
    e = (email or "").strip().lower()
    if not e:
        return None
    if e in s.admin_emails:
        return "admin"
    if e in s.viewer_emails:
        return "viewer"
    if "@" in e and e.split("@", 1)[1] in s.viewer_domains:
        return "viewer"
    return None


def dev_mode_allowed(s: Settings) -> bool:
    return s.app_env == "dev" and bool(s.dev_user_email)


def require_admin(user: Optional[User]) -> None:
    """Debe llamarse al inicio de CUALQUIER función que escriba en Google Sheets."""
    if user is None or user.role != "admin":
        raise NotAuthorized("Solo el administrador puede editar.")
