"""Study functions for rendering NIRVANA parts, measuring overlap and checking labels. See SKILL.md for source paths."""


import ast
import re
import textwrap
import common
import codes


WRAP = 200
K = 30
EDIT_TOL = 5


VIEW_KEYS = ["window_id", "dataset", "coverage", "turn_order", "prior_turns", "editor_before_request", "request", "response", "next_actions_text"]


def wrap(text):
    out = []
    for line in (text or "").split("\n"):
        out.extend(textwrap.wrap(line, WRAP, break_long_words=True, break_on_hyphens=False, replace_whitespace=False, drop_whitespace=False) or [""])
    return "\n".join(out)


def editor_text(w):
    """NIRVANA stores the editor as the repr of a list of lines."""
    raw = w.get("editor_before_request")
    if raw is None:
        return None
    try:
        v = ast.literal_eval(raw)
        return "\n".join(str(x) for x in v) if isinstance(v, list) else str(v)
    except (ValueError, SyntaxError):
        return str(raw)


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def actions_text(w):
    """Readable transcript of the trace: adjacent typing/deleting merged, log artifacts cleaned. windows.jsonl stays raw."""
    if w["dataset"] == "WildChat":
        return "NEXT USER TURN: " + w["next_request"] if w["next_request"] is not None else "(no later turn)"
    lines, buf = [], None
    t0, last_copy, repeats = w["response_time"], None, []
    for op in w["next_actions"]:
        kind = op["op_type"]
        if kind in ("i", "d") and op["op_loc"] == "editor":
            last_copy = None
            if buf and buf[0] == kind:
                buf[2] += common.clean_log_text(op["add"] if kind == "i" else op["delete"])
            else:
                if buf:
                    lines.append(f'{buf[1]:.0f}s after response, editor {"typed" if buf[0] == "i" else "deleted"}: {buf[2]}')
                buf = [kind, op["time"] - t0, common.clean_log_text(op["add"] if kind == "i" else op["delete"])]
            continue
        if buf:
            lines.append(f'{buf[1]:.0f}s after response, editor {"typed" if buf[0] == "i" else "deleted"}: {buf[2]}')
            buf = None
        if kind in ("o", "l"):
            continue
        cl = common.clean_log_text
        detail = {"p": f'pasted: {cl(op["add"]) or cl(op["selected_text"])}', "y": f'copied: {op["selected_text"]}', "x": f'cut: {cl(op["delete"])}',
                  "z": "undo", "r": "dragged text", "d_i": f'replaced "{cl(op["delete"])}" with "{cl(op["add"])}"'}.get(kind, kind)
        if kind == "y" and last_copy == op["selected_text"]:
            repeats[-1] += 1  # repeated identical copy events would swamp the cell
            lines[-1] = re.sub(r" copied(?: x\d+)?:", f" copied x{repeats[-1]}:", lines[-1], count=1)
            continue
        last_copy = op["selected_text"] if kind == "y" else None
        repeats.append(1)
        lines.append(f'{op["time"] - t0:.0f}s after response, {op["op_loc"]} {detail}')
    if buf:
        lines.append(f'{buf[1]:.0f}s after response, editor {"typed" if buf[0] == "i" else "deleted"}: {buf[2]}')
    if w.get("next_request") is not None:
        lines.append("NEXT REQUEST TO AI: " + w["next_request"])
    # Ops whose log cell holds no text would otherwise read as lost data.
    lines = [x for x in lines if not re.search(r"editor (typed|deleted): $", x)]
    return "\n".join(lines) if lines else "(no later action recorded)"


def render(w, k, n, at):
    v = {"window_id": w["window_id"], "dataset": w["dataset"], "coverage": w["coverage"], "turn_order": w["turn_order"], "prior_turns": [],
         "editor_before_request": editor_text(w), "request": w["request"], "response": w["response"], "next_actions_text": at(w)}
    assert set(v) == set(VIEW_KEYS)
    s = w["session_id"]
    p = [f"WINDOW {v['window_id']}", f"dataset: {v['dataset']}", f"coverage: {v['coverage']}", f"turn_order: {v['turn_order']}",
         f"session: {s}, part {k} of {n}", "",
         "--- EDITOR JUST BEFORE THIS REQUEST ---", wrap(v["editor_before_request"]) or "(empty)", "",
         "--- REQUEST ---", wrap(v["request"]), "", "--- AI RESPONSE ---", wrap(v["response"]), "",
         "--- WHAT HAPPENED NEXT ---", wrap(v["next_actions_text"]), "", f"=== END OF WINDOW {v['window_id']} (session {s}, part {k} of {n}) ==="]
    return "\n".join(p) + "\n"


def clean(v):
    v = v or ""
    if "\t{'t':" in v:
        v = v.split("\t", 1)[0]
    if v.endswith("'"):
        v = v[:-1]
        if v.endswith("\\"):
            v = v[:-1]
    return v.replace("\\n", "\n").replace("\\t", "\t").replace("\\'", "'")


def matched(text, source):
    """Number of chars of text inside a K-run also present in source."""
    text, source = norm(text), norm(source)
    if len(text) < K or len(source) < K:
        return 0, len(text)
    grams = {source[i:i + K] for i in range(len(source) - K + 1)}
    cov = [False] * len(text)
    for i in range(len(text) - K + 1):
        if text[i:i + K] in grams:
            for j in range(i, i + K):
                cov[j] = True
    return sum(cov), len(text)


def editor_after(w):
    raw = w.get("editor_after_next_actions") or ""
    try:
        v = ast.literal_eval(raw)
        return "\n".join(str(x) for x in v) if isinstance(v, list) else str(v)
    except (ValueError, SyntaxError):
        return raw


def facts(w, earlier_responses=""):
    ops = [o for o in w["next_actions"] if o["op_loc"] == "editor"]
    pastes = [o for o in ops if o["op_type"] == "p"]
    paste_text = " ".join(clean(o["add"]) or clean(o["selected_text"]) for o in pastes)
    typed_text = "".join(clean(o["add"]) for o in ops if o["op_type"] in ("i", "d_i"))
    deleted = sum(len(clean(o["delete"])) for o in ops if o["op_type"] in ("d", "x", "d_i"))
    pm, pl = matched(paste_text, w["response"])
    if not pm and 0 < len(norm(paste_text)) < K and norm(paste_text) in norm(w["response"]):  # short paste, under the run length
        pm = pl
    tm, tl = matched(typed_text, w["response"])
    def is_match(o):
        t = clean(o["add"]) or clean(o["selected_text"])
        return matched(t, w["response"])[0] or (0 < len(norm(t)) < K and norm(t) in norm(w["response"]))
    first = next((n for n, o in enumerate(ops) if o["op_type"] == "p" and is_match(o)), None)
    after_t = after_d = 0
    if first is not None:
        for o in ops[first + 1:]:
            if o["op_type"] in ("i", "d_i"):
                after_t += len(clean(o["add"]))
            if o["op_type"] in ("d", "x", "d_i"):
                after_d += len(clean(o["delete"]))
    retained = None
    if pm:
        after = norm(editor_after(w))
        pieces = [clean(o["add"]) or clean(o["selected_text"]) for o in pastes]
        matched_text = " ".join(p for p in pieces if matched(p, w["response"])[0] or (0 < len(norm(p)) < K and norm(p) in norm(w["response"])))
        kept, tot = matched(matched_text, after)
        if tot < K:  # too short for the run test
            kept = tot if norm(matched_text) in after else 0
        retained = round(kept / max(1, tot), 3)
    if pm:
        cls = "PASTE_MATCH_UNEDITED" if after_t + after_d <= EDIT_TOL else "PASTE_MATCH_THEN_EDITS"
    elif tm:
        cls = "TYPED_MATCH"
    elif pl or tl >= K:
        cls = "ADDED_TEXT_NO_MATCH"
    elif tl or deleted:
        cls = "SMALL_EDITS_ONLY"
    else:
        cls = "NO_EDITOR_TEXT"
    return {"class": cls, "paste_chars": pl, "paste_matched": pm, "typed_chars": tl, "typed_matched": tm, "deleted_chars": deleted,
            "typed_after_paste": after_t, "deleted_after_paste": after_d,
            "share_paste_retained": retained, "audit_u1_vs_u2": ("U1" if (retained or 0) >= 0.995 else "U2") if pm else None, "share_response_pasted": round(pm / max(1, len(norm(w["response"]))), 2)}


def problems(r, ds, cov):
    """Rule problems of one label row. Shared with the final-label check."""
    out = []
    for k, vals in codes.CODE_COLS.items():
        if k in r and r[k] not in vals:
            out.append(f"{k} is not a valid code")
    if cov == "C0" and (r["verification"] != "VX_UNOBSERVABLE" or r["uptake"] != "UX_NO_TRACE"):
        out.append("C0 needs VX and UX")
    if cov != "C0" and r["verification"] == "VX_UNOBSERVABLE":
        out.append("VX is C0 only")
    if cov == "C1" and r["uptake"][:2] in ("U1", "U2", "U3", "U7"):
        out.append("C1 never takes U1, U2, U3, U7")
    if r["uptake"].startswith("U8") and not r["verification"].startswith("V0"):
        out.append("U8 needs V0")
    if ds == "NIRVANA" and r["prior_own_work"] == "UNOBSERVABLE":
        out.append("UNOBSERVABLE is for chat-only data")
    if ds == "WildChat" and r["prior_own_work"] == "NONE_VISIBLE":
        out.append("NONE_VISIBLE is NIRVANA only")
    if ds == "NIRVANA" and r["domain"] != "ESSAY_TASK":
        out.append("NIRVANA domain is ESSAY_TASK")
    return out
