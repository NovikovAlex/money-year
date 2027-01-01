"""Generate one fictional ledger outside the skill, using no real data."""
import json
import sys
from pathlib import Path

def example():
    year=2025
    rows=[]
    def add(month,day,amount,kind,label=None,account="a",**extras):
        uid=f"r{len(rows)+1}"
        row=dict(id=uid,ref="sample:"+uid,account=account,date=f"{year}-{month:02}-{day:02}",
                 amount=str(amount),kind=kind,**extras)
        if label:
            row["label"]=label
        rows.append(row)
    for m in range(1,13):
        add(m,4,2700,"income","Оклад")
        add(m,5,-960,"expense","Жильё")
        add(m,11,-[320,295,340,315,285,301,357,355,346,349,330,388][m-1],"expense","Продукты",account="b")
        add(m,19,-[84,60,55,90,45,68,60,76,71,80,40,65][m-1],"expense","Транспорт")
        add(m,22,-[124,168,250,104,220,122,134,91,209,111,133,117][m-1],"expense","Спорт и досуг")
        add(m,25,-330,"internal",pair=f"p{m}")
        add(m,26,330,"internal",account="b",pair=f"p{m}")
        add(m,28,-400,"capital")
    for m,amount in [(2,800),(5,1100),(9,1350),(12,670)]:
        add(m,14,amount,"income","Подработка",project="Переводы")
        add(m,12,-95,"work","Редактура",project="Переводы")
    for m in [4,10]:
        add(m,9,950,"income","Подработка",project="Курс")
        add(m,18,-215,"work","Студия",project="Курс")
        add(m,8,-280,"tax","Налог с гонораров")
    add(3,12,-2100,"expense","Обустройство дома")
    add(6,23,-1680,"expense","Поездки")
    add(6,27,320,"refund","Поездки")
    add(7,22,-1990,"expense","Обустройство дома",estimated=True,evidence="Сверка с планом покупки")
    add(8,18,-920,"expense","Поездки")
    add(9,8,-640,"outside")
    add(9,13,-245,"unknown")
    add(11,10,-1270,"expense","Обустройство дома")
    add(12,21,690,"income","Премия")
    accounts=[]
    for name,start in [("a",5100),("b",-130)]:
        events=[r for r in rows if r["account"]==name]
        end=start+sum(int(r["amount"]) for r in events)
        accounts.append(dict(id=name,currency="EUR",digits=2,coverage=[["2025-01-01","2025-12-31"]],
                             opening=str(start),closing=str(end),count=len(events)))
    story={"headline":"Обустройство дома обошлось более чем вдвое дороже поездок",
           "deck":"Три платежа за обустройство дома составили 5 360 €. Один из них на 1 990 € отнесён к дому предположительно. Даже без него расходы на дом выше затрат на поездки с учётом возврата.",
           "notes":["Из двух подработок переводы принесли больше после прямых выплат. Время на каждое занятие неизвестно.",
                    "Ежемесячное вложение 400 € уменьшает остаток на счетах. Стоимость купленных активов в выписках не видна.",
                    "В сентябре 640 € перевели на свой счёт без выписки. Назначение ещё 245 € предстоит уточнить."]}
    return dict(year=year,scope="personal",demo=True,accounts=accounts,rows=rows,
                omissions=["Нет выписки по одному счёту за пределами обзора."],editorial={"EUR":story})

if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("demo.py example.json")
    with Path(sys.argv[1]).open("x", encoding="utf-8") as f:
        json.dump(example(),f,ensure_ascii=False,indent=2)

