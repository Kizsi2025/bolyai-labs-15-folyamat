"""Feladatkártya #15 – a projektvezető leírása és az összehasonlítás (MUNKAFOLYAMAT.md)."""
from pathlib import Path

from folyamat import betolt

MD = (Path(__file__).resolve().parent.parent / "MUNKAFOLYAMAT.md").read_text(encoding="utf-8")


def test_projektvezeto():
    k = betolt("agents.yaml")["projektvezeto"]
    for mezo in ["role", "goal", "backstory"]:
        assert k.get(mezo) and "TODO" not in k[mezo], f"projektvezeto.{mezo}: töltsd ki"
    szoveg = (k["goal"] + " " + k["backstory"]).lower()
    assert " nem " in f" {szoveg} ", "Írd le, mit NEM csinál a vezető (pl. nem programoz maga)."
    assert len(k["backstory"].strip()) >= 60


def test_munkafolyamat_md():
    eleje = MD.split("**Élő futás")[0]
    assert "TODO" not in eleje, "Töltsd ki a táblázatot és a két kérdést (az Élő futás rész lehet később)."
