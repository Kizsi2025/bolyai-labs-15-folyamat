import os
import sys
from pathlib import Path

import pytest

os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from al_llm import AlLLM  # noqa: E402


@pytest.fixture
def munkaterulet(tmp_path, monkeypatch):
    import eszkozok
    monkeypatch.setattr(eszkozok, "MUNKATERULET", tmp_path)
    (tmp_path / "kimenet").mkdir()
    return tmp_path


@pytest.fixture
def llm_szerver():
    szerverek = []

    def indit(**kw):
        s = AlLLM(**kw)
        szerverek.append(s)
        return s
    yield indit
    for s in szerverek:
        s.leall()


def llm_hozza(szerver):
    from crewai import LLM
    return LLM(model="openai/al", base_url=szerver.url, api_key="x", context_window_size=32000)
