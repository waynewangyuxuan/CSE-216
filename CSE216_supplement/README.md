# Supplementary materials

Wayne Wang · CSE 216 / COGS 230 · Fall 2026

*Offloading or Surrendering? Mapping Where AI Assistance Substitutes for Thinking in Formal Long-Form Writing*

The final paper is the separate Canvas upload. This folder is the evidence for that paper. Counts below refer to the submitted manuscript.

## Where to check a result

| Question | Where to look |
| --- | --- |
| Why 528 coded windows and 106 sessions? | `Final_Project/data/REPORT.md`, `Final_Project/data/counts.json`, `Final_Project/wildchat/REPORT.md` |
| What did the coders apply? | `Final_Project/codebook/CSE216_Research_Writing_Codebook_v1.1.md` and `Final_Project/inference/CSE216_Writing_Codebook_v1.2.md` |
| Pilot rounds R1–R5 | `Final_Project/codebook/pilot_results/` (`rN_labels.csv`, `rN_agreement.json`, `rN_overlap.json`) and `Final_Project/codebook/coder_briefs/` |
| Initial sample, NIRVANA, WildChat | `Final_Project/coding/`, `Final_Project/sessions/`, `Final_Project/wildchat/`. Each has the two coders' labels, the adjudication record, the final labels, and the prompts. The full-history recode described in Analysis and Study Barriers is in `Final_Project/sessions/`. |
| Paste rates, ownership, timing, and the two editor signals | `Final_Project/analysis/results/mining.md` and `Final_Project/analysis/derived/` |
| The 30 windows the author reviewed (25/30 and 23/30) | `Final_Project/author_review/reviewed_windows.csv` |
| Sampling, extra results, and further limits | `supplement_details.pdf` in this folder |

From this folder:

```sh
sh Final_Project/analysis/scripts/run_all.sh
```

The script uses the saved labels and the numeric tables in `Final_Project/analysis/derived/`. It does not read the original chats.

## What is not in this folder

Original NIRVANA and WildChat messages are not included. The same is true of coder views that quote those messages, the private author-review form, and literature-search dumps. The files here are codes, counts, prompts, and paraphrased notes.

## AI chat logs

`ai_chat_logs/` holds one log for each use named in the paper's AI Use Statement. The Claude export is available and not yet placed here. The ChatGPT figure transcript and the ImageGen prompt are in `ai_chat_logs/openai/`. Conversations that produced the other charts and tables were not recovered after the machine was rebuilt; the plotting scripts remain under `Final_Project/`. The Cursor review is in `ai_chat_logs/cursor/00_review.pdf`.
