"""Limpieza con pandas y selección de periodos."""
from dataclasses import dataclass
import math
import pandas as pd

TEXT = {"empresa", "cerrado", "proveedor", "estado_fijos", "estado_mb", "estado_pe", "color", "texto",
        "tipo", "actualizado_por", "actualizado_en"}


def _table(raw, header_row, first_row):
    if len(raw) < first_row:
        return pd.DataFrame()
    header = [str(h).strip() if h is not None else "" for h in raw[header_row - 1]]
    rows = [list(r) + [None] * (len(header) - len(r)) for r in raw[first_row - 1:]]
    df = pd.DataFrame([r[:len(header)] for r in rows], columns=header)
    df = df.loc[:, [c for c in df.columns if c]]
    if "empresa" in df:
        df = df[df["empresa"].astype(str).str.strip().replace({"None": ""}) != ""].copy()
    for c in df.columns:
        if c in TEXT or c.startswith("chk_"):
            df[c] = df[c].apply(lambda v: "" if v is None or (isinstance(v, float) and math.isnan(v)) else str(v).strip())
        else:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.reset_index(drop=True)


@dataclass
class Frames:
    datos: pd.DataFrame
    prov: pd.DataFrame
    pres: pd.DataFrame
    comments: pd.DataFrame
    params: dict


def load_frames(raw: dict) -> Frames:
    par = raw.get("Parametros", [])
    def cell(r, c):
        try:
            v = par[r][c]
            return float(v)
        except (IndexError, TypeError, ValueError):
            return None
    params = {"fijos_verde": cell(4, 11), "fijos_amarillo": cell(5, 11), "mb_amarillo": cell(6, 11),
              "pe_verde": cell(7, 11), "pe_amarillo": cell(8, 11)}
    return Frames(_table(raw["Datos"], 4, 5), _table(raw["Proveedores"], 4, 5), _table(raw["Presupuesto"], 4, 5),
                  _table(raw["Comentarios"], 1, 2), params)


def visible(df: pd.DataFrame, is_admin: bool) -> pd.DataFrame:
    return df if is_admin else df[df["cerrado"].str.lower().isin(["sí", "si"])]


def options(frames: Frames, is_admin: bool):
    """{empresa: {anio: [meses]}} con lo que el usuario puede ver."""
    d = visible(frames.datos, is_admin)
    out = {}
    for (e, a), g in d.groupby(["empresa", "anio"]):
        out.setdefault(e, {})[int(a)] = sorted(int(m) for m in g["mes"].dropna().unique())
    return out


def get_period(frames: Frames, empresa: str, anio: int, mes: int, is_admin: bool):
    d = visible(frames.datos, is_admin)
    d = d[d["empresa"] == empresa]
    cur_df = d[(d["anio"] == anio) & (d["mes"] == mes)]
    if cur_df.empty:
        return None
    cur = cur_df.iloc[-1]
    prev_df = d[d["periodo"] == cur["periodo_ant"]]
    prev = prev_df.iloc[-1] if not prev_df.empty else None
    hist = d[(d["anio"] == anio) & (d["mes"] <= mes)].sort_values("mes")

    def provs(row):
        if row is None:
            return pd.DataFrame()
        p = frames.prov
        return p[(p["empresa"] == empresa) & (p["periodo"] == row["periodo"])]

    pr = frames.pres
    pres_df = pr[(pr["empresa"] == empresa) & (pr["periodo"] == cur["periodo"])] if not pr.empty else pr
    return dict(cur=cur, prev=prev, hist=hist, provs=provs(cur), provs_prev=provs(prev),
                pres=None if pres_df.empty else pres_df.iloc[-1])


def comments_for(frames: Frames, empresa, anio, mes):
    c = frames.comments
    out = {}
    if c.empty:
        return out
    c = c[(c["empresa"] == empresa) & (c["anio"] == anio) & (c["mes"] == mes)].sort_values(["seccion", "orden"])
    for _, r in c.iterrows():
        sec = int(r["seccion"]) if not pd.isna(r["seccion"]) else None
        out.setdefault((sec, r["tipo"]), []).append({"color": r["color"], "texto": r["texto"], "orden": r["orden"]})
    return out
