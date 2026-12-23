"""Extrae los textos manuales (mensajes, semáforos, lecturas) del HTML de referencia y los guarda como CSV de comentarios."""
import csv, html, re, sys
from pathlib import Path
here = Path(__file__).parent / "fixtures"
h = (here / "referencia_feb2027.html").read_text(encoding="utf-8")
rows = []
E, A, M = "Empresa ejemplo", 2027, 2
ul = re.search(r'<ul class="m">(.*?)</ul>', h, re.S).group(1)
for i, t in enumerate(re.findall(r"<li>(.*?)</li>", ul, re.S), 1):
    rows.append([E, A, M, 1, "mensaje_clave", i, "", html.unescape(t), "fixture", ""])
sem = re.search(r'<ul class="sem">(.*?)</ul>', h, re.S).group(1)
cmap = {"g": "Verde", "y": "Amarillo", "r": "Rojo", "n": "Gris"}
for i, (c, t) in enumerate(re.findall(r'<span class="d (\w)"></span>(.*?)</li>', sem, re.S), 1):
    rows.append([E, A, M, 1, "semaforo", i, cmap[c], html.unescape(t), "fixture", ""])
reads = re.findall(r'<p class="read">Lectura: (.*?)</p>', h, re.S)
for sec, t in zip(range(2, 9), reads):
    rows.append([E, A, M, sec, "lectura", 1, "", html.unescape(t), "fixture", ""])
with open(here / "comentarios_feb2027.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["empresa", "anio", "mes", "seccion", "tipo", "orden", "color", "texto", "actualizado_por", "actualizado_en"])
    w.writerows(rows)
print(len(rows), "comentarios")
