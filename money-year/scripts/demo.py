"""Вымышленные реестры за 2025 год. Запуск: python demo.py example.json [--case salary]."""
import argparse
import json
from calendar import monthrange
from datetime import date
from pathlib import Path
from random import Random


def account(key, currency, count, inflow, outflow, opening=None, closing=None, *, coverage=None, digits=2):
    # Контрольные итоги заданы отдельно от движений, как в шапке выписки.
    result = dict(id=key, currency=currency, digits=digits, count=count,
                  inflow=str(inflow), outflow=str(outflow),
                  coverage=coverage or [["2025-01-01", "2025-12-31"]])
    if opening is not None:
        result.update(opening=str(opening), closing=str(closing))
    return result


class Sample:
    def __init__(self, *accounts, scope="personal", omissions=()):
        self.data = dict(year=2025, scope=scope, demo=True, accounts=list(accounts),
                         rows=[], omissions=list(omissions))

    def add(self, month, day, amount, kind=None, label=None, account="a", **extra):
        rows = self.data["rows"]
        uid = f"r{len(rows) + 1}"
        row = dict(id=uid, ref="sample:" + uid, account=account,
                   date=f"2025-{month:02}-{day:02}", amount=str(amount), **extra)
        if kind:
            row["kind"] = kind
        if label:
            row["label"] = label
        rows.append(row)

    def story(self, currency, headline, deck, *notes):
        self.data.setdefault("editorial", {})[currency] = dict(
            headline=headline, deck=deck, notes=list(notes)
        )


def home():
    book = Sample(
        account("a", "EUR", 250, 39230, 33072, 5100, 11258),
        account("b", "EUR", 150, 3960, 3981, -130, -151),
        omissions=["Нет выписки по счёту, на который в сентябре ушли 640 €."],
    )
    add = book.add
    rng = Random(2414)
    extra_receipts = []

    def purchases(month, euros, label, chances, account="a"):
        # Вероятность покупки по дням недели с понедельника. В конце недели закупки крупнее.
        baskets = []
        for day in range(1, monthrange(2025, month)[1] + 1):
            weekday = date(2025, month, day).weekday()
            if rng.random() * 100 < chances[weekday]:
                weight = 4 + int(rng.random() * 28)
                if label == "Продукты" and weekday in (4, 5):
                    weight += 23
                baskets.append((day, weight))
        # Разности накопленных сумм в целых центах сохраняют месячный итог.
        total = sum(weight for _, weight in baskets)
        used = paid = 0
        for index, (day, weight) in enumerate(baskets):
            used += weight
            target = euros * 100 * used // total
            cents, paid = target - paid, target
            receipt = (month, day, f"-{cents // 100}.{cents % 100:02d}", "expense", label, account)
            # Первый чек занимает место исходной строки, остальные не меняют номера других операций.
            if index == 0:
                add(*receipt)
            else:
                extra_receipts.append(receipt)

    food = [320, 295, 340, 315, 285, 301, 357, 355, 346, 349, 330, 388]
    travel = [84, 60, 55, 90, 45, 68, 60, 76, 71, 80, 40, 65]
    leisure = [124, 168, 250, 104, 220, 122, 134, 91, 209, 111, 133, 117]
    for m in range(1, 13):
        add(m, 4, 2700, "income", "Оклад")
        add(m, 5, -960, "expense", "Жильё")
        purchases(m, food[m - 1], "Продукты", (29, 31, 34, 32, 49, 73, 17), account="b")
        purchases(m, travel[m - 1], "Транспорт", (33, 34, 34, 32, 29, 12, 8))
        purchases(m, leisure[m - 1], "Спорт и досуг", (7, 15, 12, 18, 45, 63, 26))
        add(m, 25, -330, "internal", pair=f"p{m}")
        add(m, 26, 330, "internal", account="b", pair=f"p{m}")
        add(m, 28, -400, "capital")
    for m, amount in [(2, 800), (5, 1100), (9, 1350), (12, 670)]:
        add(m, 14, amount, "income", "Гонорары за переводы", project="Перевод путеводителя")
        add(m, 12, -95, "work", "Редактура", project="Перевод путеводителя")
    for m in (4, 10):
        add(m, 9, 950, "income", "Преподавание", project="Курс по редактированию")
        add(m, 18, -215, "work", "Аренда студии", project="Курс по редактированию")
        add(m, 8, -280, "tax", "Налог с гонораров")
    add(3, 12, -2100, "expense", "Обустройство дома")
    add(6, 23, -1680, "expense", "Поездки")
    add(6, 27, 320, "refund", "Поездки")
    add(7, 22, -1990, "expense", "Обустройство дома", estimated=True,
        evidence="Сумма и дата совпали с заказом мебели, чек не сохранился")
    add(8, 18, -920, "expense", "Поездки")
    add(9, 8, -640, "outside")
    add(9, 13, -245, "unknown")
    add(11, 10, -1270, "expense", "Обустройство дома")
    add(12, 21, 690, "income", "Премия")
    for receipt in extra_receipts:
        add(*receipt)
    book.story(
        "EUR",
        "Половина расходов пришлась на десять дней",
        "В шесть из этих дней платили за квартиру, в три покупали вещи для дома, в один оплачивали поездку. "
        "Назначение июльского платежа на 1 990 € пока под вопросом.",
        "Покупки для дома пришлись на март, июль и ноябрь. "
        "В каждом из этих месяцев расходы превысили доход. Июльский платёж учтён предположительно.",
        "На покупку активов уходило по 400 € в месяц. Сколько эти активы стоили в конце года, по выпискам не видно.",
        "В сентябре 640 € ушли на другой свой счёт. Назначение ещё одного платежа на 245 € неизвестно.",
    )
    book.data["editorial"]["EUR"].update(
        cover="calendar", emphasis="десять дней", lead="spending", focus=["Обустройство дома", "Поездки"],
        annotation={"month":7, "text":"Июль · возможно, 1 990 € за мебель"},
        chapters={
            "spending":dict(title="Дом обошёлся дороже двух поездок",
                body="Даже без спорной покупки в июле на обустройство дома ушло 3 370 €. Поездки после возврата стоили 2 280 €. Аренда учтена отдельно, по 960 € в месяц."),
            "earnings":dict(title="Оклад обеспечил 83% дохода",
                body="Каждый месяц приходило по 2 700 €. В шести месяцах к окладу добавлялись гонорары. В декабре одновременно пришли оплата перевода и премия."),
            "projects":dict(title="Путеводитель принёс на 2 070 € больше, чем курс",
                body="После оплаты редактуры от перевода осталось 3 540 €. От преподавания за вычетом аренды студии осталось 1 470 €. Часов работы в выписках нет."),
            "balance":dict(title="Почему на счетах прибавилось только 6 137 €",
                body="После расходов и налогов оставалось 11 822 €. Из них 4 800 € ушли на покупку активов. Разницу в 885 € объясняют два сентябрьских списания.")
        })
    return book.data


def salary():
    book = Sample(account("a", "RUB", 62, 1224000, 1152000, 180000, 252000))
    food = [21700, 22500, 24300, 21800, 22100, 23400, 21600, 24500, 22600, 23900, 23100, 24500]
    for m, amount in enumerate(food, 1):
        book.add(m, 5, 92000, "income", "Зарплата и премия")
        book.add(m, 7, -45000, "expense", "Аренда")
        book.add(m, 10, -5000, "expense", "Транспорт")
        book.add(m, 16, -amount, "expense", "Продукты")
        book.add(m, 25, -12000, "expense", "Помощь родителям")
    book.add(8, 21, -132000, "expense", "Лечение зубов")
    book.add(12, 24, 120000, "income", "Зарплата и премия", memo="Годовая премия")
    book.story(
        "RUB",
        "Без декабрьской премии расходы за год превысили бы зарплату на 48 000 ₽",
        "За год остаток вырос на 72 000 ₽. В декабре работодатель перечислил премию 120 000 ₽ "
        "сверх обычной зарплаты 92 000 ₽.",
        "В августе на лечение зубов ушло 132 000 ₽. Остальные расходы за год составили 1 020 000 ₽.",
        "Если оставить только оклад и исключить разовую оплату лечения, за год останется 84 000 ₽.",
    )
    book.data["editorial"]["RUB"].update(lead="earnings", emphasis="48 000 ₽",
        annotation={"month":12, "text":"Декабрь · разовая премия 120 000 ₽"})
    return book.data


def family():
    book = Sample(
        account("a", "EUR", 36, 27600, 21000, 1000, 7600),
        account("b", "EUR", 36, 19200, 16800, 1000, 3400),
        account("joint", "EUR", 61, 33600, 33000, 2500, 3100),
        scope="household",
    )
    food = [720, 675, 685, 690, 710, 660, 630, 740, 710, 725, 698, 757]
    for m, amount in enumerate(food, 1):
        book.add(m, 2, 2300, "income", "Зарплата в мастерской")
        book.add(m, 3, 1600, "income", "Зарплата в школе", account="b")
        book.add(m, 31 if m == 1 else 4, -1600, "internal", pair=f"a{m}")
        book.add(2 if m == 1 else m, 1 if m == 1 else 4, 1600, "internal", account="joint", pair=f"a{m}")
        book.add(m, 5, -1200, "internal", account="b", pair=f"b{m}")
        book.add(m, 5, 1200, "internal", account="joint", pair=f"b{m}")
        book.add(m, 6, -1400, "expense", "Жильё", account="joint")
        book.add(m, 8, -500, "expense", "Детский сад", account="joint")
        book.add(m, 12, -150, "expense", "Проезд")
        book.add(m, 14, -200, "expense", "Спорт", account="b")
        book.add(m, 20, -amount, "expense", "Продукты", account="joint")
    book.add(9, 12, -1800, account="joint", parts=[
        dict(kind="expense", label="Отель", amount="-1140"),
        dict(kind="expense", label="Билеты на поезд", amount="-660"),
    ])
    book.story(
        "EUR",
        "На личных счетах семьи прибавилось 9 000 €, на общем всего 600 €",
        "За год сумма на трёх счетах выросла на 9 600 €. С двух личных счетов на общий перевели "
        "33 600 €, из которых 33 000 € ушли на семейные покупки и услуги.",
        "Перевод на 1 600 € списали 31 января и зачислили 1 февраля. Из-за этого январский итог занижен, а февральский завышен на ту же сумму.",
        "Сентябрьская поездка стоила 1 800 €. Из них 1 140 € заплатили за отель и 660 € за билеты.",
    )
    book.data["editorial"]["EUR"].update(lead="accounts", emphasis="600 €", account={"id":"joint", "label":"Общий счёт"},
        annotation={"month":1, "text":"Зачисление прошло только в феврале"})
    return book.data


def freelance():
    book = Sample(account("a", "USD", 69, 55600, 46600, 8400, 17400), scope="combined")
    # Месяц получения оплаты, гонорар и выплаты подрядчикам за этап.
    orders = [
        ("Журнал «Маяк»", "Журнальная съёмка", "Фотографы",
         [(1, 4500, 2000), (5, 4500, 2400), (8, 4500, 2200), (11, 4500, 2400)]),
        ("Выставка «Линия воды»", "Оформление выставки", "Печать стендов",
         [(3, 6000, 900), (10, 9000, 1500)]),
        ("Фотокнига «Лето в городе»", "Дизайн фотокниги", "Печать пробных тиражей",
         [(4, 4000, 900), (7, 3500, 1200), (12, 3500, 1700)]),
        ("Каталог мастерской", "Вёрстка каталога", "Ретушь",
         [(5, 2200, 450), (8, 4200, 750)]),
        ("Афиши для театра", "Дизайн афиш", "Иллюстрации",
         [(3, 1200, 160), (7, 1800, 220), (12, 1800, 220)]),
    ]
    for i, (project, source, cost, jobs) in enumerate(orders):
        for m, fee, payment in jobs:
            book.add(m, 5 + i, fee, "income", source, project=project)
            book.add(m, 12 + i, -payment, "work", cost, project=project)
    book.add(12, 18, 400, "work_refund", "Печать пробных тиражей", project="Фотокнига «Лето в городе»")
    for m in range(1, 13):
        book.add(m, 2, -300, "work", "Аренда рабочего места")
        book.add(m, 10, -1200, "expense", "Жильё")
        book.add(m, 21, -600, "expense", "Продукты и транспорт")
        if m % 3 == 0:
            book.add(m, 24, -1100, "tax", "Налог с дохода")
    book.story(
        "USD",
        "После прямых затрат выставка принесла на 3 600 $ больше, чем журнал",
        "Журнал заплатил 18 000 $, половина ушла фотографам. За оформление выставки поступило "
        "15 000 $, из них на печать стендов потратили 2 400 $. В итоге осталось 9 000 $ и 12 600 $ соответственно.",
        "В феврале, июне и сентябре оплат от заказчиков не было. Только на жильё и рабочее место в эти месяцы понадобилось 4 500 $.",
        "Аренда рабочего места стоила 3 600 $ за год. Эти расходы и налоги не распределены по заказам.",
        "В декабре типография вернула 400 $. Возврат уменьшил стоимость печати фотокниги до 3 400 $ за год.",
    )
    book.data["editorial"]["USD"].update(lead="projects", emphasis="3 600 $")
    return book.data


def debt():
    book = Sample(
        account("a", "GBP", 41, 3600, 11400, 10000, 2200),
        omissions=["Нет выписки по займу и записей о покупках за наличные."],
    )
    book.add(1, 10, 3600, "financing", memo="Выдача займа")
    for m in range(1, 13):
        book.add(m, 3, -550, "expense", "Аренда")
        book.add(m, 9, -200, "expense", "Продукты")
        book.add(m, 18, -100, "outside", memo="Снятие наличных")
        if m % 3 == 0:
            book.add(m, 26, -300, parts=[
                dict(kind="financing", amount="-225"),
                dict(kind="expense", label="Проценты по займу", amount="-75"),
            ])
    book.story(
        "GBP",
        "Единственное зачисление за год составило 3 600 £. Это был заём",
        "На счёте осталось 2 200 £ из начальных 10 000 £. По займу вернули 900 £ основного долга "
        "и заплатили 300 £ процентов. Доходов в выписке нет.",
        "За год со счёта сняли 1 200 £ наличными. Нет данных, сколько из них потратили.",
        "Чтобы узнать остаток долга на конец года, нужна отдельная выписка по займу.",
    )
    book.data["editorial"]["GBP"].update(lead="balance")
    return book.data


def fx():
    book = Sample(
        account("a", "EUR", 11, 7200, 4775, coverage=[
            ["2025-01-01", "2025-03-31"], ["2025-05-01", "2025-06-15"]]),
        account("b", "EUR", 1, 450, 0, 200, 650, coverage=[["2025-01-01", "2025-06-30"]]),
        account("yen", "JPY", 4, 96000, 71000, 0, 25000,
                coverage=[["2025-05-01", "2025-07-31"]], digits=0),
        omissions=["Выписки в евро обрываются в июне, по основному счёту нет апреля.",
                   "По счёту в иенах есть только май, июнь и июль."],
    )
    for m in (1, 2, 3, 5):
        book.add(m, 5, 1800, "income", "Оплата работы")
        book.add(m, 7, -900, "expense", "Жильё")
    book.add(3, 10, -450, "unknown")
    book.add(3, 12, 450, "unknown", account="b")
    book.add(5, 10, -600, "internal", pair="exchange")
    book.add(5, 10, 96000, "internal", account="yen", pair="exchange")
    book.add(5, 12, -45000, "expense", "Гостиница", account="yen")
    book.add(6, 8, -125, "unknown")
    book.add(6, 24, -16000, "expense", "Поезда", account="yen")
    book.add(7, 4, -10000, "outside", account="yen", memo="Снятие наличных")
    book.story(
        "EUR",
        "Два мартовских платежа по 450 € могут оказаться одним переводом",
        "10 марта с одного счёта ушло 450 €, через два дня столько же поступило на другой. "
        "Без подтверждения обе операции остались неразобранными. Их сумма равна нулю.",
        "Майские 600 € обменяли на иены. В июне ещё 125 € списали по неизвестной причине.",
        "В апреле и июне есть пробелы, за второе полугодие данных в евро нет.",
    )
    book.story(
        "JPY",
        "Из 96 000 ¥ после обмена на счёте к концу июля осталось 25 000 ¥",
        "За май, июнь и июль в выписке видны платежи за гостиницу и поезда на 61 000 ¥. "
        "Ещё 10 000 ¥ сняли наличными.",
        "Все иены поступили при обмене валюты. Сведений о заработке в иенах за другие месяцы нет.",
    )
    book.data["editorial"]["EUR"].update(lead="balance")
    book.data["editorial"]["JPY"].update(lead="balance")
    return book.data


def refunds():
    # Два месяца, нулевой итог по перелёту и возврат за пределами периода покупки.
    book = Sample(
        account("a", "CAD", 9, "4860.25", "3279.25", "950.35", "2531.35",
                coverage=[["2025-06-01", "2025-07-31"]]),
        omissions=["Есть только июнь и июль. Покупка одежды, за которую пришёл возврат, была в мае."],
    )
    for m in (6, 7):
        book.add(m, 4, 2100, "income", "Зарплата")
        book.add(m, 6, -1100, "expense", "Аренда")
    book.add(6, 15, "-300.75", "expense", "Продукты")
    book.add(6, 24, "-480.25", "expense", "Авиабилеты")
    book.add(7, 5, "480.25", "refund", "Авиабилеты")
    book.add(7, 8, 180, "refund", "Одежда", memo="Возврат за майский заказ")
    book.add(7, 16, "-298.25", "expense", "Продукты")
    return book.data


CASES = dict(home=home, salary=salary, family=family, freelance=freelance,
             debt=debt, fx=fx, refunds=refunds)


def example(case="home"):
    return CASES[case]()


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("output", type=Path, help="Новый файл JSON")
    parser.add_argument("--case", choices=CASES, default="home", help="Сценарий, по умолчанию home")
    args = parser.parse_args()
    try:
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(example(args.case), output, ensure_ascii=False, indent=2)
            output.write("\n")
    except FileExistsError:
        parser.exit(2, "Файл уже существует. Укажите новое имя.\n")
    except OSError:
        parser.exit(2, "Не удалось записать пример. Проверьте путь и права доступа.\n")


if __name__ == "__main__":
    main()
