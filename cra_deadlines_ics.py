#!/usr/bin/env python3
"""cra-deadlines-ics — RFC 5545 (.ics) calendar generator for EU Cyber Resilience Act (Regulation (EU) 2024/2847).

Generates standards-compliant .ics calendar files importable into Google Calendar, Outlook, and Apple Calendar:
  1. Statutory EU CRA milestones (10 Dec 2024, 11 Sep 2026 Art. 14 reporting, 11 Dec 2027 full application)
  2. Article 14 ENISA incident response timelines (+24h early warning, +72h notification, +14d final report)
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re
import sys

__version__ = "1.0.0"

ISO_DT_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?(Z|[+-]\d{2}:\d{2})$")


def _ics_escape(text: str) -> str:
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def _fmt_utc(ts: dt.datetime) -> str:
    u = ts.astimezone(dt.timezone.utc)
    return u.strftime("%Y%m%dT%H%M%SZ")


def parse_iso_utc(raw: str) -> dt.datetime:
    s = str(raw or "").strip()
    m = ISO_DT_RE.match(s)
    if not m:
        raise ValueError(f"Invalid ISO-8601 UTC timestamp (expected YYYY-MM-DDTHH:MM:SSZ): {raw!r}")
    iso = s[:-1] + "+00:00" if s.endswith("Z") else s
    parsed = dt.datetime.fromisoformat(iso)
    return parsed.astimezone(dt.timezone.utc)


def _wrap_vcalendar(events: list[str], cal_name: str) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CRAComply//cra-deadlines-ics 1.0//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape(cal_name)}",
        *events,
        "END:VCALENDAR",
        "",
    ]
    return "\r\n".join(lines)


def build_statutory_milestones_ics(now_utc: dt.datetime | None = None) -> str:
    stamp = _fmt_utc(now_utc or dt.datetime.now(dt.timezone.utc))
    milestones = [
        (
            "cra-2024-12-10-entry-into-force@cracomply.pages.dev",
            "20241210",
            "20241211",
            "EU CRA Entry into Force — Regulation (EU) 2024/2847",
            "Official entry into force of the EU Cyber Resilience Act (20 days after OJ publication on 20 Nov 2024). Source: EUR-Lex ELI reg/2024/2847/oj.",
        ),
        (
            "cra-2026-09-11-article-14-reporting@cracomply.pages.dev",
            "20260911",
            "20260912",
            "EU CRA Article 14 Mandatory 24h/72h ENISA Reporting Applies",
            "Mandatory reporting obligations for actively exploited vulnerabilities and severe incidents (24h early warning, 72h notification, 14d final report) apply from 11 September 2026 (Article 71(2)).",
        ),
        (
            "cra-2027-12-11-full-application@cracomply.pages.dev",
            "20271211",
            "20271212",
            "EU CRA Full Application — SBOM, Annex VII & CE Marking Mandatory",
            "Full application of Regulation (EU) 2024/2847: essential cybersecurity requirements (Annex I), machine-readable SBOM, technical documentation (Annex VII), and EU Declaration of Conformity (Annex V) apply from 11 December 2027 (Article 71(1)).",
        ),
    ]
    events = []
    for uid, start_d, end_d, summary, desc in milestones:
        events.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start_d}",
            f"DTEND;VALUE=DATE:{end_d}",
            f"SUMMARY:{_ics_escape(summary)}",
            f"DESCRIPTION:{_ics_escape(desc)}",
            "URL:https://eur-lex.europa.eu/eli/reg/2024/2847/oj",
            "END:VEVENT",
        ])
    return _wrap_vcalendar(events, "EU Cyber Resilience Act (CRA) Statutory Milestones")


def build_article14_incident_ics(
    discovered_utc: dt.datetime,
    incident_id: str = "INC-001",
    now_utc: dt.datetime | None = None,
) -> str:
    safe_id = re.sub(r"[^A-Za-z0-9._-]", "-", incident_id.strip() or "INC-001")
    stamp = _fmt_utc(now_utc or dt.datetime.now(dt.timezone.utc))
    windows = [
        ("24h", dt.timedelta(hours=24), f"[{safe_id}] EU CRA Art. 14 — 24h Early Warning Deadline", "Submit early warning to designated CSIRT & ENISA Single Reporting Platform within 24 hours of becoming aware of an actively exploited vulnerability (Art. 14(2)(a))."),
        ("72h", dt.timedelta(hours=72), f"[{safe_id}] EU CRA Art. 14 — 72h Vulnerability Notification Deadline", "Submit vulnerability notification with general information, severity, and corrective/mitigating measures within 72 hours (Art. 14(2)(b))."),
        ("14d", dt.timedelta(days=14), f"[{safe_id}] EU CRA Art. 14 — 14-Day Final Report Deadline", "Submit final report within 14 days after a corrective or mitigating measure is available (Art. 14(2)(c))."),
    ]
    events = []
    for tag, delta, summary, desc in windows:
        due = discovered_utc + delta
        end = due + dt.timedelta(minutes=30)
        events.extend([
            "BEGIN:VEVENT",
            f"UID:cra-art14-{safe_id}-{tag}@cracomply.pages.dev",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{_fmt_utc(due)}",
            f"DTEND:{_fmt_utc(end)}",
            f"SUMMARY:{_ics_escape(summary)}",
            f"DESCRIPTION:{_ics_escape(desc + ' Discovered UTC: ' + _fmt_utc(discovered_utc))}",
            "END:VEVENT",
        ])
    return _wrap_vcalendar(events, f"EU CRA Art. 14 Timeline ({safe_id})")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="cra-deadlines-ics",
        description="Generate RFC 5545 (.ics) calendars for EU CRA milestones and Article 14 incident deadlines.",
    )
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ms = sub.add_parser("milestones", help="Generate EU CRA statutory milestones .ics")
    p_ms.add_argument("--out", type=pathlib.Path, required=True, help="Output .ics path")

    p_inc = sub.add_parser("incident", help="Generate Article 14 (24h/72h/14d) incident timeline .ics")
    p_inc.add_argument("--discovered", required=True, help="Discovery timestamp in ISO-8601 UTC (e.g. 2026-09-15T09:00:00Z)")
    p_inc.add_argument("--id", default="INC-001", help="Incident reference ID")
    p_inc.add_argument("--out", type=pathlib.Path, required=True, help="Output .ics path")

    args = ap.parse_args(argv)
    if args.cmd == "milestones":
        content = build_statutory_milestones_ics()
    else:
        try:
            disc = parse_iso_utc(args.discovered)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        content = build_article14_incident_ics(disc, incident_id=args.id)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(content, encoding="utf-8", newline="")
    print(f"Wrote RFC 5545 calendar to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
