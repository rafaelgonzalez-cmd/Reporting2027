import re
from html.parser import HTMLParser
from tests.helpers import render, FIX


class Txt(HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("style", "details", "title"): self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("style", "details", "title"): self.skip -= 1
    def handle_data(self, data):
        if not self.skip and data.strip(): self.out.append(" ".join(data.split()))


def texts(h):
    p = Txt(); p.feed(h)
    return p.out


# Diferencias documentadas en DECISIONES.md
KNOWN = {"DATOS SIMULADOS", "Semáforos (umbrales ilustrativos)", "Semáforos"}


def test_parity_feb2027():
    mine, _ = render()
    ref = (FIX / "referencia_feb2027.html").read_text(encoding="utf-8")
    a = [t for t in texts(mine) if t not in KNOWN and not t.startswith("Semáforo:")]
    b = [t for t in texts(ref) if t not in KNOWN and not t.startswith("Semáforo ilustrativo")]
    diffs = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert len(a) == len(b), f"distinto número de textos: app={len(a)} ref={len(b)}\n" + "\n".join(map(str, diffs[:15]))
    assert not diffs, "\n".join(map(str, diffs[:25]))
