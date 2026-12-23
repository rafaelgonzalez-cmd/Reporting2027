import re
import pandas as pd
import pytest
from auth import User, NotAuthorized, role_for
from config import Settings
from comments import save_section
from data.model import get_period, options, comments_for
from data.source import ExcelFileSource
from tests.helpers import frames, render, FIX


def test_enero_es_mes_base():
    h, ctx = render(mes=1)
    assert not ctx["has_prev"] and "Mes base" in h
    assert "Comparativo contra" not in h
    assert "$90,000" in h and "21.7" in h   # devengado total y días de inventario de enero


def test_viewer_solo_meses_cerrados():
    fr = frames()
    fr.datos.loc[fr.datos["mes"] == 2, "cerrado"] = "No"
    assert options(fr, False)["Empresa ejemplo"][2027] == [1]
    assert options(fr, True)["Empresa ejemplo"][2027] == [1, 2]
    assert get_period(fr, "Empresa ejemplo", 2027, 2, False) is None


def test_roles():
    s = Settings(admin_emails=["yo@x.com"], viewer_emails=["a@x.com"], viewer_domains=["holding.com"])
    assert role_for("YO@x.com", s) == "admin" and role_for("a@x.com", s) == "viewer"
    assert role_for("b@holding.com", s) == "viewer" and role_for("c@otro.com", s) is None and role_for("", s) is None


def test_solo_admin_escribe(tmp_path):
    src = ExcelFileSource(str(FIX / "ejemplo.xlsx"), str(tmp_path / "c.csv"))
    viewer, admin = User("v@x.com", "V", "viewer"), User("a@x.com", "A", "admin")
    with pytest.raises(NotAuthorized):
        save_section(src, viewer, "Empresa ejemplo", 2027, 2, 2, lectura="hola")
    with pytest.raises(NotAuthorized):
        save_section(src, None, "Empresa ejemplo", 2027, 2, 2, lectura="hola")
    save_section(src, admin, "Empresa ejemplo", 2027, 2, 2, lectura="Mi análisis <b>x</b>")
    save_section(src, admin, "Empresa ejemplo", 2027, 2, 1, mensajes=["Uno", "Dos"], semaforos=[("Rojo", "Alerta"), ("Gris", "")])
    fr = load(src)
    c = comments_for(fr, "Empresa ejemplo", 2027, 2)
    assert c[(2, "lectura")][0]["texto"] == "Mi análisis <b>x</b>"
    assert [m["texto"] for m in c[(1, "mensaje_clave")]] == ["Uno", "Dos"]
    assert [(s["color"], s["texto"]) for s in c[(1, "semaforo")]] == [("Rojo", "Alerta")]
    save_section(src, admin, "Empresa ejemplo", 2027, 2, 2, lectura="")   # borrar
    assert (2, "lectura") not in comments_for(load(src), "Empresa ejemplo", 2027, 2)
    with pytest.raises(ValueError):
        save_section(src, admin, "Empresa ejemplo", 2027, 2, 2, lectura="x" * 1001)


def load(src):
    from data.model import load_frames
    return load_frames(src.load_raw())


def test_texto_manual_se_escapa():
    fr = frames(False)
    fr.comments = pd.DataFrame([dict(empresa="Empresa ejemplo", anio=2027, mes=2, seccion=2, tipo="lectura", orden=1,
                                     color="", texto="<script>alert(1)</script>\nsegunda línea")])
    from report.metrics import build_context
    from report.render import render_html
    d = get_period(fr, "Empresa ejemplo", 2027, 2, True)
    h = render_html(build_context(d, comments_for(fr, "Empresa ejemplo", 2027, 2), fr.params, "Empresa ejemplo", 2027, 2))
    assert "<script>alert" not in h and "&lt;script&gt;" in h and "<br>segunda línea" in h


def test_sin_presupuesto_ni_costo_ni_proveedores():
    fr = frames(False)
    fr.pres = fr.pres.iloc[0:0]
    fr.prov = fr.prov.iloc[0:0]
    for k in ("costo_ventas", "iimp", "ifmp", "dev_mp"):
        fr.datos.loc[fr.datos["mes"] == 2, k] = 0
    from report.metrics import build_context
    from report.render import render_html
    d = get_period(fr, "Empresa ejemplo", 2027, 2, True)
    h = render_html(build_context(d, {}, fr.params, "Empresa ejemplo", 2027, 2))
    assert "no registra costo de ventas" in h and "Aún no se capturan proveedores" in h and "Sin presupuesto cargado" in h


def test_grafica_acumula_meses():
    h1, _ = render(mes=1); h2, _ = render(mes=2)
    assert len(re.findall(r"<circle", h1)) == 1 and len(re.findall(r"<circle", h2)) == 2
    assert "<polyline" not in h1 and "<polyline" in h2
