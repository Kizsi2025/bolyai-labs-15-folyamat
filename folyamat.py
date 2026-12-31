"""Bolyai Labs fejlesztőcsapat – két munkafolyamat: szekvenciális és hierarchikus (projektvezetővel),
ellenőrző kapukkal (guardrail), amelyek hibás eredménynél visszaküldik a munkát.

    python folyamat.py szekvencialis "díjszámító függvény a havi tokenhasználatból"
    python folyamat.py hierarchikus  "díjszámító függvény a havi tokenhasználatból"
"""
import ast
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

import yaml  # noqa: E402
from crewai import LLM, Agent, Crew, Process, Task  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

import eszkozok  # noqa: E402

KONFIG = Path(__file__).resolve().parent / "config"
SZEREPEK = ["kutato", "tervezo", "programozo", "tesztelo"]
TILTOTT_IMPORTOK = {"os", "subprocess", "sys", "shutil", "socket", "requests"}


def betolt(nev: str) -> dict:
    return yaml.safe_load((KONFIG / nev).read_text(encoding="utf-8"))


def nyelvi_modell() -> LLM:
    load_dotenv()
    base, modell = os.environ.get("LLM_BASE_URL", "").rstrip("/"), os.environ.get("LLM_MODEL", "")
    if not base or not modell:
        raise RuntimeError("Állítsd be az LLM_BASE_URL és az LLM_MODEL változót (.env).")
    return LLM(model=f"openai/{modell}", base_url=base, api_key=os.environ.get("LLM_API_KEY") or "nincs",
               temperature=0.2, context_window_size=32000)


# ---------------------------------------------------------------- ellenőrző kapuk (guardrail)
def _kimenet(nev: str) -> Path:
    return eszkozok.MUNKATERULET / "kimenet" / nev


def kod_ellenor(eredmeny) -> tuple[bool, Any]:
    """A Programozó kapuja: a kimenet/dij.py létezik, szintaktikailag helyes, van benne függvény docstringgel,
    és nem importál veszélyes modult. (True, eredmeny) – mehet tovább; (False, "visszajelzés") – vissza a Programozónak."""
    fajl = _kimenet("dij.py")
    ...  # TODO: sorban ellenőrizd, és az első hibánál add vissza: (False, "érthető visszajelzés a Programozónak")
    #        1. létezik-e a fájl                      → különben: mentse el a fajl_ir eszközzel, dij.py néven
    #        2. ast.parse(...) sikerül-e              → SyntaxError: írd bele a hiba sorát (e.lineno)
    #        3. van-e legalább egy függvény (ast.FunctionDef a fa.body-ban)
    #        4. minden függvénynek van-e docstringje (ast.get_docstring)
    #        5. nincs-e TILTOTT_IMPORTOK-beli import (ast.Import, ast.ImportFrom – ast.walk)
    #        Ha minden rendben: return True, eredmeny


def teszt_ellenor(eredmeny) -> tuple[bool, Any]:
    """A Tesztelő kapuja: a kimenet/test_dij.py létezik, helyes, a dij modulból importál, és legalább 3 tesztfüggvénye van."""
    fajl = _kimenet("test_dij.py")
    ...  # TODO: létezik; ast.parse sikerül; importálja a dij modult (from dij import ... vagy import dij);
    #        legalább 3 "test_" kezdetű függvény a fa.body-ban. Hibánál (False, "visszajelzés"), különben (True, eredmeny)


KAPUK = {"kod": kod_ellenor, "teszt": teszt_ellenor}


# ---------------------------------------------------------------- a csapat
def ugynokok(llm: LLM) -> dict[str, Agent]:
    konf, jog = betolt("agents.yaml"), betolt("jogosultsagok.yaml")
    return {n: Agent(role=konf[n]["role"].strip(), goal=konf[n]["goal"].strip(), backstory=konf[n]["backstory"].strip(),
                     tools=[eszkozok.ESZKOZOK[e] for e in jog.get(n) or []], llm=llm,
                     allow_delegation=False, max_iter=8, verbose=False) for n in SZEREPEK}


def feladatok(ag: dict[str, Agent] | None) -> list[Task]:
    """A tasks.yaml feladatai, kapukkal. ag=None: nincs előre kijelölt felelős (a projektvezető dönt)."""
    kesz = {}
    for nev, k in betolt("tasks.yaml").items():
        kesz[nev] = Task(description=k["description"].strip(), expected_output=k["expected_output"].strip(),
                         agent=ag[k["agent"]] if ag else None, context=[kesz[c] for c in k.get("context") or []],
                         guardrail=KAPUK.get(nev), guardrail_max_retries=2)
    return list(kesz.values())


def szekvencialis(llm: LLM) -> Crew:
    """Rögzített sorrend: minden feladatot a tasks.yaml-ban megadott ágens végez, egymás után."""
    ag = ugynokok(llm)
    return Crew(agents=list(ag.values()), tasks=feladatok(ag), process=Process.sequential, verbose=False)


def hierarchikus(llm: LLM) -> Crew:
    """Projektvezető osztja ki a feladatokat: a feladatoknak nincs előre kijelölt felelőse,
    a vezető delegál (és csak ő delegálhat); a vezető maga nem tagja a munkásoknak."""
    k = betolt("agents.yaml")["projektvezeto"]
    ...  # TODO 1: vezeto = Agent(...) a k mezőiből, llm=llm, allow_delegation=True (csak ő delegálhat!), eszközök nélkül
    #        TODO 2: Crew: a négy munkás (ugynokok(llm)), feladatok(None) – nincs előre kijelölt felelős –,
    #                process=Process.hierarchical, manager_agent=vezeto (a vezető NEM kerül az agents listába)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in {"szekvencialis", "hierarchikus"}:
        sys.exit(__doc__)
    crew = (szekvencialis if sys.argv[1] == "szekvencialis" else hierarchikus)(nyelvi_modell())
    eredmeny = crew.kickoff(inputs={"feladat": " ".join(sys.argv[2:])})
    for t in eredmeny.tasks_output:
        print(f"\n===== {t.agent} =====\n{t.raw[:600]}")
    print("\nLLM-hívások:", crew.usage_metrics.successful_requests if crew.usage_metrics else "?")
    print("Fájlok: munkaterulet/kimenet/")
