"""
Schede per anno e scadenze dei corsi.
- quadrati della home: uno per ogni anno in CRI, piu' quello dei corsi
- pagina di ogni anno: ore, turni e regola dei turni obbligatori contata dal 1 gennaio
- scadenze dei corsi, dal file scadenze_corsi.json
"""

import calendar
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import grafica
import rendiconto as r

GIORNI_SCADENZA_VICINA = int(os.environ.get("GIORNI_SCADENZA_VICINA", "90"))


# ------------------------------------------------------------------ calcoli per anno
def periodi_anno(anno, effettuati, da_fare, adesso, primo):
    """I periodi della regola in un anno, partendo sempre dal 1 gennaio."""
    periodi, p = [], datetime(anno, 1, 1, tzinfo=r.FUSO)
    while p.year == anno:
        fine = r.periodo_dopo(p)
        fatti = sum(1 for t in effettuati if p <= t["inizio"] < fine)
        previsti = sum(1 for t in da_fare if p <= t["inizio"] < fine)
        if primo is None or fine <= primo:
            stato = "prima"
        elif fatti >= r.TURNI_RICHIESTI:
            stato = "ok"
        elif p > adesso:
            stato = "futuro"
        elif fine > adesso:
            stato = "corso"
        else:
            stato = "no"
        ultimo = fine - timedelta(days=1)
        nome = r.MESI_NOMI[p.month][:3]
        if ultimo.month != p.month:
            nome += "–" + r.MESI_NOMI[ultimo.month][:3]
        periodi.append({"nome": nome, "fatti": fatti, "previsti": previsti, "stato": stato})
        p = fine
    return periodi


def analizza_anni(effettuati, da_fare, adesso):
    """Un riepilogo per ogni anno, dal primo turno in CRI all'anno corrente (il piu' recente per primo)."""
    tutti = effettuati + da_fare
    primo = min((t["inizio"] for t in tutti), default=None)
    primo_anno = min(primo.year if primo else adesso.year, adesso.year)
    anni = []
    for anno in range(adesso.year, primo_anno - 1, -1):
        turni = [t for t in effettuati if t["inizio"].year == anno]
        futuri = [t for t in da_fare if t["inizio"].year == anno]
        attivita = {}
        for t in turni:
            a = attivita.setdefault(t["attivita"], {"turni": 0, "ore_reali": 0.0})
            a["turni"] += 1
            a["ore_reali"] += t["ore_reali"]
        anni.append({
            "anno": anno, "corrente": anno == adesso.year,
            "turni": turni, "da_fare": futuri,
            "ore": sum(t["ore"] for t in turni), "ore_reali": sum(t["ore_reali"] for t in turni),
            "sospetti": [t for t in turni if t["sospetto"]],
            "attivita": sorted(attivita.items(), key=lambda kv: -kv[1]["ore_reali"]),
            "periodi": periodi_anno(anno, effettuati, da_fare, adesso, primo),
        })
    return anni


# ------------------------------------------------------------------ scadenze dei corsi
def carica_regole_scadenze(percorso=None):
    """[{"parole": ["opem"], "mesi": 24}, ...]. mesi = 0: non scade.
    "fine_anno": N al posto di "mesi": scade il 31/12 dell'anno del corso + N."""
    f = Path(percorso) if percorso else Path(__file__).with_name("scadenze_corsi.json")
    if not f.exists():
        return []
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("corsi", [])
    except Exception:
        print("Avviso: scadenze_corsi.json non valido, scadenze non calcolate.")
        return []


def aggiungi_mesi(d, mesi):
    m = d.month - 1 + mesi
    anno, mese = d.year + m // 12, m % 12 + 1
    return d.replace(year=anno, month=mese, day=min(d.day, calendar.monthrange(anno, mese)[1]))


def applica_scadenze(qualifiche, regole, adesso):
    piu_recente = {}
    for q in qualifiche:
        nome = q["nome"].lower()
        i = next((i for i, x in enumerate(regole) if any(p.lower() in nome for p in x.get("parole", []))), None)
        q["_regola"] = i
        if i is not None and q["data"] and (i not in piu_recente or q["data"] > piu_recente[i]):
            piu_recente[i] = q["data"]
    for q in qualifiche:
        q["scadenza"], q["validita"], q["giorni"] = None, "ignota", None
        i = q.pop("_regola")
        regola = None if i is None else regole[i]
        q["breve"] = regola.get("breve") or regola.get("nome") if regola else None
        # un aggiornamento con un titolo diverso sostituisce comunque il corso precedente
        if i is not None and q["data"] and q["data"] < piu_recente[i]:
            q["superata"] = True
        # corso che non si rinnova piu' perche' se ne possiede uno superiore
        if regola and any(j in piu_recente and x.get("nome") == regola.get("sostituito_da")
                          for j, x in enumerate(regole)):
            q["superata"], q["sostituita"] = True, regola["sostituito_da"]
        if q["superata"]:
            q["validita"] = "superata"
        elif regola and regola.get("mesi") == 0:
            q["validita"] = "sempre"
        elif regola and q["data"] and (regola.get("mesi") or "fine_anno" in regola):
            q["scadenza"] = (q["data"].replace(year=q["data"].year + int(regola["fine_anno"]), month=12, day=31)
                             if "fine_anno" in regola else aggiungi_mesi(q["data"], int(regola["mesi"])))
            q["giorni"] = (q["scadenza"].date() - adesso.date()).days
            q["validita"] = ("scaduta" if q["giorni"] < 0
                             else "vicina" if q["giorni"] <= GIORNI_SCADENZA_VICINA else "valida")
    return qualifiche


def tag_scadenza(q):
    if q["validita"] == "sempre":
        return '<span class="tag verde">non scade</span>'
    if q["validita"] == "ignota":
        return '<span class="tag grigio">scadenza non indicata</span>'
    if q["validita"] == "superata":
        return ""
    data = f'{q["scadenza"]:%d/%m/%Y}'
    if q["validita"] == "scaduta":
        return f'<span class="tag rosso">⚠ scaduto il {data}</span>'
    if q["validita"] == "vicina":
        quando = "oggi" if q["giorni"] == 0 else "domani" if q["giorni"] == 1 else f'fra {q["giorni"]} giorni'
        return f'<span class="tag giallo">⏳ scade il {data} ({quando})</span>'
    return f'<span class="tag verde">valido fino al {data}</span>'


# ------------------------------------------------------------------ pagina di un anno
def elenco_periodi(a):
    testi = {"ok": "In regola", "no": "Non in regola", "corso": "In corso", "futuro": "Da iniziare",
             "prima": "Prima del tuo primo turno"}
    righe = []
    for p in a["periodi"]:
        nota = testi[p["stato"]] + (f', {p["previsti"]} in programma' if p["previsti"] else "")
        numero = "" if p["stato"] == "prima" else f'{p["fatti"]}/{r.TURNI_RICHIESTI}'
        righe.append(f'<div class="periodo-riga {p["stato"]}"><b>{p["nome"].lower()}</b>'
                     f'{grafica.segmenti(p["fatti"], p["previsti"], r.TURNI_RICHIESTI)}<b>{numero}</b>'
                     f'<small>{nota}</small></div>')
    return (f'<h3>{r.TURNI_RICHIESTI} turni obbligatori ogni {r.MESI_PERIODO} mesi</h3>'
            f'<div class="periodi-elenco">{"".join(righe)}</div>')


def pagina_anno(a, per_anno):
    gaia = ("" if abs(a["ore"] - a["ore_reali"]) < 0.05 else
            f'<p class="sub">Su GAIA risultano {r.f_ore(a["ore"])} ore, perché alcuni turni durano più di '
            f'{r.TETTO_ORE_TURNO:g} ore.</p>')
    return (grafica.indietro("riepilogo", "Tutti gli anni")
            + f'<h2 class="titolo-anno">{a["anno"]}</h2>'
            f'<p class="anno-totali"><b>{len(a["turni"])}</b> turn{"o fatto" if len(a["turni"]) == 1 else "i fatti"}, <b>{r.f_ore(a["ore_reali"])}</b> ore</p>'
            f'<div class="anno-grafico">{grafica.grafico_anno(a, grafica.massimo_mensile([a]), True)}</div>{gaia}'
            f'{elenco_periodi(a)}{r.riquadro_sospetti(a["sospetti"])}'
            f'<h3>Per attività</h3>{r.tabella_attivita(a["attivita"])}<h3>Turni fatti</h3>'
            + r.tabella_turni(a["turni"], lambda t: f'<b>{r.f_ore(t["ore_reali"])} h</b>',
                              "Nessun turno fatto in questo anno.", per_mese=True))
