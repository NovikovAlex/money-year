"""Verify a private normalized ledger and build a standalone aggregate report. Python 3.10+."""
import argparse
import calendar
import json
import re
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POS = {"income", "refund", "work_refund", "tax_refund"}
NEG = {"expense", "work", "tax"}
TYPES = POS | NEG | {"internal", "financing", "capital", "settlement", "outside", "unknown"}
MAX = 2 ** 52 - 1
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,89}")
LIMIT = 200

class Invalid(ValueError):
    pass

def need(ok, explanation):
    if not ok:
        raise Invalid(explanation)

def fields(obj, required, extra, loc):
    need(isinstance(obj, dict), loc + " должен быть объектом")
    need(set(required.split()) <= obj.keys(), loc + " пропущены обязательные поля")
    need(not (obj.keys() - set((required+" "+extra).split())), loc + " неизвестное поле")

def token(s, loc):
    need(isinstance(s, str) and TOKEN.fullmatch(s), loc + " неверный псевдоним")
    return s

def safe(s, loc, limit=56):
    need(isinstance(s, str) and s.strip() and len(s) <= limit, loc + " нужна короткая подпись")
    need(not re.search(r"[\x00-\x1f<>@\\\u202a-\u202e\u2066-\u2069]|://|(?:\d[ -]?){10}", s),
         loc + " уберите разметку и возможные реквизиты")
    return s.strip()

def cents(v, digits, loc):
    need(isinstance(v, str) and re.fullmatch(r"[+-]?[0-9]{1,16}(?:\.[0-9]{1,10})?", v),
         loc + " сумма должна быть десятичной строкой")
    q = Decimal(v) * 10**digits
    need(q == int(q) and abs(q) <= MAX, loc + " недопустимая точность или размер")
    return int(q)

def day(s, year, loc):
    try:
        d = date.fromisoformat(s)
    except (ValueError,TypeError):
        raise Invalid(loc+" неверная дата") from None
    need(d.year == year and d.isoformat() == s, loc+" дата вне года или неверный формат")
    return d

def interval(pair, year, loc):
    need(isinstance(pair, list) and len(pair)==2, loc+" нужен диапазон дат")
    a,b = [day(s,year,loc) for s in pair]
    need(a<=b, loc+" неверный порядок дат")
    return set(range(a.toordinal(), b.toordinal()+1))

def check(obj):
    fields(obj,"year scope accounts rows","omissions editorial demo","input")
    year = obj["year"]
    need(type(year)==int and 1900<=year<=9999,"year неверный год")
    need(obj["scope"] in ("personal","household","combined"),"scope неверный периметр")
    need(type(obj.get("demo",False)) is bool,"demo должен быть логическим")
    need(isinstance(obj.get("omissions",[]),list),"omissions нужен список")
    omissions = [safe(s,"omissions",150) for s in obj.get("omissions",[])]
    need(isinstance(obj["accounts"],list) and obj["accounts"], "Нужны счета")
    monthsets = [interval([f"{year}-{m:02}-01", f"{year}-{m:02}-{calendar.monthrange(year,m)[1]}"],year,"year") for m in range(1,13)]
    currencies,accts,totals = {},{},{}
    for i, a in enumerate(obj["accounts"]):
        loc="accounts["+str(i)+"]"
        fields(a,"id currency digits coverage","active opening closing count inflow outflow",loc)
        name = token(a["id"], loc)
        c,n = a["currency"],a["digits"]
        need(isinstance(c,str) and re.fullmatch("[A-Z]{3}",c) and type(n)==int and 0<=n<=6,loc+" проверьте валюту и точность")
        need(name not in accts and (c not in currencies or currencies[c]["digits"]==n),loc+" повтор счёта или конфликт точности")
        scope = interval(a.get("active",[f"{year}-01-01",f"{year}-12-31"]),year,loc)
        seen = set()
        need(isinstance(a["coverage"],list),loc+" coverage нужен список")
        for seg in a["coverage"]:
            dates = interval(seg,year,loc)
            need(not seen.intersection(dates) and dates<=scope,loc+" покрытие пересекается или выходит за активный период")
            seen.update(dates)
        accts[name]=(a,seen,scope)
        totals[name]=[0,0,0]
        if c not in currencies:
            currencies[c]={"currency":c,"digits":n,"accounts":[],"cells":defaultdict(int),
                           "stages":Counter(),"verified":True,"included":0}
    need(isinstance(obj["rows"],list),"rows нужен список")
    seenid, bankids, pairs, same, possible = set(),set(),defaultdict(list),defaultdict(list),defaultdict(list)
    audit={"year":year,"accounts":[],"review":[],"possible_duplicates":[],"possible_transfers":[],"limits":[]}
    aliases={"refund":"expense","tax_refund":"tax","work_refund":"work"}
    for i,row in enumerate(obj["rows"]):
        loc="rows["+str(i)+"]"
        fields(row,"id date account amount ref","kind label pair project estimated memo bank_id currency evidence parts distinct",loc)
        ref=token(row["ref"],loc)
        uid=token(row["id"],loc)
        need(uid not in seenid,loc+" повтор id")
        seenid.add(uid)
        key=token(row["account"],loc)
        need(key in accts,loc+" неизвестный счёт")
        a,cover,scope=accts[key]
        c=a["currency"]
        need(row.get("currency",c)==c,loc+" валюта отличается от валюты счёта")
        d=day(row["date"],year,loc)
        need(d.toordinal() in cover,loc+" нет выписки за эту дату")
        val=cents(row["amount"],a["digits"],loc)
        need(val!=0,loc+" нулевая проводка")
        if row.get("bank_id"):
            bid=row["bank_id"]
            need(isinstance(bid,str) and (key,bid) not in bankids,loc+" повтор bank_id на счёте")
            bankids.add((key,bid))
        item=totals[key]
        item[0]+=1
        item[1]+=max(val,0)
        item[2]+=max(-val,0)
        split=row.get("parts",[row])
        need(isinstance(split,list) and split,loc+" пустое разбиение")
        if "parts" in row:
            need(not set(row).intersection({"kind","label","pair","estimated","project"}),loc+" классификацию задают внутри parts")
        vcheck=0
        cur=currencies[c]
        need(type(row.get("distinct",False)) is bool,loc+" distinct должен быть логическим")
        same[(key,d,val)].append((uid,row.get("distinct",False)))
        for j,r in enumerate(split):
            if "parts" in row:
                fields(r,"amount kind","pair label estimated project evidence",loc+".parts")
            v=cents(r["amount"],a["digits"],loc)
            need(v*val>0,loc+" части должны иметь знак исходной строки")
            vcheck+=v
            k=r.get("kind")
            need(k in TYPES and not (k in POS and v<0 or k in NEG and v>0),loc+" тип или знак операции")
            flag=r.get("estimated",False)
            need(type(flag) is bool,loc+" estimated должен быть логическим")
            need(not flag or bool(r.get("evidence")),loc+" для оценки нужно основание")
            need((k=="internal")==("pair" in r),loc+" пара нужна только для internal")
            need(k!="internal" or not flag,loc+" гипотезу о переводе оставьте в unknown")
            if k=="internal":
                pairs[token(r["pair"],loc)].append((key,c,v,d,uid))
            if k in {"unknown","outside","settlement"}:
                possible[(c,v)].append((uid,key,d,k))
            if k=="unknown" or flag:
                audit["review"].append({"id":uid,"part":j,"ref":ref,"currency":c,"minor":v,"kind":k})
            project=safe(r["project"],loc) if "project" in r else ""
            need(not project or k in {"income","work","work_refund"},loc+" проект допустим для дохода и рабочих расходов")
            label=safe(r["label"],loc) if "label" in r else ""
            need(label or k not in POS|NEG,loc+" нужна категория или источник")
            flow=aliases.get(k,k)
            if flow in {"unknown","outside","financing","capital","settlement","internal"}:
                label=""
            # Keep opposite signs separate for gross flows, even if the net is zero.
            cur["cells"][(d.month-1,flow,label,project,flag,v>0)] += v
            cur["included"]+=abs(v)
            need(cur["included"]<=MAX,"Переполнение точного диапазона, разделите контур")
            cur["stages"][flow]+=v
        need(vcheck==val,loc+" сумма частей отличается от оригинала")
    for group in pairs.values():
        need(len(group)==2,"У внутреннего перевода нет единственной встречной стороны")
        (ak,ac,av,ad,ai),(bk,bc,bv,bd,bi)=group
        need(ak!=bk and av*bv<0 and (ac!=bc or av+bv==0),"Неверные стороны или сумма перевода")
        if ac!=bc or ad.month!=bd.month:
            audit["limits"].append({"pair":[ai,bi],"reason":"FX" if ac!=bc else "cutoff"})
    for items in same.values():
        if len(items)>1 and not all(x[1] for x in items):
            audit["possible_duplicates"].append([x[0] for x in items])
    for (c,v),items in possible.items():
        if v>0:continue
        incoming=defaultdict(list)
        for bi,bk,bd,bt in possible.get((c,-v),[]):
            incoming[bd.toordinal()].append((bi,bk))
        for ai,ak,ad,at in items:
            for diff in range(-3,4):
                for bi,bk in incoming[ad.toordinal()+diff]:
                    if ak!=bk and len(audit["possible_transfers"])<LIMIT:
                        audit["possible_transfers"].append([ai,bi])
                if len(audit["possible_transfers"])>=LIMIT:break
    audit["review"].sort(key=lambda x:(x["currency"],-abs(x["minor"])))
    for name,(a,cover,live) in accts.items():
        c,n=a["currency"],a["digits"]
        ct,plus,minus=totals[name]
        loc="accounts["+str(list(accts).index(name))+"]"
        need("count" not in a or type(a["count"])==int and a["count"]==ct,loc+" число операций не сходится")
        for field,value in (("inflow",plus),("outflow",minus)):
            if field in a:
                need(cents(a[field],n,loc)==value,loc+" не сходится "+field)
        cur=currencies[c]
        bal=[cents(a[k],n,loc) if k in a else None for k in ("opening","closing")]
        complete=cover==live
        contiguous=bool(cover) and len(cover)==max(cover)-min(cover)+1
        verified=None not in bal and contiguous
        if verified:
            need(bal[0]+plus-minus==bal[1],loc+" расхождение остатков, проверьте знаки и дубли")
        status=["-" if not m&live else "ok" if m&live<=cover else "partial" if m&cover else "gap" for m in monthsets]
        cur["accounts"].append({"months":status,"checked":verified,"count":ct,"full":complete})
        cur["verified"] &= verified
        audit["accounts"].append({"id":name,"currency":c,"count":ct,"in":plus,"out":minus,"balance_check":verified,"complete":complete})
    narrative=obj.get("editorial",{})
    need(isinstance(narrative,dict) and set(narrative)<=currencies.keys(),"editorial проверьте валюты")
    panels=[]
    for c,cur in currencies.items():
        keyset=[k for k,(a,_,__) in accts.items() if a["currency"]==c]
        s=sum(totals[k][1]-totals[k][2] for k in keyset)
        # Compare only matched intervals. Export aggregate positions, never per-account balances.
        if cur["verified"] and all(accts[k][1] == accts[keyset[0]][1] for k in keyset):
            positions=[]
            for field in ("opening","closing"):
                values=[cents(accts[k][0][field],cur["digits"],"balance") for k in keyset]
                if sum(abs(v) for v in values)>MAX:
                    break
                positions.append([sum(max(0,v) for v in values),sum(max(0,-v) for v in values)])
            if len(positions)==2:
                (cash0,debt0),(cash1,debt1)=positions
                need(cash1-cash0-debt1+debt0==s,"Не сходятся позиции")
                cur["positions"]=positions
        need(s==sum(cur["stages"].values())==sum(cur["cells"].values()),"Не сходится свод")
        cur["months"]=[]
        for i in range(12):
            marks=[a["months"][i] for a in cur["accounts"] if a["months"][i]!="-"]
            cur["months"].append("gap" if not marks or all(v=="gap" for v in marks) else "ok" if all(v=="ok" for v in marks) else "partial")
        cur["net"]=s
        cur["cells"]=[[*k,v] for k,v in sorted(cur["cells"].items())]
        del cur["included"],cur["stages"]
        ed=narrative.get(c,{})
        fields(ed,"","headline deck notes", "editorial")
        cur["editorial"]={k:safe(ed[k],"editorial",95 if k=="headline" else 370) for k in ["headline","deck"] if k in ed}
        notes=ed.get("notes",[])
        need(isinstance(notes,list) and len(notes)<=4,"editorial нужен список до четырёх заметок")
        cur["editorial"]["notes"]=[safe(s,"notes",240) for s in notes]
        panels.append(cur)
    return {"year":year,"scope":obj["scope"],"demo":obj.get("demo",False),"omissions":omissions,
            "suspects":len(audit["possible_duplicates"]),"panels":panels},audit

def page(data):
    template=(ROOT/"assets"/"report.html").read_text(encoding="utf-8-sig")
    marker="__REPORT_INPUT__"
    need(template.count(marker)==1,"Шаблон повреждён")
    encoded=json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False)
    return template.replace(marker,encoded.replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026"))

def unique_keys(items):
    result={}
    for k,v in items:
        need(k not in result,"Повтор ключа в JSON")
        result[k]=v
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--audit",type=Path)
    parser.add_argument("--html",type=Path)
    args=parser.parse_args()
    outputs=[x for x in [args.audit,args.html] if x]
    try:
        need(len({p.resolve() for p in outputs})==len(outputs) and all(not p.exists() for p in outputs),"Укажите новые пути для результатов")
        data,audit=check(json.loads(args.input.read_text(encoding="utf-8-sig"),object_pairs_hook=unique_keys))
        if args.audit:
            with args.audit.open("x", encoding="utf-8") as f:
                json.dump(audit,f,ensure_ascii=False,indent=2)
        print("Счетов",len(audit["accounts"]),"к разбору",len(audit["review"]),"возможных повторов",data["suspects"],"возможных пар",len(audit["possible_transfers"]))
        if args.html:
            need(not data["suspects"],"Проверьте возможные повторы в приватном аудите перед выпуском HTML")
            content=page(data)
            with args.html.open("x",encoding="utf-8") as f:
                f.write(content)
    except Invalid as exc:
        parser.exit(2,"Проверка остановлена. "+str(exc)+"\n")
    except json.JSONDecodeError as exc:
        parser.exit(2,f"Ошибка JSON, строка {exc.lineno}, столбец {exc.colno}\n")
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
        parser.exit(2,"Проверьте формат входа и доступность файлов. "+type(exc).__name__+"\n")

if __name__=="__main__":
    main()

