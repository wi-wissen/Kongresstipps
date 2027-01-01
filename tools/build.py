"""Builds the static pages in docs/ from videos.yaml. Usage: python3 tools/build.py (needs PyYAML and Pillow)
A video's address is its media.ccc.de slug.
New videos: title, speakers, length and still come from api.media.ccc.de (cached in metadata.json)."""
import html, json, pathlib, urllib.request, yaml
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "docs"
NAME = "Kongresstipps"
CONGRESSES = {"40c3": ("40C3", "Model Citizens", 2026), "39c3": ("39C3", "Power Cycles", 2025), "38c3": ("38C3", "Illegal Instructions", 2024)}
LEVELS = {1: "Einstieg", 2: "Fortgeschritten", 3: "Expert:innen"}
TOPICS = ["Hacking", "Gesellschaft", "Datenanalyse"]
LANGUAGES = {"deu": "Deutsch", "eng": "Englisch"}
WARNINGS = {"warning": "Nicht nachmachen", "content": "Inhaltswarnung"}
ICONS = {
 "context": '<path d="M3 4h11v8H8l-3 3v-3H3zM17 9h4v8h-2v3l-3-3h-6v-2"/>',
 "warning": '<circle cx="12" cy="12" r="9"/><path d="M6 6l12 12"/>',
 "content": '<path d="M12 3l10 18H2zM12 10v5M12 17v2"/>',
 "tip": '<path d="M4 3v6a3 3 0 006 0V3M7 3v18M17 21v-8h-3V7c0-3 3-4 3-4z"/>'}
e = lambda s: html.escape(str(s))

# --- Data ---
videos = yaml.safe_load((ROOT / "videos.yaml").read_text())
cache = ROOT / "metadata.json"
metadata = json.loads(cache.read_text()) if cache.exists() else {}
def fetch_metadata(slug):
    with urllib.request.urlopen(f"https://api.media.ccc.de/public/events/{slug}", timeout=40) as r:
        d = json.load(r)
    urllib.request.urlretrieve(d["poster_url"], SITE / "img" / f"{slug}.jpg")
    rec = d["recordings"]
    return {"title": d["title"], "subtitle": d["subtitle"] or "", "persons": d["persons"], "seconds": d["length"],
            "language": d["original_language"], "date": d["date"][:10],
            "audio_languages": sorted({r["language"] for r in rec if r["mime_type"].startswith("video") and "-" not in r["language"]}),
            "has_subtitles": any(r["mime_type"] == "text/vtt" for r in rec)}
for v in videos:
    if v["slug"] not in metadata:
        metadata[v["slug"]] = fetch_metadata(v["slug"])
    v.update(metadata[v["slug"]])
    v["congress"] = v["slug"].split("-")[0]
    thumb = SITE / "img/small" / f"{v['slug']}.jpg"
    if not thumb.exists():
        Image.open(SITE / "img" / thumb.name).resize((640, 360), Image.LANCZOS).save(thumb, quality=88, optimize=True)
    v["minutes"] = round(v["seconds"] / 60)
    v["url"] = "https://media.ccc.de/v/" + v["slug"]
cache.write_text(json.dumps(metadata, ensure_ascii=False, indent=1))
assert len({v["slug"] for v in videos}) == len(videos), "duplicate video"
videos.sort(key=lambda v: (list(CONGRESSES).index(v["congress"]), v["level"] or 9))  # per congress: easy ones first

# --- Components ---
def write_page(filename, title, body, k="", description=""):
    def nav(target, text):
        current = ' aria-current="page"' if filename == target + ".html" or (k and target == k) else ""
        return f'<a href="{target}"{current}>{text}</a>'
    style_note = f"Diese Seite folgt der Gestaltung des {CONGRESSES[k][0]}. " if k else ""
    (SITE / filename).write_text(f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>{e(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(description or 'Ausgewählte Vorträge vom Chaos Communication Congress für den Informatikunterricht.')}">
<link rel="stylesheet" href="style.css">
</head>
<body data-theme="{k}">
<header class="band top"><a class="brand" href="./">{NAME}</a>
<nav aria-label="Hauptmenü">{"".join(nav(x, CONGRESSES[x][0]) for x in CONGRESSES)}{nav("all", "Alle<span> Videos</span>")}{nav("guide", "So schaust du")}</nav></header>
<main>
{body}
</main>
<footer class="band">
<p><b>Kein Angebot des CCC.</b> Diese Seite ist eine persönliche, unabhängige Auswahl für den Informatikunterricht. Sie gehört nicht zum Chaos Computer Club oder zum Kongress. {style_note}Logos und Gestaltung dienen nur dazu, die Vorträge zuzuordnen.</p>
<p>Vorträge und Standbilder: <a href="https://media.ccc.de/">media.ccc.de</a>, Lizenz <a href="https://creativecommons.org/licenses/by/4.0/deed.de">CC BY 4.0</a>, Namen stehen beim Video. Ein Video wird erst geladen, wenn du auf Abspielen klickst.</p>
</footer>
<script src="page.js"></script>
</body>
</html>
""")

ENGLISH_FLAG = '<svg class="flag" viewBox="0 0 60 36" role="img" aria-label="auf Englisch"><title>auf Englisch</title><path fill="#012169" d="M0 0h60v36H0z"/><path stroke="#fff" stroke-width="7" d="M0 0l60 36M60 0L0 36"/><path stroke="#c8102e" stroke-width="3" d="M0 0l60 36M60 0L0 36"/><path stroke="#fff" stroke-width="12" d="M30 0v36M0 18h60"/><path stroke="#c8102e" stroke-width="7" d="M30 0v36M0 18h60"/></svg>'
def level_dots(v):
    if not v["level"]: return ""
    name = f"Stufe {v['level']} von 3: {LEVELS[v['level']]}"
    return f'<span class="level" role="img" aria-label="{name}" title="{name}">{"".join("<b></b>" if i < v["level"] else "<s></s>" for i in range(3))}</span>'

def row(v, show_congress=False):
    notes = (f"<span>{CONGRESSES[v['congress']][0]}</span>" if show_congress else "") + "".join(f'<strong>{WARNINGS[b["kind"]]}</strong>' for b in v.get("box") or [] if b["kind"] in WARNINGS)
    search = " ".join([v["title"], v["subtitle"], v["text"], v["topic"] or "", *v["persons"]]).lower()
    return f"""<li data-topic="{v['topic'] or ''}" data-level="{v['level'] or ''}" data-congress="{v['congress']}" data-search="{e(search)}"><a href="{v['slug']}">
<span class="thumb"><img loading="lazy" src="img/small/{v['slug']}.jpg" alt="" width="240" height="135"><span>{v['minutes']} Min.</span></span>
<div class="title"><h3>{e(v['title'])}{"&nbsp;" + ENGLISH_FLAG if v['language'] == 'eng' else ""}</h3>{level_dots(v)}</div>
<p>{e(v['text'])}{f'<span class="notes">{notes}</span>' if notes else ""}</p></a></li>"""

def chips(key, name, values, video_list):
    counts = {w: sum(1 for v in video_list if str(v[key] or "") == str(w)) for w, _ in values}
    buttons = "".join(f'<button data-filter="{key}" data-value="{w}" aria-pressed="false">{t}</button>' for w, t in values if counts[w])
    options = "".join(f'<option value="{w}">{t}</option>' for w, t in values if counts[w])
    return f'<div class="group" role="group" aria-label="{name}"><span>{name}</span>{buttons}<select data-filter="{key}" aria-label="{name}"><option value="">{name}</option>{options}</select></div>' if sum(1 for n in counts.values() if n) else ""

def video_list(L, show_all=False):
    f = (chips("congress", "Kongress", [(k, CONGRESSES[k][0]) for k in CONGRESSES], L) if show_all else "") \
        + chips("level", "Stufe", list(LEVELS.items()), L) + chips("topic", "Thema", [(t, t) for t in TOPICS], L)
    search = '<input type="search" id="search" placeholder="Stichwort, Titel oder Person" aria-label="Videos durchsuchen">' if show_all else ""
    return f"""<div class="filters">{search}{f}</div>
<p class="status"><span id="count" aria-live="polite">{len(L)} Videos</span> <button id="reset" hidden>Alle wieder anzeigen</button></p>
<ul class="list">{"".join(row(v, show_all) for v in L)}</ul>
<p id="empty" hidden>Dazu gibt es hier kein Video. Nimm einen Filter heraus oder probier ein anderes Wort.</p>"""

def boxes(v, kinds):
    return "".join(f'<aside class="box {b["kind"]}"><h2><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">{ICONS[b["kind"]]}</svg>{e(b["title"])}</h2><p>{e(b["text"])}</p></aside>'
                   for b in v.get("box") or [] if b["kind"] in kinds)

# --- Pages ---
def cycle_logo():
    import math
    return '<div class="cycle" aria-hidden="true">' + "".join("<div>" + "".join(
        f'<i style="font-weight:{round(500 + 400 * math.cos((i + z * 2) / 12 * 2 * math.pi))}">{"&nbsp;" if b == " " else b}</i>' for i, b in enumerate("POWER CYCLES")) + "</div>" for z in range(6)) + "</div>"
posters = "".join(f"""<a data-theme="{k}" href="{k}"><div class="logo">{cycle_logo() if k == "39c3" else f'<img src="logos/{k}.svg" alt="Logo {n}">'}</div>
<div><b>{m}</b><span>{n}, {j}, {sum(v['congress'] == k for v in videos)} Videos</span></div></a>""" for k, (n, m, j) in CONGRESSES.items())

write_page("index.html", NAME, f"""<section class="band hero"><div class="intro"><h1>Ausgewählte Vorträge vom größten Hackertreffen Deutschlands</h1>
<p>Der Kongress hat Hunderte Vorträge. Das hier ist eine kleine, persönliche Auswahl für den Informatikunterricht. Such dir einen Jahrgang aus oder <a href="all">blättere durch alle Videos</a>.</p></div>
<div class="posters">{posters}</div></section>
<section class="band two"><div><h2>Was ist der Kongress?</h2>
<p>Jedes Jahr zwischen Weihnachten und Silvester treffen sich in Hamburg Tausende Menschen, die Technik verstehen, auseinandernehmen und verbessern wollen. Veranstaltet wird der Chaos Communication Congress vom Chaos Computer Club (CCC) und vielen Freiwilligen.</p>
<p>Hacken heißt hier: neugierig sein, Dinge anders benutzen als gedacht und gefundene Sicherheitslücken verantwortungsvoll melden. Die Vorträge stehen danach kostenlos im Netz.</p>
<p>Jeder Kongress hat eine Nummer, ein Motto und eine eigene Gestaltung. Deshalb sieht hier auch jede Kongress-Seite anders aus.</p></div>
<div><h3>Zum Weiterlesen</h3><ul class="reading">
<li><a href="https://de.wikipedia.org/wiki/Chaos_Communication_Congress">Chaos Communication Congress</a><span>Überblick und Geschichte, Wikipedia</span></li>
<li><a href="https://www.heise.de/select/ct/2027/1/2625215194120933185">Aufstieg der Hackerparty</a><span>Wie der Kongress groß wurde, c’t 1/2027</span></li>
<li><a href="https://www.heise.de/thema/Chaos-Communication-Congress">Alle Artikel zum Kongress</a><span>Aktuelle Berichte, heise online</span></li></ul></div></section>
<section class="band tips"><h2>Du musst kein Video ganz schauen</h2>
<img class="strip" src="img/strip.jpg" alt="Vorschaustreifen eines Vortrags">
<div class="three"><div><h3>Springen</h3><p>Unten im Player zeigt ein Streifen das ganze Video auf einen Blick. So findest du schnell die Stelle, die dich interessiert. <a href="guide">So liest du den Streifen</a></p></div>
<div><h3>Nachschlagen</h3><p>Niemand versteht alles. Halt an, schreib dir den Begriff auf und such ihn zum Beispiel bei <a href="https://duckduckgo.com/">DuckDuckGo</a>.</p></div>
<div><h3>Eine KI fragen</h3><p>Lass dir etwas einfacher erklären, zum Beispiel bei <a href="https://duck.ai/">duck.ai</a>. Eine KI kann sich irren, also prüf Wichtiges noch an einer zweiten Stelle.</p></div></div></section>""")

for k, (n, m, j) in CONGRESSES.items():
    L = [v for v in videos if v["congress"] == k]
    write_page(f"{k}.html", f"{n}: {m}", f"""<section class="band masthead"><a class="masthead-logo" href="https://media.ccc.de/c/{k}"><img src="logos/{k}.svg" alt="{n} auf media.ccc.de"></a><div><h1><a href="https://media.ccc.de/c/{k}">{m}</a></h1><p>{n}, Hamburg, 27. bis 30. Dezember {j}</p><p><a href="https://media.ccc.de/c/{k}">Alle Vorträge auf media.ccc.de</a></p></div></section>
<section class="band flush">{video_list(L)}</section>""", k)

write_page("all.html", "Alle Videos", f'<section class="band"><h1>Alle Videos</h1>{video_list(videos, True)}</section>')

for v in videos:
    n = CONGRESSES[v["congress"]][0]
    t = v.get("start")
    start_label = f" ab {t // 60}:{t % 60:02d}" if t else ""
    hash_ = f"#t={t}" if t else ""
    more = [x for x in videos if x is not v and x["congress"] == v["congress"]]
    more = sorted(more, key=lambda x: (x["topic"] != v["topic"], x["level"] != v["level"]))[:3]
    facts = [("Von", ", ".join(v["persons"])), ("Länge", f"{v['minutes']} Minuten"), ("Gesprochen", LANGUAGES[v["language"]] + (", im Player auf Deutsch umschaltbar" if v["language"] != "deu" and "deu" in v["audio_languages"] else "")),
              ("Stufe", LEVELS.get(v["level"])), ("Thema", v["topic"])]
    write_page(f"{v['slug']}.html", v["title"], f"""<article class="band video"><div class="center"><a class="back" href="{v['congress']}">Alle Videos vom {n}</a>
<h1>{e(v['title'])}</h1>{f'<p class="subtitle">{e(v["subtitle"])}</p>' if v["subtitle"] else ""}<p class="lead">{e(v['text'])}</p>
{boxes(v, ("warning", "content", "tip"))}</div>
<div class="player" data-src="{v['url']}/oembed{hash_}" data-title="{e(v['title'])}"><img src="img/{v['slug']}.jpg" alt=""><a class="play" href="{v['url']}{hash_}">Abspielen{start_label}</a></div>
<div class="center below"><div><p><a href="guide">So springst du zu den spannenden Stellen</a></p>
<p><a href="{v['url']}{hash_}">Auf media.ccc.de ansehen</a></p></div>
<dl>{"".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in facts if b)}</dl></div>
<div class="center">{boxes(v, ("context",))}</div></article>
<section class="band flush"><h2>Mehr vom {n}</h2><ul class="list">{"".join(map(row, more))}</ul></section>""", v["congress"], v["text"])

STOPS = [("a", 6.2, "Warum Humanoid?", "Kapitelfolie"), ("b", 18.4, "Warum jetzt?", "Kapitelfolie"),
        ("c", 30, "Roboter live", "Vorführung auf der Bühne"), ("d", 40.1, "Was ist noch schwer?", "Kapitelfolie"),
        ("e", 52.6, "Was können wir daraus lernen?", "Kapitelfolie"), ("f", 88, "Fragerunde", "Gespräch mit dem Publikum")]
example = next(v for v in videos if v["slug"].startswith("40c3-3278-"))
timestamp = lambda p: (lambda s: f"{s // 60}:{s % 60:02d}")(round(p / 100 * example["seconds"]))
write_page("guide.html", "So schaust du", f"""<section class="band"><h1>So findest du die spannenden Stellen</h1>
<p class="lead">Der Streifen unten im Player zeigt das ganze Video. Klick hinein, um zu springen. Beispiel: <a href="{example['slug']}">Zwei Beine, viel Hype</a>.</p>
<div class="annotated"><div class="pins">{"".join(f'<button style="left:{p}%" data-i="{i}" aria-label="{t}, {timestamp(p)}">{i + 1}</button>' for i, (_, p, t, _) in enumerate(STOPS))}</div>
<div class="track"><img class="strip" src="img/strip.jpg" alt="Streifen mit dunklen Flächen, farbigen Strichen und einem langen bunten Block am Ende"><span id="needle"></span></div></div>
<ol class="stops">{"".join(f'<li data-i="{i}"><img src="img/stop-{b}.jpg" alt=""><div><h3>{i + 1}. {t}</h3><p>{x}, {timestamp(p)}</p></div></li>' for i, (b, p, t, x) in enumerate(STOPS))}</ol></section>
<section class="band flush"><h2>Was der Player noch kann</h2><dl class="controls"><dt>Zahnrad</dt><dd>Sprache wechseln. Alle Vorträge hier gibt es auch auf Deutsch.</dd><dt>CC</dt><dd>Untertitel einschalten, wenn es welche gibt. Sie sind automatisch erstellt und haben Fehler.</dd><dt>1.00x</dt><dd>Langsamer oder schneller abspielen.</dd><dt>Runde Pfeile</dt><dd>15 Sekunden zurück oder 30 Sekunden vor.</dd></dl></section>""")
print(len(videos), "videos,", len(list(SITE.glob("*.html"))), "pages")
