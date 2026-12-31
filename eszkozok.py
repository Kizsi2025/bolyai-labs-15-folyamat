"""A csapat eszközei CrewAI-eszközként (@tool). Hogy melyik ágens melyiket kapja, azt a config/jogosultsagok.yaml dönti el."""
import ast
import operator
import os
from pathlib import Path

import requests
from crewai.tools import tool

from beagyazo import HelyiBeagyazo
from rag import VektorTar, betolt_tudastar

MUNKATERULET = Path(__file__).resolve().parent / "munkaterulet"
OLVASHATO = {".md", ".txt", ".csv", ".py"}
IRHATO = {".md", ".py"}
MAX_OLVASAS = 4000
MAX_IRAS = 8000
FEJLEC = {"User-Agent": "BolyaiLabs-oktatasi-agens/1.0 (iskolai projekt)"}
_tar = None


def biztonsagos_utvonal(nev: str, engedett: set[str]) -> Path:
    """A munkaterület-beli útvonal; ValueError, ha kilépne belőle, vagy nem engedett a kiterjesztés."""
    if not nev or Path(nev).is_absolute() or "\\" in nev:
        raise ValueError("Csak a munkaterületen belüli, relatív útvonal adható meg.")
    gyoker = MUNKATERULET.resolve()
    utvonal = (gyoker / nev).resolve()
    if not utvonal.is_relative_to(gyoker):
        raise ValueError("Az útvonal kilép a munkaterületről.")
    if utvonal.suffix.lower() not in engedett:
        raise ValueError(f"Csak ezek a fájltípusok engedettek: {sorted(engedett)}")
    return utvonal


@tool("tudastar_kereses")
def tudastar_kereses(kerdes: str) -> str:
    """Keresés a Bolyai Labs belső dokumentumaiban (árak, kvóták, API-kulcsok, adatvédelem, ügyfélszolgálat).
    A 3 legjobb találatot adja vissza, mindegyiket a forrásfájl nevével."""
    global _tar
    if _tar is None:
        _tar = VektorTar(HelyiBeagyazo())
        _tar.hozzaad(betolt_tudastar())
    return "\n".join(f"[{d['forras']}] {d['szoveg']}" for _, d in _tar.keres(kerdes, 3))


@tool("wiki_kereses")
def wiki_kereses(kifejezes: str) -> str:
    """Keresés a magyar Wikipédiában általános fogalmakra. A cégről NEM ezt használd."""
    url = os.environ.get("WIKI_URL", "https://hu.wikipedia.org/w/api.php")
    v = requests.get(url, params={"action": "query", "list": "search", "srsearch": kifejezes, "srlimit": 3,
                                  "format": "json", "utf8": 1}, headers=FEJLEC, timeout=10)
    if v.status_code != 200:
        return f"HIBA: a Wikipédia HTTP {v.status_code} választ adott"
    lista = v.json().get("query", {}).get("search", [])
    tiszta = lambda s: s.replace('<span class="searchmatch">', "").replace("</span>", "")
    return "\n".join(f"- {t['title']}: {tiszta(t['snippet'])}" for t in lista) or "Nincs találat."


_MUVELETEK = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
              ast.USub: operator.neg, ast.UAdd: operator.pos}


@tool("szamol")
def szamol(kifejezes: str) -> str:
    """Pontos számolás: számok, + - * / és zárójel, például (25000-10000)/1000*2.5*0.5."""
    def ertek(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _MUVELETEK:
            return _MUVELETEK[type(n.op)](ertek(n.left), ertek(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _MUVELETEK:
            return _MUVELETEK[type(n.op)](ertek(n.operand))
        raise ValueError("csak számok és + - * / ( ) használhatók")
    try:
        return f"{ertek(ast.parse(kifejezes.replace(',', '.').replace(' ', ''), mode='eval').body):g}"
    except (ValueError, SyntaxError, ZeroDivisionError) as e:
        return f"HIBA: {e}"


@tool("fajl_olvas")
def fajl_olvas(nev: str) -> str:
    """Egy munkaterület-beli fájl tartalma (.md, .txt, .csv, .py; legfeljebb 4000 karakter), például kimenet/dij.py."""
    try:
        utvonal = biztonsagos_utvonal(nev, OLVASHATO)
    except ValueError as e:
        return f"HIBA: {e}"
    if not utvonal.is_file():
        return f"HIBA: nincs ilyen fájl: {nev}"
    szoveg = utvonal.read_text(encoding="utf-8")
    return szoveg if len(szoveg) <= MAX_OLVASAS else szoveg[:MAX_OLVASAS] + "\n[… levágva]"


@tool("fajl_ir")
def fajl_ir(nev: str, tartalom: str) -> str:
    """Fájl mentése a munkaterület kimenet mappájába (csak .py vagy .md, legfeljebb 8000 karakter). A nev csak fájlnév, például dij.py."""
    if "/" in nev or "\\" in nev:
        return "HIBA: csak fájlnév adható meg, mappa nem"
    try:
        utvonal = biztonsagos_utvonal(f"kimenet/{nev}", IRHATO)
    except ValueError as e:
        return f"HIBA: {e}"
    if len(tartalom) > MAX_IRAS:
        return f"HIBA: legfeljebb {MAX_IRAS} karakter írható"
    utvonal.parent.mkdir(parents=True, exist_ok=True)
    utvonal.write_text(tartalom, encoding="utf-8")
    return f"Mentve: kimenet/{nev} ({len(tartalom)} karakter)"


ESZKOZOK = {e.name: e for e in [tudastar_kereses, wiki_kereses, szamol, fajl_olvas, fajl_ir]}
