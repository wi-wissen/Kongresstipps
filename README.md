# Kongresstipps

Persönliche Auswahl von Vorträgen des Chaos Communication Congress für den Informatikunterricht. Kein Angebot des CCC.

## Texte ändern oder Videos ergänzen

Alles steht in `videos.yaml`. Für ein neues Video reichen der `slug` (das Ende der Adresse auf `media.ccc.de/v/…`) und ein `text`. Titel, Personen, Länge und Bild kommen von media.ccc.de.

Danach die Seiten neu bauen:

```bash
pip install pyyaml pillow
python3 werkzeug/bauen.py
```

Die HTML-Dateien in `docs/` werden dabei überschrieben, also nicht von Hand ändern. Aussehen: `docs/stil.css`.

## GitHub Pages

Settings → Pages → Deploy from a branch → `main`, Ordner `/docs`.

## Lizenzen

Vorträge und Standbilder: media.ccc.de, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de). Schriften: siehe Lizenzdateien in `docs/fonts/`.
