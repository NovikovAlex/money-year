#!/usr/bin/env python3
"""Локальный импорт одной выписки. Формат карты см. в references/import.md."""

import argparse
import csv
import json
import re
import sys
import warnings
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path


class Problem(Exception):
    """Сообщение без значений из выписки и путей к файлам."""


def check(condition, message):
    if not condition:
        raise Problem(message)


def unique_keys(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "В карте повторяется ключ JSON")
    return obj


def text(value):
    return "" if value is None else str(value).strip()


def statuses(values):
    check(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
          "Список статусов должен содержать строки")
    return {v.strip().casefold() for v in values}


def read_map(path, excel):
    try:
        m = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    except (ValueError, OSError):
        raise Problem("Не удалось прочитать карту JSON в UTF-8") from None
    fields = {"source", "account", "currency", "columns", "date_format", "decimal",
              "thousands", "header_row", "posted_only", "posted", "skip", "invert"}
    fields.update({"sheet"} if excel else {"encoding", "delimiter"})
    check(isinstance(m, dict) and m.keys() <= fields, "Неверная карта или лишний параметр для формата")
    for key in ("source", "account"):
        check(isinstance(m.get(key), str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", m[key]),
              f"Задайте короткий латинский псевдоним {key}")
    check(isinstance(m.get("currency"), str) and re.fullmatch(r"[A-Z]{3}", m["currency"]),
          "Задайте валюту счёта currency из трёх заглавных букв")
    cols = m.get("columns")
    allowed = {"date", "amount", "debit", "credit", "currency", "memo", "bank_id", "status"}
    check(isinstance(cols, dict) and "date" in cols and cols.keys() <= allowed,
          "Проверьте columns и обязательную колонку date")
    check(all(isinstance(v, str) and v.strip() == v and v for v in cols.values())
          and len(set(cols.values())) == len(cols), "Нужны разные непустые имена колонок без крайних пробелов")
    check(cols.keys() & {"amount", "debit", "credit"} in ({"amount"}, {"debit", "credit"}),
          "Задайте amount либо пару debit и credit")
    check(isinstance(m.get("invert", False), bool) and ("invert" not in m or "amount" in cols),
          "Параметр invert допустим только для amount и принимает true или false")
    if "status" in cols:
        check("posted_only" not in m, "Уберите posted_only при наличии статуса")
        m["posted"] = statuses(m.get("posted"))
        m["skip"] = statuses(m.get("skip", []))
        check(m["posted"] and m["posted"].isdisjoint(m["skip"]), "Проверьте списки posted и skip")
    else:
        check(m.get("posted_only") is True and "posted" not in m and "skip" not in m,
              "Укажите колонку status или подтвердите posted_only для выписки только с проводками")
    fmt = m.get("date_format")
    check(isinstance(fmt, str) and all(fmt.count(s) == 1 for s in ("%Y", "%m", "%d")) and "%%" not in fmt,
          "Для date_format нужны год %Y, месяц %m и день %d")
    check(m.get("decimal") in (".", ","), "Задайте decimal точкой или запятой")
    group = m.get("thousands")
    check(group in (None, " ", ".", ",", "'") and group != m["decimal"], "Проверьте thousands и decimal")
    row = m.setdefault("header_row", 1)
    check(type(row) is int and row > 0, "header_row должен быть целым положительным числом")
    if excel:
        check(isinstance(m.get("sheet"), str) and m["sheet"], "Укажите точное имя листа sheet")
    else:
        check(isinstance(m.get("encoding", "utf-8-sig"), str), "Проверьте encoding")
        check(m.get("delimiter", ",") in (",", ";", "\t", "|"), "Проверьте delimiter")
    return m


def csv_rows(path, m):
    delimiter = m.get("delimiter", "\t" if path.suffix.lower() == ".tsv" else ",")
    with path.open(encoding=m.get("encoding", "utf-8-sig"), newline="") as stream:
        offset = m["header_row"] - 1
        for _ in range(offset):
            check(stream.readline(), "Нет строки заголовков")
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        while True:
            line = offset + reader.line_num + 1
            try:
                row = next(reader, None)
            except csv.Error:
                raise Problem(f"Строка {line}. Проверьте кавычки и структуру CSV") from None
            if row is None:
                break
            check(not any("\x00" in v for v in row), f"Строка {line}. Проверьте кодировку")
            yield line, row


def excel_rows(path, m):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise Problem("Для XLSX нужен openpyxl. Можно выгрузить CSV") from None
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        check(m["sheet"] in book.sheetnames, "Лист sheet не найден")
        sheet = book[m["sheet"]]
        sheet.reset_dimensions()
        start = m["header_row"]
        for line, cells in enumerate(sheet.iter_rows(min_row=start), start):
            check(not any(c.data_type in ("f", "e") for c in cells),
                  f"Строка {line}. В XLSX есть формула или ошибка, нужна выгрузка значений")
            yield line, [c.value for c in cells]
    finally:
        book.close()


def money(value, m, field):
    problem = f"Проверьте число в {field} и разделители"
    if type(value) in (float, int):
        number = Decimal(str(value))
    else:
        s = text(value).replace("\u2212", "-").replace("\xa0", " ").replace("\u202f", " ")
        if s.startswith("(") and s.endswith(")") and s[1:2].isdigit():
            s = "-" + s[1:-1]
        group = m.get("thousands")
        integer = r"[0-9]+"
        if group:
            integer = rf"(?:{integer}|[0-9]{{1,3}}(?:{re.escape(group)}[0-9]{{3}})+)"
        sep = m["decimal"]
        check(re.fullmatch(rf"[+-]?{integer}(?:{re.escape(sep)}[0-9]+)?", s), problem)
        if group:
            s = s.replace(group, "")
        number = Decimal(s.replace(sep, "."))
    check(number.is_finite(), problem)
    return number


def signed_amount(row, m):
    if "amount" in row:
        number = money(row["amount"], m, "amount")
        if m.get("invert"):
            number = number.copy_negate()
    else:
        debit, credit = (money(row[k], m, k) if text(row[k]) else Decimal(0)
                         for k in ("debit", "credit"))
        check(debit >= 0 and credit >= 0 and not (debit and credit),
              "В debit и credit допустима одна положительная сумма")
        number = debit.copy_negate() if debit else credit
    check(number, "Нулевая сумма или нет движения. Проверьте тип строки")
    return format(number, "f")


def posting_date(value, fmt):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.isoformat()
    try:
        return datetime.strptime(text(value), fmt).date().isoformat()
    except (ValueError, OverflowError, TypeError, IndexError, re.error):
        raise Problem("Проверьте дату проводки и date_format") from None


def convert(row, line, m):
    if "status" in row:
        status = text(row["status"]).casefold()
        if status in m["skip"]:
            return None
        check(status in m["posted"], "Статус отсутствует в posted и skip")
    if "currency" in row:
        check(text(row["currency"]).upper() == m["currency"], "Валюта суммы не совпадает с валютой счёта")
    ref = f"{m['source']}:{line}"
    memo = text(row.get("memo")).replace("\r\n", "\n").replace("\r", "\n")
    result = {"id": ref, "ref": ref, "account": m["account"], "currency": m["currency"],
              "date": posting_date(row["date"], m["date_format"]),
              "amount": signed_amount(row, m), "kind": "unknown", "memo": memo}
    if text(row.get("bank_id")):
        check(isinstance(row["bank_id"], str), "В XLSX нужен текстовый bank_id без потери цифр")
        result["bank_id"] = text(row["bank_id"])
    return result


def normalize(rows, m, excel):
    _, header = next(rows, (None, []))
    header = [text(v).lstrip("\ufeff") for v in header]
    check(any(header), "Не найдены заголовки таблицы")
    indexes = {}
    for key, name in m["columns"].items():
        check(header.count(name) == 1, f"Колонка {key} не найдена или повторяется. Проверьте карту и формат")
        indexes[key] = header.index(name)
    results, skipped = [], 0
    for line, values in rows:
        if not any(text(v) for v in values):
            continue
        try:
            if excel:
                values.extend([None] * (len(header) - len(values)))
                check(not any(text(v) for v in values[len(header):]), "Данные за границей заголовков")
            else:
                check(len(values) == len(header), "Число полей отличается от заголовка")
            record = convert({key: values[i] for key, i in indexes.items()}, line, m)
        except Problem as exc:
            raise Problem(f"Строка {line}. {exc}") from None
        if record is None:
            skipped += 1
        else:
            results.append(record)
    check(results, "Нет проведённых операций. Проверьте источник и статусы")
    return results, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("statement", type=Path, help="Один CSV, TSV или XLSX")
    parser.add_argument("--map", type=Path, required=True, help="Карта полей JSON")
    parser.add_argument("--out", type=Path, required=True, help="Новый приватный JSON")
    args = parser.parse_args()
    suffix = args.statement.suffix.lower()
    check(suffix in (".csv", ".tsv", ".xlsx"), "Поддерживаются CSV, TSV и XLSX")
    excel = suffix == ".xlsx"
    m = read_map(args.map, excel)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rows = (excel_rows if excel else csv_rows)(args.statement, m)
        try:
            records, skipped = normalize(rows, m, excel)
        finally:
            rows.close()
    data = (json.dumps(records, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        with args.out.open("xb") as output:
            output.write(data)
    except FileExistsError:
        raise Problem("Выходной файл существует. Задайте другое имя") from None
    print(f"Проводок {len(records)}, исключено по статусу {skipped}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if not stream.isatty():
            stream.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as exc:
        if isinstance(exc, Problem):
            message = str(exc)
        elif isinstance(exc, (UnicodeError, LookupError)):
            message = "Проверьте кодировку и формат выписки"
        elif isinstance(exc, OSError):
            message = "Ошибка чтения или записи. Проверьте файлы, права и свободное место"
        else:
            message = "Импорт не удался. Проверьте целостность файла и формат карты"
        sys.exit("Ошибка. " + message)
