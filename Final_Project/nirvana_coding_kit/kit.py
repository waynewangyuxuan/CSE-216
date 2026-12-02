#!/usr/bin/env python3
"""Prepare NIRVANA coder prompts, reconcile two sets of codes, and apply the study rules."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "study"))
import apply_rules
import codes
import trace

FIELDS = [field for field in codes.CODE_COLS if field != "confidence"]
SUBTYPES = {"RESTATE_OR_ELABORATE", "MORE_OUTPUTS", "QUESTION", "STYLE", "ADD_OR_REMOVE_CONTENT", "OTHER"}
NOTE_FIELDS = ["confidence", "u4_subtype", "evidence_note", "flag_field", "flag_note"]
CSV_FIELDS = ["window_id", "dataset", "session_id", "coverage", *FIELDS]
RULE_HASH = "95ca331603b27eeacc1e4c275a5adb23199238606e1832011b70370fdeb46ac1"
REFERENCE_HASH = "de6663da55fa9385a81e5b8d576fb3a337b00b2efd07721b05767f6ac65b6a5f"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, record):
    data = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    # Fully written temporary file, then an exclusive link: no overwritten or partial decisions.
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.link(tmp, path)
    except FileExistsError:
        if path.read_text(encoding="utf-8") != data:
            raise ValueError(f"Existing file differs: {path}. Use a new run to revise decisions.")
    finally:
        tmp.unlink()


def check_rules():
    for file, expected in [("apply_rules.py", RULE_HASH), ("inference_codebook.md", REFERENCE_HASH)]:
        actual = hashlib.sha256((HERE / "study" / file).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"{file} differs from the study snapshot")


def prepare(args):
    import extract_windows

    root = args.run.resolve()
    if root.exists():
        raise ValueError(f"Choose a new working directory: {root}")
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        scratch = Path(temp)
        extract_windows.XLSX = str(args.workbook.resolve())
        extract_windows.common.WORK = str(scratch)
        with contextlib.redirect_stdout(io.StringIO()):
            extract_windows.main()
        rows = [json.loads(line) for line in (scratch / "nirvana_windows.jsonl").read_text().splitlines()]
        for i, w in enumerate(rows):
            following = rows[i + 1] if i + 1 < len(rows) else {}
            w["next_request"] = following.get("request") if following.get("session_id") == w["session_id"] else None
        sessions = {}
        excluded = []
        for w in rows:
            if args.session and w["session_id"] != args.session:
                continue
            if w["coverage"] == "CX":
                excluded.append(w["window_id"])
                continue
            sessions.setdefault(w["session_id"], []).append(w)
        if not sessions:
            raise ValueError("No usable windows found for the requested selection.")
        staged = scratch / "run"
        staged.mkdir(mode=0o700)
        windows = {}
        for sid, ws in sessions.items():
            for pos, w in enumerate(ws, 1):
                wid = w["window_id"]
                part = staged / "parts" / f"{wid}.txt"
                part.parent.mkdir(parents=True, exist_ok=True)
                part.write_text(trace.render(w, pos, len(ws), trace.actions_text), encoding="utf-8")
                audit = trace.facts(w)["audit_u1_vs_u2"] if w["coverage"] == "C2" else None
                windows[wid] = {"session_id": sid, "coverage": w["coverage"], "paste_audit": audit}
        save_json(staged / "index.json", {"windows": windows, "excluded_CX": excluded})
        staged.rename(root)
    print(f"{len(windows)} usable windows in {len(sessions)} sessions; {len(excluded)} excluded CX. Index: {root/'index.json'}")


def get_window(args):
    windows = read_json(args.run / "index.json")["windows"]
    if args.window not in windows:
        raise ValueError("Window ID is absent from this run's index.")
    return windows, windows[args.window]


def prompt_text(args, windows, role):
    """Read only earlier and current parts from the same session, in original order."""
    sid = windows[args.window]["session_id"]
    blocks = []
    for w, info in windows.items():
        if info["session_id"] == sid:
            blocks.append((args.run / "parts" / f"{w}.txt").read_text())
        if w == args.window:
            break
    prompt = (HERE / "prompts" / f"{role}.md").read_text()
    book = (HERE / "prompts/behavior_codebook.md").read_text()
    return f"{prompt}\n\nTARGET WINDOW: {args.window}\n\nCODING MANUAL\n{book}\n\nTRACE DATA IN ORDER\n" + "\n".join(blocks)


def prompt(args):
    windows, _ = get_window(args)
    print(prompt_text(args, windows, "coder"))


def validate_label(path, wid, coverage):
    row = read_json(path)
    keys = {"window_id", *FIELDS, *NOTE_FIELDS}
    if not isinstance(row, dict) or set(row) != keys or row["window_id"] != wid:
        raise ValueError(f"{path}: wrong window ID or keys (see prompts/coder.md)")
    if any(not isinstance(v, str) for v in row.values()):
        raise ValueError(f"{path}: every field is a string")
    problems = trace.problems(row, "NIRVANA", coverage)
    if not row["evidence_note"].strip():
        problems.append("evidence_note is empty")
    if row["uptake"] == "U4_CHAT_ITERATE":
        if row["u4_subtype"] not in SUBTYPES:
            problems.append("a U4 subtype is required")
    elif row["u4_subtype"]:
        problems.append("u4_subtype must be empty except with U4")
    if problems:
        raise ValueError(f"{path}: " + ", ".join(problems))
    return row


def rulings_for(path, disputed):
    rulings = read_json(path)
    if not isinstance(rulings, dict) or set(rulings) != set(disputed):
        raise ValueError("Adjudicator must return exactly the disputed field names.")
    for field, item in rulings.items():
        if (not isinstance(item, dict) or set(item) != {"value", "rule", "reason"}
                or not all(isinstance(v, str) and v.strip() for v in item.values())):
            raise ValueError(f"{field}: each ruling needs a value, cited rule and reason.")
        if item["value"] != "UNSETTLED" and item["value"] not in codes.CODE_COLS[field]:
            raise ValueError(f"{field}: unknown adjudicated code")
    return rulings


def reconcile(args):
    windows, info = get_window(args)
    a, b = [validate_label(p, args.window, info["coverage"]) for p in (args.a, args.b)]
    disputed = [f for f in FIELDS if a[f] != b[f]]
    if disputed and not args.rulings:
        flip = hashlib.sha256(args.window.encode()).digest()[0] % 2
        pair = (b, a) if flip else (a, b)
        choices = {f: [coder[f] for coder in pair] for f in disputed}
        print(prompt_text(args, windows, "adjudicator"))
        print("\nDISPUTED FIELDS\n" + json.dumps(choices, indent=2))
        print("\nCODER NOTES (same order)\n" + json.dumps([r["evidence_note"] for r in pair]))
        return
    rulings = rulings_for(args.rulings, disputed) if args.rulings else {}
    merged = {f: rulings[f]["value"] if f in rulings else a[f] for f in FIELDS}
    audit = info["paste_audit"]
    if merged["uptake"] in {"U1_EDITOR_DIRECT", "U2_EDITOR_SURFACE"} and audit:
        merged["uptake"] = {"U1": "U1_EDITOR_DIRECT", "U2": "U2_EDITOR_SURFACE"}[audit]
    # Validate settled fields together. Substitute values compatible with the observed coverage
    # solely for the validity check, then preserve unresolved fields in the actual output.
    check_row = dict(merged)
    if check_row["domain"] == "UNSETTLED":
        check_row["domain"] = "ESSAY_TASK"
    if check_row["verification"] == "UNSETTLED":
        check_row["verification"] = "VX_UNOBSERVABLE" if info["coverage"] == "C0" else "V0_NONE_VISIBLE"
    if check_row["uptake"] == "UNSETTLED":
        check_row["uptake"] = "UX_NO_TRACE" if info["coverage"] == "C0" else "U6_REJECT"
    errors = [e for e in trace.problems(check_row, "NIRVANA", info["coverage"])
              if not (e.endswith(" is not a valid code") and merged[e.split()[0]] == "UNSETTLED")]
    if errors:
        raise ValueError("Inconsistent final labels: " + ", ".join(errors))
    final = {"window_id": args.window, "dataset": "NIRVANA", "session_id": info["session_id"],
             "coverage": info["coverage"], **merged}
    save_json(args.run / "decisions" / f"{args.window}.json",
              {"final": final, "rulings": rulings, "paste_audit": audit})
    print(f"Recorded {args.window}. Disputed fields: {len(disputed)}.", file=sys.stderr)


def classify(args):
    check_rules()
    if args.out.exists():
        raise ValueError(f"Choose a new output directory: {args.out}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        staged = Path(temp) / "results"
        staged.mkdir()
        if args.command == "replay":
            source = HERE / "study/saved_labels.csv"
        else:
            windows = read_json(args.run / "index.json")["windows"]
            missing = [w for w in windows if not (args.run / "decisions" / f"{w}.json").exists()]
            if missing:
                raise ValueError(f"{len(missing)} windows still need decisions, beginning with {missing[0]}.")
            source = staged / "final_labels.csv"
            with source.open("w", newline="") as f:
                writer = csv.DictWriter(f, CSV_FIELDS, lineterminator="\n")
                writer.writeheader()
                for wid in windows:
                    writer.writerow(read_json(args.run / "decisions" / f"{wid}.json")["final"])
        with contextlib.redirect_stdout(io.StringIO()):
            apply_rules.main(source, staged)
        staged.rename(args.out)
    summary = read_json(args.out / "summary.json")
    print(f"{summary['n_windows']} windows. {args.out/'window_categories.csv'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", help="Extract a supplied NIRVANA workbook into a new private working directory.")
    p.add_argument("workbook", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("--session", help="Optional session ID, e.g. e01.")
    for name in ("prompt", "reconcile"):
        p = sub.add_parser(name)
        p.add_argument("run", type=Path)
        p.add_argument("window")
        if name == "reconcile":
            p.add_argument("a", type=Path)
            p.add_argument("b", type=Path)
            p.add_argument("--rulings", type=Path)
    for name in ("classify", "replay"):
        p = sub.add_parser(name)
        if name == "classify":
            p.add_argument("run", type=Path)
        p.add_argument("out", type=Path)
    args = parser.parse_args()
    action = {"prepare": prepare, "prompt": prompt, "reconcile": reconcile, "classify": classify, "replay": classify}[args.command]
    try:
        action(args)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
