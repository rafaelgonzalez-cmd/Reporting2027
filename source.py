"""Fuentes de datos: Google Sheets (producción) y archivo Excel local (pruebas/desarrollo)."""
import csv
import os
from abc import ABC, abstractmethod
from datetime import datetime

SHEETS = ["Datos", "Proveedores", "Presupuesto", "Parametros", "Comentarios"]
COMMENT_COLS = ["empresa", "anio", "mes", "seccion", "tipo", "orden", "color", "texto",
                "actualizado_por", "actualizado_en"]


class DataSource(ABC):
    @abstractmethod
    def load_raw(self) -> dict:
        """Devuelve {nombre_hoja: lista de filas (listas de valores)}."""

    @abstractmethod
    def replace_comments(self, delete_keys: list, new_rows: list) -> None:
        """Borra las filas cuya (empresa, anio, mes, seccion, tipo) esté en delete_keys y agrega new_rows."""


def _key(row):
    return (str(row[0]).strip(), _i(row[1]), _i(row[2]), _i(row[3]), str(row[4]).strip())


def _i(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


class ExcelFileSource(DataSource):
    """Lee el libro con valores ya calculados. Los comentarios se guardan en un CSV local."""

    def __init__(self, path: str, comments_csv: str = ""):
        self.path, self.comments_csv = path, comments_csv

    def load_raw(self) -> dict:
        import openpyxl
        wb = openpyxl.load_workbook(self.path, data_only=True, read_only=True)
        raw = {}
        for name in SHEETS:
            if name in wb.sheetnames:
                raw[name] = [list(r) for r in wb[name].iter_rows(values_only=True)]
            else:
                raw[name] = []
        if self.comments_csv and os.path.exists(self.comments_csv):
            with open(self.comments_csv, newline="", encoding="utf-8") as f:
                raw["Comentarios"] = [r for r in csv.reader(f)]
        return raw

    def replace_comments(self, delete_keys, new_rows):
        rows = self.load_raw()["Comentarios"] or [COMMENT_COLS]
        header, body = rows[0], rows[1:]
        dk = set(delete_keys)
        body = [r for r in body if len(r) >= 5 and r[0] not in (None, "") and _key(r) not in dk]
        body += [list(r) for r in new_rows]
        if self.comments_csv:
            with open(self.comments_csv, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows([header] + body)


class GoogleSheetsSource(DataSource):
    """Producción. Credenciales de cuenta de servicio en st.secrets['gcp_service_account']."""

    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

    def __init__(self, spreadsheet_id: str, service_account_info: dict):
        self.spreadsheet_id, self.info = spreadsheet_id, dict(service_account_info)
        self._sh = None

    def _spreadsheet(self):
        if self._sh is None:
            import gspread
            from google.oauth2.service_account import Credentials
            creds = Credentials.from_service_account_info(self.info, scopes=self.SCOPES)
            self._sh = gspread.authorize(creds).open_by_key(self.spreadsheet_id)
        return self._sh

    def load_raw(self) -> dict:
        sh = self._spreadsheet()
        raw = {}
        for name in SHEETS:
            ws = sh.worksheet(name)
            raw[name] = ws.get_all_values(value_render_option="UNFORMATTED_VALUE")
        return raw

    def replace_comments(self, delete_keys, new_rows):
        ws = self._spreadsheet().worksheet("Comentarios")
        values = ws.get_all_values(value_render_option="UNFORMATTED_VALUE")
        header = values[0] if values else COMMENT_COLS
        dk = set(delete_keys)
        body = [r for r in values[1:] if len(r) >= 5 and r[0] != "" and _key(r) not in dk]
        body += [list(r) for r in new_rows]
        out = [header] + body
        ws.update(range_name="A1", values=out, value_input_option="RAW")
        extra = len(values) - len(out)
        if extra > 0:
            ws.batch_clear([f"A{len(out)+1}:J{len(values)}"])


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
