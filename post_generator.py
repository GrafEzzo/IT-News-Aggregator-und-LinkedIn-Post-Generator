#!/usr/bin/env python3
"""
LinkedIn Content Scout - Post Generator
Generates LinkedIn post drafts from news headlines using configurable
style rules and post angles. Designed to produce drafts that need
human review and personalization before publishing.

NOTE: This script generates a structured TEMPLATE. The actual post text
should be refined by the LLM (OpenClaw agent) or by the user manually.
For LLM-based refinement, pass the output to your configured model.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
STYLE_FILE = SCRIPT_DIR / "style_config.json"


def load_style():
    with open(STYLE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_draft_prompt(headline, url, angle, style_config, custom_context=None):
    """
    Generate a structured prompt that can be used with any LLM to create
    a LinkedIn post draft. This is the core output -- the OpenClaw agent
    or another LLM uses this prompt to generate the actual post text.
    """
    ps = style_config["post_style"]
    persona = ps.get("persona", {}) if "persona" in ps else style_config.get("persona", {})
    structure = ps["structure"]
    angles = style_config.get("post_angles", {}) if "post_angles" in style_config else ps.get("post_angles", {})

    # Fallback: angles might be nested in post_style or at root of style_config
    if not angles:
        angles = style_config.get("post_style", {}).get("post_angles", {})

    angle_desc = ""
    # Try from style_config root first, then from post_style
    for angles_source in [style_config.get("post_angles", {}), ps.get("post_angles", {})]:
        if angle in angles_source:
            angle_desc = angles_source[angle]
            break
    if not angle_desc:
        angle_desc = "Allgemeine Einordnung mit Praxisbezug."

    tone_rules = "\n".join(f"- {t}" for t in ps.get("tone_guidelines", []))
    forbidden = ", ".join(ps.get("forbidden_phrases", []))
    hashtags = ", ".join(ps.get("hashtag_pool", [])[:10])

    prompt = f"""Du bist ein {persona.get('role', 'IT-Experte')} und schreibst einen LinkedIn-Post.

NACHRICHT:
Headline: {headline}
URL: {url}

POST-ANGLE: {angle}
{angle_desc}

STRUKTUR:
1. HOOK: {structure['hook']}
2. KONTEXT: {structure['context']}
3. MEINUNG: {structure['opinion']}
4. CTA: {structure['cta']}

STILREGELN:
{tone_rules}

VERBOTENE PHRASEN: {forbidden}

FORMATIERUNG:
- Laenge: {ps['min_length']}-{ps['max_length']} Zeichen
- Sprache: {'Deutsch' if ps['language'] == 'de' else 'Englisch'}
- Keine Emojis
- Absaetze mit Leerzeilen trennen
- Am Ende: 3-5 Hashtags aus diesem Pool: {hashtags}
- Die URL NICHT in den Post einbauen (wird separat als Link angehaengt)

EXPERTISE-KONTEXT:
{chr(10).join('- ' + e for e in persona.get('expertise', []))}

{f'ZUSAETZLICHER KONTEXT: {custom_context}' if custom_context else ''}

Schreibe NUR den Post-Text. Keine Erklaerung, keine Metakommentare."""

    return prompt


def generate_draft_template(headline, url, angle, style_config):
    """
    Generate a fill-in-the-blank template for manual post creation
    (when no LLM is available or for quick drafts).
    """
    ps = style_config["post_style"]
    structure = ps["structure"]

    template = f"""--- LINKEDIN POST-ENTWURF ---
Datum:    {datetime.now().strftime('%d.%m.%Y')}
Thema:    {headline}
Angle:    {angle}
Quelle:   {url}

--- POST-TEXT (VORLAGE ZUM AUSFUELLEN) ---

[HOOK - 1 praegnanter Satz]
> {structure['hook']}
> Tipp: Starte mit einer klaren Aussage oder ueberraschenden Erkenntnis.

[LEERZEILE]

[KONTEXT - 2-3 Saetze]
> {structure['context']}

[LEERZEILE]

[EIGENE MEINUNG - 2-3 Saetze]
> {structure['opinion']}
> Tipp: Beziehe dich auf deine Erfahrung bei Bechtle / in der Service-Transformation.

[LEERZEILE]

[FRAGE / CTA - 1 Satz]
> {structure['cta']}
> Tipp: Stelle eine echte Frage, die zur Diskussion einlaedt.

[LEERZEILE]

#ITSystemhaus #ManagedServices [+ 2-3 weitere passende Hashtags]

--- CHECKLISTE ---
[ ] Hook zieht Aufmerksamkeit?
[ ] Eigene Meinung/Erfahrung drin?
[ ] Praxisbezug fuer IT-Entscheider?
[ ] Unter 1.300 Zeichen?
[ ] Keine verbotenen Phrasen?
[ ] 3-5 relevante Hashtags?

--- ENDE ---"""

    return template


def main():
    parser = argparse.ArgumentParser(description="LinkedIn Content Scout - Post Generator")
    parser.add_argument("--headline", type=str, required=True,
                        help="News-Headline fuer den Post")
    parser.add_argument("--url", type=str, required=True,
                        help="URL des Quell-Artikels")
    parser.add_argument("--angle", type=str, default="praxis",
                        choices=["praxis", "kritisch", "chance", "personal", "erklaerung"],
                        help="Post-Perspektive (default: praxis)")
    parser.add_argument("--context", type=str, default=None,
                        help="Zusaetzlicher Kontext (z.B. eigene Erfahrung)")
    parser.add_argument("--mode", choices=["prompt", "template", "both"], default="both",
                        help="Output: prompt (fuer LLM), template (zum Ausfuellen), both")
    parser.add_argument("--format", choices=["text", "json"], default="text",
                        help="Ausgabeformat")

    args = parser.parse_args()
    style = load_style()

    if args.format == "json":
        result = {
            "headline": args.headline,
            "url": args.url,
            "angle": args.angle,
            "generated_at": datetime.now().isoformat(),
        }
        if args.mode in ("prompt", "both"):
            result["llm_prompt"] = generate_draft_prompt(
                args.headline, args.url, args.angle, style, args.context
            )
        if args.mode in ("template", "both"):
            result["template"] = generate_draft_template(
                args.headline, args.url, args.angle, style
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))

    else:  # text
        if args.mode in ("prompt", "both"):
            print("=" * 60)
            print("LLM-PROMPT (an OpenClaw / Claude / Llama weitergeben)")
            print("=" * 60)
            prompt = generate_draft_prompt(
                args.headline, args.url, args.angle, style, args.context
            )
            print(prompt)

        if args.mode == "both":
            print("\n\n")

        if args.mode in ("template", "both"):
            print("=" * 60)
            print("MANUELLE VORLAGE (zum Ausfuellen)")
            print("=" * 60)
            template = generate_draft_template(
                args.headline, args.url, args.angle, style
            )
            print(template)


if __name__ == "__main__":
    main()
