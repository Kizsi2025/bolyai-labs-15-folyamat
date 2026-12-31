"""Feladatkártya #15 – a két munkafolyamat felépítése és futása (CrewAI, ál-LLM-mel)."""
import json

from conftest import llm_hozza
from crewai import Process

from folyamat import betolt, hierarchikus, kod_ellenor, szekvencialis, teszt_ellenor

MUNKASOK = ["Kutató", "Tervező", "Programozó", "Tesztelő"]


def test_szekvencialis_fut(munkaterulet, llm_szerver):
    s = llm_szerver()
    crew = szekvencialis(llm_hozza(s))
    assert crew.process == Process.sequential
    eredmeny = crew.kickoff(inputs={"feladat": "havi díj"})
    assert [t.agent for t in eredmeny.tasks_output] == MUNKASOK
    assert [sz for sz in dict.fromkeys(s.szerepek())] == MUNKASOK
    assert (munkaterulet / "kimenet" / "dij.py").exists() and (munkaterulet / "kimenet" / "test_dij.py").exists()


def test_kapuk_a_feladatokon(munkaterulet, llm_szerver):
    crew = szekvencialis(llm_hozza(llm_szerver()))
    kapuk = {t.agent.role: t.guardrail for t in crew.tasks}
    assert kapuk["Programozó"] is kod_ellenor and kapuk["Tesztelő"] is teszt_ellenor


def test_hierarchikus_felepites(munkaterulet, llm_szerver):
    crew = hierarchikus(llm_hozza(llm_szerver()))
    assert crew.process == Process.hierarchical
    vezeto = crew.manager_agent
    assert vezeto is not None and vezeto.role == betolt("agents.yaml")["projektvezeto"]["role"].strip()
    assert vezeto.allow_delegation is True and not vezeto.tools
    assert vezeto not in crew.agents and [a.role for a in crew.agents] == MUNKASOK
    assert all(a.allow_delegation is False for a in crew.agents), "Csak a vezető delegálhat."
    assert all(t.agent is None for t in crew.tasks), "Hierarchikus folyamatban a vezető osztja ki a feladatokat."


def test_hierarchikus_fut(munkaterulet, llm_szerver):
    s = llm_szerver()
    vezeto = betolt("agents.yaml")["projektvezeto"]["role"].strip()
    hierarchikus(llm_hozza(s)).kickoff(inputs={"feladat": "havi díj"})
    sorrend = s.szerepek()
    assert sorrend[0] == "Projektvezető" == vezeto
    assert all(m in sorrend for m in MUNKASOK), "Minden csapattag kapott munkát a vezetőtől."
    delegalasok = [json.loads(t["function"]["arguments"])["coworker"]
                   for sz, b in s.keresek if sz == "Projektvezető"
                   for m in b["messages"] if m.get("role") == "assistant" and m.get("tool_calls")
                   for t in m["tool_calls"]]
    assert len(s.keresek) > 2 * len(MUNKASOK), "A hierarchikus folyamat több hívás – a vezető is dolgozik."
    assert (munkaterulet / "kimenet" / "dij.py").exists()


def test_visszakuldes(munkaterulet, llm_szerver):
    s = llm_szerver(rossz_kod_eloszor=True)
    szekvencialis(llm_hozza(s)).kickoff(inputs={"feladat": "havi díj"})
    assert s.kod_irasok == 2, "A hibás kódot a kapunak vissza kell küldenie a Programozónak."
    programozo = [json.dumps(b["messages"], ensure_ascii=False) for sz, b in s.keresek if sz == "Programozó"]
    assert any("szintaktikai" in p.lower() or "syntax" in p.lower() for p in programozo[1:]), \
        "A Programozó kapja meg a kapu visszajelzését."
    assert "docstring" in (munkaterulet / "kimenet" / "dij.py").read_text(encoding="utf-8").lower() or \
        '"""' in (munkaterulet / "kimenet" / "dij.py").read_text(encoding="utf-8")
