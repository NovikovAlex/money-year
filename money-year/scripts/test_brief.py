"""Synthetic cases for brief.py. Run with python -B test_brief.py."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
import brief
from demo import example


def ledger(*entries, end="03-31"):
    account = dict(id="privateA", currency="EUR", digits=2,
                   coverage=[["2024-01-01", "2024-" + end]])
    rows = []
    for i, (month, kind, value, label, *extra) in enumerate(entries, 1):
        row = dict(id=f"private{i}", ref=f"private:{i}", date=f"2024-{month:02}-15",
                   account="privateA", kind=kind, amount=str(value), memo="private")
        if label:
            row["label"] = label
        if extra:
            row.update(extra[0])
        rows.append(row)
    return dict(year=2024, scope="personal", accounts=[account], rows=rows)


def panel(data):
    return brief.build(data)["panels"][0]


class Brief(unittest.TestCase):
    def test_exact_peak_and_months(self):
        b = ledger((1, "expense", "-2.01", "Rent"), (2, "expense", -4, "Rent"),
                   (3, "expense", -2, "Rent"), (3, "expense", -10, "Trip"),
                   (3, "refund", 1, "Trip"), (4, "expense", -999, "Part"),
                   (4, "income", 888, "Part"), end="04-16")
        p = panel(b)
        self.assertEqual(p["months"][3:5], ["partial", "gap"])
        self.assertEqual(p["full_months"], [1, 2, 3])
        v = p["with_estimates"]
        self.assertEqual(v["period"]["income"], 88800)
        self.assertEqual(v["full"]["income"], 0)
        self.assertEqual(v["full"]["personal_median"], {"num": 400, "den": 1})
        self.assertEqual(v["full"]["peak"], dict(month=3, personal=1100, den=2,
                         other_mean_num=601, delta_num=1599, rest_num=-201,
                         drivers=[dict(label="Trip", delta_num=1800)]))

    def test_coverage_and_no_comparison(self):
        b = ledger((1, "expense", "-0.01", "A"), end="02-29")
        full = panel(b)["with_estimates"]["full"]
        self.assertEqual(full["personal_median"], {"num": 1, "den": 2})
        self.assertIsNone(full["peak"])
        b["accounts"][0].update(active=["2024-01-15", "2024-02-12"],
                                coverage=[["2024-01-15", "2024-02-12"]])
        p = panel(b)
        self.assertIsNone(p["with_estimates"]["full"])
        self.assertEqual(p["with_estimates"]["period"]["personal"], 1)
        tied = ledger((1, "expense", -2, "A"), (2, "expense", -2, "B"),
                      (1, "income", 5, "A"), (2, "income", 5, "A"))
        full = panel(tied)["with_estimates"]["full"]
        self.assertIsNone(full["peak"])
        self.assertIsNone(full["income_peak"])

    def test_income_and_projects(self):
        b = ledger((1, "income", 12, "Job"), (2, "income", 50, "Side", {"project": "X"}),
                   (2, "work", -20, "Travel", {"project": "X"}),
                   (2, "work_refund", 5, "Travel", {"project": "X"}),
                   (2, "tax", -3, "Tax"), (2, "expense", -40, "Rent"),
                   (3, "work", -1, "Office"), (3, "income", 12, "Job"))
        v = panel(b)["with_estimates"]
        full = v["full"]
        self.assertEqual(full["shortfalls"], [dict(month=2, available=3200, personal=4000, gap=800)])
        self.assertEqual(full["income"], 7400)
        self.assertEqual(full["top_sources"][0], dict(label="Side", income=5000))
        self.assertEqual(full["income_peak"], dict(month=2, income=5000, after=-800,
                         income_without_month=2400, after_without_month=2300,
                         after_without_income_only=-3500))
        self.assertEqual(v["projects"], [dict(project="X", revenue=5000, direct=1500,
                         direct_recorded=True, after_direct=3500)])
        self.assertEqual(v["unassigned"]["after_direct"], 2300)

    def test_strict_gross_and_privacy(self):
        guess = dict(estimated=True, evidence="private", bank_id="private")
        b = ledger((1, "income", 20, "Guest", dict(guess, project="Guess")),
                   (1, "expense", -15, "Ride", dict(guess, bank_id="privateB")),
                   (2, "unknown", -6, ""), (2, "unknown", 6, ""),
                   (3, "outside", -7, ""), (3, "capital", 1, ""))
        b.update(omissions=["private"], editorial={"EUR": {"deck": "private"}})
        result = brief.build(b)
        self.assertNotIn("private", json.dumps(result))
        p = result["panels"][0]
        self.assertEqual(p["estimated"], {"in": 2000, "out": 1500})
        v, strict = p["with_estimates"], p["without_estimates"]
        self.assertEqual(v["period"]["other"]["unknown"], {"in": 600, "out": 600})
        self.assertEqual(strict["period"]["other"]["unknown"], {"in": 2600, "out": 2100})
        self.assertEqual(strict["projects"], [])
        self.assertEqual(strict["full"]["source_count"], 0)
        for mode in (v, strict):
            a = mode["period"]
            self.assertEqual(a["net"], -100)
            self.assertEqual(a["after"] + a["other_net"], a["net"])

    def test_fx(self):
        b = ledger((1, "internal", -2, "", {"pair": "private"}),
                   (1, "internal", 350, "", {"pair": "private", "account": "B"}))
        b["accounts"].append(dict(b["accounts"][0], id="B", currency="JPY", digits=0))
        d = brief.build(b)
        self.assertEqual(d["pair_limits"], {"FX": 1})
        self.assertEqual([p["with_estimates"]["period"]["net"] for p in d["panels"]], [-200, 350])

    def test_demo_and_cli(self):
        with TemporaryDirectory() as root:
            source, out = Path(root) / "in.json", Path(root) / "out.json"
            args = [sys.executable, "-B", str(Path(brief.__file__).resolve()), str(source), "--out", str(out)]
            source.write_text(json.dumps(example()), encoding="utf-8-sig")
            subprocess.run(args, cwd=root, check=True)
            original = out.read_bytes()
            p = json.loads(original)["panels"][0]
            self.assertEqual(p["with_estimates"]["period"]["net"], 613700)
            self.assertEqual(p["without_estimates"]["period"]["personal"], 2372800)
            self.assertNotEqual(subprocess.run(args, cwd=root, capture_output=True).returncode, 0)
            self.assertEqual(original, out.read_bytes())
            source.write_text('{"year":1,"year":2}', encoding="utf-8")
            args[-1] = str(Path(root) / "invalid.json")
            self.assertNotEqual(subprocess.run(args, cwd=root, capture_output=True).returncode, 0)
            self.assertFalse(Path(args[-1]).exists())

    def test_duplicates(self):
        b = ledger((1, "expense", -2, "A"), (1, "expense", -2, "A"))
        with self.assertRaises(brief.report.Invalid):
            brief.build(b)


if __name__ == "__main__":
    unittest.main()
