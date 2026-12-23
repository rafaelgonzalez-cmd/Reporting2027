from pathlib import Path
from data.source import ExcelFileSource
from data.model import load_frames, get_period, comments_for
from report.metrics import build_context
from report.render import render_html

FIX = Path(__file__).parent / "fixtures"


def frames(csv=True):
    src = ExcelFileSource(str(FIX / "ejemplo.xlsx"), str(FIX / "comentarios_feb2027.csv") if csv else "")
    return load_frames(src.load_raw())


def render(empresa="Empresa ejemplo", anio=2027, mes=2, admin=True, csv=True, tag=False):
    fr = frames(csv)
    d = get_period(fr, empresa, anio, mes, admin)
    ctx = build_context(d, comments_for(fr, empresa, anio, mes), fr.params, empresa, anio, mes, tag)
    return render_html(ctx), ctx
