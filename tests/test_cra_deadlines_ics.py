#!/usr/bin/env python3
"""Unit tests for cra-deadlines-ics."""
import datetime as dt
import pathlib
import tempfile
import unittest

import cra_deadlines_ics as cal


class TestCraDeadlinesIcs(unittest.TestCase):
    def test_statutory_milestones_contains_exact_regulation_dates(self):
        ics = cal.build_statutory_milestones_ics(dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone.utc))
        self.assertIn("BEGIN:VCALENDAR\r\n", ics)
        self.assertIn("END:VCALENDAR\r\n", ics)
        self.assertIn("DTSTART;VALUE=DATE:20241210\r\n", ics)
        self.assertIn("DTSTART;VALUE=DATE:20260911\r\n", ics)
        self.assertIn("DTSTART;VALUE=DATE:20271211\r\n", ics)
        self.assertIn("DTSTART;VALUE=DATE:20260611\r\n", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 4)

    def test_article14_incident_exact_24h_72h_14d_math(self):
        disc = cal.parse_iso_utc("2026-09-15T09:00:00Z")
        ics = cal.build_article14_incident_ics(disc, incident_id="CVE-2026-9999", fix_available_utc=disc)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 3)
        self.assertIn("DTSTART:20260916T090000Z\r\n", ics)
        self.assertIn("DTSTART:20260918T090000Z\r\n", ics)
        self.assertIn("DTSTART:20260929T090000Z\r\n", ics)
        self.assertIn("CVE-2026-9999", ics)

    def test_timezone_offset_normalizes_to_utc(self):
        disc = cal.parse_iso_utc("2026-09-15T11:00:00+02:00")
        self.assertEqual(disc, dt.datetime(2026, 9, 15, 9, 0, tzinfo=dt.timezone.utc))

    def test_invalid_timestamp_returns_exit_code_2(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "bad.ics"
            rc = cal.main(["incident", "--discovered", "2026-02-30T10:00:00Z", "--out", str(out)])
            self.assertEqual(rc, 2)
            self.assertFalse(out.exists())

    def test_cli_writes_valid_ics_file(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "milestones.ics"
            rc = cal.main(["milestones", "--out", str(out)])
            self.assertEqual(rc, 0)
            txt = out.read_text(encoding="utf-8")
            self.assertIn("20260911", txt)
            self.assertIn("20271211", txt)


if __name__ == "__main__":
    unittest.main()
