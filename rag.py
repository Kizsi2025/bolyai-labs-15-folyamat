"""Bolyai Labs – Dokumentum-kereső modul (RAG): darabolás, vektoros keresés, forrásalapú válasz."""
from pathlib import Path

import numpy as np

from llm_kliens import json_valasz

TUDASTAR = Path(__file__).resolve().parent / "tudastar"
NEM_TUDOM = "Nem tudom"


def darabol(szoveg: str, meret: int = 60, atfedes: int = 15) -> list[str]:
    """Szavanként darabol: minden darab legfeljebb `meret` szó, a szomszédos darabok `atfedes` szót közösen tartalmaznak."""
    if not 0 <= atfedes < meret:
        raise ValueError("Az átfedés legyen 0 és a méret közötti.")
    szavak = szoveg.split()
    lepes = meret - atfedes
    darabok = []
    for eleje in range(0, len(szavak), lepes):
        darabok.append(" ".join(szavak[eleje:eleje + meret]))
        if eleje + meret >= len(szavak):
            break
    return darabok


def betolt_tudastar(mappa: Path = TUDASTAR, meret: int = 60, atfedes: int = 15) -> list[dict]:
    """A mappa összes .md fájlját feldarabolja: [{"id": "arazas.md#0", "forras": "arazas.md", "szoveg": ...}, ...]"""
    darabok = []
    for fajl in sorted(Path(mappa).glob("*.md")):
        for i, d in enumerate(darabol(fajl.read_text(encoding="utf-8"), meret, atfedes)):
            darabok.append({"id": f"{fajl.name}#{i}", "forras": fajl.name, "szoveg": d})
    return darabok


def koszinusz(a, b) -> float:
    """Két vektor koszinusz-hasonlósága (-1 … 1); ha bármelyik nullvektor, 0.0."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(a @ b / (na * nb))


class VektorTar:
    """Egyszerű memóriabeli vektoradatbázis: darabok + a vektoraik."""

    def __init__(self, beagyazo):
        self.beagyazo = beagyazo
        self.darabok: list[dict] = []
        self.vektorok = None

    def hozzaad(self, darabok: list[dict]) -> None:
        self.darabok = list(darabok)
        szovegek = [d["szoveg"] for d in self.darabok]
        self.beagyazo.illeszt(szovegek)
        self.vektorok = self.beagyazo.beagyaz(szovegek)

    def keres(self, kerdes: str, k: int = 3) -> list[tuple[float, dict]]:
        """A kérdéshez legjobban hasonlító k darab, csökkenő pontszám szerint: [(pontszam, darab), ...]"""
        q = self.beagyazo.beagyaz([kerdes])[0]
        pontok = [koszinusz(q, v) for v in self.vektorok]
        sorrend = sorted(range(len(pontok)), key=lambda i: pontok[i], reverse=True)
        return [(pontok[i], self.darabok[i]) for i in sorrend[:k]]


RENDSZER = (
    "A Bolyai Labs ügyfélszolgálati asszisztense vagy. KIZÁRÓLAG a megadott forrásokból válaszolj, magyarul, "
    "röviden. Ha a válasz nincs benne a forrásokban, a válasz pontosan ez legyen: \"" + NEM_TUDOM + "\". "
    "JSON-objektummal válaszolj: {\"valasz\": \"...\", \"forrasok\": [\"fajlnev.md\", ...]} – a forrasok "
    "listában csak azok a fájlnevek legyenek, amelyekből a választ vetted."
)


def rag_prompt(kerdes: str, talalatok: list[tuple[float, dict]]) -> list[dict]:
    """Üzenetlista a modellnek: rendszerüzenet a szabályokkal + a források és a kérdés."""
    forrasok = "\n\n".join(f"[{i}] ({d['forras']}) {d['szoveg']}" for i, (_, d) in enumerate(talalatok, 1))
    return [{"role": "system", "content": RENDSZER},
            {"role": "user", "content": f"Források:\n{forrasok}\n\nKérdés: {kerdes}"}]


def valaszol(kerdes: str, tar: VektorTar, k: int = 3) -> dict:
    """Keresés + generálás: {"valasz": ..., "forrasok": [...]}; csak a ténylegesen megtalált forrásokat engedi át."""
    talalatok = tar.keres(kerdes, k)
    adat = json_valasz(rag_prompt(kerdes, talalatok), ["valasz", "forrasok"])
    talalt = {d["forras"] for _, d in talalatok}
    forrasok = [f for f in dict.fromkeys(adat["forrasok"] or []) if f in talalt]
    valasz = str(adat["valasz"]).strip()
    if valasz == NEM_TUDOM:
        forrasok = []
    return {"valasz": valasz, "forrasok": forrasok}
