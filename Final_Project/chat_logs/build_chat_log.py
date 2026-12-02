"""Build a faithful, plain chat log of the final-project main session.

Reads the raw Claude Code transcript (.jsonl) and writes an HTML file that
Chrome prints to PDF. Kept: every message Wayne typed and every text reply
Claude wrote, in order, verbatim. Dropped: tool calls and tool output, system
and harness messages, and three long pasted documents (replaced by a note).

Usage: python build_chat_log.py <transcript.jsonl> <out_dir> [translations_dir]  (one HTML per day)
"""
import html
import json
import re
import sys
from datetime import datetime, timedelta, timezone

import markdown

PT = timezone(timedelta(hours=-8))  # all messages fall after Nov 1, so PST

# Long pasted documents are replaced by a note (match on their first words).
OMIT_PASTES = [
    ("要不我跟你说一下我们的这个任务",
     "My earlier conversation with ChatGPT about the project background "
     "(proposal, Milestone 1, codebook)"),
    ("这份 10/17 的 notes 很有帮助",
     "A later part of the same ChatGPT conversation"),
    ("Submission 1: Final Paper",
     "The course instructions and grading rubric for the final paper and "
     "supplementary materials"),
]
SKIP_PREFIXES = ("Base directory for this skill", "<command-", "<local-command",
                 "Caveat:", "<task-notification", "This session is being continued",
                 "<side-sessions-event>")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def text_of(content):
    if isinstance(content, str):
        return content
    if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
        return None
    return "\n".join(x.get("text", "") for x in content
                     if isinstance(x, dict) and x.get("type") == "text")


def clean_user(s):
    s = re.sub(r"<system-reminder>.*?</system-reminder>", "", s, flags=re.S)
    s = re.sub(r"<cross-session-message.*?</cross-session-message>", "", s, flags=re.S)

    def paste(m):
        body = m.group(1).strip("\n")
        for start, desc in OMIT_PASTES:
            if body.lstrip().startswith(start):
                return f"\n\n*[Pasted text omitted: {desc}, {len(body):,} characters.]*\n\n"
        quoted = "\n".join("> " + ln if ln.strip() else ">" for ln in body.split("\n"))
        return f"\n\n*[Pasted text:]*\n\n{quoted}\n\n"

    s = re.sub(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", paste, s, flags=re.S)
    s = re.sub(r"<!-- reply \d* ?-->", "", s)
    return s.strip()


def clean_claude(s):
    # session links and file links become plain text
    s = re.sub(r"\[([^\]]+)\]\((?:#local_|Final_Project/|/)[^)]*\)", r"\1", s)
    return s.strip()


BLOCK_START = re.compile(r"^(\s*[-*+] |\s*\d+\. |\|)")


def blank_before_blocks(s):
    """Markdown needs a blank line before a list or table; chat replies often omit it."""
    out = []
    for ln in s.split("\n"):
        prev = out[-1] if out else ""
        if BLOCK_START.match(ln) and prev.strip() and not BLOCK_START.match(prev) and not prev.startswith(">"):
            out.append("")
        out.append(ln)
    return "\n".join(out)


def to_html(s):
    s = EMAIL.sub("[email removed]", s)
    s = blank_before_blocks(s)
    # keep single line breaks inside Wayne's chat-style messages
    return markdown.markdown(s, extensions=["tables", "fenced_code", "nl2br", "sane_lists"])


def stamp(ts):
    t = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(PT)
    return t.strftime("%a %b %-d, %-I:%M %p")


def load(path):
    seen, turns = set(), []
    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except json.JSONDecodeError:
            continue
        if o.get("uuid") in seen or o.get("isMeta"):
            continue
        seen.add(o.get("uuid"))
        kind, msg = o.get("type"), o.get("message") or {}
        if kind not in ("user", "assistant"):
            continue
        s = text_of(msg.get("content"))
        if not s or not s.strip():
            continue
        if kind == "user":
            if s.lstrip().startswith(SKIP_PREFIXES):
                continue
            s = clean_user(s)
            if not s or s.startswith(SKIP_PREFIXES):
                continue
            turns.append(("Wayne", o["timestamp"], s))
        else:
            turns.append(("Claude", o["timestamp"], clean_claude(s)))
    return turns


CSS = """
@page { size: Letter; margin: 0.7in 0.75in 0.75in;
  @bottom-center { content: counter(page) " / " counter(pages); font: 8.5pt -apple-system, 'Helvetica Neue', sans-serif; color: #777; } }
body { font: 9.6pt/1.5 -apple-system, 'Helvetica Neue', 'PingFang SC', sans-serif; color: #111; }
h1 { font-size: 15pt; margin: 0 0 4pt; }
.meta { color: #444; font-size: 8.8pt; border-bottom: 1px solid #bbb; padding-bottom: 8pt; margin-bottom: 10pt; }
.meta p { margin: 3pt 0; }
.day { font-weight: 600; font-size: 10pt; margin: 14pt 0 4pt; padding: 3pt 0; border-bottom: 1px solid #ddd; color: #333; break-after: avoid; }
.msg { margin: 0 0 7pt; padding: 0 0 0 9pt; border-left: 2.5px solid #ccc; }
.msg.w { border-left-color: #1f4e9c; }
.who { font-size: 8.3pt; font-weight: 700; letter-spacing: .02em; color: #555; margin-bottom: 1pt; break-after: avoid; }
.msg.w .who { color: #1f4e9c; }
.who span { font-weight: 400; color: #888; margin-left: 6pt; }
.body p { margin: 2pt 0 4pt; }
.body h1, .body h2, .body h3 { font-size: 9.8pt; margin: 6pt 0 2pt; }
.body ul, .body ol { margin: 2pt 0 4pt; padding-left: 16pt; }
.body li { margin: 1pt 0; }
.body blockquote { margin: 3pt 0 4pt; padding: 1pt 0 1pt 8pt; border-left: 2px solid #ddd; color: #555; }
.body table { border-collapse: collapse; margin: 4pt 0 6pt; font-size: 8.6pt; width: auto; }
.body th, .body td { border: 1px solid #d4d4d4; padding: 2pt 5pt; vertical-align: top; text-align: left; }
.body th { background: #f3f3f3; }
.body tr { break-inside: avoid; }
code { font: 8.4pt Menlo, monospace; background: #f3f3f3; padding: 0 2px; border-radius: 2px; }
pre { background: #f5f5f5; padding: 5pt 7pt; white-space: pre-wrap; font-size: 8.2pt; }
pre code { background: none; padding: 0; }
em { color: inherit; }
.tr { margin: 3pt 0 2pt; padding: 3pt 7pt 2pt; background: #f7f8fa; border-radius: 2px; color: #333; }
.tr .lab { font-size: 7.6pt; font-weight: 700; letter-spacing: .04em; color: #888; margin-bottom: 1pt; }
"""

HEADER = """
<h1>Chat log: CSE 216 / COGS 230 final project, {day}</h1>
<div class="meta">
<p><b>What this is.</b> Part {part} of {parts} of the main conversation between me (Wayne) and Claude Code (Claude Opus 5.5) in which I planned and directed the final project. The AI agents that pulled the data, built the codebook, batch-coded the conversations and ran the analysis were started and checked from this conversation. One file per day; times are Pacific.</p>
<p><b>How it was exported.</b> Every message I typed and every text reply Claude wrote that day is included, in order and unedited. The conversation was in Chinese and English and is shown as written; under each message that contains Chinese, an English translation is printed (translated by Claude, then checked against the original). Not shown: tool calls and their output (commands, file edits, searches), automatic status messages between sessions, and long documents I pasted, each marked where it appeared. Email addresses are removed. Session links in Claude's replies appear as plain text.</p>
</div>
"""


def day_of(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(PT)


def build(turns, part, parts, en):
    d = day_of(turns[0][2])
    out = [HEADER.format(day=d.strftime("%A, %B %-d, %Y"), part=part, parts=parts)]
    for i, who, ts, s in turns:
        cls = "w" if who == "Wayne" else "c"
        tr = ""
        if i in en:
            tr = f'<div class="tr"><div class="lab">ENGLISH TRANSLATION</div><div class="body">{to_html(en[i])}</div></div>'
        out.append(f'<div class="msg {cls}"><div class="who">{who.upper()}<span>{stamp(ts)}</span></div>'
                   f'<div class="body">{to_html(s)}</div>{tr}</div>')
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>Claude chat log {d:%Y-%m-%d}</title>"
            f"<style>{CSS}</style></head><body>{''.join(out)}</body></html>")


if __name__ == "__main__":
    # Usage: python build_chat_log.py <transcript.jsonl> <out_dir> [translations_dir]
    import glob
    import os
    turns = [(i, *t) for i, t in enumerate(load(sys.argv[1]))]
    en = {}
    if len(sys.argv) > 3:
        for f in sorted(glob.glob(os.path.join(sys.argv[3], "out_*.json"))):
            en.update({x["id"]: x["en"] for x in json.load(open(f, encoding="utf-8"))})
    days = {}
    for t in turns:
        days.setdefault(day_of(t[2]).strftime("%Y-%m-%d"), []).append(t)
    os.makedirs(sys.argv[2], exist_ok=True)
    for i, (d, ts) in enumerate(sorted(days.items()), 1):
        path = os.path.join(sys.argv[2], f"{d}_claude_main_session.html")
        open(path, "w", encoding="utf-8").write(build(ts, i, len(days), en))
        print(path, len(ts), "messages,", sum(1 for t in ts if t[1] == "Wayne"), "translated:", sum(1 for t in ts if t[0] in en), "from Wayne")
