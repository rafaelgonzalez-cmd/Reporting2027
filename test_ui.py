"""Prueba de humo de la interfaz con Streamlit AppTest (modo desarrollo, fuente Excel)."""
import shutil
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def run(tmp_path, email, admin=True):
    shutil.copy(ROOT / "tests/fixtures/comentarios_feb2027.csv", tmp_path / "c.csv")
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.secrets["data_source"] = "excel"
    at.secrets["excel_path"] = str(ROOT / "tests/fixtures/ejemplo.xlsx")
    at.secrets["comments_csv"] = str(tmp_path / "c.csv")
    at.secrets["APP_ENV"] = "dev"
    at.secrets["DEV_USER_EMAIL"] = email
    at.secrets["ADMIN_EMAILS"] = ["admin@x.com"]
    at.secrets["VIEWER_EMAILS"] = ["dir@x.com"]
    return at.run()


def test_admin_ve_tabs_y_selectores(tmp_path):
    at = run(tmp_path, "admin@x.com")
    assert not at.exception
    assert [s.label for s in at.selectbox][:3] == ["Empresa", "Año", "Mes"]
    assert [t.label for t in at.tabs] == ["Reporte", "Editar comentarios"]


def test_visualizador_sin_edicion(tmp_path):
    at = run(tmp_path, "dir@x.com")
    assert not at.exception
    assert len(at.tabs) == 0 and len(at.get("download_button")) == 0


def test_sin_autorizar(tmp_path):
    at = run(tmp_path, "intruso@x.com")
    assert any("No tienes acceso" in e.value for e in at.error)
