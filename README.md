# cra-deadlines-ics

Calendar files (`.ics`) for the EU Cyber Resilience Act, Regulation (EU) 2024/2847: the dates from which it applies, and the Article 14 reporting deadlines for a vulnerability or incident.

## Dates of the regulation

Import the file in your language into your calendar program:
[English](calendars/cra-milestones-en.ics), [Spanish](calendars/cra-milestones-es.ics), [German](calendars/cra-milestones-de.ics), [French](calendars/cra-milestones-fr.ics), [Italian](calendars/cra-milestones-it.ics), [Dutch](calendars/cra-milestones-nl.ics).

| Date | What happens | Source |
|---|---|---|
| 10 December 2024 | The regulation enters into force | Art. 71(1) |
| 11 June 2026 | Rules on notifying conformity assessment bodies apply (Chapter IV) | Art. 71(2) |
| 11 September 2026 | Manufacturers must report actively exploited vulnerabilities and severe incidents (Article 14) | Art. 71(2) |
| 11 December 2027 | Everything else applies | Art. 71(2) |

## Reporting deadlines

It needs Python 3.10 or later and has no other dependencies.

```bash
pip install git+https://github.com/cracomply-eu/cra-deadlines-ics@v1.1.0
```

For an actively exploited vulnerability:

```bash
cra-deadlines-ics incident --id CVE-2026-1234 --discovered 2026-09-15T09:00:00Z --out deadlines.ics
```

This writes the early warning (24 hours) and the notification (72 hours). The final report counts from the day a fix or mitigation is available, so add it when you know that date:

```bash
cra-deadlines-ics incident --id CVE-2026-1234 --discovered 2026-09-15T09:00:00Z --fix-available 2026-10-01T12:00:00Z --out deadlines.ics
```

The events keep the same identifiers, so programs that follow RFC 5545 update them instead of adding copies.

For a severe incident, the final report is due one month after you send the 72-hour notification:

```bash
cra-deadlines-ics incident --type incident --id INC-7 --discovered 2026-09-15T09:00:00Z --notified 2026-09-17T16:00:00Z --out deadlines.ics
```

| Report | Vulnerability, Art. 14(2) | Severe incident, Art. 14(4) |
|---|---|---|
| Early warning | 24 hours after becoming aware | 24 hours after becoming aware |
| Notification | 72 hours after becoming aware | 72 hours after becoming aware |
| Final report | 14 days after a corrective or mitigating measure is available | One month after the notification |

Other options: `--lang en|es|de|fr|it|nl`, and `--out -` for standard output. Without installing it, use `python cra_deadlines_ics.py` in place of `cra-deadlines-ics`.

Some calendar programs ignore the reminders in imported files. Check that yours keeps them.

## Limits

It adds hours, days or a month to the time you enter. It does not move deadlines for weekends or public holidays, and it does not decide whether you must report. It is not legal advice. The [text of the regulation](https://eur-lex.europa.eu/eli/reg/2024/2847/oj) prevails.

## Tests

```bash
python -m unittest discover -s tests -t .
```

## Related

[CRAComply](https://cracomply.pages.dev/) checks dependencies for known vulnerabilities in the browser and helps to prepare CRA documents. It is made by the same author.

## Licence

[MIT](LICENSE)
