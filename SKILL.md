---
name: linkedin-content-scout
version: 1.0.0
description: >
  IT-Branchen-News-Aggregator und LinkedIn-Post-Generator fuer Corporate Influencer.
  Scannt deutsche und internationale IT-Quellen, filtert nach konfigurierbaren Themen,
  generiert LinkedIn-Post-Entwuerfe mit persoenlicher Note und liefert alles per
  Telegram oder als Markdown-Report.
author: graf-ezzo
tags:
  - linkedin
  - news
  - content-creation
  - social-media
  - rss
  - german
  - it-industry
requires:
  env:
    - CONTENT_SCOUT_TOPICS
  python: ">=3.10"
  packages:
    - feedparser
    - requests
    - python-dateutil
user-invocable: true
---

# LinkedIn Content Scout

IT-Branchen-News-Aggregator und LinkedIn-Post-Generator.

## Wann aktivieren

Nutze diesen Skill wenn der User nach einem dieser Muster fragt:

- "LinkedIn Content", "Post-Ideen", "Content Scout", "was gibt es Neues in IT"
- "Erstell mir einen LinkedIn-Post", "Post-Entwurf", "Content fuer diese Woche"
- "News-Briefing", "IT-News", "Tech-Briefing", "was ist los in der IT-Welt"
- "content scout scan", "scout briefing", "weekly content"
- Deutsche und englische Varianten

## Ueberblick

Der Skill hat drei Modi:

### 1. News-Scan (`scan`)
Liest RSS-Feeds aus konfigurierten IT-Quellen, filtert nach Relevanz-Themen
und liefert ein strukturiertes Briefing.

```bash
python3 {baseDir}/scripts/news_scanner.py --mode scan --topics "ai,cloud,security,managed-services"
```

### 2. Post-Generator (`generate`)
Nimmt eine News-Headline + URL und generiert einen LinkedIn-Post-Entwurf
im definierten Stil des Users.

```bash
python3 {baseDir}/scripts/post_generator.py --headline "HEADLINE" --url "URL" --angle "praxis"
```

### 3. Wochen-Briefing (`weekly`)
Kombiniert Scan + Generierung: Erstellt 3 Post-Entwuerfe fuer die kommende Woche
basierend auf den relevantesten News der letzten 7 Tage.

```bash
python3 {baseDir}/scripts/news_scanner.py --mode weekly --topics "ai,cloud,security,managed-services" --count 3
```

## Konfiguration

### Themen-Filter (CONTENT_SCOUT_TOPICS)

Komma-separierte Liste von Themen. Standard-Set fuer IT-Systemhaus-Kontext:

```
ai,kuenstliche-intelligenz,cloud,azure,aws,security,it-sicherheit,managed-services,
servicenow,digitale-souveraenitaet,copilot,microsoft,transformation,systemhaus,
bechtle,public-sector,nist,bsi,kritis
```

### Quellen

Die Quellen sind in `scripts/sources.json` konfiguriert. Standard-Set:

**Deutsche IT-Quellen:**
- Heise Online (heise.de/rss/heise-atom.xml)
- Golem.de (rss.golem.de/rss.php?feed=ATOM1.0)
- ComputerBase (computerbase.de/rss/news.xml)
- IT-Business (it-business.de/rss)
- CloudComputing-Insider (cloudcomputing-insider.de/rss)
- Security-Insider (security-insider.de/rss)
- Bechtle Newsroom (bechtle.com/rss -- sofern verfuegbar)

**Internationale IT-Quellen:**
- The Register (theregister.com/headlines.atom)
- Ars Technica (feeds.arstechnica.com/arstechnica/technology-lab)
- TechCrunch (feeds.feedburner.com/TechCrunch)
- The Verge (theverge.com/rss/index.xml)
- ZDNet (zdnet.com/news/rss.xml)

**Hersteller-Blogs:**
- Microsoft Blog (blogs.microsoft.com/feed)
- AWS Blog (aws.amazon.com/blogs/aws/feed)
- Google Cloud Blog (cloud.google.com/feeds/gcp-blog.xml)

### Post-Stil

Der Post-Generator nutzt folgende Stilregeln (anpassbar in `scripts/style_config.json`):

- **Laenge:** 800-1.300 Zeichen (LinkedIn-Optimum)
- **Struktur:** Hook (1 Satz) → Einordnung (2-3 Saetze) → Praxisbezug (2-3 Saetze) → Frage/CTA (1 Satz)
- **Ton:** Professionell, zugaenglich, meinungsstark, kein Marketing-Sprech
- **Keine Emojis** (ausser der User wuenscht es explizit)
- **Hashtags:** Max. 3-5, am Ende des Posts
- **Sprache:** Deutsch (Standard), Englisch auf Wunsch

## Workflow-Integration

### Heartbeat-Integration (automatisch, taeglich)

Fuer taegliche automatische Briefings via OpenClaw Heartbeat:

```json
{
  "heartbeat": {
    "schedule": "0 7 * * 1-5",
    "instruction": "Fuehre den LinkedIn Content Scout News-Scan aus und sende das Ergebnis per Telegram."
  }
}
```

### Telegram-Delivery

Die Ergebnisse werden als Markdown formatiert und koennen direkt via
OpenClaw Telegram-Integration zugestellt werden. Formatierung:

```
--- LINKEDIN CONTENT SCOUT ---
Datum: {date}
Gefundene relevante Artikel: {count}

TOP 3 FUER POSTS:

1. {headline}
   Quelle: {source} | Themen: {topics}
   Link: {url}
   Relevanz: {score}/10
   Post-Angle: {suggested_angle}

2. ...

--- POST-ENTWURF #1 ---
{draft_text}

--- ENDE ---
```

## Ausgabe-Formate

- **Terminal:** Strukturierte Textausgabe
- **JSON:** Maschinenlesbares Format fuer Weiterverarbeitung
- **Markdown:** Fuer Reports und Telegram-Zustellung

```bash
# JSON-Output
python3 {baseDir}/scripts/news_scanner.py --mode scan --format json

# Markdown-Report speichern
python3 {baseDir}/scripts/news_scanner.py --mode weekly --format markdown --output /path/to/reports/
```

## Hinweise

- Keine API-Keys erforderlich (nur oeffentliche RSS-Feeds)
- Ergebnisse sind Rohmaterial -- der User sollte IMMER eigene Meinung und Praxisbezug hinzufuegen
- Post-Entwuerfe sind Ausgangspunkte, keine fertigen Posts
- Der Skill durchsucht KEINE Webseiten ueber RSS hinaus (kein Scraping)
- Fuer tiefere Recherche zu einem Artikel: User kann den Link manuell oeffnen oder web_search nutzen
