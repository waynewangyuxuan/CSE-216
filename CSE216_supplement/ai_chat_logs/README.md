# AI chat logs

These three logs match the AI Use Statement.

| Folder | System | What the log should show |
| --- | --- | --- |
| `claude/` | Claude Code | Understanding the datasets, annotating interactions, and mining them, and entering the experimental results into the manuscript: the main conversation in which I planned the work, directed the agents that ran the codebook pilots, the coding, the adjudication and the analysis, and reviewed their results. One PDF per day, `2026-11-06_claude_main_session.pdf` to `2026-11-23_claude_main_session.pdf` (6 files). The prompts the coder and adjudicator agents received are the `coder_brief.md` and `adjudicator_brief.md` files in `Final_Project/coding/`, `Final_Project/sessions/` and `Final_Project/wildchat/`; the analysis scripts are in `Final_Project/analysis/scripts/`. |
| `openai/` | OpenAI | `CSE216_Figure_Design_Chat_Excerpt.pdf` is the ChatGPT transcript for the figure design, with Chinese and an English translation beside it. It also records light edits that check the prose against the results and the data. The ImageGen prompt is `worked_manuscripts.prompt.pdf`. Chats for the other charts and tables were not recovered after the machine was rebuilt; `Final_Project/analysis/scripts/` and `Final_Project/paper/scripts/make_figures.py` are the remaining record of that work. |
| `cursor/` | Cursor (Grok 4.7) | The review of the manuscript against the course requirements, including the revision of the AI Use Statement. The log is `00_review.pdf`. |

Each log is exported by the system that produced it. Tool calls and other lengthy operational detail are removed. The remaining record still shows how that system was used. Where a turn or a prompt is in Chinese, an English translation is printed beside or directly under the original.

The Claude Code conversation is in `claude/`, one PDF per day. The ChatGPT figure transcript is in `openai/CSE216_Figure_Design_Chat_Excerpt.pdf`. The Cursor review is in `cursor/00_review.pdf`. The other chart and table conversations were not recovered.
