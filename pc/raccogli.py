"""
Lettura di GAIA dal PC di casa.
GAIA non risponde ai server esteri di GitHub: il PC legge le pagine, le cifra con la
password della pagina e le manda su GitHub (ramo "dati"). Il resto lo fa GitHub.

  python raccogli.py --imposta   chiede e salva le credenziali (Gestione credenziali di Windows)
  python raccogli.py             legge GAIA e invia i dati
"""
import base64
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent))
import rendiconto  # noqa: E402

REPO = os.environ.get("RENDICONTO_REPO", "https://github.com/danieledima2/rendiconto-gaia.git")
SERVIZIO = "rendiconto-gaia"
VOCI = [("GAIA_EMAIL", "Email di GAIA"), ("GAIA_PASSWORD", "Password di GAIA"),
        ("PASSWORD_PAGINA", "Password della pagina (la stessa che usi per aprire il rendiconto)")]
BLOCCO = QUI / "credenziali_da_rivedere.txt"
AVVISA = """name: Nuovi dati dal PC
on:
  push:
    branches: [dati]
permissions:
  actions: write
jobs:
  avvia:
    runs-on: ubuntu-latest
    steps:
      - run: gh workflow run rendiconto.yml --ref main --repo "$GITHUB_REPOSITORY"
        env:
          GH_TOKEN: ${{ github.token }}
"""


def scrivi_log(testo):
    f = QUI / "registro.txt"
    righe = f.read_text(encoding="utf-8").splitlines()[-200:] if f.exists() else []
    f.write_text("\n".join(righe + [f"{datetime.now():%d/%m/%Y %H:%M} {testo}"]) + "\n", encoding="utf-8")
    if sys.stdout:
        print(testo)


def credenziale(nome):
    if os.environ.get(nome):
        return os.environ[nome]
    import keyring
    return keyring.get_password(SERVIZIO, nome)


def imposta():
    import getpass
    import keyring
    print("Le credenziali restano su questo PC. Mentre scrivi le password non si vede nulla: e' normale.")
    for nome, domanda in VOCI:
        valore = input(domanda + ": ") if nome.endswith("EMAIL") else getpass.getpass(domanda + ": ")
        if valore.strip():
            keyring.set_password(SERVIZIO, nome, valore.strip())
    BLOCCO.unlink(missing_ok=True)


def git(cartella, *args):
    nascosto = {"creationflags": 0x08000000} if os.name == "nt" else {}
    esito = subprocess.run(["git", *args], cwd=cartella, capture_output=True, text=True, timeout=180, **nascosto)
    if esito.returncode:
        raise RuntimeError(f"git {args[0]}: {esito.stderr.strip()[-300:]}")


def invia(pacchetto):
    cartella = Path(tempfile.mkdtemp())
    try:
        (cartella / ".github/workflows").mkdir(parents=True)
        (cartella / ".github/workflows/avvisa.yml").write_text(AVVISA, encoding="utf-8")
        (cartella / "gaia.enc").write_text(json.dumps(pacchetto), encoding="utf-8")
        git(cartella, "init", "-q", "-b", "dati")
        git(cartella, "config", "user.name", "Rendiconto PC")
        git(cartella, "config", "user.email", "rendiconto@localhost")
        git(cartella, "config", "commit.gpgsign", "false")
        git(cartella, "add", "-A")
        git(cartella, "commit", "-q", "-m", "Dati GAIA")
        # un solo commit, sempre sovrascritto: il repository non cresce
        git(cartella, "push", "-q", "--force", REPO, "dati")
    finally:
        shutil.rmtree(cartella, ignore_errors=True)


def leggi_profilo(cartella=QUI / "profilo"):
    """Nome, ruoli e foto delle patch: restano sul PC e viaggiano solo dentro i dati cifrati."""
    f = cartella / "profilo.json"
    if not f.exists():
        return None
    try:
        profilo = json.loads(f.read_text(encoding="utf-8"))
        for p in profilo.get("patch", []):
            tipo = {"webp": "webp", "png": "png"}.get(p["file"].rsplit(".", 1)[-1].lower(), "jpeg")
            dati = base64.b64encode((cartella / p["file"]).read_bytes()).decode()
            p["immagine"] = f"data:image/{tipo};base64,{dati}"
        return profilo
    except Exception as errore:
        scrivi_log(f"Avviso: profilo non letto ({type(errore).__name__}).")
        return None


def main():
    if "--imposta" in sys.argv:
        return imposta()
    if BLOCCO.exists():
        return scrivi_log("Fermo: GAIA ha rifiutato la password. Riavvia installa.bat per reinserirla.")
    valori = {nome: credenziale(nome) for nome, _ in VOCI}
    if not all(valori.values()):
        return scrivi_log("Mancano le credenziali: avvia installa.bat.")
    try:
        storico, calendari, corsi, qualifiche = rendiconto.scarica_da_gaia(
            valori["GAIA_EMAIL"], valori["GAIA_PASSWORD"])
    except rendiconto.GaiaNonRaggiungibile as errore:
        return scrivi_log(f"GAIA non raggiungibile ({errore}): riprovo al prossimo giro.")
    except SystemExit:
        # non insisto ogni ora con una password sbagliata: GAIA potrebbe bloccare l'account
        BLOCCO.write_text("GAIA ha rifiutato email o password. Riavvia installa.bat.", encoding="utf-8")
        return scrivi_log("Accesso a GAIA rifiutato: email o password non corrette.")
    if not rendiconto.leggi_storico(storico):
        return scrivi_log("Storico di GAIA vuoto o non riconosciuto: non invio nulla.")
    dati = {"letto": datetime.now(rendiconto.FUSO).isoformat(), "storico": storico,
            "calendari": calendari, "corsi": corsi, "qualifiche": qualifiche,
            "profilo": leggi_profilo()}
    compresso = base64.b64encode(gzip.compress(json.dumps(dati).encode())).decode()
    invia(rendiconto.cifra(compresso, valori["PASSWORD_PAGINA"]))
    scrivi_log("Dati inviati a GitHub.")


if __name__ == "__main__":
    try:
        main()
    except Exception as errore:
        scrivi_log(f"Errore: {type(errore).__name__}: {errore}")
        sys.exit(1)
