"""Build a private fact sheet from a checked ledger. Python 3.10+, no network."""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
import report


def gross():
    return {"in": 0, "out": 0}


def project_totals(values):
    return {"revenue": values["income"], "direct": -values["work"],
            "direct_recorded": "work" in values,
            "after_direct": values["income"] + values["work"]}


def single_peak(values):
    best = max(values.values())
    leaders = [m for m, v in values.items() if v == best]
    return leaders[0] if best > 0 and len(leaders) == 1 else None


def peak_details(personal, categories):
    """Peak minus the mean of all other complete months, including quiet ones."""
    m = single_peak(personal)
    den = len(personal) - 1
    if m is None or den < 2:
        return None
    others = sum(personal.values()) - personal[m]
    delta = personal[m] * den - others
    contributions = []
    for label, amounts in categories.items():
        num = (den + 1) * amounts[m] - sum(amounts.values())
        if num > 0:
            contributions.append({"label": label, "delta_num": num})
    leaders = sorted(contributions, key=lambda x: (-x["delta_num"], x["label"]))[:3]
    return {"month": m, "personal": personal[m], "den": den, "other_mean_num": others,
            "delta_num": delta, "drivers": leaders,
            "rest_num": delta - sum(x["delta_num"] for x in leaders)}


def compare(monthly, categories, sources):
    if not monthly:
        return None
    incomes = {m: a["income"] for m, a in monthly.items()}
    personal = {m: -a["expense"] for m, a in monthly.items()}
    available = {m: a["income"] + a["work"] + a["tax"] for m, a in monthly.items()}
    after = {m: available[m] - personal[m] for m in monthly}
    shortfalls = [{"month": m, "available": available[m], "personal": personal[m],
                   "gap": -after[m]} for m in monthly if after[m] < 0]
    ordered = sorted(personal.values())
    n = len(ordered)
    middle = ordered[(n-1)//2:n//2+1]
    total, balance = sum(incomes.values()), sum(after.values())
    scenario = None
    m = single_peak(incomes)
    if m is not None and n >= 2:
        # Two distinct operations: omit the month entirely or remove just its income.
        scenario = {"month": m, "income": incomes[m], "after": after[m],
                    "income_without_month": total - incomes[m],
                    "after_without_month": balance - after[m],
                    "after_without_income_only": balance - incomes[m]}
    return {"income": total, "after": balance, "shortfalls": shortfalls,
            "personal_median": {"num": sum(middle), "den": len(middle)},
            "peak": peak_details(personal, categories),
            "source_count": len(sources),
            "shares_valid": total > 0 and all(v >= 0 for v in sources.values()),
            "top_sources": [{"label": k, "income": v} for k, v in sources.most_common(3)],
            "income_peak": scenario}


def day_concentration(daily, strict, year):
    """Match feature.js: rank calendar days by personal purchases before refunds."""
    order = []
    for month, day, status, confirmed, estimated, *_ in daily:
        if status != "ok":
            return None
        amount = confirmed + (0 if strict else estimated)
        if amount > 0:
            order.append((amount, month + 1, day))
    if not order:
        return None
    # The earlier date wins ties. Stop at the first day reaching each target.
    order.sort(key=lambda x: (-x[0], x[1], x[2]))
    total = sum(v for v, _, _ in order)
    thresholds = {}
    amount = count = 0
    for share in (25, 50, 75, 90):
        while amount * 100 < total * share:
            amount += order[count][0]
            count += 1
        thresholds[str(share)] = {"days": count, "amount": amount}
    return {"active_days": len(order), "gross": total, "thresholds": thresholds,
            "top_days": [{"date": f"{year}-{m:02}-{d:02}", "amount": v}
                         for v, m, d in order[:10]]}


def view(panel, months, strict, year):
    totals, sources = Counter(), Counter()
    monthly = {m: Counter() for m in months}
    categories, projects = defaultdict(Counter), defaultdict(Counter)
    other = defaultdict(gross)
    for i, kind, label, project, estimated, positive, value in panel["cells"]:
        m = i + 1
        if strict and estimated:
            kind = "unknown"
        totals[kind] += value
        if kind in {"income", "work"}:
            projects[project][kind] += value
        if kind not in {"income", "work", "expense", "tax"}:
            other[kind]["in" if positive else "out"] += abs(value)
        if m in monthly:
            monthly[m][kind] += value
            if kind == "expense":
                categories[label][m] -= value
            elif kind == "income":
                sources[label] += value

    after = sum(totals[k] for k in ("income", "work", "expense", "tax"))
    other_net = sum(t["in"] - t["out"] for t in other.values())
    report.need(after + other_net == panel["net"], "Не сходится итог по выпискам")
    other.setdefault("unknown", gross())
    period = {"income": totals["income"], "work": -totals["work"], "tax": -totals["tax"],
              "personal": -totals["expense"], "after": after, "other": dict(other),
              "other_net": other_net, "net": panel["net"]}
    unassigned = projects.pop("", Counter())
    return {"period": period, "full": compare(monthly, categories, sources),
            "day_concentration": day_concentration(panel["daily"], strict, year),
            "projects": [{"project": k, **project_totals(v)} for k, v in sorted(projects.items())],
            "unassigned": project_totals(unassigned)}


def build(ledger):
    data, audit = report.check(ledger)
    report.need(not data["suspects"], "Сначала проверьте возможные повторы через report.py --audit")
    panels = []
    for panel in data["panels"]:
        months = [m for m, status in enumerate(panel["months"], 1) if status == "ok"]
        estimated = gross()
        for *_, flag, positive, value in panel["cells"]:
            if flag:
                estimated["in" if positive else "out"] += abs(value)
        summary = {k: panel[k] for k in ("currency", "digits", "months", "verified", "positions")
                   if k in panel}
        summary.update(full_months=months, estimated=estimated,
                       with_estimates=view(panel, months, False, data["year"]),
                       without_estimates=view(panel, months, True, data["year"]))
        panels.append(summary)
    return {"year": data["year"], "scope": data["scope"], "demo": data["demo"],
            "has_omissions": bool(data["omissions"]),
            "transfer_candidates": len(audit["possible_transfers"]),
            "pair_limits": dict(Counter(x["reason"] for x in audit["limits"])),
            "panels": panels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        ledger = json.loads(args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=report.unique_keys)
        content = json.dumps(build(ledger), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        with args.out.open("x", encoding="utf-8") as f:
            f.write(content + "\n")
    except report.Invalid as exc:
        parser.exit(2, "Проверка остановлена. " + str(exc) + "\n")
    except FileExistsError:
        parser.exit(2, "Укажите новый файл для результата.\n")
    except json.JSONDecodeError as exc:
        parser.exit(2, f"Ошибка JSON, строка {exc.lineno}, столбец {exc.colno}\n")
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.exit(2, "Проверьте входные данные и доступность файлов. " + type(exc).__name__ + "\n")


if __name__ == "__main__":
    main()
