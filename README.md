# Bolyai Labs – 15. blokk: Munkamegosztás (ágens-munkafolyamatok)

## Feladatkártya #15 – Csapat-ágens implementáció

> Fejlesztési vezetőként szeretném kipróbálni a csapatot kétféle munkarendben: rögzített sorrendben és egy projektvezetővel, aki maga osztja ki a munkát. Hibás kód ne mehessen tovább a Tesztelőhöz: menjen vissza a Programozónak, a hiba leírásával.

| Fájl | Feladat |
| --- | --- |
| `folyamat.py` | **a te részed:** `kod_ellenor`, `teszt_ellenor` (ellenőrző kapuk), `hierarchikus` (projektvezetővel) |
| `config/agents.yaml` | **a te részed:** az új `projektvezeto` szerep |
| `MUNKAFOLYAMAT.md` | **a te részed:** a két folyamat összevetése mérés alapján |
| `osszehasonlit.py` | kész: a két folyamat futtatása ál-LLM-mel, kulcs nélkül (hívásszám, sorrend) |
| `config/tasks.yaml`, `jogosultsagok.yaml`, `eszkozok.py` | kész: a 14. blokk csapata |

- [ ] saját repó ebből a sablonból (pl. `folyamat-13b-07`, Public), Python 3.12-es venv, `pip install -r requirements.txt`
- [ ] a TODO-k kitöltve, `python -m pytest` zöld helyben és az Actions fülön (**Feladatkártya 15**)
- [ ] `python osszehasonlit.py` és `python osszehasonlit.py --rossz` – az eredmény a `MUNKAFOLYAMAT.md`-be
- [ ] ha van kulcsod: `python folyamat.py hierarchikus "díjszámító függvény a havi tokenhasználatból"`
- [ ] commitüzenet: `feat: szekvenciális és hierarchikus munkafolyamat kapukkal (feladatkártya #15)`, repólink a Teams-feladatba

**Érték:** 5 sprintpont. **Határidő:** a 2. óra vége.

## Két munkarend

- **Szekvenciális** (`Process.sequential`): a feladatok a `tasks.yaml` sorrendjében futnak, mindegyiket az előre kijelölt ágens végzi.
- **Hierarchikus** (`Process.hierarchical`): a feladatoknak nincs felelőse; a **projektvezető** (`manager_agent`) futás közben dönti el, kire bízza őket (`delegate_work_to_coworker` eszközzel), és ő veszi át az eredményt.

## Ellenőrző kapuk (guardrail)

A `Task(guardrail=...)` függvény a feladat eredményét kapja. `(True, eredmeny)`: mehet tovább. `(False, "visszajelzés")`: a CrewAI visszaküldi a feladatot ugyanannak az ágensnek a visszajelzéssel („Previous attempt failed validation: …”), legfeljebb `guardrail_max_retries`-szor. A kapu nem futtatja a kódot (az a 16. blokk), csak statikusan ellenőrzi (`ast`).

## Indulás

```bash
git clone https://github.com/<felhasznalonev>/folyamat-13b-07.git
cd folyamat-13b-07
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m pytest
python osszehasonlit.py
```
