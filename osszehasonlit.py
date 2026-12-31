"""A két munkafolyamat összevetése ál-LLM-mel (kulcs nélkül): hány hívás, milyen sorrendben, ki végezte a munkát.

    python osszehasonlit.py            mindkét folyamat
    python osszehasonlit.py --rossz    a Programozó először hibás kódot ment – működik a visszaküldés?
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))

import al_llm  # noqa: E402
import eszkozok  # noqa: E402
import folyamat  # noqa: E402
from crewai import LLM  # noqa: E402

rossz = "--rossz" in sys.argv
for nev, epit in [("szekvencialis", folyamat.szekvencialis), ("hierarchikus", folyamat.hierarchikus)]:
    eszkozok.MUNKATERULET = Path(tempfile.mkdtemp())
    s = al_llm.AlLLM(rossz_kod_eloszor=rossz)
    eredmeny = epit(LLM(model="openai/al", base_url=s.url, api_key="x", context_window_size=32000)).kickoff(
        inputs={"feladat": "díjszámító függvény a havi tokenhasználatból"})
    print(f"\n=== {nev} ===")
    print("LLM-hívások:", len(s.keresek))
    print("Sorrend:    ", " → ".join(s.szerepek()))
    print("Kódmentések:", s.kod_irasok)
    print("Feladatok eredménye:", ", ".join(t.agent for t in eredmeny.tasks_output))
    s.leall()
