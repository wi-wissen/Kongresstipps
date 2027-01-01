"""Baut aus videos.yaml die fertigen Seiten in docs/. Aufruf: python3 werkzeug/bauen.py (braucht PyYAML und Pillow)
Die Adresse eines Videos ist sein slug von media.ccc.de.
Neue Videos: Titel, Personen und Länge kommen automatisch von api.media.ccc.de (gemerkt in metadaten.json)."""
import html, json, pathlib, urllib.request, yaml
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "docs"
NAME = "Kongresstipps"
KON = {"40c3": ("40C3", "Model Citizens", 2026), "39c3": ("39C3", "Power Cycles", 2025), "38c3": ("38C3", "Illegal Instructions", 2024)}
STUFE = {1: "Einstieg", 2: "Fortgeschritten", 3: "Expert:innen"}
THEMEN = ["Hacking", "Gesellschaft", "Datenanalyse"]
SPR = {"deu": "Deutsch", "eng": "Englisch"}
MERK = {"warnung": "Nicht nachmachen", "inhalt": "Inhaltswarnung"}
SYM = {
 "einordnung": '<path d="M3 4h11v8H8l-3 3v-3H3zM17 9h4v8h-2v3l-3-3h-6v-2"/>',
 "warnung": '<circle cx="12" cy="12" r="9"/><path d="M6 6l12 12"/>',
 "inhalt": '<path d="M12 3l10 18H2zM12 10v5M12 17v2"/>',
 "tipp": '<path d="M4 3v6a3 3 0 006 0V3M7 3v18M17 21v-8h-3V7c0-3 3-4 3-4z"/>'}
e = lambda s: html.escape(str(s))

# --- Daten ---
V = yaml.safe_load((ROOT / "videos.yaml").read_text())
merk = ROOT / "metadaten.json"
META = json.loads(merk.read_text()) if merk.exists() else {}
def hole(slug):
    with urllib.request.urlopen(f"https://api.media.ccc.de/public/events/{slug}", timeout=40) as r:
        d = json.load(r)
    urllib.request.urlretrieve(d["poster_url"], SITE / "img" / f"{slug}.jpg")
    rec = d["recordings"]
    return {"titel": d["title"], "untertitel": d["subtitle"] or "", "personen": d["persons"], "sekunden": d["length"],
            "sprache": d["original_language"], "datum": d["date"][:10],
            "tonspuren": sorted({r["language"] for r in rec if r["mime_type"].startswith("video") and "-" not in r["language"]}),
            "untertitelspur": any(r["mime_type"] == "text/vtt" for r in rec)}
for v in V:
    if v["slug"] not in META:
        META[v["slug"]] = hole(v["slug"])
    v.update(META[v["slug"]])
    v["k"] = v["slug"].split("-")[0]
    klein = SITE / "img/klein" / f"{v['slug']}.jpg"
    if not klein.exists():
        Image.open(SITE / "img" / klein.name).resize((640, 360), Image.LANCZOS).save(klein, quality=88, optimize=True)
    v["min"] = round(v["sekunden"] / 60)
    v["url"] = "https://media.ccc.de/v/" + v["slug"]
merk.write_text(json.dumps(META, ensure_ascii=False, indent=1))
assert len({v["slug"] for v in V}) == len(V), "Video doppelt"
V.sort(key=lambda v: (list(KON).index(v["k"]), v["stufe"] or 9))  # je Kongress: leichte zuerst

# --- Bausteine ---
def seite(datei, titel, koerper, k="", beschreibung=""):
    def nav(ziel, text):
        an = ' aria-current="page"' if datei == ziel + ".html" or (k and ziel == k) else ""
        return f'<a href="{ziel}"{an}>{text}</a>'
    stil = f"Diese Seite folgt der Gestaltung des {KON[k][0]}. " if k else ""
    (SITE / datei).write_text(f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>{e(titel)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(beschreibung or 'Ausgewählte Vorträge vom Chaos Communication Congress für den Informatikunterricht.')}">
<link rel="stylesheet" href="stil.css">
</head>
<body data-c="{k}">
<header class="band top"><a class="marke" href="./">{NAME}</a>
<nav aria-label="Hauptmenü">{"".join(nav(x, KON[x][0]) for x in KON)}{nav("alle", "Alle<span> Videos</span>")}{nav("anleitung", "So schaust du")}</nav></header>
<main>
{koerper}
</main>
<footer class="band">
<p><b>Kein Angebot des CCC.</b> Diese Seite ist eine persönliche, unabhängige Auswahl für den Informatikunterricht. Sie gehört nicht zum Chaos Computer Club oder zum Kongress. {stil}Logos und Gestaltung dienen nur dazu, die Vorträge zuzuordnen.</p>
<p>Vorträge und Standbilder: <a href="https://media.ccc.de/">media.ccc.de</a>, Lizenz <a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>, Namen stehen beim Video. Ein Video wird erst geladen, wenn du auf Abspielen klickst.</p>
</footer>
<script src="seite.js"></script>
</body>
</html>
""")

ENGLISCH = '<svg class="flagge" viewBox="0 0 60 36" role="img" aria-label="auf Englisch"><title>auf Englisch</title><path fill="#012169" d="M0 0h60v36H0z"/><path stroke="#fff" stroke-width="7" d="M0 0l60 36M60 0L0 36"/><path stroke="#c8102e" stroke-width="3" d="M0 0l60 36M60 0L0 36"/><path stroke="#fff" stroke-width="12" d="M30 0v36M0 18h60"/><path stroke="#c8102e" stroke-width="7" d="M30 0v36M0 18h60"/></svg>'
def stufe(v):
    if not v["stufe"]: return ""
    name = f"Stufe {v['stufe']} von 3: {STUFE[v['stufe']]}"
    return f'<span class="stufe" role="img" aria-label="{name}" title="{name}">{"".join("<b></b>" if i < v["stufe"] else "<s></s>" for i in range(3))}</span>'

def zeile(v, mit_kongress=False):
    merk = (f"<span>{KON[v['k']][0]}</span>" if mit_kongress else "") + "".join(f'<strong>{MERK[b["art"]]}</strong>' for b in v.get("box") or [] if b["art"] in MERK)
    such = " ".join([v["titel"], v["untertitel"], v["text"], v["thema"] or "", *v["personen"]]).lower()
    return f"""<li data-thema="{v['thema'] or ''}" data-stufe="{v['stufe'] or ''}" data-kongress="{v['k']}" data-such="{e(such)}"><a href="{v['slug']}">
<span class="bild"><img loading="lazy" src="img/klein/{v['slug']}.jpg" alt="" width="240" height="135"><span>{v['min']} Min.</span></span>
<div class="titel"><h3>{e(v['titel'])}{"&nbsp;" + ENGLISCH if v['sprache'] == 'eng' else ""}</h3>{stufe(v)}</div>
<p>{e(v['text'])}{f'<span class="merk">{merk}</span>' if merk else ""}</p></a></li>"""

def chips(g, name, werte, liste):
    zahl = {w: sum(1 for v in liste if str(v["k"] if g == "kongress" else v[g] or "") == str(w)) for w, _ in werte}
    knoepfe = "".join(f'<button data-g="{g}" data-w="{w}" aria-pressed="false">{t}</button>' for w, t in werte if zahl[w])
    wahl = "".join(f'<option value="{w}">{t}</option>' for w, t in werte if zahl[w])
    return f'<div class="reihe" role="group" aria-label="{name}"><span>{name}</span>{knoepfe}<select data-g="{g}" aria-label="{name}"><option value="">{name}</option>{wahl}</select></div>' if sum(1 for n in zahl.values() if n) else ""

def liste(L, alle=False):
    f = (chips("kongress", "Kongress", [(k, KON[k][0]) for k in KON], L) if alle else "") \
        + chips("stufe", "Stufe", list(STUFE.items()), L) + chips("thema", "Thema", [(t, t) for t in THEMEN], L)
    suche = '<input type="search" id="suche" placeholder="Stichwort, Titel oder Person" aria-label="Videos durchsuchen">' if alle else ""
    return f"""<div class="filter">{suche}{f}</div>
<p class="stand"><span id="anzahl" aria-live="polite">{len(L)} Videos</span> <button id="leeren" hidden>Alle wieder anzeigen</button></p>
<ul class="liste">{"".join(zeile(v, alle) for v in L)}</ul>
<p id="nichts" hidden>Dazu gibt es hier kein Video. Nimm einen Filter heraus oder probier ein anderes Wort.</p>"""

def boxen(v, arten):
    return "".join(f'<aside class="box {b["art"]}"><h2><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">{SYM[b["art"]]}</svg>{e(b["titel"])}</h2><p>{e(b["text"])}</p></aside>'
                   for b in v.get("box") or [] if b["art"] in arten)

# --- Seiten ---
def zyklus():
    import math
    return '<div class="zyklus" aria-hidden="true">' + "".join("<div>" + "".join(
        f'<i style="font-weight:{round(500 + 400 * math.cos((i + z * 2) / 12 * 2 * math.pi))}">{"&nbsp;" if b == " " else b}</i>' for i, b in enumerate("POWER CYCLES")) + "</div>" for z in range(6)) + "</div>"
poster = "".join(f"""<a data-c="{k}" href="{k}"><div class="logo">{zyklus() if k == "39c3" else f'<img src="logos/{k}.svg" alt="Logo {n}">'}</div>
<div><b>{m}</b><span>{n}, {j}, {sum(v['k'] == k for v in V)} Videos</span></div></a>""" for k, (n, m, j) in KON.items())

seite("index.html", NAME, f"""<section class="band hero"><div class="intro"><h1>Ausgewählte Vorträge vom größten Hackertreffen Deutschlands</h1>
<p>Der Kongress hat Hunderte Vorträge. Das hier ist eine kleine, persönliche Auswahl für den Informatikunterricht. Such dir einen Jahrgang aus oder <a href="alle">blättere durch alle Videos</a>.</p></div>
<div class="poster">{poster}</div></section>
<section class="band zwei"><div><h2>Was ist der Kongress?</h2>
<p>Jedes Jahr zwischen Weihnachten und Silvester treffen sich in Hamburg Tausende Menschen, die Technik verstehen, auseinandernehmen und verbessern wollen. Veranstaltet wird der Chaos Communication Congress vom Chaos Computer Club (CCC) und vielen Freiwilligen.</p>
<p>Hacken heißt hier: neugierig sein, Dinge anders benutzen als gedacht und gefundene Sicherheitslücken verantwortungsvoll melden. Die Vorträge stehen danach kostenlos im Netz.</p>
<p>Jeder Kongress hat eine Nummer, ein Motto und eine eigene Gestaltung. Deshalb sieht hier auch jede Kongress-Seite anders aus.</p></div>
<div><h3>Zum Weiterlesen</h3><ul class="lesen">
<li><a href="https://de.wikipedia.org/wiki/Chaos_Communication_Congress">Chaos Communication Congress</a><span>Überblick und Geschichte, Wikipedia</span></li>
<li><a href="https://www.heise.de/select/ct/2027/1/2625215194120933185">Aufstieg der Hackerparty</a><span>Wie der Kongress groß wurde, c’t 1/2027</span></li>
<li><a href="https://www.heise.de/thema/Chaos-Communication-Congress">Alle Artikel zum Kongress</a><span>Aktuelle Berichte, heise online</span></li></ul></div></section>
<section class="band tun"><h2>Du musst kein Video ganz schauen</h2>
<img class="streifen" src="img/leiste.jpg" alt="Vorschaustreifen eines Vortrags">
<div class="drei"><div><h3>Springen</h3><p>Unten im Player zeigt ein Streifen das ganze Video auf einen Blick. So findest du schnell die Stelle, die dich interessiert. <a href="anleitung">So liest du den Streifen</a></p></div>
<div><h3>Nachschlagen</h3><p>Niemand versteht alles. Halt an, schreib dir den Begriff auf und such ihn zum Beispiel bei <a href="https://duckduckgo.com/">DuckDuckGo</a>.</p></div>
<div><h3>Eine KI fragen</h3><p>Lass dir etwas einfacher erklären, zum Beispiel bei <a href="https://duck.ai/">duck.ai</a>. Eine KI kann sich irren, also prüf Wichtiges noch an einer zweiten Stelle.</p></div></div></section>""")

for k, (n, m, j) in KON.items():
    L = [v for v in V if v["k"] == k]
    seite(f"{k}.html", f"{n}: {m}", f"""<section class="band kopf"><a class="kopflogo" href="https://media.ccc.de/c/{k}"><img src="logos/{k}.svg" alt="{n} auf media.ccc.de"></a><div><h1><a href="https://media.ccc.de/c/{k}">{m}</a></h1><p>{n}, Hamburg, 27. bis 30. Dezember {j}</p><p><a href="https://media.ccc.de/c/{k}">Alle Vorträge auf media.ccc.de</a></p></div></section>
<section class="band ohne">{liste(L)}</section>""", k)

seite("alle.html", "Alle Videos", f'<section class="band"><h1>Alle Videos</h1>{liste(V, True)}</section>')

for v in V:
    n = KON[v["k"]][0]
    t = v.get("start")
    ab = f" ab {t // 60}:{t % 60:02d}" if t else ""
    hash_ = f"#t={t}" if t else ""
    mehr = [x for x in V if x is not v and x["k"] == v["k"]]
    mehr = sorted(mehr, key=lambda x: (x["thema"] != v["thema"], x["stufe"] != v["stufe"]))[:3]
    fakten = [("Von", ", ".join(v["personen"])), ("Länge", f"{v['min']} Minuten"), ("Gesprochen", SPR[v["sprache"]] + (", im Player auf Deutsch umschaltbar" if v["sprache"] != "deu" and "deu" in v["tonspuren"] else "")),
              ("Stufe", STUFE.get(v["stufe"])), ("Thema", v["thema"])]
    seite(f"{v['slug']}.html", v["titel"], f"""<article class="band video"><div class="mitte"><a class="zurueck" href="{v['k']}">Alle Videos vom {n}</a>
<h1>{e(v['titel'])}</h1>{f'<p class="unter">{e(v["untertitel"])}</p>' if v["untertitel"] else ""}<p class="text">{e(v['text'])}</p>
{boxen(v, ("warnung", "inhalt", "tipp"))}</div>
<div class="player" data-src="{v['url']}/oembed{hash_}" data-titel="{e(v['titel'])}"><img src="img/{v['slug']}.jpg" alt=""><a class="ab" href="{v['url']}{hash_}">Abspielen{ab}</a></div>
<div class="mitte unten"><div><p><a href="anleitung">So springst du zu den spannenden Stellen</a></p>
<p><a href="{v['url']}{hash_}">Auf media.ccc.de ansehen</a></p></div>
<dl>{"".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in fakten if b)}</dl></div>
<div class="mitte">{boxen(v, ("einordnung",))}</div></article>
<section class="band ohne"><h2>Mehr vom {n}</h2><ul class="liste">{"".join(map(zeile, mehr))}</ul></section>""", v["k"], v["text"])

HALT = [("a", 6.2, "Warum Humanoid?", "Kapitelfolie"), ("b", 18.4, "Warum jetzt?", "Kapitelfolie"),
        ("c", 30, "Roboter live", "Vorführung auf der Bühne"), ("d", 40.1, "Was ist noch schwer?", "Kapitelfolie"),
        ("e", 52.6, "Was können wir daraus lernen?", "Kapitelfolie"), ("f", 88, "Fragerunde", "Gespräch mit dem Publikum")]
robo = next(v for v in V if v["slug"].startswith("40c3-3278-"))
zeit = lambda p: (lambda s: f"{s // 60}:{s % 60:02d}")(round(p / 100 * robo["sekunden"]))
seite("anleitung.html", "So schaust du", f"""<section class="band"><h1>So findest du die spannenden Stellen</h1>
<p class="text">Der Streifen unten im Player zeigt das ganze Video. Klick hinein, um zu springen. Beispiel: <a href="{robo['slug']}">Zwei Beine, viel Hype</a>.</p>
<div class="lupe"><div class="pins">{"".join(f'<button style="left:{p}%" data-i="{i}" aria-label="{t}, {zeit(p)}">{i + 1}</button>' for i, (_, p, t, _) in enumerate(HALT))}</div>
<div class="bahn"><img class="streifen" src="img/leiste.jpg" alt="Streifen mit dunklen Flächen, farbigen Strichen und einem langen bunten Block am Ende"><span id="nadel"></span></div></div>
<ol class="halte">{"".join(f'<li data-i="{i}"><img src="img/halt-{b}.jpg" alt=""><div><h3>{i + 1}. {t}</h3><p>{x}, {zeit(p)}</p></div></li>' for i, (b, p, t, x) in enumerate(HALT))}</ol></section>
<section class="band ohne"><h2>Was der Player noch kann</h2><dl class="kann"><dt>Zahnrad</dt><dd>Sprache wechseln. Alle Vorträge hier gibt es auch auf Deutsch.</dd><dt>CC</dt><dd>Untertitel einschalten, wenn es welche gibt. Sie sind automatisch erstellt und haben Fehler.</dd><dt>1.00x</dt><dd>Langsamer oder schneller abspielen.</dd><dt>Runde Pfeile</dt><dd>15 Sekunden zurück oder 30 Sekunden vor.</dd></dl></section>""")
print(len(V), "Videos,", len(list(SITE.glob("*.html"))), "Seiten")
