"""Tests for version 1.1."""
import contextlib
import datetime as dt
import io
import pathlib
import re
import tempfile
import unittest

import cra_deadlines_ics as cal

ROOT = pathlib.Path(__file__).resolve().parents[1]
AWARE = "2026-09-15T09:00:00Z"


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cal.main(list(args))
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue(), err.getvalue()


def events(ics):
    """Reads a calendar the way a calendar program does: unfold, split, unescape."""
    out = []
    for block in re.findall(r"BEGIN:VEVENT\r\n(.*?)END:VEVENT\r\n", ics.replace("\r\n ", ""), re.S):
        main, *alarms = block.split("BEGIN:VALARM\r\n")
        event = {}
        for line in main.splitlines():
            name, value = line.split(":", 1)
            event[name.split(";")[0]] = re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], value)
        event["alarms"] = [re.search(r"TRIGGER:(\S+)", alarm)[1] for alarm in alarms]
        out.append(event)
    return out


def incident(*args, aware=AWARE):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "x.ics"
        code, out, err = run("incident", "--discovered", aware, "--out", str(path), *args)
        ics = path.read_bytes().decode("utf-8") if path.exists() else ""
    return code, events(ics), out + err


class Format(unittest.TestCase):
    def all_calendars(self):
        aware = cal.parse_iso_utc(AWARE)
        for lang in cal.LANGUAGES:
            yield cal.build_statutory_milestones_ics(lang=lang)
            for kind in ("vulnerability", "incident"):
                yield cal.build_article14_incident_ics(
                    aware, "Ñandú; a, b\\c " + "é" * 90, kind=kind, lang=lang, fix_available_utc=aware, notified_utc=aware)

    def test_no_line_is_longer_than_75_octets(self):
        for ics in self.all_calendars():
            for line in ics.split("\r\n"):
                self.assertLessEqual(len(line.encode("utf-8")), 75)

    def test_every_line_ends_in_crlf(self):
        for ics in self.all_calendars():
            self.assertNotIn("\n", ics.replace("\r\n", ""))
            self.assertNotIn("\r", ics.replace("\r\n", ""))

    def test_text_survives_folding_and_escaping(self):
        name = "Ñandú; a, b\\c " + "é" * 90
        ics = cal.build_article14_incident_ics(cal.parse_iso_utc(AWARE), name)
        self.assertIn(name, events(ics)[0]["SUMMARY"])

    def test_line_breaks_in_the_id_cannot_add_calendar_lines(self):
        for name in ("a\r\nATTENDEE:x", "a\rATTENDEE:x", "a\nATTENDEE:x", "a\x00b\x0bATTENDEE:x", "a\u2028ATTENDEE:x"):
            ics = cal.build_article14_incident_ics(cal.parse_iso_utc(AWARE), name)
            self.assertFalse([line for line in ics.splitlines() if line.startswith("ATTENDEE")], repr(name))
            self.assertNotRegex(ics, r"[\x00-\x09\x0b\x0c\x0e-\x1f]")

    def test_uids_are_unique_and_differ_between_names(self):
        aware = cal.parse_iso_utc(AWARE)
        uids = [e["UID"] for name in ("A B", "A-B", "Ä", "Ö")
                for e in events(cal.build_article14_incident_ics(aware, name))]
        self.assertEqual(len(uids), len(set(uids)))


class Milestones(unittest.TestCase):
    def test_same_dates_and_uids_in_every_language(self):
        base = [(e["UID"], e["DTSTART"], e["DTEND"]) for e in events(cal.build_statutory_milestones_ics())]
        self.assertEqual([b[1] for b in base], ["20241210", "20260611", "20260911", "20271211"])
        titles = set()
        for lang in cal.LANGUAGES:
            found = events(cal.build_statutory_milestones_ics(lang=lang))
            self.assertEqual([(e["UID"], e["DTSTART"], e["DTEND"]) for e in found], base)
            titles.add(tuple(e["SUMMARY"] for e in found))
        self.assertEqual(len(titles), 6)

    def test_only_dates_still_ahead_have_reminders(self):
        self.assertEqual([e["alarms"] for e in events(cal.build_statutory_milestones_ics())],
                         [[], [], [], ["-P180D", "-P30D"]])

    def test_each_description_names_its_article(self):
        for lang in cal.LANGUAGES:
            text = [e["DESCRIPTION"] for e in events(cal.build_statutory_milestones_ics(lang=lang))]
            for item in text:
                self.assertIn("71", item)
            self.assertIn("2024/2847", text[0])

    def test_two_runs_give_the_same_file(self):
        self.assertEqual(cal.build_statutory_milestones_ics(), cal.build_statutory_milestones_ics())

    def test_published_calendars_are_what_the_program_writes(self):
        for lang in cal.LANGUAGES:
            path = ROOT / "calendars" / f"cra-milestones-{lang}.ics"
            self.assertEqual(path.read_bytes().decode("utf-8"), cal.build_statutory_milestones_ics(lang=lang))
        old = ROOT / "calendars" / "eu-cra-statutory-milestones.ics"
        self.assertEqual(old.read_bytes().decode("utf-8"), cal.build_statutory_milestones_ics())


class Incident(unittest.TestCase):
    def test_final_report_is_not_invented_when_the_fix_date_is_unknown(self):
        code, found, said = incident()
        self.assertEqual(code, 0)
        self.assertEqual([e["DTSTART"] for e in found], ["20260916T090000Z", "20260918T090000Z"])
        self.assertIn("--fix-available", said)

    def test_final_report_counts_from_the_fix(self):
        _, found, _ = incident("--fix-available", "2026-10-01T12:00:00+02:00")
        self.assertEqual(found[2]["DTSTART"], "20261015T100000Z")

    def test_severe_incident_final_report_is_one_month_after_the_notification(self):
        for sent, due in (("2027-01-31T10:00:00Z", "20270228T100000Z"), ("2027-12-15T10:00:00Z", "20280115T100000Z"),
                          ("2028-01-31T10:00:00Z", "20280229T100000Z")):
            _, found, _ = incident("--type", "incident", "--notified", sent)
            self.assertEqual(found[2]["DTSTART"], due)

    def test_severe_incident_without_notification_says_what_is_missing(self):
        _, found, said = incident("--type", "incident")
        self.assertEqual(len(found), 2)
        self.assertIn("--notified", said)

    def test_options_of_the_other_type_are_refused(self):
        self.assertEqual(incident("--notified", AWARE)[0], 2)
        self.assertEqual(incident("--type", "incident", "--fix-available", AWARE)[0], 2)

    def test_notification_before_awareness_is_refused(self):
        code, found, said = incident("--type", "incident", "--notified", "2026-09-14T09:00:00Z")
        self.assertEqual((code, found), (2, []))
        self.assertIn("--notified", said)

    def test_deadlines_have_reminders(self):
        _, found, _ = incident("--fix-available", AWARE)
        self.assertEqual([e["alarms"] for e in found], [["-PT6H"], ["-PT24H"], ["-P3D"]])

    def test_every_language(self):
        titles = set()
        for lang in cal.LANGUAGES:
            _, found, _ = incident("--lang", lang, "--id", "CVE-2026-1", "--fix-available", AWARE)
            self.assertTrue(all("CVE-2026-1" in e["SUMMARY"] for e in found))
            self.assertTrue(all("14(" in e["DESCRIPTION"] for e in found))
            titles.add(tuple(e["SUMMARY"] for e in found))
        self.assertEqual(len(titles), 6)

    def test_date_too_far_ahead_is_an_error_not_a_crash(self):
        self.assertEqual(incident(aware="9999-12-31T23:00:00Z")[0], 2)


class Cli(unittest.TestCase):
    def test_dash_writes_to_standard_output(self):
        code, out, _ = run("milestones", "--lang", "es", "--out", "-")
        self.assertEqual(code, 0)
        self.assertEqual(len(events(out)), 4)

    def test_folder_as_output_is_an_error_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run("milestones", "--out", tmp)
        self.assertEqual(code, 2)
        self.assertIn("Error", err)

    def test_version_is_the_same_everywhere(self):
        self.assertIn(f'\nversion = "{cal.__version__}"\n', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn(f"## {cal.__version__}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn(f"cra-deadlines-ics@v{cal.__version__}", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
