"""Tests for the cleaning + final-incident logic on a tiny fixture."""
import csv
import os
import tempfile
import unittest

from analysis import COLUMNS, clean, load_db


class TestAnalysis(unittest.TestCase):
    def test_clean_missing_and_dates(self):
        self.assertIsNone(clean("category", "?"))
        self.assertEqual(clean("opened_at", "29/2/2016 01:16"),
                         "2016-02-29 01:16:00")

    def test_final_incident_is_latest_event(self):
        rows = []
        for state, updated, sla in [("New", "1/3/2016 09:00", "true"),
                                    ("Closed", "3/3/2016 09:00", "false")]:
            row = {c: "?" for c in COLUMNS}
            row.update(number="INC1", incident_state=state,
                       sys_updated_at=updated, made_sla=sla,
                       opened_at="1/3/2016 08:00", priority="3 - Moderate",
                       category="Category 1", reassignment_count="0",
                       reopen_count="0")
            rows.append(row)
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False, newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader(); w.writerows(rows)
            path = f.name
        conn = load_db(path)
        self.assertEqual(
            conn.execute("SELECT incident_state, made_sla "
                         "FROM final_incidents").fetchone(),
            ("Closed", "false"))
        os.unlink(path)


if __name__ == "__main__":
    unittest.main()
