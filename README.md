# Reporte mensual de gastos (Streamlit)

App que lee tu Google Sheets (plantilla `Plantilla_Reporte_Gastos`) y muestra el reporte mensual por empresa, año y mes.
Solo el administrador edita mensajes clave, semáforos y lecturas; los demás usuarios autorizados solo visualizan.

## 1. Probar en tu computadora (sin Google)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests -q                              # 11 pruebas
```
Crea `.streamlit/secrets.toml` con:
```toml
data_source = "excel"
excel_path = "tests/fixtures/ejemplo.xlsx"
comments_csv = "dev_comentarios.csv"
APP_ENV = "dev"
DEV_USER_EMAIL = "tu.correo@empresa.com"
ADMIN_EMAILS = ["tu.correo@empresa.com"]
```
```bash
streamlit run app.py
```

## 2. Conectar con tu Google Sheets
1. Sube `Plantilla_Reporte_Gastos_VACIA.xlsx` a Google Drive y ábrelo como Google Sheets (Archivo > Importar, o abrir con Hojas de cálculo). Verifica que las pestañas se llamen exactamente `Datos`, `Proveedores`, `Presupuesto`, `Parametros`, `Comentarios`.
2. En Google Cloud Console crea un proyecto, activa **Google Sheets API** y crea una **cuenta de servicio**. Descarga su llave JSON.
3. En el Sheet, botón Compartir: agrega el correo de la cuenta de servicio (`...@...iam.gserviceaccount.com`) como **Editor** (la app escribe en `Comentarios`).
4. Copia el `spreadsheet_id` de la URL del Sheet (el texto entre `/d/` y `/edit`).
5. Para el inicio de sesión: en Google Cloud > APIs y servicios > Credenciales crea un **ID de cliente OAuth** (tipo Web) con la URI de redirección `http://localhost:8501/oauth2callback` (y la de producción cuando despliegues).
6. Copia `.streamlit/secrets.toml.example` a `.streamlit/secrets.toml` y llena todo (cuenta de servicio, `[auth]`, correos de administrador y visualizadores).

## 3. Uso mensual
Llena el Excel/Sheets (hojas Datos y Proveedores), revisa que CONTROL GENERAL diga OK, cambia "Mes cerrado" a Sí. En la app, entra como administrador, elige el mes, escribe tus comentarios en "Editar comentarios" y comparte con los directores.

## 4. Despliegue
Cualquier hosting de Streamlit sirve (Streamlit Community Cloud, Cloud Run, un servidor propio). Carga los secretos en el panel del hosting, no en el repositorio. Verifica con TI las políticas de la empresa antes de subir estados financieros a un servicio externo.

## Estructura
`app.py` interfaz · `auth.py` roles · `config.py` configuración · `data/` fuentes y modelo · `report/` formato, contexto y plantilla Jinja2 · `comments.py` escritura de comentarios · `tests/` pruebas · `DECISIONES.md` diferencias y lo no verificado.
