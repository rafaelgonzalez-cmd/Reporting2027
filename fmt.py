"""Formato numérico en español: redondeo half-up, paréntesis para negativos y signos."""
import math
from decimal import Decimal, ROUND_HALF_UP

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
ABR = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DASH = "—"
MINUS = "−"


def ok(v):
    if v is None:
        return False
    try:
        return not math.isnan(float(v))
    except (TypeError, ValueError):
        return False


def rnd(v, d=0):
    q = Decimal(1).scaleb(-d)
    return Decimal(str(float(v))).quantize(q, rounding=ROUND_HALF_UP)


def _grp(v, d=0):
    r = rnd(abs(float(v)), d)
    return f"{r:,.{d}f}"


def n0(v):
    if not ok(v):
        return DASH
    r = rnd(v, 0)
    return ("-" if r < 0 else "") + _grp(v, 0) if r != 0 else "0"


def par(v):
    """Negativos entre paréntesis: (1,000)."""
    if not ok(v):
        return DASH
    r = rnd(v, 0)
    if r == 0:
        return "0"
    return f"({_grp(v)})" if r < 0 else _grp(v)


def msgn(v):
    """Variación en moneda: +6,000 / (1,000) / 0."""
    if not ok(v):
        return DASH
    r = rnd(v, 0)
    if r == 0:
        return "0"
    return f"({_grp(v)})" if r < 0 else f"+{_grp(v)}"


def cur(v):
    return DASH if not ok(v) else "$" + _grp(v) if rnd(v, 0) >= 0 else "-$" + _grp(v)


def pc(v, d=1):
    return DASH if not ok(v) else f"{rnd(float(v) * 100, d):.{d}f}%"


def spc(v, d=1):
    if not ok(v):
        return DASH
    r = rnd(float(v) * 100, d)
    return f"+{r:.{d}f}%" if r > 0 else (f"{MINUS}{abs(r):.{d}f}%" if r < 0 else f"{r:.{d}f}%")


def ppd(v, d=1):
    """Diferencia de fracciones en puntos porcentuales: +1.3 pp."""
    if not ok(v):
        return DASH
    r = rnd(float(v) * 100, d)
    s = f"+{r:.{d}f}" if r > 0 else (f"{MINUS}{abs(r):.{d}f}" if r < 0 else f"{r:.{d}f}")
    return s + " pp"


def dsgn(v, d=0, suffix=""):
    if not ok(v):
        return DASH
    r = rnd(v, d)
    body = f"{abs(r):,.{d}f}"
    return (f"+{body}" if r > 0 else (f"{MINUS}{body}" if r < 0 else body)) + suffix


def mx(v, d=2):
    return DASH if not ok(v) else f"{rnd(v, d):.{d}f}x"


def dd(v):
    return DASH if not ok(v) else f"{rnd(v, 1):.1f}"
