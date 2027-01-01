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
import brief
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

    def test_daily_calendar(self):
        leap=panel(book())["daily"]
        self.assertEqual(len(leap),366)
        self.assertEqual(leap[0],[0,1,"ok",0,0,0,0,0,0])
        self.assertEqual(leap[59],[1,29,"ok",0,0,0,0,0,0])
        self.assertEqual(leap[60][:2],[2,1])
        self.assertEqual(leap[-1][:2],[11,31])
        regular=panel(example())["daily"]
        self.assertEqual(len(regular),365)
        self.assertEqual(regular[59][:2],[2,1])

    def test_daily_coverage(self):
        b=book(row("p","-1.10","expense",label="A",date="2024-01-03"),
               row("q","800","income",label="A",account="j",date="2024-01-03"))
        a=b["accounts"][0]
        a.update(active=["2024-01-02","2024-01-05"],coverage=[["2024-01-03","2024-01-05"]])
        other=account("b")
        other.update(active=["2024-01-03","2024-01-04"],coverage=[["2024-01-04","2024-01-04"]])
        b["accounts"].extend([other,account("j","JPY",0)])
        eur,jpy=check(b)[0]["panels"]
        self.assertEqual([r[2] for r in eur["daily"][:6]],["-","gap","partial","ok","ok","-"])
        self.assertEqual(eur["daily"][2],[0,3,"partial",110,0,0,0,0,0])
        self.assertEqual(jpy["daily"][2],[0,3,"ok",0,0,0,0,800,0])
        self.assertEqual(eur["months"][0],"partial")
        self.assertEqual(jpy["months"][0],"ok")

    def test_daily_amounts_and_privacy(self):
        guess=dict(estimated=True,evidence="PRIVATE")
        split=row("PRIVATE","-8",memo="PRIVATE",bank_id="PRIVATE")
        del split["kind"]
        split["parts"]=[dict(kind="expense",amount="-2.11",label="First"),
                        dict(kind="expense",amount="-3.35",label="Second",**guess),
                        dict(kind="tax",amount="-2.54",label="Tax")]
        b=book(split,row("a","-1.03","expense",label="First",account="b"),
               row("b","0.23","refund",label="First"),
               row("c","0.75","refund",label="Second",**guess),
               row("d","12.03","income",label="Job",project="X"),
               row("e","-14","income_refund",label="Job",project="X"),
               row("f","3.11","income",label="Job",**guess),
               row("g","-5","income_refund",label="Job",**guess),
               row("h","-2","work",label="Work"),row("i","0.50","work_refund",label="Work"),
               row("j","-20","outside"),row("k","25","unknown"))
        b["accounts"].append(account("b"))
        p=panel(b)
        self.assertEqual(p["daily"][59],[1,29,"ok",314,335,23,75,-197,-189])
        self.assertNotIn("PRIVATE",json.dumps(p))
        self.assertTrue(all(len(r)==9 and all(type(v) is int for v in r[3:]) for r in p["daily"]))
        for data in (p,panel(example())):
            for m in range(12):
                days=[d for d in data["daily"] if d[0]==m]
                for flag in (0,1):
                    cells=[c for c in data["cells"] if c[0]==m and c[4]==bool(flag)]
                    self.assertEqual(sum(d[5+flag]-d[3+flag] for d in days),
                                     sum(c[-1] for c in cells if c[1]=="expense"))
                    self.assertEqual(sum(d[7+flag] for d in days),
                                     sum(c[-1] for c in cells if c[1]=="income"))

    def test_day_concentration_home(self):
        p=brief.build(example("home"))["panels"][0]
        for mode,gross,thresholds in (
                ("with_estimates",2603800,[(4,713774),(10,1310156),(17,1978156),(83,2346760)]),
                ("without_estimates",2404800,[(4,619016),(10,1206991),(19,1809091),(87,2164492)])):
            c=p[mode]["day_concentration"]
            self.assertEqual((c["active_days"],c["gross"]),(238,gross))
            self.assertEqual(c["thresholds"],{
                str(q):dict(days=n,amount=v) for q,(n,v) in zip((25,50,75,90),thresholds)})
            self.assertEqual(len(c["top_days"]),10)
            self.assertEqual(sum(r["amount"] for r in c["top_days"]),c["thresholds"]["50"]["amount"])
            self.assertEqual(c["top_days"][0],dict(date="2025-03-12",amount=215505))
        self.assertEqual(p["with_estimates"]["day_concentration"]["top_days"][1],
                         dict(date="2025-07-22",amount=199165))
        self.assertEqual(p["without_estimates"]["day_concentration"]["top_days"][1],
                         dict(date="2025-06-23",amount=170659))

    def test_day_concentration_gross_and_ties(self):
        b=book(row("a","-0.25","expense",label="A",date="2024-12-31"),
               row("b","-0.10","expense",label="B"),
               row("c","-0.15","expense",label="C",estimated=True,evidence="Test"),
               row("d","-0.25","expense",label="D",date="2024-01-01"),
               row("e","-0.25","expense",label="E",date="2024-04-04",estimated=True,evidence="Test"),
               row("f","1.00","refund",label="A"),row("g","-3","work",label="Work"))
        p=brief.build(b)["panels"][0]
        c=p["with_estimates"]["day_concentration"]
        self.assertEqual((c["active_days"],c["gross"]),(4,100))
        self.assertEqual([r["date"] for r in c["top_days"]],
                         ["2024-01-01","2024-02-29","2024-04-04","2024-12-31"])
        self.assertEqual(c["thresholds"]["50"],dict(days=2,amount=50))
        self.assertEqual(c["thresholds"]["90"],dict(days=4,amount=100))
        strict=p["without_estimates"]["day_concentration"]
        self.assertEqual((strict["active_days"],strict["gross"]),(3,60))
        self.assertEqual(strict["thresholds"]["50"],dict(days=2,amount=50))

    def test_day_concentration_requires_full_year_and_purchases(self):
        b=book(row("a","-1","expense",label="A",estimated=True,evidence="Test"))
        p=brief.build(b)["panels"][0]
        self.assertIsNone(p["without_estimates"]["day_concentration"])
        self.assertEqual(p["with_estimates"]["day_concentration"]["thresholds"]["25"],
                         dict(days=1,amount=100))
        b["accounts"][0]["coverage"]=[["2024-01-02","2024-12-31"]]
        self.assertIsNone(brief.build(b)["panels"][0]["with_estimates"]["day_concentration"])
        b["accounts"].append(account("b"))
        self.assertIsNone(brief.build(b)["panels"][0]["with_estimates"]["day_concentration"])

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
