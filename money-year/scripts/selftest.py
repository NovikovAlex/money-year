"""Run locally with python selftest.py. No bank data or network required."""
import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
sys.dont_write_bytecode=True
from report import check, page, Invalid, unique_keys
from demo import example
import ingest

def account(key,currency="EUR",digits=2):
    return dict(id=key,currency=currency,digits=digits,coverage=[["2024-01-01","2024-12-31"]])
def row(key,n,kind="unknown",**fields):
    return dict(id=key,ref="t:"+key,account="a",amount=n,kind=kind,date="2024-02-29") | fields
def book(*rows):
    return dict(year=2024,scope="personal",accounts=[account("a")],rows=list(rows))
def panel(b):
    return check(b)[0]["panels"][0]

class Ledger(unittest.TestCase):
    def bad(self,d):
        with self.assertRaises(Invalid):
            check(d)
    def test_demo(self):
        p=panel(example())
        self.assertEqual(p["net"],613700)
        self.assertEqual(sum(r[-1] for r in p["cells"] if r[1]=="expense"),-2571800)
        self.assertTrue(p["verified"])
    def test_positions(self):
        p=panel(example())
        self.assertEqual(p["positions"],[[510000,13000],[1125800,15100]])
        b=example()
        b["accounts"][1]["coverage"]=[["2025-01-02","2025-12-31"]]
        self.assertNotIn("positions",panel(b))
    def test_decimal(self):
        self.assertEqual(panel(book(row("a","0.01")))["net"],1)
        for value in ("-1.234","0","NaN","1e4",1.3,True):
            self.bad(book(row("a",value)))
    def test_coverage(self):
        b=book(row("a","-1"))
        b["accounts"][0]["coverage"]=[["2024-02-26","2024-03-31"]]
        self.assertEqual(panel(b)["months"][:3],["gap","partial","ok"])
        self.assertFalse(panel(b)["verified"])
        b["accounts"][0]["coverage"].append(["2024-03-31","2024-04-04"])
        self.bad(b)
    def test_bad_date(self):
        for d in ["2023-02-28","2024-02-30","2024-2-2"]:
            self.bad(book(row("a","1",date=d)))
    def test_no_activity(self):
        self.assertEqual(panel(book())["months"],["ok"]*12)
        self.assertEqual(panel(book())["net"],0)
    def test_signs(self):
        self.bad(book(row("x","-1","income",label="X")))
        self.bad(book(row("x","1","expense",label="X")))
        self.bad(book(row("x","1","unknown",estimated=True)))
    def test_statement(self):
        for k in ("inflow","outflow","closing","count"):
            b=example()
            b["accounts"][0][k]=0 if k=="count" else "0"
            self.bad(b)
    def test_transfer(self):
        b=book(row("x","-20","internal",pair="p"),row("y","20","internal",pair="p",account="b"))
        b["accounts"].append(account("b"))
        self.assertEqual(panel(b)["net"],0)
        b["rows"][1]["amount"]="19.99"
        self.bad(b)
        b["rows"].pop()
        self.bad(b)
    def test_fx(self):
        b=book(row("x","-10","internal",pair="p"),row("y","1500","internal",pair="p",account="b"))
        b["accounts"].append(account("b","JPY",0))
        data,audit=check(b)
        self.assertEqual([x["net"] for x in data["panels"]],[-1000,1500])
        self.assertEqual(audit["limits"][0]["reason"],"FX")
    def test_repeated(self):
        b=book(row("x","1.10"),row("y","1.10"))
        self.assertEqual(check(b)[0]["suspects"],1)
        for r in b["rows"]:
            r["distinct"]=True
        self.assertEqual(check(b)[0]["suspects"],0)
        for r in b["rows"]:
            r["bank_id"]="same"
        self.bad(b)
    def test_candidate(self):
        b=book(row("a","-100"),row("b","100",account="b"))
        b["accounts"].append(account("b"))
        data,audit=check(b)
        self.assertEqual(len(audit["possible_transfers"]),1)
        self.assertEqual({r[1] for r in panel(b)["cells"]},{"unknown"})
    def test_split(self):
        r=row("x","-55")
        del r["kind"]
        r["parts"]=[dict(kind="expense",amount="-5",label="Fee"),dict(kind="financing",amount="-50")]
        b=book(r)
        self.assertEqual(panel(b)["net"],-5500)
        r["parts"][0]["amount"]="-4.99"
        self.bad(b)
    def test_reversal(self):
        b=book(row("a","-200","expense",label="A"),row("b","200","refund",label="A"))
        p=panel(b)
        self.assertEqual(p["net"],0)
        self.assertEqual(len(p["cells"]),2)
    def test_private(self):
        b=book(row("x","1",memo="</script>PRIVATE",bank_id="PRIVATE",evidence="PRIVATE"))
        self.assertNotIn("PRIVATE",page(check(b)[0]))
        b["rows"][0]["label"]="<img>"
        self.bad(b)
        b["rows"][0]["label"]="1234 5678 9012 3456"
        self.bad(b)
    def test_income_return(self):
        rows=[row("a","12","income",label="Studio",project="Print"),
              row("b","-14","income_refund",label="Studio",project="Print")]
        p=panel(book(*rows))
        self.assertEqual(p["net"],-200)
        self.assertEqual({r[1] for r in p["cells"]},{"income"})
        self.bad(book(row("c","14","income_refund",label="Studio")))

    def test_calendar_boundary(self):
        b=book()
        a=b["accounts"][0]
        a["active"]=["2024-01-21","2024-12-31"]
        a["coverage"]=[a["active"]]
        self.assertEqual(panel(b)["months"][:2],["partial","ok"])
        self.assertTrue(panel(b)["accounts"][0]["full"])

    def test_account_comparison(self):
        b=example("family")
        a=panel(b)["editorial"]["account"]
        self.assertEqual(sum(a["series"]),60000)
        self.assertNotIn("id",a)
        self.assertEqual(set(a),{"label","series"})
        b["editorial"]["EUR"]["account"]["id"]="missing"
        self.bad(b)

    def test_copy_and_translation(self):
        b=example()
        data,_=check(b)
        for loc in ["en-IN","ar-EG","ru-RU"]:
            html=page(data,loc)
            self.assertNotIn("__REPORT_INPUT__",html)
            self.assertIn('"locale":"'+loc+'"',html)
        lexicon=json.loads((Path(__file__).resolve().parents[1]/"assets"/"en.json").read_text(encoding="utf-8"))
        self.assertIn('"dir":"rtl"',page(data,"ar-EG"))
        self.assertIn('"locale":"es-MX"',page(data,"es-MX",lexicon))
        with self.assertRaises(Invalid):
            page(data,"es-MX",dict(lexicon,known="Bad placeholders"))
        with self.assertRaises(Invalid):
            page(data,"es-MX",dict(lexicon,name="</script>"))
        for k,v in (("focus",["Not a category"]),("annotation",dict(month=13,text="hi")),
                    ("lead","other"),("chapters",{"spending":{"title":"Bad"}})):
            b2=deepcopy(b)
            b2["editorial"]["EUR"][k]=v
            self.bad(b2)

    def test_json(self):
        with self.assertRaises(Invalid):
            json.loads('{"key":1,"key":2}',object_pairs_hook=unique_keys)
    def test_import(self):
        with TemporaryDirectory() as root:
            a=Path(root)/"map.json"
            a.write_text(json.dumps(dict(source="sample",account="a",currency="EUR",columns=dict(date="Date",amount="Value",status="Status"),posted=["yes"],skip=["no"],date_format="%d.%m.%Y",decimal=",",delimiter=";")),encoding="utf-8")
            c=Path(root)/"bank.csv"
            c.write_text("Date;Value;Status\n29.02.2024;-3,10;yes\n29.02.2024;2,05;no\n", encoding="utf-8")
            m=ingest.read_map(a,False)
            events,ignored=ingest.normalize(ingest.csv_rows(c,m),m,False)
            self.assertEqual(ignored,1)
            self.assertEqual(panel(book(*events))["net"],-310)
if __name__=="__main__":
    unittest.main()
