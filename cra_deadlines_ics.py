#!/usr/bin/env python3
"""Calendar files (.ics) with the dates of the EU Cyber Resilience Act, Regulation (EU) 2024/2847.

Two kinds of calendar:
  milestones  the dates in Article 71(2) from which the regulation applies
  incident    the Article 14 deadlines for one vulnerability or severe incident
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import hashlib
import pathlib
import re
import sys

__version__ = "1.1.0"

SOURCE = "https://eur-lex.europa.eu/eli/reg/2024/2847/oj"
REVISED = "20261223T000000Z"  # When the milestone texts last changed.
ISO_DT_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?(Z|[+-]\d{2}:\d{2})$")
LANGUAGES = ("en", "es", "de", "fr", "it", "nl")

# (UID, first day, reminders)
MILESTONES = (
    ("cra-2024-12-10-entry-into-force", dt.date(2024, 12, 10), ()),
    ("cra-2026-06-11-conformity-assessment-bodies", dt.date(2026, 6, 11), ()),
    ("cra-2026-09-11-article-14-reporting", dt.date(2026, 9, 11), ()),
    ("cra-2027-12-11-full-application", dt.date(2027, 12, 11), ("-P180D", "-P30D")),
)

MILESTONE_TEXT = {
    "en": ("Cyber Resilience Act: dates", (
        ("CRA in force", "Regulation (EU) 2024/2847 entered into force, 20 days after its publication. Art. 71(1)."),
        ("CRA: rules for conformity assessment bodies apply", "Chapter IV (Articles 35 to 51), on notifying conformity assessment bodies, applies from today. Art. 71(2)."),
        ("CRA: manufacturers must report vulnerabilities and incidents", "Article 14 applies from today: manufacturers report actively exploited vulnerabilities and severe incidents through the single reporting platform. First warning within 24 hours. Art. 71(2)."),
        ("CRA applies in full", "All other obligations apply from today to products placed on the market: essential requirements (Annex I), technical documentation (Annex VII), EU declaration of conformity (Annex V) and CE marking. Art. 71(2)."),
    )),
    "es": ("Reglamento de Ciberresiliencia: fechas", (
        ("CRA en vigor", "Entró en vigor el Reglamento (UE) 2024/2847, 20 días después de su publicación. Art. 71(1)."),
        ("CRA: se aplican las normas de los organismos de evaluación", "Desde hoy se aplica el capítulo IV (artículos 35 a 51), sobre la notificación de los organismos de evaluación de la conformidad. Art. 71(2)."),
        ("CRA: los fabricantes deben notificar vulnerabilidades e incidentes", "Desde hoy se aplica el artículo 14: los fabricantes notifican las vulnerabilidades explotadas activamente y los incidentes graves en la plataforma única de notificación. Primera alerta en 24 horas. Art. 71(2)."),
        ("El CRA se aplica por completo", "Desde hoy se aplican las demás obligaciones a los productos que se introduzcan en el mercado: requisitos esenciales (anexo I), documentación técnica (anexo VII), declaración UE de conformidad (anexo V) y marcado CE. Art. 71(2)."),
    )),
    "de": ("Cyberresilienz-Verordnung: Termine", (
        ("CRA in Kraft", "Die Verordnung (EU) 2024/2847 ist 20 Tage nach ihrer Veröffentlichung in Kraft getreten. Art. 71(1)."),
        ("CRA: Regeln für Konformitätsbewertungsstellen gelten", "Ab heute gilt Kapitel IV (Artikel 35 bis 51) über die Notifizierung von Konformitätsbewertungsstellen. Art. 71(2)."),
        ("CRA: Hersteller müssen Schwachstellen und Vorfälle melden", "Ab heute gilt Artikel 14: Hersteller melden aktiv ausgenutzte Schwachstellen und schwerwiegende Sicherheitsvorfälle über die einheitliche Meldeplattform. Erste Warnung innerhalb von 24 Stunden. Art. 71(2)."),
        ("CRA gilt vollständig", "Ab heute gelten alle übrigen Pflichten für Produkte, die in Verkehr gebracht werden: grundlegende Anforderungen (Anhang I), technische Dokumentation (Anhang VII), EU-Konformitätserklärung (Anhang V) und CE-Kennzeichnung. Art. 71(2)."),
    )),
    "fr": ("Règlement sur la cyberrésilience : dates", (
        ("CRA en vigueur", "Le règlement (UE) 2024/2847 est entré en vigueur 20 jours après sa publication. Art. 71(1)."),
        ("CRA : les règles sur les organismes d’évaluation s’appliquent", "Le chapitre IV (articles 35 à 51), sur la notification des organismes d’évaluation de la conformité, s’applique à partir d’aujourd’hui. Art. 71(2)."),
        ("CRA : les fabricants doivent notifier vulnérabilités et incidents", "L’article 14 s’applique à partir d’aujourd’hui : les fabricants notifient les vulnérabilités activement exploitées et les incidents graves sur la plateforme unique de signalement. Première alerte dans les 24 heures. Art. 71(2)."),
        ("Le CRA s’applique entièrement", "Toutes les autres obligations s’appliquent à partir d’aujourd’hui aux produits mis sur le marché : exigences essentielles (annexe I), documentation technique (annexe VII), déclaration UE de conformité (annexe V) et marquage CE. Art. 71(2)."),
    )),
    "it": ("Regolamento sulla ciberresilienza: date", (
        ("CRA in vigore", "Il regolamento (UE) 2024/2847 è entrato in vigore 20 giorni dopo la pubblicazione. Art. 71(1)."),
        ("CRA: si applicano le norme sugli organismi di valutazione", "Da oggi si applica il capo IV (articoli da 35 a 51), sulla notifica degli organismi di valutazione della conformità. Art. 71(2)."),
        ("CRA: i fabbricanti devono notificare vulnerabilità e incidenti", "Da oggi si applica l’articolo 14: i fabbricanti notificano le vulnerabilità attivamente sfruttate e gli incidenti gravi tramite la piattaforma unica di segnalazione. Primo preallarme entro 24 ore. Art. 71(2)."),
        ("Il CRA si applica per intero", "Da oggi tutti gli altri obblighi si applicano ai prodotti immessi sul mercato: requisiti essenziali (allegato I), documentazione tecnica (allegato VII), dichiarazione di conformità UE (allegato V) e marcatura CE. Art. 71(2)."),
    )),
    "nl": ("Verordening cyberweerbaarheid: data", (
        ("CRA in werking", "Verordening (EU) 2024/2847 is in werking getreden, 20 dagen na de bekendmaking. Art. 71(1)."),
        ("CRA: regels voor beoordelingsinstanties gelden", "Vanaf vandaag geldt hoofdstuk IV (artikelen 35 tot en met 51), over het aanmelden van conformiteitsbeoordelingsinstanties. Art. 71(2)."),
        ("CRA: fabrikanten moeten kwetsbaarheden en incidenten melden", "Vanaf vandaag geldt artikel 14: fabrikanten melden actief uitgebuite kwetsbaarheden en ernstige incidenten via het centrale meldingsplatform. Eerste waarschuwing binnen 24 uur. Art. 71(2)."),
        ("CRA geldt volledig", "Vanaf vandaag gelten alle andere verplichtingen voor producten die in de handel worden gebracht: essentiële eisen (bijlage I), technische documentatie (bijlage VII), EU-conformiteitsverklaring (bijlage V) en CE-markering. Art. 71(2)."),
    )),
}

# Title of the calendar, then per deadline: title, description. {p} is the paragraph of Article 14.
INCIDENT_TEXT = {
    "en": ("CRA reporting", "Aware since", {
        "24h": ("early warning due", "Send the early warning, at the latest 24 hours after becoming aware. Art. 14({p})(a)."),
        "72h": ("notification due", "Send the notification, at the latest 72 hours after becoming aware. Art. 14({p})(b)."),
        "14d": ("final report due", "Send the final report, at the latest 14 days after a corrective or mitigating measure is available. Art. 14(2)(c)."),
        "1m": ("final report due", "Send the final report, within one month after sending the 72-hour notification. Art. 14(4)(c)."),
    }),
    "es": ("Notificación CRA", "Conocido desde", {
        "24h": ("vence la alerta temprana", "Envía la alerta temprana, como máximo 24 horas después de tener conocimiento. Art. 14({p})(a)."),
        "72h": ("vence la notificación", "Envía la notificación, como máximo 72 horas después de tener conocimiento. Art. 14({p})(b)."),
        "14d": ("vence el informe final", "Envía el informe final, como máximo 14 días después de que haya una medida correctora o paliativa disponible. Art. 14(2)(c)."),
        "1m": ("vence el informe final", "Envía el informe final en el plazo de un mes desde que enviaste la notificación de las 72 horas. Art. 14(4)(c)."),
    }),
    "de": ("CRA-Meldung", "Bekannt seit", {
        "24h": ("Frühwarnung fällig", "Frühwarnung senden, spätestens 24 Stunden nach Kenntnisnahme. Art. 14({p})(a)."),
        "72h": ("Meldung fällig", "Meldung senden, spätestens 72 Stunden nach Kenntnisnahme. Art. 14({p})(b)."),
        "14d": ("Abschlussbericht fällig", "Abschlussbericht senden, spätestens 14 Tage nachdem eine Korrektur- oder Minderungsmaßnahme verfügbar ist. Art. 14(2)(c)."),
        "1m": ("Abschlussbericht fällig", "Abschlussbericht senden, innerhalb eines Monats nach dem Senden der 72-Stunden-Meldung. Art. 14(4)(c)."),
    }),
    "fr": ("Notification CRA", "Connaissance depuis", {
        "24h": ("alerte précoce à envoyer", "Envoyez l’alerte précoce au plus tard 24 heures après en avoir eu connaissance. Art. 14({p})(a)."),
        "72h": ("notification à envoyer", "Envoyez la notification au plus tard 72 heures après en avoir eu connaissance. Art. 14({p})(b)."),
        "14d": ("rapport final à envoyer", "Envoyez le rapport final au plus tard 14 jours après qu’une mesure corrective ou d’atténuation est disponible. Art. 14(2)(c)."),
        "1m": ("rapport final à envoyer", "Envoyez le rapport final dans le mois qui suit l’envoi de la notification des 72 heures. Art. 14(4)(c)."),
    }),
    "it": ("Notifica CRA", "Noto dal", {
        "24h": ("scade il preallarme", "Invia il preallarme entro 24 ore da quando ne sei venuto a conoscenza. Art. 14({p})(a)."),
        "72h": ("scade la notifica", "Invia la notifica entro 72 ore da quando ne sei venuto a conoscenza. Art. 14({p})(b)."),
        "14d": ("scade la relazione finale", "Invia la relazione finale entro 14 giorni da quando è disponibile una misura correttiva o di attenuazione. Art. 14(2)(c)."),
        "1m": ("scade la relazione finale", "Invia la relazione finale entro un mese dall’invio della notifica delle 72 ore. Art. 14(4)(c)."),
    }),
    "nl": ("CRA-melding", "Bekend sinds", {
        "24h": ("vroegtijdige waarschuwing uiterlijk nu", "Verstuur de vroegtijdige waarschuwing, uiterlijk 24 uur nadat je ervan op de hoogte bent. Art. 14({p})(a)."),
        "72h": ("melding uiterlijk nu", "Verstuur de melding, uiterlijk 72 uur nadat je ervan op de hoogte bent. Art. 14({p})(b)."),
        "14d": ("eindverslag uiterlijk nu", "Verstuur het eindverslag, uiterlijk 14 dagen nadat een corrigerende of beperkende maatregel beschikbaar is. Art. 14(2)(c)."),
        "1m": ("eindverslag uiterlijk nu", "Verstuur het eindverslag binnen een maand na het versturen van de melding van 72 uur. Art. 14(4)(c)."),
    }),
}

REMINDERS = {"24h": "-PT6H", "72h": "-PT24H", "14d": "-P3D", "1m": "-P3D"}


def _ics_escape(text: str) -> str:
    text = re.sub(r"\r\n|[\r\n\x0b\x0c\x85\u2028\u2029]", "\n", str(text))
    text = re.sub(r"[\x00-\x09\x0e-\x1f\x7f]", " ", text)
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")


def _fold(line: str) -> str:
    """Breaks a line so that no part is longer than 75 octets (RFC 5545, section 3.1)."""
    parts, current, size = [], "", 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            parts.append(current)
            current, size = " ", 1
        current += char
        size += width
    return "\r\n".join([*parts, current])


def _fmt_utc(ts: dt.datetime) -> str:
    return ts.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def parse_iso_utc(raw: str) -> dt.datetime:
    text = str(raw or "").strip()
    if not ISO_DT_RE.match(text):
        raise ValueError(f"{raw!r} is not a date and time with time zone, such as 2026-09-15T09:00:00Z")
    try:
        return dt.datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text).astimezone(dt.timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"{raw!r} is not a valid date and time") from exc


def _one_month_later(ts: dt.datetime) -> dt.datetime:
    year, month = (ts.year + 1, 1) if ts.month == 12 else (ts.year, ts.month + 1)
    return ts.replace(year=year, month=month, day=min(ts.day, calendar.monthrange(year, month)[1]))


def _event(uid: str, stamp: str, times: list[str], title: str, text: str, reminders=()) -> list[str]:
    lines = [
        "BEGIN:VEVENT", f"UID:{uid}@cracomply.pages.dev", f"DTSTAMP:{stamp}", *times,
        f"SUMMARY:{_ics_escape(title)}", f"DESCRIPTION:{_ics_escape(text)}", f"URL:{SOURCE}", "TRANSP:TRANSPARENT",
    ]
    for trigger in reminders:
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_escape(title)}", f"TRIGGER:{trigger}", "END:VALARM"]
    return [*lines, "END:VEVENT"]


def _calendar(events: list[str], name: str, lang: str) -> str:
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//CRAComply//cra-deadlines-ics {__version__}//{lang.upper()}",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{_ics_escape(name)}", *events, "END:VCALENDAR",
    ]
    return "\r\n".join(map(_fold, lines)) + "\r\n"


def build_statutory_milestones_ics(now_utc: dt.datetime | None = None, lang: str = "en") -> str:
    name, texts = MILESTONE_TEXT[lang]
    stamp = _fmt_utc(now_utc) if now_utc else REVISED
    events: list[str] = []
    for (uid, day, reminders), (title, text) in zip(MILESTONES, texts):
        times = [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}"]
        events += _event(uid, stamp, times, title, text, reminders)
    return _calendar(events, name, lang)


def build_article14_incident_ics(
    discovered_utc: dt.datetime,
    incident_id: str = "INC-001",
    now_utc: dt.datetime | None = None,
    *,
    kind: str = "vulnerability",
    lang: str = "en",
    fix_available_utc: dt.datetime | None = None,
    notified_utc: dt.datetime | None = None,
) -> str:
    """The final report is included only when the date it counts from is given."""
    label = " ".join(re.sub(r"[\x00-\x1f\x7f\x85\u2028\u2029]", " ", incident_id).split()) or "INC-001"
    uid = re.sub(r"[^A-Za-z0-9._-]", "-", label)
    if uid != label or len(uid) > 60:
        uid = f"{uid[:40]}-{hashlib.sha256(label.encode('utf-8', 'replace')).hexdigest()[:12]}"
    stamp = _fmt_utc(now_utc or dt.datetime.now(dt.timezone.utc))
    name, aware, texts = INCIDENT_TEXT[lang]
    due = {"24h": discovered_utc + dt.timedelta(hours=24), "72h": discovered_utc + dt.timedelta(hours=72)}
    if kind == "vulnerability" and fix_available_utc:
        due["14d"] = fix_available_utc + dt.timedelta(days=14)
    if kind == "incident" and notified_utc:
        due["1m"] = _one_month_later(notified_utc)
    events: list[str] = []
    for tag, moment in due.items():
        title, text = texts[tag]
        text = text.format(p=2 if kind == "vulnerability" else 4) + f"\n{aware}: {discovered_utc:%Y-%m-%d %H:%M} UTC."
        times = [f"DTSTART:{_fmt_utc(moment)}", f"DTEND:{_fmt_utc(moment + dt.timedelta(minutes=30))}"]
        events += _event(f"cra-art14-{uid}-{tag}", stamp, times, f"{label}: {title}", text, [REMINDERS[tag]])
    return _calendar(events, f"{name}: {label}", lang)


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cra-deadlines-ics", description="Writes calendar files with the dates of the EU Cyber Resilience Act.")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    milestones = sub.add_parser("milestones", help="dates from which the regulation applies")
    incident = sub.add_parser("incident", help="Article 14 deadlines for one vulnerability or incident")
    incident.add_argument("--type", choices=("vulnerability", "incident"), default="vulnerability",
                          help="actively exploited vulnerability (default) or severe incident")
    incident.add_argument("--discovered", required=True, metavar="TIME", help="when you became aware, such as 2026-09-15T09:00:00Z")
    incident.add_argument("--fix-available", metavar="TIME", help="when a corrective or mitigating measure became available; adds the final report of a vulnerability")
    incident.add_argument("--notified", metavar="TIME", help="when you sent the 72-hour notification; adds the final report of an incident")
    incident.add_argument("--id", default="INC-001", help="name shown in the calendar")
    for command in (milestones, incident):
        command.add_argument("--lang", choices=LANGUAGES, default="en")
        command.add_argument("--out", required=True, metavar="FILE", help="file to write, or - for standard output")
    return ap


def _incident(args: argparse.Namespace) -> tuple[str, str]:
    needed, other = ("fix_available", "notified") if args.type == "vulnerability" else ("notified", "fix_available")
    flag = lambda name: "--" + name.replace("_", "-")
    if getattr(args, other):
        raise ValueError(f"{flag(other)} does not apply to --type {args.type}")
    aware = parse_iso_utc(args.discovered)
    start = parse_iso_utc(getattr(args, needed)) if getattr(args, needed) else None
    if args.type == "incident" and start and start < aware:
        raise ValueError("--notified is earlier than --discovered")
    content = build_article14_incident_ics(aware, args.id, kind=args.type, lang=args.lang, **{f"{needed}_utc": start})
    note = "" if start else f"The final report is not included. Run again with {flag(needed)} when you know that date."
    return content, note


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        content, note = (build_statutory_milestones_ics(lang=args.lang), "") if args.cmd == "milestones" else _incident(args)
        if args.out == "-":
            binary = getattr(sys.stdout, "buffer", None)
            if binary:
                binary.write(content.encode("utf-8"))
                binary.flush()
            else:
                sys.stdout.write(content)
        else:
            path = pathlib.Path(args.out)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
            print(f"Written: {path}")
    except (ValueError, OverflowError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if note:
        print(note, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
