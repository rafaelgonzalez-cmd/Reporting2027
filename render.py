"""Render Jinja2 -> HTML autocontenido (el mismo que se ve en pantalla y que se descarga)."""
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

HERE = Path(__file__).parent / "templates"
_env = Environment(loader=FileSystemLoader(str(HERE)), autoescape=select_autoescape(["j2", "html"], default_for_string=True,
                                                                                  default=True))
_env.filters["multiline"] = lambda s: Markup(str(escape(str(s))).replace("\n", "<br>"))


def render_html(ctx: dict) -> str:
    css = (HERE / "report.css").read_text(encoding="utf-8")
    return _env.get_template("report.html.j2").render(c=ctx, css=css)
