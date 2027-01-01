#!/usr/bin/env python3
"""Interface web pour NOMI_TRAINER.py : relire et modifier chaque réponse avant envoi.

Lancement (dans le dossier qui contient NOMI_TRAINER.py et config.json) :
    python3 server.py
    python3 server.py --config autre_config.json
puis ouvrir http://localhost:8000
"""

import json
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

# On réutilise le code qui fonctionne déjà. L'import lit config.json
# (et l'option --config), mais ne lance pas la boucle du terminal.
try:
    import NOMI_TRAINER as nt
except KeyError as e:
    sys.exit(f"Clé manquante dans le fichier de configuration : {e}")

PORT = 8000
PAGE = Path(__file__).with_name("ollama_nomi_interface.html")
ALLOWED_HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}

# ---- État de la conversation (gardé par le serveur) ----
state = {
    "nomi": None,               # {"uuid": ..., "name": ...}
    "messages": [],             # ce que la page affiche
    "history": [],              # ce que le LLM local reçoit
    "turn": 0,
    "draft": nt.OPENING_MESSAGE,
    "tone": None,
    "transcript": None,
}
lock = threading.Lock()         # une seule action à la fois


def public_state():
    return {
        "nomi": state["nomi"],
        "messages": state["messages"],
        "turn": state["turn"],
        "draft": state["draft"],
        "tone": state["tone"],
        "model": nt.OLLAMA_MODEL,
        "limit": nt.MAX_CHAR_LIMIT,
        "max_turns": nt.MAX_TURNS,
        "delay": nt.DELAY_SECONDS,
    }


def list_nomis():
    resp = requests.get(nt.NOMI_BASE_URL, headers=nt.NOMI_HEADERS, timeout=15)
    resp.raise_for_status()
    return [{"uuid": n["uuid"], "name": n["name"]} for n in resp.json().get("nomis", [])]


def choose_nomi(data):
    nomi = next((n for n in list_nomis() if n["uuid"] == data.get("uuid")), None)
    if nomi is None:
        raise ValueError("Nomi introuvable.")
    state.update(nomi=nomi, messages=[], history=[], turn=0,
                 draft=nt.OPENING_MESSAGE, tone=None,
                 transcript=nt.init_transcript(nomi["name"]))


def post_to_nomi(text, retries=3):
    """Envoie le texte tel quel : ce que vous voyez est ce qui part."""
    url = f"{nt.NOMI_BASE_URL}/{state['nomi']['uuid']}/chat"
    for attempt in range(1, retries + 1):
        resp = requests.post(url, headers=nt.NOMI_HEADERS,
                             json={"messageText": text}, timeout=60)
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            time.sleep(10 * attempt)
            continue
        if not resp.ok:
            raise RuntimeError(f"Erreur Nomi {resp.status_code} : {resp.text}")
        return resp.json()["replyMessage"]["text"]


def send(data):
    text = (data.get("text") or "").strip()
    if not state["nomi"]:
        raise ValueError("Choisissez d'abord un Nomi.")
    if not text:
        raise ValueError("Le message est vide.")
    if len(text) > nt.MAX_CHAR_LIMIT:
        raise ValueError(f"Message trop long : {len(text)}/{nt.MAX_CHAR_LIMIT} caractères.")
    if state["turn"] >= nt.MAX_TURNS:
        raise ValueError("Nombre maximal de tours atteint (max_turns).")

    reply = post_to_nomi(text)

    state["turn"] += 1
    turn, name = state["turn"], state["nomi"]["name"]
    state["history"] += [{"role": "assistant", "content": text},
                         {"role": "user", "content": reply}]
    state["messages"] += [{"who": "ollama", "name": "Vous (LLM local)", "text": text, "turn": turn},
                          {"who": "nomi", "name": name, "text": reply, "turn": turn}]
    state["draft"], state["tone"] = "", None
    nt.log_turn(state["transcript"], turn, "Ollama", text)
    nt.log_turn(state["transcript"], turn, name, reply)


def make_draft(data):
    """Même construction du prompt que la boucle principale de NOMI_TRAINER.py."""
    history = state["history"]
    if not history:
        state["draft"] = nt.OPENING_MESSAGE
        return

    tone = nt.classify_tone(history[-1]["content"])
    messages = [dict(m) for m in history[-nt.MAX_HISTORY:]]

    first_user = next(m for m in messages if m["role"] == "user")
    first_user["content"] = f"{nt.OLLAMA_PERSONA}\n\n{first_user['content']}"
    messages[-1]["content"] = f"{nt.TONE_CUES[tone]}\n\n{messages[-1]['content']}"

    raw = nt.ask_ollama(messages)
    trimmed = nt.smart_trim(raw, nt.MAX_CHAR_LIMIT)
    state["draft"] = nt.ensure_non_empty_message(trimmed)
    state["tone"] = tone


ACTIONS = {"/api/select": choose_nomi, "/api/send": send, "/api/draft": make_draft}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        # Refuse les requêtes adressées à un autre nom que localhost
        return self.headers.get("Host") in ALLOWED_HOSTS

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "Accès refusé"})
        try:
            if self.path == "/":
                # Seule la page est servie : config.json (clé API) reste privé
                self.reply(200, PAGE.read_bytes(), "text/html")
            elif self.path == "/api/state":
                self.reply(200, public_state())
            elif self.path == "/api/nomis":
                self.reply(200, {"nomis": list_nomis()})
            else:
                self.reply(404, {"error": "Introuvable"})
        except Exception as e:
            self.reply(500, {"error": str(e)})

    def do_POST(self):
        # Exiger du JSON empêche un autre site web d'envoyer des messages à votre place
        if not self.allowed() or self.headers.get("Content-Type") != "application/json":
            return self.reply(403, {"error": "Accès refusé"})
        action = ACTIONS.get(self.path)
        if action is None:
            return self.reply(404, {"error": "Introuvable"})
        if not lock.acquire(blocking=False):
            return self.reply(409, {"error": "Une action est déjà en cours."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            action(json.loads(self.rfile.read(length) or b"{}"))
            self.reply(200, public_state())
        except Exception as e:
            self.reply(500, {"error": str(e)})
        finally:
            lock.release()


if __name__ == "__main__":
    # 127.0.0.1 : accessible uniquement depuis votre ordinateur
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as httpd:
        url = f"http://localhost:{PORT}"
        print(f"Interface disponible sur {url}  (Ctrl+C pour arrêter)")
        webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nArrêt du serveur.")
