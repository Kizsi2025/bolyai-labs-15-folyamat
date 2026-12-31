"""Beágyazók (embedding): szövegből számvektor, hogy a hasonló jelentésű szövegek közel legyenek egymáshoz.

HelyiBeagyazo  – karakter-n-gram TF-IDF (scikit-learn); kulcs és hálózat nélkül fut, ezt használja a CI.
ApiBeagyazo    – OpenAI-kompatibilis /embeddings végpont (például Gemini: gemini-embedding-001).
"""
import os

import numpy as np
import requests
from dotenv import load_dotenv
from sklearn.feature_extraction.text import TfidfVectorizer

from llm_kliens import IDOKORLAT_MP, LLMHiba, beallitasok


class HelyiBeagyazo:
    """Betűcsoport-alapú vektorok: a 'számla' és a 'számlát' is sok közös 3–5 betűs darabot tartalmaz."""

    nev = "helyi TF-IDF"

    def __init__(self):
        self.vektorizalo = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.illesztve = False

    def illeszt(self, szovegek: list[str]) -> None:
        """A szókincs megtanulása a tudástárból (ezt egyszer kell, a hozzáadáskor)."""
        self.vektorizalo.fit(szovegek)
        self.illesztve = True

    def beagyaz(self, szovegek: list[str]) -> np.ndarray:
        if not self.illesztve:
            raise RuntimeError("Előbb illeszt() a tudástár szövegeivel.")
        return self.vektorizalo.transform(szovegek).toarray()


class ApiBeagyazo:
    """Szemantikus beágyazás egy OpenAI-kompatibilis API-n keresztül (a kulcs a .env-ből jön)."""

    CSOMAG = 50  # egy kérésben ennyi szöveg

    def __init__(self, modell: str):
        self.modell = modell
        self.nev = f"API: {modell}"

    def illeszt(self, szovegek: list[str]) -> None:
        pass  # az API-modellt nem kell illeszteni

    def beagyaz(self, szovegek: list[str]) -> np.ndarray:
        b = beallitasok()
        fejlec = {"Authorization": f"Bearer {b['api_key']}"}
        vektorok = []
        for i in range(0, len(szovegek), self.CSOMAG):
            torzs = {"model": self.modell, "input": szovegek[i:i + self.CSOMAG]}
            v = requests.post(f"{b['base_url']}/embeddings", json=torzs, headers=fejlec, timeout=IDOKORLAT_MP)
            if v.status_code != 200:
                raise LLMHiba(f"Beágyazás: HTTP {v.status_code}: {v.text[:200]}")
            adat = sorted(v.json()["data"], key=lambda d: d["index"])
            vektorok += [d["embedding"] for d in adat]
        return np.array(vektorok, dtype=float)


def valaszt_beagyazo():
    """Ha a .env-ben van LLM_EMBED_MODEL, az API-t használja, különben a helyi beágyazót."""
    load_dotenv()
    modell = os.environ.get("LLM_EMBED_MODEL", "").strip()
    return ApiBeagyazo(modell) if modell else HelyiBeagyazo()
