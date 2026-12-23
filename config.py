"""Configuración de la app a partir de st.secrets (o de un diccionario en pruebas)."""
from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass
class Settings:
    data_source: str = "gsheets"            # "gsheets" | "excel" (solo desarrollo y pruebas)
    spreadsheet_id: str = ""
    excel_path: str = ""
    comments_csv: str = ""                  # solo con data_source="excel"
    admin_emails: list = field(default_factory=list)
    viewer_emails: list = field(default_factory=list)
    viewer_domains: list = field(default_factory=list)
    allow_viewer_download: bool = False
    show_simulated_tag: bool = False
    app_env: str = "prod"                   # "dev" permite DEV_USER_EMAIL; nunca en prod
    dev_user_email: str = ""
    cache_ttl: int = 300


def _lower(xs):
    return [str(x).strip().lower() for x in (xs or [])]


def load_settings(secrets: Mapping[str, Any]) -> Settings:
    g = lambda k, d=None: secrets[k] if k in secrets else d
    return Settings(
        data_source=g("data_source", "gsheets"),
        spreadsheet_id=g("spreadsheet_id", ""),
        excel_path=g("excel_path", ""),
        comments_csv=g("comments_csv", ""),
        admin_emails=_lower(g("ADMIN_EMAILS", [])),
        viewer_emails=_lower(g("VIEWER_EMAILS", [])),
        viewer_domains=_lower(g("VIEWER_DOMAINS", [])),
        allow_viewer_download=bool(g("ALLOW_VIEWER_DOWNLOAD", False)),
        show_simulated_tag=bool(g("SHOW_SIMULATED_TAG", False)),
        app_env=str(g("APP_ENV", "prod")).lower(),
        dev_user_email=str(g("DEV_USER_EMAIL", "")).strip().lower(),
        cache_ttl=int(g("CACHE_TTL", 300)),
    )
