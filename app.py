"""Reporte mensual de gastos: app Streamlit. Administrador edita comentarios; el resto solo visualiza."""
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import auth
import comments
from config import load_settings
from data.model import comments_for, get_period, load_frames, options
from data.source import ExcelFileSource, GoogleSheetsSource
from report.fmt import MESES
from report.metrics import build_context
from report.render import render_html

st.set_page_config(page_title="Reporte mensual de gastos", page_icon="📊", layout="wide")
settings = load_settings(st.secrets)

st.markdown("""<style>
.block-container{padding-top:1rem;max-width:1100px}
.hdr{background:#0f2a4a;color:#fff;padding:14px 18px;border-radius:10px;margin-bottom:12px}
.hdr b{font-size:18px}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ acceso
def get_user() -> auth.User:
    if auth.dev_mode_allowed(settings):
        email, name = settings.dev_user_email, "Modo desarrollo"
    else:
        if not st.user.is_logged_in:
            st.title("📊 Reporte mensual de gastos")
            st.write("Inicia sesión con tu cuenta de Google autorizada.")
            st.button("Iniciar sesión con Google", on_click=st.login, type="primary")
            st.stop()
        email, name = st.user.email, st.user.get("name", st.user.email)
    role = auth.role_for(email, settings)
    if role is None:
        st.error("No tienes acceso a esta aplicación.")
        if not auth.dev_mode_allowed(settings):
            st.button("Cerrar sesión", on_click=st.logout)
        st.stop()
    return auth.User(email=email, name=name, role=role)


user = get_user()


# ------------------------------------------------------------------ datos
@st.cache_resource
def get_source():
    if settings.data_source == "excel":
        return ExcelFileSource(settings.excel_path, settings.comments_csv)
    return GoogleSheetsSource(settings.spreadsheet_id, dict(st.secrets["gcp_service_account"]))


@st.cache_data(ttl=settings.cache_ttl, show_spinner="Cargando datos…")
def load_raw():
    return get_source().load_raw()


try:
    frames = load_frames(load_raw())
except Exception as e:  # sin trazas técnicas para el usuario
    st.error("No se pudo leer la hoja de cálculo. Intenta de nuevo en unos minutos o avisa al administrador.")
    if user.is_admin:
        st.caption(f"Detalle (solo administrador): {type(e).__name__}: {e}")
    st.stop()

opts = options(frames, user.is_admin)
if not opts:
    st.info("Todavía no hay meses disponibles para mostrar.")
    st.stop()

# ------------------------------------------------------------------ encabezado
st.markdown(f'<div class="hdr"><b>📊 Reporte mensual de gastos</b></div>', unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns([3, 1.3, 2, 3])
empresa = c1.selectbox("Empresa", sorted(opts))
anios = sorted(opts[empresa], reverse=True)
anio = c2.selectbox("Año", anios)
cerrado = {(int(r["anio"]), int(r["mes"])): str(r["cerrado"]).lower() in ("sí", "si")
           for _, r in frames.datos[frames.datos["empresa"] == empresa].iterrows()}
meses = sorted(opts[empresa][anio], reverse=True)
label = lambda m: MESES[m - 1].capitalize() + ("" if cerrado.get((anio, m), False) else " (abierto)")
mes = c3.selectbox("Mes", meses, format_func=label)
with c4:
    st.caption(f"👤 {user.name} · {'Administrador' if user.is_admin else 'Visualizador'}")
    cols = st.columns(2)
    if user.is_admin and cols[0].button("Actualizar datos"):
        st.cache_data.clear()
        st.rerun()
    if not auth.dev_mode_allowed(settings):
        cols[1].button("Cerrar sesión", on_click=st.logout)

d = get_period(frames, empresa, anio, mes, user.is_admin)
if d is None:
    st.info("No hay datos para el periodo seleccionado.")
    st.stop()
cm = comments_for(frames, empresa, anio, mes)
ctx = build_context(d, cm, frames.params, empresa, anio, mes, settings.show_simulated_tag)
html_doc = render_html(ctx)


def report_tab():
    if user.is_admin and str(d["cur"].get("chk_general", "OK")) != "OK":
        st.warning("Este mes tiene controles de captura por revisar: " + ", ".join(
            k.replace("chk_", "").replace("_", " ") for k in ctx["warnings"]) + ".")
    if user.is_admin or settings.allow_viewer_download:
        st.download_button("Descargar reporte (HTML)", html_doc.encode("utf-8"),
                           file_name=f"reporte_gastos_{empresa.replace(' ', '_')}_{anio}-{mes:02d}.html",
                           mime="text/html")
    height = 1500 + 34 * html_doc.count("<tr")
    components.html(html_doc, height=height, scrolling=True)


# ------------------------------------------------------------------ edición (solo administrador)
SECCIONES = {1: "1 · Resumen ejecutivo", 2: "2 · Devengado vs. pagado", 3: "3 · Costo de ventas e inventarios",
             4: "4 · Proveedores", 5: "5 · Impacto en los estados financieros", 6: "6 · Cuentas por pagar",
             7: "7 · Análisis financiero de gastos", 8: "8 · Comportamiento del mes vs. presupuesto"}


def edit_tab():
    auth.require_admin(user)
    pkey = f"{empresa}|{anio}|{mes}"
    prev_y, prev_m = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    prev_cm = comments_for(frames, empresa, prev_y, prev_m)
    st.caption("Escribe a mano los mensajes clave, los semáforos y las lecturas. Cada sección se guarda por separado. "
               "Un semáforo es un color más un texto; las filas vacías se ignoran.")
    for n, title in SECCIONES.items():
        with st.expander(title, expanded=(n == 1)):
            ver_k = f"ver|{pkey}|{n}"
            st.session_state.setdefault(ver_k, 0)
            src = st.session_state.get(f"draft|{pkey}|{n}") or cm
            kk = f"{pkey}|{n}|{st.session_state[ver_k]}"
            msgs_df = sem_df = None
            if n == 1:
                st.markdown("**Mensajes clave**")
                msgs_df = st.data_editor(
                    pd.DataFrame({"Mensaje": [x["texto"] for x in src.get((1, "mensaje_clave"), [])]}),
                    num_rows="dynamic", hide_index=True, use_container_width=True, key=f"m|{kk}",
                    column_config={"Mensaje": st.column_config.TextColumn(max_chars=comments.MAX_CHARS, width="large")})
            st.markdown("**Semáforos** (color + texto)")
            sem_df = st.data_editor(
                pd.DataFrame([{"Color": x["color"] or "Gris", "Texto": x["texto"]} for x in src.get((n, "semaforo"), [])],
                             columns=["Color", "Texto"]),
                num_rows="dynamic", hide_index=True, use_container_width=True, key=f"s|{kk}",
                column_config={"Color": st.column_config.SelectboxColumn(options=comments.COLORES, required=True, default="Gris"),
                               "Texto": st.column_config.TextColumn(max_chars=comments.MAX_CHARS, width="large")})
            lec = None
            if n >= 2:
                lec = st.text_area("Lectura", value=(src.get((n, "lectura"), [{}])[0].get("texto") or ""),
                                   max_chars=comments.MAX_CHARS, key=f"l|{kk}", height=110)
            b1, b2, _ = st.columns([1, 1.4, 4])
            if b1.button("Guardar", key=f"save|{kk}", type="primary"):
                try:
                    comments.save_section(
                        get_source(), user, empresa, anio, mes, n,
                        mensajes=None if msgs_df is None else [str(x) for x in msgs_df["Mensaje"].fillna("")],
                        semaforos=[(str(r.Color), str(r.Texto)) for r in sem_df.fillna("").itertuples()],
                        lectura=lec)
                    st.session_state.pop(f"draft|{pkey}|{n}", None)
                    st.cache_data.clear()
                    st.success("Guardado.")
                    st.rerun()
                except auth.NotAuthorized as e:
                    st.error(str(e))
                except ValueError as e:
                    st.error(str(e))
                except Exception:
                    st.error("No se pudo guardar. Intenta de nuevo.")
            if b2.button("Copiar del mes anterior", key=f"copy|{kk}"):
                st.session_state[f"draft|{pkey}|{n}"] = prev_cm
                st.session_state[ver_k] += 1
                st.rerun()


if user.is_admin:
    t1, t2 = st.tabs(["Reporte", "Editar comentarios"])
    with t1:
        report_tab()
    with t2:
        edit_tab()
else:
    report_tab()
