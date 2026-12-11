#!/usr/bin/env python3
"""Generate docs/HYPOTHESES.md -- the register of what has been tested and what has not.

The map (docs/LP2-KNOWN-MAP.md) is narrative and ordered by topic; the ledger
(analysis/map-ledger.jsonl) is the machine-readable truth. Neither answers the question a
worker actually asks at the start of a session: *is this idea already dead, and if not what
would kill it?* This script answers exactly that, from the ledger, so the register can never
drift from it -- `map_ledger.py check` already guards the evidence pins.

Buckets, in the order someone should read them:

  ОТКРЫТО          epistemic open      -- alive, with the named way to decide it
  ПРОВЕРЕНО        established          -- we measured it here; the number is given
  ЗАКРЫТО (граница) bounded             -- closed, and the bound says how far
  ОПРОВЕРГНУТО     superseded           -- was in circulation, later refuted or replaced
  НЕ ПРОВЕРЕНО     unverified           -- in circulation here and never audited

Usage: python3 analysis/hypothesis_register.py [--out docs/HYPOTHESES.md]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

BUCKETS = [
    ("open", "ОТКРЫТО — гипотезы, которые ещё живы",
     "Каждая строка — то, что не закрыто, и чем это решается. Это рабочая очередь."),
    ("established", "ПРОВЕРЕНО — измерено здесь, число указано",
     "Не пересказ: у каждого пункта есть артефакт, и `check` следит, что он не изменился "
     "после того, как утверждение записали."),
    ("bounded", "ЗАКРЫТО С ГРАНИЦЕЙ — опровергнуто, но только в указанных пределах",
     "Граница — часть утверждения. Расширять её — новая работа, а не пересказ."),
    ("superseded", "ОПРОВЕРГНУТО — было в обороте, потом снято",
     "Оставлено намеренно: чтобы формулировка не вернулась в оборот второй раз."),
    ("unverified", "НЕ ПРОВЕРЕНО — в обороте, но здесь не аудировано",
     "Ни подтверждать, ни повторять, пока не проверено: это самая дешёвая работа в проекте."),
]


def load():
    rows = []
    for line in open(LEDGER, encoding="utf-8"):
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def cell(text, limit=None):
    t = " ".join(str(text or "").split())
    t = t.replace("|", "/")
    if limit and len(t) > limit:
        t = t[: limit - 1].rstrip() + "…"
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(LP, "docs", "HYPOTHESES.md"))
    ap.add_argument("--width", type=int, default=320)
    args = ap.parse_args()

    rows = load()
    claims = [r for r in rows if r.get("kind") == "claim"]
    exps = [r for r in rows if r.get("kind") == "experiment"]
    by = collections.defaultdict(list)
    for r in claims:
        by[r.get("epistemic", "unverified")].append(r)

    out = []
    out.append("# Реестр гипотез — что проверено, а что нет")
    out.append("")
    out.append("_Сгенерировано `analysis/hypothesis_register.py` %s из "
               "`analysis/map-ledger.jsonl`. Не редактировать руками: правьте реестр "
               "командой `map_ledger.py claim|experiment`, потом пересоберите._"
               % time.strftime("%Y-%m-%d"))
    out.append("")
    out.append("Карта (`LP2-KNOWN-MAP.md`) рассказывает по темам, реестр "
               "(`map-ledger.jsonl`) хранит истину, а этот файл отвечает на вопрос, с "
               "которого начинается рабочий день: **эта идея уже мертва, и если нет — чем "
               "её убить?**")
    out.append("")
    out.append("| раздел | записей |")
    out.append("|---|---:|")
    for key, title, _desc in BUCKETS:
        out.append("| %s | %d |" % (title.split(" — ")[0], len(by.get(key, []))))
    out.append("| экспериментов всего | %d |" % len(exps))
    out.append("| **всего записей** | **%d** |" % len(rows))
    out.append("")

    for key, title, desc in BUCKETS:
        items = sorted(by.get(key, []), key=lambda r: r.get("id", ""))
        out.append("## %s" % title)
        out.append("")
        out.append(desc)
        out.append("")
        if not items:
            out.append("_пусто._")
            out.append("")
            continue
        out.append("| id | утверждение | детали, число, граница | пин |")
        out.append("|---|---|---|---|")
        for r in items:
            ev = r.get("evidence") or []
            pin = "—"
            if ev:
                src = ev[0].get("source") or ""
                pin = "`%s`" % os.path.basename(str(src)) if src else "есть"
            out.append("| `%s` | %s | %s | %s |"
                       % (r.get("id"), cell(r.get("text"), 200),
                          cell(r.get("detail"), args.width), pin))
        out.append("")

    # experiments, as the audit trail of how the above were decided
    out.append("## Эксперименты — чем именно решалось")
    out.append("")
    out.append("| id | вопрос | вердикт | артефакт |")
    out.append("|---|---|---|---|")
    for e in sorted(exps, key=lambda r: r.get("id", "")):
        out.append("| `%s` | %s | %s | `%s` |"
                   % (e.get("id"), cell(e.get("question"), 150),
                      e.get("verdict", ""), e.get("artifact", "")))
    out.append("")

    text = "\n".join(out) + "\n"
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("wrote %s: %d claims, %d experiments, %d bytes"
          % (os.path.relpath(args.out, LP), len(claims), len(exps), len(text)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
