"""
Aspetto dell'app: colori e caratteri, testata con le bande riflettenti della divisa,
stato dei turni obbligatori, quadrati degli anni e barra di navigazione in basso.
"""
import rendiconto as r

e = r.e
MESI = ["", "gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]
MESI_INTERI = [m.lower() for m in r.MESI_NOMI]
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


def icona(nome):
    tratti = {
        "home": '<path d="M4 11.5 12 4.5l8 7V20h-5.5v-5h-5v5H4z"/>',
        "dafare": '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4M9 15l2.2 2.2L15.5 13"/>',
        "disponibili": '<circle cx="12" cy="12" r="8.2"/><path d="M12 8.2v7.6M8.2 12h7.6"/>',
        "qualifiche": '<path d="M2.5 9 12 4.5 21.5 9 12 13.5z"/><path d="M6.5 11.2V16c3 2.6 8 2.6 11 0v-4.8"/>',
        "altro": '<path d="M4.5 7h15M4.5 12h15M4.5 17h15"/>',
        "avanti": '<path d="m9.5 6 6 6-6 6"/>', "indietro": '<path d="m14.5 6-6 6 6 6"/>',
    }
    return f'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">{tratti[nome]}</svg>'


def data_estesa(d):
    return f"{GIORNI[d.weekday()]} {d.day} {MESI_INTERI[d.month]}"


def indietro(scheda, testo):
    return (f'<label class="indietro" for="t-{scheda}" role="button" tabindex="0">'
            f'{icona("indietro")}{e(testo)}</label>')


def segmenti(fatti, previsti, richiesti):
    """Una tacca per ogni turno obbligatorio."""
    return '<span class="segmenti" aria-hidden="true">' + "".join(
        f'<i class="{"pieno" if i < fatti else "previsto" if i < fatti + previsti else ""}"></i>'
        for i in range(richiesti)) + "</span>"


# ------------------------------------------------------------------ home
def testata(d):
    adesso, letto = d["adesso"], d.get("letto", d["adesso"])
    giorni = (adesso.date() - letto.date()).days
    quando = "oggi" if giorni == 0 else "ieri" if giorni == 1 else f"il {letto.day} {MESI_INTERI[letto.month]}"
    avviso = ""
    if (adesso - letto).total_seconds() >= 36 * 3600:
        avviso = f'<p class="fermo">Dati fermi da {giorni} giorni. Accendi il PC per aggiornarli.</p>'
    p = d.get("profilo")
    if p:
        mini = "".join(f'<img class="{e(x.get("forma", "larga"))}" src="{e(x["immagine"])}" alt="{e(x["nome"])}">'
                       for x in p.get("patch", []))
        testi = (f'<label class="testi" for="t-profilo" role="button" tabindex="0"><span><h1>{e(p["nome"])}</h1>'
                 f'<p>{e(", ".join(p.get("ruoli", [])))}</p>'
                 + (f'<span class="mini">{mini}</span>' if mini else "") + f'</span>{icona("avanti")}</label>')
    else:
        testi = '<div class="testi"><span><h1>Turni CRI</h1></span></div>'
    avviso = f'<p class="letti">Dati di GAIA letti {quando} alle {letto:%H:%M}</p>' + avviso
    return (f'<header class="testata">{testi}'
            f'<div class="bande" aria-hidden="true"><i></i><i></i></div></header>{avviso}')


def stato(d):
    x = d["regola"]
    mancano = r.TURNI_RICHIESTI - x["fatti"]
    parole = {"ok": "Sei in regola", "attenzione": f'Manca{"no" if mancano != 1 else ""} {mancano} turn{"i" if mancano != 1 else "o"}',
              "allarme": f'Manca{"no" if mancano != 1 else ""} {mancano} turn{"i" if mancano != 1 else "o"}'}
    ini = r.inizio_periodo(d["adesso"])
    fine = r.periodo_dopo(ini) - r.timedelta(days=1)
    mesi = MESI_INTERI[ini.month] + (f" e {MESI_INTERI[fine.month]}" if fine.month != ini.month else "")
    righe = [f'{x["fatti"]} turn{"o fatto" if x["fatti"] == 1 else "i fatti"} su {r.TURNI_RICHIESTI} obbligatori, {mesi}.']
    if mancano > 0:
        if x["previsti"]:
            righe.append(f'{x["previsti"]} già in programma'
                         + ("." if x["mancano"] == 0 else f', {x["mancano"]} ancora da prenotare.'))
        righe.append(f"Hai tempo fino al {fine.day} {MESI_INTERI[fine.month]}.")
    return (f'<section class="stato {x["livello"]}"><h2>{parole[x["livello"]]}</h2>'
            f'{segmenti(x["fatti"], x["previsti"], r.TURNI_RICHIESTI)}<p>{" ".join(righe)}</p></section>')


def prossimo(d):
    if not d["da_fare"]:
        return ('<label class="prossimo vuoto-turno" for="t-disponibili" role="button" tabindex="0">'
                '<span class="p-testo"><b>Nessun turno in programma</b>'
                f'<span>Guarda i turni disponibili</span></span>{icona("avanti")}</label>')
    t = d["da_fare"][0]
    giorni = (t["inizio"].date() - d["adesso"].date()).days
    quando = "Oggi" if giorni <= 0 else "Domani" if giorni == 1 else f"Fra {giorni} giorni"
    parti = f'<span>Parti da casa alle {t["partenza"]:%H:%M}</span>' if t.get("partenza") else ""
    return (f'<h3>Prossimo turno</h3><label class="prossimo" for="t-dafare" role="button" tabindex="0">'
            f'<span class="p-data"><b>{t["inizio"].day}</b>{MESI[t["inizio"].month]}</span>'
            f'<span class="p-testo"><b>{e(r.titolo_breve(t["turno"]))}</b>'
            f'<span>{quando}, {t["inizio"]:%H:%M}–{t["fine"]:%H:%M}</span>{parti}</span>{icona("avanti")}</label>')


def grafico_anno(a, massimo, con_mesi=False):
    """Un punto per ogni turno, dodici colonne; sotto, una riga per ogni periodo della regola."""
    conta = [0] * 12
    for t in a["turni"]:
        conta[t["inizio"].month - 1] += 1
    righe = max(massimo, 6)
    passo, y0 = 10, righe * 10
    punti = "".join(
        f'<circle cx="{m * passo + 5}" cy="{y0 - k * passo - 5}" r="3.4"/>'
        for m, n in enumerate(conta) for k in range(n))
    largo = passo * r.MESI_PERIODO
    basi = "".join(
        f'<rect class="b-{p["stato"]}" x="{i * largo + 1.4}" y="{y0 + 2}" width="{largo - 2.8}" height="3" rx="1.5"/>'
        for i, p in enumerate(a["periodi"]))
    lettere = "".join(f'<text x="{m * passo + 5}" y="{y0 + 14}" text-anchor="middle">{MESI[m + 1][0].upper()}</text>'
                      for m in range(12)) if con_mesi else ""
    return (f'<svg class="punti" viewBox="0 0 120 {y0 + (17 if con_mesi else 6)}" role="img" '
            f'aria-label="{len(a["turni"])} turni nel {a["anno"]}">{punti}{basi}{lettere}</svg>')


def massimo_mensile(per_anno):
    mesi = {}
    for a in per_anno:
        for t in a["turni"]:
            k = (t["inizio"].year, t["inizio"].month)
            mesi[k] = mesi.get(k, 0) + 1
    return max(mesi.values(), default=0)


def quadrati(d):
    massimo = massimo_mensile(d["per_anno"])
    voci = [f'<label class="quadrato" for="t-anno-{a["anno"]}" role="button" tabindex="0">'
            f'<span class="q-testa"><b>{a["anno"]}</b>{icona("avanti")}</span>'
            f'{grafico_anno(a, massimo)}<span class="q-dati">{len(a["turni"])} turn{"o" if len(a["turni"]) == 1 else "i"}, '
            f'{r.f_ore(a["ore_reali"]).removesuffix(",0")} ore</span></label>' for a in d["per_anno"]]
    attivi = [q for q in d["qualifiche"] if not q["superata"]]
    con_data = sorted((q for q in attivi if q["scadenza"]), key=lambda q: q["scadenza"])
    if con_data:
        q = con_data[0]
        s = q["scadenza"]
        verbo = "Scaduto" if q["validita"] == "scaduta" else "Prima scadenza"
        nota = (f'<span class="q-scad {q["validita"]}"><span>{verbo}</span><b>{e(q.get("breve") or "Corso")}</b>'
                f'<span>{s.day} {MESI[s.month]} {s.year}</span></span>')
    else:
        nota = '<span class="q-scad"><span>Attestati e scadenze</span></span>'
    voci.append(f'<label class="quadrato" for="t-qualifiche" role="button" tabindex="0">'
                f'<span class="q-testa"><b>Corsi</b>{icona("avanti")}</span>{nota}'
                f'<span class="q-dati">{len(attivi)} corsi validi</span></label>')
    return f'<div class="quadrati">{"".join(voci)}</div>'


def scheda_profilo(d):
    p = d["profilo"]
    patch = "".join(f'<figure class="{e(x.get("forma", "larga"))}"><img src="{e(x["immagine"])}" alt="Patch {e(x["nome"])}">'
                    f'<figcaption>{e(x["nome"])}</figcaption></figure>' for x in p.get("patch", []))
    primo = min((t["inizio"] for t in d["effettuati"]), default=None)
    dal = (f'<p class="sub">In servizio da {MESI_INTERI[primo.month]} {primo.year}: {d["totale"]["turni"]} turni, '
           f'{r.f_ore(d["totale"]["ore_reali"])} ore.</p>' if primo else "")
    return (f'{indietro("riepilogo", "Home")}<h2 class="titolo">Il tuo profilo</h2>'
            f'<p class="ruoli">{"<br>".join(e(x) for x in p.get("ruoli", []) + [p.get("comitato", "")] if x)}</p>{dal}'
            + (f'<h3>Le mie patch</h3><div class="patch">{patch}</div>' if patch else ""))


# ------------------------------------------------------------------ navigazione
BARRA = [("riepilogo", "Home", "home"), ("dafare", "Da fare", "dafare"),
         ("disponibili", "Disponibili", "disponibili"), ("qualifiche", "Corsi", "qualifiche"),
         ("altro", "Altro", "altro")]


def scheda_altro(voci):
    righe = "".join(f'<label class="riga" for="t-{k}" role="button" tabindex="0"><b>{e(n)}</b>'
                    f'<span>{e(nota)}</span>{icona("avanti")}</label>' for k, n, nota in voci)
    return f'<h2 class="titolo">Altro</h2><div class="righe">{righe}</div>'


def barra(d):
    numeri = {"dafare": len(d["da_fare"])}
    return '<nav class="barra">' + "".join(
        f'<label for="t-{k}" role="button" tabindex="0"><span class="i">{icona(i)}'
        + (f'<em>{numeri[k]}</em>' if numeri.get(k) else "") + f'</span>{n}</label>' for k, n, i in BARRA) + "</nav>"


def css_schede(chiavi):
    """Quale voce della barra si accende per ogni scheda."""
    in_barra = {k for k, _, _ in BARRA}
    out = []
    for k in chiavi:
        voce = k if k in in_barra else "riepilogo" if k.startswith("anno-") or k == "profilo" else "altro"
        out.append(f"#t-{k}:checked~nav label[for=t-{voce}]{{color:var(--rosso)}}#t-{k}:checked~main .p-{k}{{display:block}}")
    return "".join(out)


CSS = """
:root{--rosso:#c8102e;--argento:#cfd5db;--notte:#14213a;--verde:#1b7f4b;--ambra:#a85f00;--scuro:#14213a;--grigio:#56617a;--bordo:#dbe0e6;--sfondo:#eef1f4}
.app{font-family:Barlow,-apple-system,"Segoe UI",sans-serif;color:var(--notte);font-size:1.03rem;line-height:1.4;max-width:720px;padding:0 0 calc(92px + env(safe-area-inset-bottom))}
.app main{padding:0 max(16px,env(safe-area-inset-right)) 0 max(16px,env(safe-area-inset-left))}
.app h1,.app h2,.app h3,.app h4,.p-data,.q-testa b,.card .num,.periodo-riga b,.stato h2{font-family:"Barlow Semi Condensed",Barlow,sans-serif;font-weight:700}
.app h3{font-size:1.25rem;margin:30px 0 10px;letter-spacing:0}
.app h4{font-size:1.02rem;text-transform:none;letter-spacing:0;color:var(--grigio);margin:22px 0 8px}
h2.titolo{font-size:1.9rem;margin:22px 0 14px;line-height:1.1}
.ico{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round;flex:none}
.sub{color:var(--grigio);font-size:.92rem}
label[role=button]{cursor:pointer;-webkit-tap-highlight-color:transparent}
label[role=button]:focus-visible,a:focus-visible,button:focus-visible{outline:3px solid #2f6fd0;outline-offset:2px}

.testata{background:var(--rosso);color:#fff;margin:0;padding:calc(14px + env(safe-area-inset-top)) 0 0}
.testata .testi{padding:0 max(16px,env(safe-area-inset-right)) 16px max(16px,env(safe-area-inset-left))}
.testata .testi{display:flex;align-items:center;justify-content:space-between}
.mini{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px;margin-top:12px}
.mini img{display:block;height:34px;width:auto;border-radius:3px;box-shadow:0 0 0 1.5px rgba(255,255,255,.9)}
.mini img.tonda{height:44px;border-radius:50%;box-shadow:none}
.letti{margin:0;padding:12px 16px 0;color:var(--grigio);font-size:.92rem}
.ruoli{margin:0 0 8px;font-size:1.15rem;line-height:1.45}
.patch{display:grid;grid-template-columns:1fr 1fr;gap:22px 16px}.patch .larga{grid-column:1/-1;max-width:420px}
.patch figure{margin:0}.patch img{width:100%;display:block;border-radius:5px;filter:drop-shadow(0 1px 1.5px rgba(20,33,58,.45))}
.patch .tonda img{border-radius:50%}
.patch figcaption{margin-top:9px;font-weight:600}
.testata h1{color:#fff;font-size:2.1rem;line-height:1;margin:0}
.testata p{margin:6px 0 0;font-size:.95rem;color:#fff}
.bande{display:grid;gap:7px;padding-bottom:12px}
.bande i{display:block;height:9px;background:linear-gradient(100deg,#aeb6bf 0,#e9edf0 22%,#c3cad1 45%,#f7f9fa 63%,#b9c1c9 82%,#dfe4e8 100%)}
.fermo{margin:0;padding:12px 16px;background:#fff1d6;color:#6b3d00;font-weight:600}

.stato{padding:24px 0 6px}
.stato h2{font-size:2.6rem;line-height:1;margin:0 0 14px;color:var(--verde)}
.stato.attenzione h2{color:var(--ambra)}.stato.allarme h2{color:var(--rosso)}
.stato p{margin:12px 0 0}
.segmenti{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:5px}
.segmenti i{height:14px;border-radius:3px;background:#fff;box-shadow:inset 0 0 0 1.5px #a9b3c0}
.segmenti i.pieno{background:var(--verde);box-shadow:none}
.segmenti i.previsto{background:repeating-linear-gradient(115deg,var(--verde) 0 3px,#d3eadd 3px 7px);box-shadow:inset 0 0 0 1.5px var(--verde)}

.prossimo{display:flex;align-items:center;gap:16px;background:#fff;border-radius:6px;padding:14px 12px 14px 0;overflow:hidden}
.prossimo .ico,.q-testa .ico,.riga .ico{color:#8b96a8}
.p-data{align-self:stretch;margin:-14px 0;min-width:78px;display:grid;align-content:center;justify-items:center;background:var(--notte);color:#fff;font-size:1.1rem;line-height:1.1}
.p-data b{font-size:2.2rem;line-height:.95}
.p-testo{flex:1;display:grid;gap:2px;min-width:0}.p-testo b{font-weight:600;font-size:1.1rem;line-height:1.25}
.p-testo span{color:var(--grigio)}
.vuoto-turno{margin-top:22px;padding-left:16px}

.quadrati{display:grid;grid-template-columns:repeat(auto-fill,minmax(158px,1fr));gap:12px}
.quadrato,.quadrato.corsi{aspect-ratio:1;background:#fff;border:0;border-radius:6px;padding:12px 14px;display:flex;flex-direction:column;justify-content:space-between;box-sizing:border-box}
.quadrato:active,.prossimo:active,.riga:active{background:#e2e7ec;transform:none}
.q-testa{display:flex;justify-content:space-between;align-items:center}.q-testa b{font-size:1.75rem;line-height:1}
.q-dati{font-size:1rem;font-weight:600}
.punti{width:100%;height:auto;display:block}
.quadrato .punti{max-height:58%}
.punti circle{fill:var(--notte)}
.punti rect{fill:var(--argento)}.punti .b-ok{fill:var(--verde)}.punti .b-no{fill:var(--rosso)}.punti .b-corso{fill:#e09a2b}
.punti text{font-size:6.5px;fill:var(--grigio);font-family:Barlow,sans-serif}
.q-scad{display:grid;line-height:1.25;color:var(--grigio)}
.q-scad b{font-family:"Barlow Semi Condensed",sans-serif;font-size:1.5rem;color:var(--notte);line-height:1.15}
.q-scad.vicina b{color:var(--ambra)}.q-scad.scaduta b{color:var(--rosso)}
.legenda-punti{margin:12px 0 0}

.indietro+h2.titolo{margin-top:6px}
.pan>h2.titolo+h3{margin-top:0}
.indietro{display:inline-flex;align-items:center;gap:2px;margin:14px 0 0 -6px;padding:8px 10px 8px 0;color:var(--rosso);font-weight:600}
.titolo-anno{font-size:2.6rem;line-height:1;margin:6px 0 4px}
.anno-totali{font-size:1.15rem;margin:0 0 16px}
.anno-grafico{background:#fff;border-radius:6px;padding:16px}
.periodi-elenco{background:#fff;border-radius:6px;padding:2px 14px}
.periodo-riga{display:grid;grid-template-columns:72px 1fr 46px;gap:4px 12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--bordo)}
.periodo-riga:last-child{border:0}
.periodo-riga b{font-size:1.1rem}.periodo-riga b:nth-of-type(2){text-align:right}
.periodo-riga small{grid-column:2/-1;font-size:.9rem;color:var(--grigio)}
.periodo-riga.no small,.periodo-riga.no b:nth-of-type(2){color:var(--rosso)}
.periodo-riga.ok small,.periodo-riga.ok b:nth-of-type(2){color:var(--verde)}
.periodo-riga.prima,.periodo-riga.futuro{color:#7b8699}
.periodo-riga.no .segmenti .pieno{background:var(--rosso)}

.righe{background:#fff;border-radius:6px}
.riga{display:flex;align-items:center;gap:10px;padding:15px 12px 15px 16px;border-bottom:1px solid var(--bordo)}
.riga:last-child{border:0}.riga b{flex:1;font-weight:600}.riga span{color:var(--grigio)}

.voce,.app table,.box,.card{border:0;border-radius:6px}
.lista{gap:8px}.voce{padding:13px 14px}.voce.mia{border-left:0;box-shadow:inset 5px 0 0 var(--verde)}
.voce .ora{font-size:.95rem;color:var(--grigio);font-weight:600}
.app b,.app strong,th{font-weight:600}
.app h2 b{font-weight:700}
.tag{border-radius:4px;font-size:.85rem;padding:2px 7px}
.bottone{border-radius:5px;padding:9px 13px;font-size:.95rem}
.box.avviso,.box.evidenza{border-left:0}
details.box summary{padding:2px 0}
.grafico{border:0;border-radius:6px}
.app footer{padding:0 16px}

.barra{position:fixed;left:0;right:0;bottom:0;z-index:5;display:flex;justify-content:center;gap:0;margin:0;overflow:visible;background:#fff;border-top:1px solid var(--bordo);padding:6px 4px max(6px,calc(env(safe-area-inset-bottom) - 6px))}
.barra label{flex:1;max-width:144px;display:grid;justify-items:center;gap:2px;padding:5px 0;background:none;border:0;border-radius:0;font-size:.8rem;font-weight:600;color:var(--grigio)}
.barra .i{position:relative;height:26px}.barra .ico{width:26px;height:26px}
.barra em{position:absolute;top:-4px;left:19px;min-width:17px;height:17px;box-sizing:border-box;padding:0 4px;border-radius:9px;background:var(--rosso);color:#fff;font:600 .72rem/17px Barlow,sans-serif;text-align:center}
@media print{.barra,.testata{display:none}}
"""
