import datetime
import re
import time
import requests
import argparse
import json
from pathlib import Path


# ===========================================
# ---- Arguments de ligne de commande ----
# ===========================================
parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path, default=Path("config.json"),
                    help="Fichier JSON de configuration")
args = parser.parse_args()

# ---- Lecture de la config ----
with args.config.open(encoding="utf-8") as f:
    config = json.load(f)

TEMPERATURE = config["temperature"]
OLLAMA_PERSONA = config["persona"]




# ==========================================
# 1. CONFIGURATION & PERSONA
# ==========================================
NOMI_API_KEY = config["api_key"]
OLLAMA_MODEL = config["model"]                  # Match a model from `ollama ls`

MAX_CHAR_LIMIT = config["max_char_limit"]       ##800        # Set to 400 (free tier) or 800 (paid Nomi plan)
DELAY_SECONDS = 8                               # Pause between turns
MAX_TURNS = config["max_turns"]                 # Safety limit
MAX_HISTORY = config["max_history"]             #15                              # Messages renvoyés à Ollama (nombre impair)
OPENING_MESSAGE =  config["opening_message"]    # Premier message avant le début de l'échange



# ==========================================
# 2. ENDPOINTS & HEADERS
# ==========================================
NOMI_BASE_URL = "https://" + "api.nomi.ai" + "/v1/nomis"
OLLAMA_CHAT_URL = "http://" + "127.0.0.1" + ":11434/api/chat"

NOMI_HEADERS = {
    "Authorization": NOMI_API_KEY,
    "Content-Type": "application/json",
}

# ==========================================
# 3. HELPERS (TRIMMING & LOGGING)
# ==========================================

# ------

import re


def smart_trim(text: str, limit: int) -> str:
    """Ne garde que les phrases complètes (terminées par . ! ? …) tenant dans `limit`."""
    if not text or limit <= 0:
        return ""

    clean = re.sub(r"\s+", " ", text).strip()

    # On tronque d'abord à `limit` uniquement si le texte est trop long
    candidate = clean[:limit] if len(clean) > limit else clean

    # On cherche la dernière vraie fin de phrase (. ! ? …),
    # suivie éventuellement de guillemets, parenthèses ou astérisques fermants
    matches = list(re.finditer(r'[.!?…]+(?!\d)["\')\]»”*]*', candidate))

    if not matches:
        return ""

    return candidate[:matches[-1].end()].strip()

# prévient l'evoi de message vide qui provoquerait une erreur

def ensure_non_empty_message(text: str, fallback: str = "Je t'écoute, continue.") -> str:
    cleaned = (text or "").strip()
    return cleaned if cleaned else fallback


# -------

def init_transcript(nomi_name):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', nomi_name)
    filename = f"nomi_chat_{safe_name}_{timestamp}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# Chat Log: Ollama ({OLLAMA_MODEL}) & {nomi_name}\n")
        f.write(f"*Started: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n---\n\n")
    return filename

def log_turn(filename, turn, speaker, message):
    with open(filename, "a", encoding="utf-8") as f:
        f.write(f"**[Turn {turn}] {speaker}:** {message}\n\n")

# ==========================================
# 4. API FUNCTIONS
# ==========================================
def select_nomi():
    resp = requests.get(NOMI_BASE_URL, headers=NOMI_HEADERS, timeout=15)
    resp.raise_for_status()
    nomis = resp.json().get("nomis", [])
    if not nomis:
        raise RuntimeError("No Nomis found on this account.")
    if len(nomis) == 1:
        return nomis[0]["uuid"], nomis[0]["name"]

    print("Your Nomis:")
    for i, n in enumerate(nomis):
        print(f"  [{i}] {n['name']} ({n['uuid']})")
    choice = int(input("Enter the number of the Nomi to chat with: "))
    return nomis[choice]["uuid"], nomis[choice]["name"]

def send_to_nomi(nomi_uuid, message_text, retries=3):
    safe_text = smart_trim(message_text, MAX_CHAR_LIMIT)
    url = f"{NOMI_BASE_URL}/{nomi_uuid}/chat"

    for attempt in range(1, retries + 1):
        resp = requests.post(url, headers=NOMI_HEADERS, json={"messageText": safe_text}, timeout=60)
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            wait = 10 * attempt
            print(f"  [Nomi busy ({resp.status_code}), retrying in {wait}s...]")
            time.sleep(wait)
            continue
        if not resp.ok:
            raise RuntimeError(f"Nomi API error {resp.status_code}: {resp.text}")
        return resp.json()["replyMessage"]["text"], safe_text

def ask_ollama(chat_history):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": chat_history,
        "stream": False,
        "think": False,  # Top-level key, not inside "options"
        "options": {
            "num_predict": 220,   # 110 coupait souvent la réponse en pleine phrase
            "top_p" : config["top_p"],  
            "repeat_penalty" : config["repeat_penalty"],
            "num_ctx": config["num_ctx"],           # mémoire de conversation
            "temperature": TEMPERATURE,
        },
    }
    resp = requests.post(OLLAMA_CHAT_URL, json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["message"]["content"]


# ==========================================
# 5. MODULATION DE TON GEMINI
# ==========================================

def get_tone_cue(turn: int) -> str:
    if turn <= 3:
        return (
            "[Régie de ton : sois très romantique, tendre et un peu sirupeux "
            "dans ta façon de parler, tout en restant cohérent avec ton rôle.]"
        )
    elif turn <= 6:
        return (
            "[Régie de ton : passe à un ton beaucoup plus cru, direct et familier, "
            "presque vulgaire dans l'expression, sans tomber dans l'insulte gratuite.]"
        )
    else:
        return (
            "[Régie de ton : reviens à un ton calme, modéré, classique et posé.]"
        )

def get_reactive_tone_cue(nomi_reply: str, turn: int) -> str:
    text = nomi_reply.lower()

    # Si Nomi provoque, ironise ou se montre distante / piquante -> ton plus cru et direct
    if any(word in text for word in ["provoc", "jeu", "piquant", "froide", "distance", "défi", "sérieux"]):
        return (
            "[Régie de ton : passe à un registre plus cru, cash et familier, "
            "presque vulgaire dans l'expression, sans insulte gratuite.]"
        )

    # Si Nomi est tendre, douce, complice ou affective -> ton très romantique / sirupeux
    if any(word in text for word in ["tendre", "douce", "cœur", "coeur", "amour", "proche", "rassur"]):
        return (
            "[Régie de ton : sois très romantique, tendre et un peu sirupeux "
            "dans ta formulation, tout en gardant ta cohérence.]"
        )

    # Sinon -> retour progressif vers un ton moyen, posé et modéré
    return (
        "[Régie de ton : adopte un ton calme, modéré, naturel et mesuré.]"
    )

# ==== AJOUT MISTRAL VIBE

CLASSIFY_PROMPT = """Tu es un analyseur de ton. Classifie le message suivant dans UNE seule catégorie :
- TENDRE : affectueux, complice, rassurant, romantique
- PIQUANT : provocateur, ironique, distant, compétitif
- NEUTRE : informationnel, calme, ni l'un ni l'autre

Réponds UNIQUEMENT par le mot : TENDRE, PIQUANT ou NEUTRE.

Message : "{text}"""

def classify_tone(nomi_reply: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": CLASSIFY_PROMPT.format(text=nomi_reply[:500])}],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.0,   # classification déterministe
            "num_predict": 5,     # on veut un seul mot
            "top_p" : 0.9, 
            "repeat_penalty" : 1.15,
            "num_ctx" :  8192
        },
    }
    try:
        resp = requests.post(OLLAMA_CHAT_URL, json=payload, timeout=30)
        resp.raise_for_status()
        raw = resp.json()["message"]["content"].upper()
        for tone in ("TENDRE", "PIQUANT", "NEUTRE"):
            if tone in raw:
                return tone
    except requests.RequestException:
        pass  # si la classification échoue, on retombe sur NEUTRE
    return "NEUTRE"

TONE_CUES = {
    "TENDRE": "[Régie de ton : sois très romantique, tendre et un peu sirupeux, tout en gardant ta cohérence.]",
    "PIQUANT": "[Régie de ton : registre plus cru, cash et familier, presque vulgaire, sans insulte gratuite.]",
    "NEUTRE": "[Régie de ton : ton calme, modéré, naturel et mesuré.]",
}

# ==== /AJOUT MISTRAL VIBE

# ==========================================
# 6. MAIN LOOP MODIFIE GEMINI
# ==========================================
if __name__ == "__main__":
    nomi_uuid, nomi_name = select_nomi()
    transcript_file = init_transcript(nomi_name)
    print(f"Connected to {nomi_name}. Saving transcript to: {transcript_file}\n")

    # Pas de message "system" : il remplacerait le SYSTEM (backstory) du Modelfile
    history = []
    next_message = OPENING_MESSAGE

    try:
        for turn in range(1, MAX_TURNS + 1):
            print(f"--- Turn {turn} ---")
            nomi_reply, sent_message = send_to_nomi(nomi_uuid, next_message)

            print(f"Ollama: {sent_message}")
            log_turn(transcript_file, turn, "Ollama", sent_message)

            print(f"{nomi_name}: {nomi_reply}\n")
            log_turn(transcript_file, turn, nomi_name, nomi_reply)

            # Le modèle local doit aussi connaître le message d'ouverture
            if turn == 1:
                history.append({"role": "assistant", "content": sent_message})

            # On garde l'historique propre, sans les balises de régie
            history.append({"role": "user", "content": nomi_reply})

            # Copie des derniers messages : la persona et la régie n'entrent pas dans l'historique
            # ----- MODIF MISTRAL VIBE -----------
            # tone_cue = get_reactive_tone_cue(nomi_reply, turn)
            tone = classify_tone(nomi_reply)
            tone_cue = TONE_CUES[tone]
            # ---------- /MODIF MISTRAL VIBE -------
            payload_messages = [dict(m) for m in history[-MAX_HISTORY:]]

            # Persona en tête du plus ancien message utilisateur conservé
            first_user = next(m for m in payload_messages if m["role"] == "user")
            first_user["content"] = f"{OLLAMA_PERSONA}\n\n{first_user['content']}"

            # Régie de ton devant le dernier message
            payload_messages[-1]["content"] = f"{tone_cue}\n\n{payload_messages[-1]['content']}"

            raw_ollama_reply = ask_ollama(payload_messages)
            trimmed = smart_trim(raw_ollama_reply, MAX_CHAR_LIMIT)
            next_message = ensure_non_empty_message(trimmed)

            history.append({"role": "assistant", "content": next_message})
            time.sleep(DELAY_SECONDS)

    except KeyboardInterrupt:
        print(f"\nStopped by user. Full chat saved in {transcript_file}.")

    

