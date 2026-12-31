"""Ál-LLM-szerver a munkafolyamatok teszteléséhez (OpenAI-kompatibilis Chat Completions)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

JO_KOD = 'def havi_dij(tokenek: int) -> float:\n    """Havi díj USD-ben."""\n    return 0.0\n'
ROSSZ_KOD = 'def havi_dij(tokenek: int -> float:\n    return 0.0\n'
JO_TESZT = ("from dij import havi_dij\n\n\ndef test_ingyenes():\n    assert havi_dij(0) == 0\n\n\n"
            "def test_keret():\n    assert havi_dij(10000) == 0\n\n\ndef test_folotte():\n    assert havi_dij(11000) > 0\n")
SZEREPEK = ["Projektvezető", "Kutató", "Tervező", "Programozó", "Tesztelő"]


def _szerep(rendszer: str) -> str:
    for s in SZEREPEK:
        if rendszer.startswith(f"You are {s}."):
            return s
    return "?"


def _feladat_gazdaja(szoveg: str) -> str:
    """Melyik csapattagnak való a feladat (a tasks.yaml leírásainak kulcsszavai alapján)?"""
    if "test_dij.py" in szoveg:
        return "Tesztelő"
    if "dij.py" in szoveg:
        return "Programozó"
    if "specifikáció" in szoveg.lower():
        return "Tervező"
    return "Kutató"


class AlLLM:
    def __init__(self, rossz_kod_eloszor: bool = False):
        self.keresek = []        # (szerep, torzs)
        self.rossz_kod_eloszor = rossz_kod_eloszor
        self.kod_irasok = 0
        szerver = self

        class Kezelo(BaseHTTPRequestHandler):
            def do_POST(self):
                hossz = int(self.headers.get("Content-Length", 0))
                torzs = json.loads(self.rfile.read(hossz) or b"{}")
                uz = torzs.get("messages", [])
                szerep = _szerep(uz[0]["content"] if uz else "")
                szerver.keresek.append((szerep, torzs))
                uzenet = szerver.valasz(szerep, uz, torzs)
                ok = "tool_calls" if uzenet.get("tool_calls") else "stop"
                kimenet = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": torzs.get("model"),
                                      "choices": [{"index": 0, "message": uzenet, "finish_reason": ok}],
                                      "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(kimenet)))
                self.end_headers()
                self.wfile.write(kimenet)

            def log_message(self, *a):
                pass

        self.httpd = HTTPServer(("127.0.0.1", 0), Kezelo)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/v1"

    @staticmethod
    def _eszkoz(nev, argumentumok):
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"h{nev}", "type": "function", "function": {"name": nev, "arguments": json.dumps(argumentumok, ensure_ascii=False)}}]}

    def valasz(self, szerep, uz, torzs):
        utolso = uz[-1] if uz else {}
        volt_eszkoz = utolso.get("role") == "tool"
        nevek = {t["function"]["name"] for t in torzs.get("tools", [])}
        szoveg = json.dumps(uz[1:], ensure_ascii=False)
        if szerep == "Projektvezető" and not volt_eszkoz and "delegate_work_to_coworker" in nevek:
            gazda = _feladat_gazdaja(uz[1]["content"] if len(uz) > 1 else "")
            return self._eszkoz("delegate_work_to_coworker", {"task": uz[1]["content"][:300], "context": "lásd a feladatot",
                                                              "coworker": gazda})
        if szerep == "Programozó" and not volt_eszkoz and "fajl_ir" in nevek and "test_dij.py" not in szoveg:
            self.kod_irasok += 1
            rossz = self.rossz_kod_eloszor and self.kod_irasok == 1
            return self._eszkoz("fajl_ir", {"nev": "dij.py", "tartalom": ROSSZ_KOD if rossz else JO_KOD})
        if szerep == "Tesztelő" and not volt_eszkoz and "fajl_ir" in nevek:
            return self._eszkoz("fajl_ir", {"nev": "test_dij.py", "tartalom": JO_TESZT})
        return {"role": "assistant", "content": f"EREDMÉNY-{len(self.keresek)} ({szerep})"}

    def szerepek(self):
        return [s for s, _ in self.keresek]

    def leall(self):
        self.httpd.shutdown()
