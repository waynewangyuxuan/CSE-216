"""Build the private author-review packet or summarize a human-completed export."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
FP = HERE.parent
PRIVATE = HERE / "private"
SEED = "cse216-author-review-2026-11-27"
FIELDS = ("operation", "function", "object", "decision", "verification", "uptake", "prior_own_work")
RATINGS = ("agree", "partly", "disagree", "insufficient")
QUOTAS = {
    "NIRVANA": {"OFFLOADING": 4, "AUGMENTING": 4, "NEUTRAL_MECHANICAL": 4, "INDETERMINATE": 4, "request": 2, "behavior": 2},
    "WildChat": {"OFFLOADING": 2, "AUGMENTING": 1, "NEUTRAL_MECHANICAL": 2, "INDETERMINATE": 2, "request": 2, "behavior": 1},
}


def read_rows(path):
    with (FP / path).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sample():
    pools = defaultdict(list)
    for row in read_rows("analysis/results/v12_final/window_categories.csv"):
        if row["dataset"] not in QUOTAS:
            continue
        group = row["category"]
        if group == "SURRENDER_LEANING":
            group = "request" if row["rule"] == "R16" else "behavior"
        pools[(row["dataset"], group)].append(row)
    # Reserve sessions for the sparsest strata first. Selection precedes reading any trace.
    assert sum(map(len, pools.values())) == 498
    selected, seen = [], set()
    rank = lambda r: hashlib.sha256((SEED + ":" + r["window_id"]).encode()).digest()
    for (source, group), rows in sorted(pools.items(), key=lambda x: (len({r["session_id"] for r in x[1]}), x[0])):
        needed = QUOTAS[source][group]
        for row in sorted(rows, key=rank):
            session = (source, row["session_id"])
            if session in seen:
                continue
            selected.append(row)
            seen.add(session)
            needed -= 1
            if not needed:
                break
        if needed:
            raise ValueError(f"Insufficient distinct sessions for {source} {group}")
    assert len(selected) == len(seen) == 30
    return sorted(selected, key=rank)


def identity(rows):
    return "author-review-" + hashlib.sha256("\n".join(r["window_id"] for r in rows).encode()).hexdigest()[:16]


def parse_part(path):
    """Read the existing masked coder view without interpolating the source text into markup."""
    content = path.read_text()
    body, marker, _ = content.rpartition("\n=== END OF WINDOW ")
    if not marker:
        raise ValueError(f"Missing end marker in {path}")
    next_mark = "\n--- WHAT HAPPENED NEXT ---\n"
    response_mark = "\n--- AI RESPONSE ---\n"
    req_mark = "\n--- REQUEST (writer) ---\n" if "\n--- REQUEST (writer) ---\n" in body else "\n--- REQUEST ---\n"
    before, req = body.split(req_mark, 1)
    request, after = req.split(response_mark, 1)
    response, nxt = after.split(next_mark, 1)
    return {"before": before.partition("\n--- EDITOR JUST BEFORE THIS REQUEST ---\n")[2].strip(), "request": request.strip(), "response": response.strip(), "next": nxt.strip()}


def evidence(row, label, index):
    sid, wid = row["session_id"], row["window_id"]
    if row["dataset"] == "NIRVANA":
        ids = index["sessions"][sid]
        parts = [FP / "sessions/blind/parts" / sid / (i + ".txt") for i in ids[:ids.index(wid) + 1]]
        if label.get("source") == "bet4_kept":
            # Restore the exact shorter prior-turn context used for this retained label.
            path = FP / "coding/blind/views" / (wid + ".txt")
            item = parse_part(path)
            prefix = path.read_text().split("\n--- EDITOR JUST BEFORE THIS REQUEST ---\n", 1)[0]
            previous = prefix.partition("\n--- EARLIER TURN ")
            item["history"] = "--- EARLIER TURN " + previous[2] if previous[1] else ""
            return item
    else:
        current = int(row["order"])
        parts = [FP / "wildchat/blind/views" / sid / f"part_{i:02}.txt" for i in range(1, current + 1)]
    item = parse_part(parts[-1])
    item["history"] = "\n\n".join(p.read_text().strip() for p in parts[:-1])
    return item


def inline_json(data):
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build(rows):
    codes = {}
    for rel in ("sessions/results/final_labels_nirvana.csv", "wildchat/results/final_labels_wildchat.csv"):
        codes.update((r["window_id"], r) for r in read_rows(rel))
    codebook = (FP / "codebook/CSE216_Research_Writing_Codebook_v1.1.md").read_text()
    meanings = {}
    for code, meaning in re.findall(r"^\| `([A-Z0-9_]+)` \| ([^|]+) \|", codebook, re.M):
        meanings.setdefault(code, meaning.replace("**", "").replace("`", "").strip())
    rules = {}
    for line in (FP / "inference/CSE216_Writing_Codebook_v1.2.md").read_text().splitlines():
        if re.match(r"^\| R\d\d \|", line):
            rule, pattern, _, _, _, alt = (p.strip() for p in line.strip("|").split("|"))
            rules[rule] = {"pattern": pattern.replace("`", ""), "alternative": alt.replace("`", "")}
    index = json.loads((FP / "sessions/blind/index.json").read_text())
    cases = []
    for row in rows:
        wid = row["window_id"]
        label = codes[wid]
        item = {key: row[key] for key in ("window_id", "dataset", "coverage", "category", "strength", "rule")}
        item["labels"] = {f: label[f] for f in FIELDS}
        item["trace"] = evidence(row, label, index)
        cases.append(item)
    data = {"id": identity(rows), "cases": cases, "meanings": meanings, "rules": rules}
    template = (HERE / "template.html").read_text()
    assert template.count("__REVIEW_PAYLOAD__") == 1
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    output = PRIVATE / "Review_30_Windows.html"
    output.write_text(template.replace("__REVIEW_PAYLOAD__", inline_json(data)))
    output.chmod(0o600)
    print(f"{len(rows)} windows, {len({r['session_id'] for r in rows})} sessions. Open {output}")


def complete(a):
    if not a.get("confirmed") or any(a.get(k) not in RATINGS for k in ("codes", "category")):
        return False
    needs_fields = a["codes"] in ("partly", "disagree")
    needs_note = needs_fields or a["category"] in ("partly", "disagree")
    return (not needs_fields or bool(a.get("fields"))) and (not needs_note or bool(a.get("note", "").strip()))


def summarize(path, rows):
    if path.suffix.lower() == ".csv":
        expected = {r["window_id"]: r for r in rows}
        answers = {}
        with path.open(newline="", encoding="utf-8") as f:
            for record in csv.DictReader(f):
                wid = record["window_id"]
                if wid not in expected or wid in answers:
                    raise ValueError(f"Unknown or duplicate reviewed window: {wid}")
                original = expected[wid]
                for column, key in (("dataset", "dataset"), ("coverage", "coverage"), ("rule", "rule"), ("original_category", "category")):
                    if record[column] != original[key]:
                        raise ValueError(f"{column} differs from the study record for {wid}")
                answers[wid] = {"confirmed": True, "codes": record["behavior_judgment"],
                                "category": record["category_judgment"], "fields": record["flagged_field"].split(),
                                "note": record["review_note_en"]}
    else:
        export = json.loads(path.read_text())
        if export.get("packet") != identity(rows):
            raise ValueError("Export belongs to a different sample.")
        answers = export["answers"]
    ids = {r["window_id"] for r in rows}
    if not isinstance(answers, dict) or not set(answers) <= ids:
        raise ValueError("Unrecognized review responses.")
    reviewed = []
    for wid, a in answers.items():
        if not isinstance(a, dict) or not isinstance(a.get("confirmed"), bool):
            raise ValueError("Invalid review record.")
        if not isinstance(a.get("fields"), list) or not set(a["fields"]) <= set(FIELDS):
            raise ValueError("Invalid disputed fields.")
        if a.get("codes") not in ("", *RATINGS) or a.get("category") not in ("", *RATINGS) or not isinstance(a.get("note"), str):
            raise ValueError("Invalid rating or note.")
        if a["confirmed"] and not complete(a):
            raise ValueError(f"Incomplete confirmed record: {wid}")
        if complete(a):
            reviewed.append(a)
    print(f"Confirmed by the reviewer: {len(reviewed)}/{len(rows)} windows.")
    for k, title in (("codes", "Behavioral codes"), ("category", "Inferred category")):
        counts = Counter(a[k] for a in reviewed)
        print(title + ": " + ", ".join(f"{v} {counts[v]}" for v in RATINGS) + f" (denominator {len(reviewed)}).")
    issues = Counter(f for a in reviewed for f in a["fields"])
    print("Codes the reviewer flagged: " + ", ".join(f"{f} {issues[f]}" for f in FIELDS))
    print("One author's label-visible review of a deliberately balanced sample. Report these counts for the reviewed windows only.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--summarize", type=Path, metavar="REVIEW_FILE", help="Read a browser JSON export or the submitted review CSV.")
    args = cli.parse_args()
    rows = sample()
    if args.summarize:
        summarize(args.summarize, rows)
    else:
        build(rows)
