# Changelog

## 1.1.0

Fixed:

- The final report on a vulnerability was counted from the day of discovery. Article 14(2)(c) counts the 14 days from the day a corrective or mitigating measure is available. Give that date with `--fix-available`. Without it, the final report is left out.
- The milestone of 11 June 2026 (Chapter IV) was missing.
- Lines longer than 75 octets were not folded, as RFC 5545 asks.
- Two names with different punctuation could produce the same event identifier.

If you made an incident calendar with version 1.0, make it again.

Added:

- `--type incident` for severe incidents, with the final report one month after the notification (`--notified`).
- Texts in English, Spanish, German, French, Italian and Dutch (`--lang`).
- Reminders before each deadline.
- `--out -` for standard output, and installation with pip.

## 1.0.0

First version.
