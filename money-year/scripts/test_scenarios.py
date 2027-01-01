"""Проверки вымышленных историй. Запуск из scripts командой python test_scenarios.py."""
import json
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from demo import CASES, example
from report import Invalid, check


# Все контрольные суммы указаны в минимальных единицах своей валюты.
EXPECTED = {
    "home": {"EUR": 613_700},
    "salary": {"RUB": 7_200_000},
    "family": {"EUR": 960_000},
    "freelance": {"USD": 900_000},
    "debt": {"GBP": -780_000},
    "fx": {"EUR": 287_500, "JPY": 25_000},
    "refunds": {"CAD": 158_100},
}


def total(panel, flow=None, *, label=None, project=None, month=None, estimated=None, incoming=None):
    """Сумма по срезу отчёта. Номера месяцев от 1 до 12."""
    return sum(value for m, k, name, job, flag, credit, value in panel["cells"]
               if (flow is None or k == flow) and (label is None or label == name)
               and (project is None or project == job) and (month is None or month == m + 1)
               and (estimated is None or estimated == flag) and (incoming is None or incoming == credit))


def panel(case):
    return check(example(case))[0]["panels"][0]


class Scenarios(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(set(CASES), set(EXPECTED))
        self.assertEqual(example(), example("home"))
        for case, expected in EXPECTED.items():
            with self.subTest(case=case):
                data, audit = check(example(case))
                self.assertTrue(data["demo"])
                self.assertEqual(data["suspects"], 0)
                self.assertEqual({p["currency"]: p["net"] for p in data["panels"]}, expected)
                for p in data["panels"]:
                    self.assertEqual(total(p), expected[p["currency"]])
                    if case not in ("fx", "refunds"):
                        self.assertEqual(p["months"], ["ok"] * 12)
                        self.assertTrue(p["verified"])
                self.assertEqual(len(audit["review"]), {"home": 2, "fx": 3}.get(case, 0))

    def test_home(self):
        p = panel("home")
        home = -total(p, "expense", label="Обустройство дома", estimated=False)
        trips = -total(p, "expense", label="Поездки")
        self.assertEqual((home, trips, home - trips), (337_000, 228_000, 109_000))
        self.assertEqual(total(p, "expense", label="Обустройство дома"), -536_000)
        self.assertEqual(total(p, "expense", estimated=True), -199_000)
        self.assertEqual(total(p, project="Перевод путеводителя"), 354_000)
        self.assertEqual(total(p, project="Курс по редактированию"), 147_000)
        self.assertEqual(total(p, "capital"), -480_000)

    def test_home_receipts(self):
        book = example("home")
        rows = book["rows"]
        self.assertEqual(len(rows), 400)
        expected = {
            "Продукты": ("b", [320, 295, 340, 315, 285, 301, 357, 355, 346, 349, 330, 388]),
            "Транспорт": ("a", [84, 60, 55, 90, 45, 68, 60, 76, 71, 80, 40, 65]),
            "Спорт и досуг": ("a", [124, 168, 250, 104, 220, 122, 134, 91, 209, 111, 133, 117]),
        }
        days = set()
        for label, (account, amounts) in expected.items():
            monthly = [0] * 12
            for r in rows:
                if r.get("label") != label:
                    continue
                self.assertEqual((r["account"], r["kind"]), (account, "expense"))
                self.assertRegex(r["amount"], r"^-\d+\.\d{2}$")
                posted = date.fromisoformat(r["date"])
                days.add(posted)
                monthly[posted.month - 1] -= Decimal(r["amount"])
            self.assertEqual(monthly, amounts)
        self.assertTrue(200 < len(days) < 300)
        self.assertEqual({d.weekday() for d in days}, set(range(7)))
        card = Decimal(book["accounts"][1]["opening"])
        for r in sorted(rows, key=lambda x: x["date"]):
            if r["account"] == "b":
                card += Decimal(r["amount"])
                self.assertLessEqual(card, 0)

    def test_salary(self):
        p = panel("salary")
        self.assertEqual(len({r[2] for r in p["cells"] if r[1] == "income"}), 1)
        ordinary = total(p, "income", month=1)
        self.assertEqual([total(p, "income", month=i) for i in range(1, 12)], [9_200_000] * 11)
        bonus = total(p, "income", month=12) - ordinary
        self.assertEqual(bonus, 12_000_000)
        self.assertEqual(p["net"] - bonus, -4_800_000)
        self.assertEqual(p["net"] - bonus - total(p, "expense", label="Лечение зубов"), 8_400_000)

    def test_family(self):
        data, audit = check(example("family"))
        p = data["panels"][0]
        self.assertEqual(data["scope"], "household")
        self.assertEqual([a["in"] - a["out"] for a in audit["accounts"]], [660_000, 240_000, 60_000])
        self.assertEqual(total(p, "internal", incoming=True), 3_360_000)
        self.assertEqual(total(p, "internal"), 0)
        self.assertEqual([total(p, "internal", month=m) for m in [1, 2]], [-160_000, 160_000])
        self.assertEqual([item["reason"] for item in audit["limits"]], ["cutoff"])
        self.assertEqual(total(p, "expense", label="Отель") + total(p, "expense", label="Билеты на поезд"), -180_000)

    def test_freelance(self):
        data, _ = check(example("freelance"))
        self.assertEqual(data["scope"], "combined")
        p = data["panels"][0]
        self.assertEqual(total(p, "income"), 5_520_000)
        self.assertEqual(total(p, "work", project=""), -360_000)
        self.assertEqual(total(p, "work", incoming=True), 40_000)
        self.assertEqual(total(p, "tax"), -440_000)
        self.assertEqual([i for i in range(1, 13) if total(p, "income", month=i) == 0], [2, 6, 9])
        projects = {r[3] for r in p["cells"] if r[3]}
        results = {job: (total(p, "income", project=job), total(p, project=job)) for job in projects}
        self.assertEqual(results, {
            "Журнал «Маяк»": (1_800_000, 900_000),
            "Выставка «Линия воды»": (1_500_000, 1_260_000),
            "Фотокнига «Лето в городе»": (1_100_000, 760_000),
            "Каталог мастерской": (640_000, 520_000),
            "Афиши для театра": (480_000, 420_000),
        })

    def test_debt(self):
        p = panel("debt")
        self.assertEqual(total(p, "income"), 0)
        self.assertEqual(total(p, "financing", incoming=True), 360_000)
        self.assertEqual(total(p, "financing", incoming=False), -90_000)
        self.assertEqual(total(p, "expense", label="Проценты по займу"), -30_000)
        self.assertEqual(total(p, "outside"), -120_000)
        self.assertEqual(p["positions"], [[1_000_000, 0], [220_000, 0]])

    def test_fx(self):
        data, audit = check(example("fx"))
        by_currency = {p["currency"]: p for p in data["panels"]}
        eur, yen = by_currency["EUR"], by_currency["JPY"]
        self.assertNotIn("positions", eur)
        self.assertEqual(eur["months"], ["ok"] * 3 + ["partial", "ok", "partial"] + ["gap"] * 6)
        self.assertEqual(yen["months"], ["gap"] * 4 + ["ok"] * 3 + ["gap"] * 5)
        self.assertEqual((total(eur, "internal"), total(yen, "internal")), (-60_000, 96_000))
        self.assertEqual((yen["digits"], total(yen, "expense")), (0, -61_000))
        self.assertEqual([item["reason"] for item in audit["limits"]], ["FX"])
        self.assertEqual(len(audit["possible_transfers"]), 1)
        unclassified = {r["id"]: r["minor"] for r in audit["review"]}
        self.assertEqual([unclassified[i] for i in audit["possible_transfers"][0]], [-45_000, 45_000])
        self.assertEqual(total(eur, "unknown"), -12_500)

    def test_refunds(self):
        self.assertNotIn("editorial", example("refunds"))
        p = panel("refunds")
        self.assertEqual(p["months"], ["gap"] * 5 + ["ok", "ok"] + ["gap"] * 5)
        self.assertEqual([total(p, month=m) for m in [6, 7]], [21_900, 136_200])
        self.assertEqual([total(p, label="Авиабилеты", month=m) for m in [6, 7]], [-48_025, 48_025])
        self.assertEqual(total(p, "expense", label="Одежда"), 18_000)
        self.assertEqual(total(p, "income"), 420_000)
        self.assertEqual(p["positions"], [[95_035, 0], [253_135, 0]])

    def test_bad_control(self):
        book = example("refunds")
        book["rows"][0]["amount"] = "2100.01"
        with self.assertRaises(Invalid):
            check(book)

    def test_cli(self):
        script = Path(__file__).resolve().with_name("demo.py")
        with TemporaryDirectory() as folder:
            for case in [None, *CASES]:
                dest = Path(folder) / f"{case or 'default'}.json"
                args = [sys.executable, "-B", script, dest]
                if case:
                    args.extend(["--case", case])
                subprocess.run(args, cwd=folder, check=True)
                self.assertEqual(json.loads(dest.read_text(encoding="utf-8")), example(case or "home"))
            before = dest.read_bytes()
            self.assertNotEqual(subprocess.run(args, cwd=folder, capture_output=True).returncode, 0)
            self.assertEqual(dest.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
