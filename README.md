# cra-deadlines-ics

Zero-dependency Python CLI and ready-to-import **RFC 5545 (`.ics`)** calendars for the **EU Cyber Resilience Act (Regulation (EU) 2024/2847)**.

## Pre-generated calendar
Import [`calendars/eu-cra-statutory-milestones.ics`](calendars/eu-cra-statutory-milestones.ics) directly into Google Calendar, Outlook, or Apple Calendar for the statutory dates:
- **10 Dec 2024** — Entry into force
- **11 Sep 2026** — Mandatory Article 14 ENISA vulnerability/incident reporting (24h / 72h / 14d)
- **11 Dec 2027** — Full application (Annex I, SBOM, Annex VII technical documentation, Annex V CE marking)

## Generate an Article 14 incident response calendar (Python 3.10+, zero dependencies)

```bash
python cra_deadlines_ics.py incident \
  --discovered 2026-09-15T09:00:00Z \
  --id CVE-2026-1234 \
  --out incident-timeline.ics
```

Regenerate statutory milestones:
```bash
python cra_deadlines_ics.py milestones --out calendars/eu-cra-statutory-milestones.ics
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Disclaimer & Related
Reference tooling based on Regulation (EU) 2024/2847 (EUR-Lex). Not legal advice; official ENISA/CSIRT notifications remain the manufacturer's responsibility.

For a full client-side EU CRA SBOM & Article 14 browser workspace, see **[CRAComply](https://github.com/Chausillo/cracomply)** ([live app](https://cracomply.pages.dev/)).

## License
MIT — see [LICENSE](LICENSE).
