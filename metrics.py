"""Arma el contexto del reporte: solo comparativos y formato; los indicadores ya vienen de la hoja Datos."""
import html as _html
import pandas as pd
from markupsafe import Markup, escape
from .fmt import *
from .fmt import _grp

COLOR_CLS = {"verde": "g", "amarillo": "y", "rojo": "r", "gris": "n"}
STATUS_TXT = {
    "fijos": {"Verde": "Favorable", "Amarillo": "Desfavorable", "Rojo": "Muy desfavorable", "Gris": "Sin presupuesto"},
    "mb": {"Verde": "Favorable", "Amarillo": "Ligeramente por debajo", "Rojo": "Por debajo", "Gris": "Sin presupuesto"},
    "pe": {"Verde": "Por encima", "Amarillo": "Cerca del equilibrio", "Rojo": "Por debajo del equilibrio", "Gris": "Sin presupuesto"},
}


def C(v, cls="", html=False):
    return {"v": v, "cls": cls, "html": html}


def R(cells, cls=""):
    return {"cells": [c if isinstance(c, dict) else C(c) for c in cells], "cls": cls}


def T(head, rows):
    return {"head": head, "rows": rows}


def _num(v):
    try:
        f = float(v)
        return None if pd.isna(f) else f
    except (TypeError, ValueError):
        return None


def prev_ym(anio, mes):
    return (anio - 1, 12) if mes == 1 else (anio, mes - 1)


def caja_svg(hist, anio):
    pts = [(int(r["mes"]), float(r["dias_caja"])) for _, r in hist.iterrows() if ok(r["dias_caja"])]
    ymin, ymax = 30, 60
    if pts:
        while min(v for _, v in pts) < ymin:
            ymin -= 15
        while max(v for _, v in pts) > ymax:
            ymax += 15
    X = lambda m: 40 + (m - 1) * 340 / 11
    Y = lambda v: 110 - (v - ymin) / (ymax - ymin) * 90
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    mid = (ymin + ymax) / 2
    s = ['<svg viewBox="0 0 400 140" width="100%" style="max-width:520px" role="img" aria-label="Días de caja por mes">',
         '<g style="stroke:var(--bd)"><line x1="40" y1="20" x2="385" y2="20"/><line x1="40" y1="65" x2="385" y2="65"/><line x1="40" y1="110" x2="385" y2="110"/></g>',
         '<g style="fill:var(--mu);font-size:10px" text-anchor="middle">',
         f'<text x="14" y="23">{f(ymax)}</text><text x="14" y="68">{f(mid)}</text><text x="14" y="113">{f(ymin)}</text>']
    s += [f'<text x="{f(X(m))}" y="128">{ABR[m-1].capitalize()}</text>' for m in range(1, 13)]
    s.append("</g>")
    if len(pts) > 1:
        s.append('<polyline points="' + " ".join(f"{f(X(m))},{f(Y(v))}" for m, v in pts) +
                 '" style="fill:none;stroke:var(--ac);stroke-width:2"/>')
    s.append('<g style="fill:var(--ac)">' + "".join(f'<circle cx="{f(X(m))}" cy="{f(Y(v))}" r="4"/>' for m, v in pts) + "</g>")
    s.append('<g text-anchor="middle" style="fill:var(--tx);font-size:11px">' +
             "".join(f'<text x="{f(X(m))}" y="{f(Y(v) - 10)}">{dd(v)}</text>' for m, v in pts) + "</g></svg>")
    return Markup("".join(s))


def build_context(d, comments, params, empresa, anio, mes, show_tag=False):
    cur_, prev = d["cur"], d["prev"]
    has_prev = prev is not None
    py, pm = prev_ym(anio, mes)
    ab = ABR[pm - 1]
    N, P = MESES[mes - 1].capitalize(), MESES[pm - 1].capitalize()
    cv = lambda k: _num(cur_[k]) if k in cur_.index else None
    pv = lambda k: _num(prev[k]) if has_prev and k in prev.index else None
    dif = lambda k: (cv(k) - pv(k)) if ok(cv(k)) and ok(pv(k)) else None
    rdif = lambda k, n: (float(rnd(cv(k), n)) - float(rnd(pv(k), n))) if ok(cv(k)) and ok(pv(k)) else None  # diferencia de lo que se ve en pantalla
    vp = lambda k: (cv(k) / pv(k) - 1) if ok(cv(k)) and ok(pv(k)) and pv(k) != 0 else None
    cls_up = lambda x, hi=True: "" if not ok(x) or round(float(x), 6) == 0 else ("up" if (x > 0) == hi else "dn")
    heads = lambda *a: list(a)

    ctx = dict(empresa=empresa, anio=anio, mes_cap=N, show_tag=show_tag, has_prev=has_prev,
               prev_label=f"{MESES[pm-1]} {py}", ab=ab, P=P, N=N)

    # ---- 1. KPIs
    cmp_ = lambda txt: f"{txt} vs. {ab}" if has_prev else ""
    def sub(*parts):
        return " · ".join(p for p in parts if p)
    cxp_v = vp("cxp_fin_total") if not ok(pv("cxp_fin_total")) else vp("cxp_fin_total")
    if ok(cv("cxp_ini_total")) and cv("cxp_ini_total") != 0:
        cxp_v = cv("cxp_fin_total") / cv("cxp_ini_total") - 1
    vd = cv("cxp_var_total")
    vd_s = f"{'+' if vd >= 0 else MINUS}${_grp(vd)}" if ok(vd) else DASH
    kpis = [
        dict(label="Gasto devengado", value=cur(cv("dev_total")),
             sub=sub(f"{spc(vp('dev_total'))} vs. {ab}" if has_prev else "", f"{pc(cv('dev_total_pct'))} de ventas")),
        dict(label="Gasto pagado", value=cur(cv("pag_total")),
             sub=sub(f"{spc(vp('pag_total'))} vs. {ab}" if has_prev else "", f"{pc(cv('pct_total'))} de lo devengado")),
        dict(label="Cuentas por pagar", value=cur(cv("cxp_fin_total")),
             sub=f"{spc(cxp_v)} vs. {ab} ({vd_s})"),
        dict(label="Costo de ventas", value=cur(cv("costo_ventas")),
             sub=sub(f"{spc(vp('costo_ventas'))} vs. {ab}" if has_prev else "", f"{pc(cv('costo_pct'))} de ventas")),
        dict(label="Margen bruto", value=pc(cv("mb_pct")),
             sub=f"{ppd(dif('mb_pct'))} vs. {ab}" if has_prev else "Mes base", cls=cls_up(dif("mb_pct"))),
        dict(label="Margen neto", value=pc(cv("margen_neto")),
             sub=sub(f"{ppd(dif('margen_neto'))} vs. {ab}" if has_prev else "", cur(cv("util_neta"))), cls=cls_up(dif("margen_neto"))),
        dict(label="Días de inventario", value=dd(cv("dio")),
             sub=sub(f"{dd(pv('dio'))} en {ab}" if has_prev else "", "base 30 días")),
        dict(label="Días de caja", value=dd(cv("dias_caja")),
             sub=sub(f"{dd(pv('dias_caja'))} en {ab}" if has_prev else "", "base 30 días")),
    ]
    ctx["kpis"] = kpis

    # ---- 2. Devengado vs pagado
    cats = [("Materia prima", "mp", ""), ("Operativo", "op", ""), ("Impuestos", "imp", ""),
            ("Subtotal sin capex", "sincapex", "t"), ("Capex", "capex", ""), ("Total", "total", "t")]
    head = heads("Clasificación", "Devengado", "Pagado", "Diferencia", "% pagado") + ([f"% pagado {ab}"] if has_prev else [])
    rows = []
    for lab, k, cl in cats:
        dev = "dev_" + k; pag = "pag_" + k
        cells = [lab, n0(cv(dev)), n0(cv(pag)), par(cv("dif_" + k)), pc(cv("pct_" + k))]
        if has_prev:
            cells.append(pc(pv("pct_" + k)))
        rows.append(R(cells, cl))
    ctx["t2"] = T(head, rows)
    ctx["t2m"] = T(["Mes", "Devengado", "Pagado", "Brecha"],
                   [R([MESES[int(r["mes"]) - 1].capitalize(), n0(r["dev_total"]), n0(r["pag_total"]), par(r["dif_total"])])
                    for _, r in d["hist"].iterrows()])
    ctx["concil"] = dict(dev=n0(cv("dev_total")), pag=n0(cv("pag_total")), var=n0(cv("dif_total")),
                         ini=n0(cv("cxp_ini_total")), fin=n0(cv("cxp_fin_total")), delta=msgn(cv("cxp_var_total")),
                         ok=str(cur_.get("chk_cxp", "")) == "OK")

    # ---- 3. Costo de ventas e inventarios
    ctx["no_cost"] = all((cv(k) or 0) == 0 for k in ("costo_ventas", "iimp", "ifmp", "dev_mp"))
    ctx["eq3"] = dict(iimp=n0(cv("iimp")), compras=n0(cv("compras")), ifmp=n0(cv("ifmp")), costo=n0(cv("costo_ventas")))
    def r3(lab, k, f, chg, cls=""):
        return R([lab, f(pv(k)) if has_prev else DASH, f(cv(k)), C(chg if has_prev else DASH, cls if has_prev else "")])
    rows3 = [
        r3("Costo de ventas / ventas", "costo_pct", pc, ppd(dif("costo_pct")), cls_up(dif("costo_pct"), False)),
        r3("Inventario promedio", "inv_prom", n0, dsgn(rdif("inv_prom", 0), 0)),
        r3("Rotación (veces)", "rotacion", lambda v: mx(v, 2), dsgn(rdif("rotacion", 2), 2)),
        r3("Días de inventario (base 30)", "dio", dd, dsgn(rdif("dio", 1), 1), cls_up(dif("dio"), False)),
        r3("Compras / consumo", "compras_consumo", lambda v: pc(v, 0), ppd(dif("compras_consumo"), 0), cls_up(dif("compras_consumo"), False)),
    ]
    ctx["t3"] = T(["Indicador", P, N, "Cambio"], rows3)

    # ---- 4. Proveedores (solo el mes actual)
    pr = d["provs"]
    prov_rows, prov_total = [], 0
    if not pr.empty:
        pr = pr.sort_values("rank_monto")
        prov_total = float(pr["monto"].sum())
        for _, r in pr.iterrows():
            nm = escape(str(r["proveedor"]))
            if r["llega80"] == 1:
                prov_rows.append(R([C(Markup(f"<b>{nm}</b>"), html=True), n0(r["monto"]), pc(r["pct_total"]),
                                    C(Markup(f"<b>{pc(r['pct_acum'])} ← llega al 80%</b>"), html=True)]))
            else:
                prov_rows.append(R([str(r["proveedor"]), n0(r["monto"]), pc(r["pct_total"]), pc(r["pct_acum"])]))
        prov_rows.append(R(["Total", n0(prov_total), "100%", ""], "t"))
    ctx["prov_total"] = cur(prov_total)
    ctx["t4"] = T(["Proveedor", "Monto", "% del total", "% acumulado"], prov_rows) if prov_rows else None

    # ---- 5. Estados financieros
    def er(lab, k, sg=1, cl=""):
        a, b = (pv(k) * sg if ok(pv(k)) else None), (cv(k) * sg if ok(cv(k)) else None)
        return R([lab, par(a) if has_prev else DASH, par(b), msgn(b - a) if ok(a) and ok(b) else DASH], cl)
    ctx["t5a"] = T(["Concepto", P, N, "Var."], [
        er("Ventas", "ventas"), er("Costo de ventas", "costo_ventas", -1), er("Utilidad bruta", "util_bruta", 1, "t"),
        er("Gastos operativos", "dev_op", -1), er("EBIT", "ebit", 1, "t"), er("Intereses", "intereses", -1),
        er("Impuestos", "dev_imp", -1), er("Utilidad neta", "util_neta", 1, "t")])
    def fr(lab, k, sg=1, cl=""):
        return R([lab, par(pv(k) * sg) if ok(pv(k)) else DASH, par(cv(k) * sg) if ok(cv(k)) else DASH], cl)
    ctx["t5b"] = T(["Concepto", P, N], [
        fr("Ingresos y cobranza", "ingresos"), fr("Pago de materia prima", "egr_mp", -1),
        fr("Pago de gastos operativos e impuestos", "egr_opimp", -1), fr("Flujo operativo", "flujo_op", 1, "t"),
        fr("Inversión (pago de capex)", "inversion"), fr("Financiación (amortización e intereses)", "financiacion"),
        fr("Aumento neto de efectivo", "aumento_neto", 1, "t"), fr("Efectivo inicial", "efectivo_ini"),
        fr("Efectivo final", "efectivo_fin", 1, "t")])
    mark = lambda row: " ✔" if row is not None and str(row.get("chk_flujo", "")) == "OK" else " ✖"
    def brow(lab, k):
        return R([lab, par(pv(k)) if has_prev else DASH, par(cv(k))])
    ctx["t5c"] = T(["Concepto", P, N], [
        brow("Utilidad neta", "br_un"), brow("+ Intereses (se muestran en financiación)", "br_int"),
        brow("− Aumento de cuentas por cobrar", "br_cxc"), brow("± Cambio en inventarios", "br_inv"),
        brow("+ Aumento de CxP operativa (gasto no pagado)", "br_cxp"),
        R(["Flujo operativo", (par(pv("br_total")) + mark(prev)) if has_prev else DASH, par(cv("br_total")) + mark(cur_)], "t")])

    # ---- 6. CxP
    cats6 = [("Materia prima", "mp"), ("Operativo", "op"), ("Impuestos", "imp"), ("Capex", "capex"), ("Total", "total")]
    h6 = ["Categoría"] + ([ABR[prev_ym(py, pm)[1] - 1].capitalize()] if has_prev else []) + \
         [ABR[pm - 1].capitalize(), ABR[mes - 1].capitalize(), f"Var. {ABR[mes-1]}"]
    r6 = []
    for lab, k in cats6:
        cells = [lab] + ([n0(pv("cxp_ini_" + k))] if has_prev else []) + [n0(cv("cxp_ini_" + k)), n0(cv("cxp_fin_" + k)),
                msgn(cv("cxp_fin_" + k) - cv("cxp_ini_" + k)) if ok(cv("cxp_fin_" + k)) and ok(cv("cxp_ini_" + k)) else DASH]
        r6.append(R(cells, "t" if k == "total" else ""))
    ctx["t6a"] = T(h6, r6)
    # proveedores con mayor saldo
    sup_rows = []
    if not pr.empty:
        top = pr[pr["rank_saldo"].notna()].sort_values("rank_saldo").head(5)
        pp_ = d["provs_prev"]
        prevmap = {str(r["proveedor"]).strip().lower(): _num(r["saldo"]) for _, r in pp_.iterrows()} if not pp_.empty else {}
        sum_c = sum(_num(r["saldo"]) or 0 for _, r in top.iterrows())
        sum_p = 0
        for _, r in top.iterrows():
            a = prevmap.get(str(r["proveedor"]).strip().lower(), 0 if has_prev and not pp_.empty else None)
            b = _num(r["saldo"]) or 0
            sum_p += a or 0
            sup_rows.append(R([str(r["proveedor"]), n0(a), n0(b), msgn(b - a) if ok(a) else DASH]))
        tot_c, tot_p = _num(cur_.get("prov_saldo_total")) or 0, (_num(prev.get("prov_saldo_total")) if has_prev else None)
        oc = tot_c - sum_c
        op_ = (tot_p - sum_p) if ok(tot_p) else None
        if round(oc) != 0 or round(op_ or 0) != 0:
            sup_rows.append(R(["Otros", n0(op_), n0(oc), msgn(oc - op_) if ok(op_) else DASH]))
    ctx["t6b"] = T(["Proveedor", P, N, "Var."], sup_rows) if sup_rows else None
    ctx["h6c"] = f"Compromisos y colchón de caja al cierre de {MESES[mes-1]}"
    def kr(lab, k, f, cl=""):
        return R([lab, f(pv(k)) if has_prev else DASH, f(cv(k))], cl)
    ctx["t6c"] = T(["Indicador", P, N], [
        kr("Compromisos de pago del mes siguiente", "compromisos", n0), kr("Efectivo al cierre", "efectivo_fin", n0),
        kr("Egresos totales del mes", "egresos_totales", n0), kr("Egreso diario promedio", "egreso_diario", n0),
        kr("Días de caja (base 30)", "dias_caja", dd, "t")])
    ctx["chart_title"] = f"Evolución de días de caja en {anio} (base 30 días)"
    ctx["svg"] = caja_svg(d["hist"], anio)

    # ---- 7. Análisis financiero
    def ir(lab, k, f, chg, cls=""):
        return R([lab, f(pv(k)) if has_prev else DASH, f(cv(k)), C(chg if has_prev else DASH, cls if has_prev else "")])
    ctx["t7a"] = T(["Indicador", P, N, "Cambio"], [
        ir("Costo de ventas / ventas", "costo_pct", pc, ppd(dif("costo_pct")), cls_up(dif("costo_pct"), False)),
        ir("Gastos operativos / ventas", "gop_pct", pc, ppd(dif("gop_pct")), cls_up(dif("gop_pct"), False)),
        ir("Margen bruto", "mb_pct", pc, ppd(dif("mb_pct")), cls_up(dif("mb_pct"))),
        ir("Margen EBIT", "margen_ebit", pc, ppd(dif("margen_ebit")), cls_up(dif("margen_ebit"))),
        ir("Margen neto", "margen_neto", pc, ppd(dif("margen_neto")), cls_up(dif("margen_neto"))),
        ir("Días de inventario (base 30)", "dio", dd, dsgn(rdif("dio", 1), 1), cls_up(dif("dio"), False)),
        ir("Cobertura de intereses (EBIT / intereses)", "cobertura", lambda v: mx(v, 1), dsgn(rdif("cobertura", 1), 1, "x"), cls_up(dif("cobertura"))),
        ir("Apalancamiento financiero (deuda / capital)", "deuda_capital", lambda v: mx(v, 2), dsgn(rdif("deuda_capital", 2), 2, "x"), cls_up(dif("deuda_capital"), False))])
    def val(r, f):
        return f(r) if r is not None else DASH
    def fv(r, k):
        return _num(r[k]) if r is not None and k in r.index else None
    def mcell(r):
        return f"{n0(fv(r,'mc'))} ({pc(fv(r,'mc_pct'))})" if r is not None else DASH
    def neg(a, b):
        return -(a + b) if ok(a) and ok(b) else None
    rows7 = [
        R(["Ventas", n0(pv("ventas")) if has_prev else DASH, n0(cv("ventas"))]),
        R(["Costo de ventas y gastos variables", par(neg(pv("costo_ventas"), pv("op_variables"))) if has_prev else DASH,
           par(neg(cv("costo_ventas"), cv("op_variables")))]),
        R(["Margen de contribución", mcell(prev), mcell(cur_)], "t"),
        R(["Gastos operativos fijos", par(-pv("op_fijos")) if has_prev and ok(pv("op_fijos")) else DASH, par(-cv("op_fijos")) if ok(cv("op_fijos")) else DASH]),
        R(["EBIT", n0(pv("ebit")) if has_prev else DASH, n0(cv("ebit"))], "t"),
        R(["Punto de equilibrio (ventas)", n0(pv("pe")) if has_prev else DASH, n0(cv("pe"))]),
        R(["Margen de seguridad", pc(pv("margen_seg")) if has_prev else DASH, pc(cv("margen_seg"))]),
        R(["Apalancamiento operativo", mx(pv("gao"), 2) if has_prev else DASH, mx(cv("gao"), 2)])]
    ctx["t7b"] = T(["Concepto", P, N], rows7)

    # ---- 8. Presupuesto
    pres = d["pres"]
    ctx["has_pres"] = pres is not None and ok(cv("pres_fijos"))
    dot = lambda color, txt: C(Markup(f'<span class="d {COLOR_CLS.get(color.lower(), "n")}" style="display:inline-block;margin:0 6px 0 0"></span>{escape(txt)}'), html=True)
    e_f, e_m, e_p = (str(cur_.get(k, "Gris")) or "Gris" for k in ("estado_fijos", "estado_mb", "estado_pe"))
    ctx["t8"] = T(["Concepto", "Presupuesto", f"Real {MESES[mes-1]}", "Variación", "Estado"], [
        R(["Gastos fijos mensuales", n0(cv("pres_fijos")), n0(cv("op_fijos")),
           f"{dsgn(cv('var_fijos'), 0)} ({spc(cv('var_fijos_pct'))})", dot(e_f, STATUS_TXT["fijos"].get(e_f, e_f))]),
        R(["Margen bruto", pc(cv("pres_mb")), pc(cv("mb_pct")), ppd(cv("var_mb_pp")), dot(e_m, STATUS_TXT["mb"].get(e_m, e_m))]),
        R(["Ventas vs. punto de equilibrio", f"PE {n0(cv('pres_pe'))}", f"Ventas {n0(cv('ventas'))}",
           f"{mx(cv('ventas_pe_x'), 1)} el PE", dot(e_p, STATUS_TXT["pe"].get(e_p, e_p))])]) if ctx["has_pres"] else None
    pm_ = params
    pctf = lambda v: "—" if v is None else f"{rnd(v*100,0):.0f}%"
    mxf = lambda v: "—" if v is None else f"{rnd(v,1):.1f}x"
    ctx["note8"] = (f"Semáforo: gastos fijos verde si no superan el presupuesto, ámbar hasta +{pctf(pm_.get('fijos_amarillo'))} y rojo arriba; "
                    f"margen bruto verde si alcanza el presupuesto, ámbar hasta {rnd((pm_.get('mb_amarillo') or 0)*100,0):.0f} puntos abajo y rojo más abajo; "
                    f"ventas verde desde {mxf(pm_.get('pe_verde'))} el punto de equilibrio, ámbar desde {mxf(pm_.get('pe_amarillo'))}. "
                    "El punto de equilibrio presupuestado es gastos fijos ÷ margen bruto, y difiere del de la sección 7, que además descuenta gastos variables.")

    # ---- Manual
    ctx["mensajes"] = [x["texto"] for x in comments.get((1, "mensaje_clave"), []) if x["texto"]]
    ctx["sem"] = {n: [dict(cls=COLOR_CLS.get(str(x["color"]).lower(), "n"), texto=x["texto"])
                      for x in comments.get((n, "semaforo"), []) if x["texto"]] for n in range(1, 9)}
    ctx["lectura"] = {n: (comments.get((n, "lectura"), [{}])[0].get("texto") or "") for n in range(2, 9)}
    ctx["warnings"] = [k for k in cur_.index if str(k).startswith("chk_") and k != "chk_general" and str(cur_[k]) != "OK"]
    return ctx
