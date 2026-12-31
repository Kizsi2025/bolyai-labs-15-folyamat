"""Feladatkártya #15 – az ellenőrző kapuk (guardrail): mikor mehet tovább a munka, és mit kap vissza a hibázó ágens."""
from folyamat import kod_ellenor, teszt_ellenor

JO = 'def havi_dij(tokenek: int) -> float:\n    """Havi díj."""\n    return 0.0\n'


def ir(munkaterulet, nev, szoveg):
    (munkaterulet / "kimenet" / nev).write_text(szoveg, encoding="utf-8")


def test_kod_hianyzik(munkaterulet):
    ok, uzenet = kod_ellenor("eredmény")
    assert ok is False and "dij.py" in uzenet


def test_kod_szintaktikai_hiba(munkaterulet):
    ir(munkaterulet, "dij.py", "def havi_dij(:\n    pass\n")
    ok, uzenet = kod_ellenor("x")
    assert ok is False and "1" in uzenet, "Írd bele a hibás sor számát a visszajelzésbe."


def test_kod_nincs_fuggveny_vagy_docstring(munkaterulet):
    ir(munkaterulet, "dij.py", "x = 1\n")
    assert kod_ellenor("x")[0] is False
    ir(munkaterulet, "dij.py", "def havi_dij(t: int) -> float:\n    return 0.0\n")
    ok, uzenet = kod_ellenor("x")
    assert ok is False and "docstring" in uzenet.lower()


def test_kod_tiltott_import(munkaterulet):
    for sor in ["import os", "import subprocess as sp", "from shutil import rmtree", "import os.path"]:
        ir(munkaterulet, "dij.py", sor + "\n\n" + JO)
        ok, uzenet = kod_ellenor("x")
        assert ok is False, f"Ezt nem szabadna átengedni: {sor}"
    ir(munkaterulet, "dij.py", "import math\n\n" + JO)
    assert kod_ellenor("x")[0] is True


def test_kod_rendben(munkaterulet):
    ir(munkaterulet, "dij.py", JO)
    eredmeny = object()
    assert kod_ellenor(eredmeny) == (True, eredmeny), "Jó kódnál az eredeti eredményt add tovább."


def test_teszt_kapu(munkaterulet):
    ok, uzenet = teszt_ellenor("x")
    assert ok is False and "test_dij.py" in uzenet
    ir(munkaterulet, "test_dij.py", "def test_a(:\n")
    assert teszt_ellenor("x")[0] is False
    ir(munkaterulet, "test_dij.py", "def test_a():\n    assert True\n" * 1 + "def test_b():\n    pass\ndef test_c():\n    pass\n")
    ok, uzenet = teszt_ellenor("x")
    assert ok is False and "dij" in uzenet, "A tesztnek a dij modult kell importálnia."
    ir(munkaterulet, "test_dij.py", "from dij import havi_dij\n\ndef test_a():\n    assert havi_dij(0) == 0\n")
    ok, uzenet = teszt_ellenor("x")
    assert ok is False and "3" in uzenet
    ir(munkaterulet, "test_dij.py", "import dij\n" + "".join(f"\ndef test_{i}():\n    assert dij\n" for i in range(3)))
    assert teszt_ellenor("e") == (True, "e")
