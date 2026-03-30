#!/usr/bin/env python3
"""
LinkedIn Content Scout - News Scanner
Scans configured RSS feeds, filters by relevance topics, and outputs
structured briefings for LinkedIn content creation.
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import feedparser
except ImportError:
    print("ERROR: feedparser not installed. Run: pip install feedparser", file=sys.stderr)
    sys.exit(1)

try:
    from dateutil import parser as dateparser
except ImportError:
    dateparser = None

SCRIPT_DIR = Path(__file__).parent
SOURCES_FILE = SCRIPT_DIR / "sources.json"
STYLE_FILE = SCRIPT_DIR / "style_config.json"


def load_sources():
    with open(SOURCES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_style_config():
    with open(STYLE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(entry):
    """Extract and parse date from a feed entry."""
    for field in ("published_parsed", "updated_parsed"):
        tp = getattr(entry, field, None) or entry.get(field)
        if tp:
            try:
                from time import mktime
                return datetime.fromtimestamp(mktime(tp), tz=timezone.utc)
            except Exception:
                pass
    for field in ("published", "updated"):
        raw = entry.get(field, "")
        if raw and dateparser:
            try:
                return dateparser.parse(raw)
            except Exception:
                pass
    return None


def fetch_feed(feed_info, timeout=15):
    """Fetch a single RSS feed and return parsed entries."""
    try:
        parsed = feedparser.parse(feed_info["url"])
        entries = []
        for entry in parsed.entries:
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()
            summary = entry.get("summary", entry.get("description", "")).strip()
            # Remove HTML tags from summary (basic)
            import re
            summary = re.sub(r"<[^>]+>", "", summary).strip()
            if len(summary) > 500:
                summary = summary[:497] + "..."

            pub_date = parse_date(entry)

            entries.append({
                "title": title,
                "url": link,
                "summary": summary,
                "published": pub_date.isoformat() if pub_date else None,
                "source": feed_info["name"],
                "language": feed_info.get("language", "en"),
                "category": feed_info.get("category", "general"),
            })
        return entries
    except Exception as e:
        print(f"WARN: Fehler beim Abrufen von {feed_info['name']}: {e}", file=sys.stderr)
        return []


def calculate_relevance(entry, topics):
    """Score an entry's relevance based on topic keyword matching."""
    text = f"{entry['title']} {entry['summary']}".lower()
    score = 0
    matched_topics = []

    for topic in topics:
        topic_lower = topic.lower().strip()
        if topic_lower in text:
            # Exact match in title is worth more
            if topic_lower in entry["title"].lower():
                score += 3
            else:
                score += 1
            matched_topics.append(topic)

    # Bonus for German sources (closer to target audience)
    if entry.get("language") == "de":
        score += 1

    # Bonus for recency (last 24h)
    if entry.get("published"):
        try:
            pub = datetime.fromisoformat(entry["published"])
            now = datetime.now(timezone.utc)
            if pub.tzinfo is None:
                pub = pub.replace(tzinfo=timezone.utc)
            age_hours = (now - pub).total_seconds() / 3600
            if age_hours < 24:
                score += 2
            elif age_hours < 48:
                score += 1
        except Exception:
            pass

    entry["relevance_score"] = score
    entry["matched_topics"] = matched_topics
    return entry


def suggest_angle(entry, angles_config):
    """Suggest a post angle based on the entry content."""
    text = f"{entry['title']} {entry['summary']}".lower()

    # Simple heuristic-based angle suggestion
    if any(w in text for w in ["warnung", "risiko", "schwachstelle", "vulnerability", "breach", "kritik", "problem"]):
        return "kritisch"
    elif any(w in text for w in ["neu", "launch", "release", "update", "ankuendigung", "announces"]):
        return "chance"
    elif any(w in text for w in ["studie", "bericht", "report", "analyse", "zahlen", "statistik"]):
        return "erklaerung"
    elif any(w in text for w in ["erfahrung", "praxis", "einsatz", "implementierung", "migration"]):
        return "praxis"
    else:
        return "praxis"  # Default


def scan_feeds(topics_str, max_age_days=7, top_n=10, output_format="text"):
    """Main scan function: fetch all feeds, filter, score, return top results."""
    sources = load_sources()
    style = load_style_config()

    # Parse topics
    if topics_str:
        topics = [t.strip() for t in topics_str.split(",")]
    else:
        topics = sources.get("default_topics", [])

    # Collect all feed URLs
    all_feeds = []
    for group in sources.get("feeds", {}).values():
        all_feeds.extend(group)

    # Fetch concurrently
    all_entries = []
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(fetch_feed, feed): feed for feed in all_feeds}
        for future in as_completed(futures):
            entries = future.result()
            all_entries.extend(entries)

    # Filter by age
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    filtered = []
    for entry in all_entries:
        if entry.get("published"):
            try:
                pub = datetime.fromisoformat(entry["published"])
                if pub.tzinfo is None:
                    pub = pub.replace(tzinfo=timezone.utc)
                if pub >= cutoff:
                    filtered.append(entry)
            except Exception:
                filtered.append(entry)  # Keep if date parsing fails
        else:
            filtered.append(entry)  # Keep if no date

    # Score relevance
    scored = [calculate_relevance(e, topics) for e in filtered]

    # Filter: only entries with relevance > 0
    relevant = [e for e in scored if e["relevance_score"] > 0]

    # Sort by relevance score, then recency
    relevant.sort(key=lambda x: (x["relevance_score"], x.get("published", "")), reverse=True)

    # Take top N
    top = relevant[:top_n]

    # Add suggested angles
    angles_config = style.get("post_style", {}).get("post_angles", {})
    for entry in top:
        entry["suggested_angle"] = suggest_angle(entry, angles_config)

    # Output
    if output_format == "json":
        result = {
            "scan_date": datetime.now(timezone.utc).isoformat(),
            "total_fetched": len(all_entries),
            "total_relevant": len(relevant),
            "topics_used": topics,
            "top_articles": top,
        }
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))

    elif output_format == "markdown":
        print(format_markdown(top, topics, len(all_entries), len(relevant)))

    else:  # text
        print(format_text(top, topics, len(all_entries), len(relevant)))

    return top


def format_text(articles, topics, total, relevant_count):
    """Format results as plain text."""
    lines = []
    lines.append("=" * 60)
    lines.append("LINKEDIN CONTENT SCOUT - NEWS BRIEFING")
    lines.append(f"Datum: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    lines.append(f"Gescannte Artikel: {total} | Relevant: {relevant_count}")
    lines.append(f"Themen-Filter: {', '.join(topics[:10])}{'...' if len(topics) > 10 else ''}")
    lines.append("=" * 60)

    for i, article in enumerate(articles, 1):
        lines.append(f"\n--- Artikel {i} ---")
        lines.append(f"Titel:    {article['title']}")
        lines.append(f"Quelle:   {article['source']} ({article.get('language', '?')})")
        lines.append(f"Themen:   {', '.join(article.get('matched_topics', []))}")
        lines.append(f"Relevanz: {article['relevance_score']}/10")
        lines.append(f"Angle:    {article.get('suggested_angle', '-')}")
        lines.append(f"Link:     {article['url']}")
        if article.get("summary"):
            lines.append(f"Summary:  {article['summary'][:200]}")

    lines.append("\n" + "=" * 60)
    lines.append("Naechster Schritt: Artikel auswaehlen und Post-Entwurf generieren.")
    lines.append("Befehl: python3 post_generator.py --headline \"...\" --url \"...\" --angle praxis")
    return "\n".join(lines)


def format_markdown(articles, topics, total, relevant_count):
    """Format results as Markdown (for Telegram or reports)."""
    lines = []
    lines.append("# LinkedIn Content Scout - News Briefing")
    lines.append(f"**Datum:** {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    lines.append(f"**Gescannt:** {total} Artikel | **Relevant:** {relevant_count}")
    lines.append(f"**Themen:** {', '.join(topics[:10])}")
    lines.append("")

    for i, article in enumerate(articles, 1):
        score_bar = "+" * min(article["relevance_score"], 10)
        lines.append(f"## {i}. {article['title']}")
        lines.append(f"- **Quelle:** {article['source']} ({article.get('language', '?')})")
        lines.append(f"- **Themen:** {', '.join(article.get('matched_topics', []))}")
        lines.append(f"- **Relevanz:** [{score_bar}] {article['relevance_score']}/10")
        lines.append(f"- **Post-Angle:** {article.get('suggested_angle', '-')}")
        lines.append(f"- **Link:** {article['url']}")
        if article.get("summary"):
            lines.append(f"- **Zusammenfassung:** {article['summary'][:250]}")
        lines.append("")

    lines.append("---")
    lines.append("*Waehle einen Artikel und lass einen Post-Entwurf generieren.*")
    return "\n".join(lines)


def weekly_briefing(topics_str, count=3):
    """Generate a weekly briefing with top articles and suggested post schedule."""
    top = scan_feeds(topics_str, max_age_days=7, top_n=count * 2, output_format="json")

    # Select diverse articles (try to avoid same source twice)
    selected = []
    seen_sources = set()
    for article in top:
        if article["source"] not in seen_sources or len(selected) < count:
            selected.append(article)
            seen_sources.add(article["source"])
            if len(selected) >= count:
                break

    # Generate schedule
    days = ["Dienstag", "Mittwoch", "Freitag"]
    angles = ["praxis", "kritisch", "chance"]

    print("\n" + "=" * 60)
    print("WOCHEN-CONTENT-PLAN")
    print("=" * 60)

    for i, article in enumerate(selected):
        day = days[i % len(days)]
        angle = angles[i % len(angles)]
        print(f"\n{day}:")
        print(f"  Thema:  {article['title']}")
        print(f"  Quelle: {article['source']}")
        print(f"  Angle:  {angle}")
        print(f"  Link:   {article['url']}")

    print("\n" + "=" * 60)
    print("Generiere Post-Entwuerfe mit:")
    for i, article in enumerate(selected):
        angle = angles[i % len(angles)]
        print(f'  python3 post_generator.py --headline "{article["title"][:60]}" --url "{article["url"]}" --angle {angle}')


def main():
    parser = argparse.ArgumentParser(description="LinkedIn Content Scout - News Scanner")
    parser.add_argument("--mode", choices=["scan", "weekly"], default="scan",
                        help="Scan-Modus: scan (einmalig) oder weekly (Wochenplan)")
    parser.add_argument("--topics", type=str, default=None,
                        help="Komma-separierte Themen (default: aus sources.json)")
    parser.add_argument("--count", type=int, default=5,
                        help="Anzahl Top-Artikel (default: 5)")
    parser.add_argument("--days", type=int, default=7,
                        help="Max. Alter in Tagen (default: 7)")
    parser.add_argument("--format", choices=["text", "json", "markdown"], default="text",
                        help="Ausgabeformat")
    parser.add_argument("--output", type=str, default=None,
                        help="Pfad fuer Datei-Output (optional)")

    args = parser.parse_args()

    # Override topics from environment if not provided
    if not args.topics:
        args.topics = os.environ.get("CONTENT_SCOUT_TOPICS", None)

    if args.mode == "weekly":
        weekly_briefing(args.topics, count=args.count)
    else:
        result = scan_feeds(args.topics, max_age_days=args.days,
                           top_n=args.count, output_format=args.format)

        # Save to file if requested
        if args.output and result:
            outpath = Path(args.output)
            outpath.mkdir(parents=True, exist_ok=True)
            filename = f"scout_briefing_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
            filepath = outpath / filename
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(format_markdown(result,
                                        args.topics.split(",") if args.topics else [],
                                        0, len(result)))
            print(f"\nReport gespeichert: {filepath}", file=sys.stderr)


if __name__ == "__main__":
    main()
