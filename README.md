# LinkedIn Content Scout

OpenClaw-Skill fuer automatisiertes IT-News-Monitoring und LinkedIn-Post-Generierung.

## Was der Skill macht

1. **News-Scan**: Liest taeglich 15+ deutsche und internationale IT-RSS-Feeds
2. **Relevanz-Filter**: Bewertet Artikel nach konfigurierbaren Themen (AI, Cloud, Security, Managed Services, etc.)
3. **Post-Entwurf**: Generiert strukturierte LinkedIn-Post-Vorlagen mit definiertem Stil
4. **Wochen-Briefing**: Erstellt einen Content-Plan mit 3 Post-Vorschlaegen fuer die Woche

## Installation

### Voraussetzungen

- Python 3.10+
- OpenClaw (installiert und konfiguriert)
- Telegram-Integration (optional, fuer automatische Briefings)

### Setup

```bash
# 1. Skill-Verzeichnis in OpenClaw kopieren
cp -r linkedin-content-scout ~/.openclaw/skills/linkedin-content-scout

# 2. Abhaengigkeiten installieren
pip install feedparser python-dateutil

# 3. Testen
python3 ~/.openclaw/skills/linkedin-content-scout/scripts/news_scanner.py --mode scan --count 5
```

### Auf deinem Hetzner VPS (Data)

```bash
# SSH zum Server
ssh root@dein-server

# Skill kopieren
mkdir -p /path/to/openclaw/workspace/skills/linkedin-content-scout
# (Dateien hochladen via scp oder git)

# Abhaengigkeiten
pip install feedparser python-dateutil --break-system-packages

# Test
python3 /path/to/skills/linkedin-content-scout/scripts/news_scanner.py --mode scan
```

## Verwendung

### Direkt in OpenClaw (Chat)

Einfach den Butler fragen:

- "Was gibt es Neues in der IT?"
- "Erstell mir LinkedIn-Content fuer diese Woche"
- "Content Scout Scan"
- "Mach mir einen Post-Entwurf zu [Thema]"

### Kommandozeile

```bash
# Einfacher Scan (Top 5 relevante Artikel)
python3 scripts/news_scanner.py --mode scan --count 5

# Scan mit eigenen Themen
python3 scripts/news_scanner.py --mode scan --topics "ai,security,bsi,kritis"

# Wochen-Briefing (3 Post-Vorschlaege)
python3 scripts/news_scanner.py --mode weekly --count 3

# JSON-Output (fuer Weiterverarbeitung)
python3 scripts/news_scanner.py --mode scan --format json

# Markdown-Report speichern
python3 scripts/news_scanner.py --mode scan --format markdown --output ./reports/

# Post-Entwurf generieren
python3 scripts/post_generator.py \
  --headline "Microsoft kuendigt neue Copilot-Funktionen an" \
  --url "https://example.com/article" \
  --angle praxis

# Post-Entwurf nur als LLM-Prompt (zum Weitergeben an das Modell)
python3 scripts/post_generator.py \
  --headline "BSI warnt vor kritischer Schwachstelle" \
  --url "https://example.com/bsi" \
  --angle kritisch \
  --mode prompt
```

### Automatisches Tages-Briefing (Heartbeat)

In deiner OpenClaw-Konfiguration (`openclaw.json`):

```json
{
  "heartbeat": {
    "schedule": "0 7 * * 1-5",
    "instruction": "Fuehre den LinkedIn Content Scout aus: Scanne die News der letzten 24 Stunden, finde die 3 relevantesten Artikel, und sende mir ein Briefing per Telegram mit Post-Vorschlaegen."
  }
}
```

## Anpassung

### Eigene Quellen hinzufuegen

Editiere `scripts/sources.json`:

```json
{
  "name": "Meine Quelle",
  "url": "https://example.com/rss.xml",
  "language": "de",
  "category": "custom"
}
```

### Themen anpassen

Editiere `default_topics` in `scripts/sources.json` oder setze die
Umgebungsvariable:

```bash
export CONTENT_SCOUT_TOPICS="ai,security,cloud,sap,servicenow"
```

### Post-Stil anpassen

Editiere `scripts/style_config.json`:

- `post_style.tone_guidelines`: Stilregeln
- `post_style.forbidden_phrases`: Verbotene Floskeln
- `post_style.hashtag_pool`: Hashtag-Auswahl
- `post_angles`: Verschiedene Perspektiven
- `persona`: Dein Profil und deine Expertise

## Workflow: Vom Scan zum LinkedIn-Post

```
1. SCAN      -> Data scannt morgens die Feeds (automatisch oder manuell)
2. BRIEFING  -> Du bekommst per Telegram die Top-3-Artikel mit Bewertung
3. AUSWAHL   -> Du waehlst einen Artikel aus
4. ENTWURF   -> Data generiert einen Post-Entwurf via LLM
5. REVIEW    -> Du ueberarbeitest, fuegst deine persoenliche Note hinzu
6. PUBLISH   -> Du postest auf LinkedIn (manuell oder via Buffer/Scheduling)
```

Der wichtigste Schritt ist #5: Deine eigene Stimme, deine Erfahrung,
deine Meinung machen den Post authentisch. Der Skill liefert das Rohmaterial
und die Struktur -- du lieferst den Inhalt.

## Post-Angles

| Angle | Beschreibung |
|-------|-------------|
| praxis | Praktische Auswirkungen fuer IT-Entscheider |
| kritisch | Kritische Einordnung, Fallstricke aufzeigen |
| chance | Chancen und Moeglichkeiten hervorheben |
| personal | Verbindung zu eigener Erfahrung |
| erklaerung | Komplexes verstaendlich erklaeren |

## Lizenz

MIT - Frei verwendbar und anpassbar.
