# Offloading or Surrendering? Research evidence

Wayne Wang · CSE 216 / COGS 230 · Fall 2026

Open [Supplementary Details](paper/supplement_details.pdf) for the sampling procedure, coding protocol, additional figures, sensitivity checks and study barriers. This draft archive contains the research evidence for a secondary analysis of two existing datasets. The recovered AI conversation PDFs are in `CSE216_supplement/ai_chat_logs/`.

## Checking the paper's findings

The [NIRVANA coding kit](nirvana_coding_kit/SKILL.md) includes the coding and adjudication prompts, scripts and a worked example. Use it to prepare a window from the NIRVANA workbook or replay the saved classifications. The [author-review protocol](author_review/README.md) documents selection of the 30 windows. The [completed review sheet](author_review/reviewed_windows.csv) contains both author judgments for each window and English paraphrases of the notes. For the history of the study plan, see the [project brief](BRIEF.md) and the [Milestone 2 report](report/M2_report.pdf).

| Question | Where to look |
| --- | --- |
| Why are there 528 coded windows and 106 sessions? | The [input flags](analysis/results/inputs/flags.csv) identify the 347 NIRVANA windows and 151 WildChat windows in the session analysis, plus 30 earlier WildChat windows used for coding only. See the [WildChat sampling report](wildchat/REPORT.md) for the 35 selected conversations. |
| What evidence did the coders use? | The [behavior codebook](codebook/CSE216_Research_Writing_Codebook_v1.1.md) defines five questions. The [inference rules](inference/CSE216_Writing_Codebook_v1.2.md) map the resulting codes to categories. The [window labels and rule assignments](analysis/results/v12_final/window_categories.csv) identify which rule fired for each exchange. Window IDs connect these files. |
| How often did coders agree? | The [calibration report](coding/REPORT.md), [NIRVANA agreement table](sessions/results/tables.md) and [WildChat agreement table](wildchat/results/agreement_tables_wildchat.md) give agreement by field. These agreement figures compare AI coders. The separate author review reports endorsement counts on its own 30-window sample. |
| **§4.1** How often did writers paste? Did they report owning the essay? | Sections 5 and 8 of the [analysis tables](analysis/results/mining.md) give the paste rates and correlations. The [session outcomes](analysis/results/mining/outcome_sessions.csv) connect category shares to essay composition and self-reported ownership. The [worked examples](report/narratives.md) describe sessions e41 and e24. |
| **§4.2** How did sessions differ when the author already had a draft? | Sections 3 and 5 of the analysis tables report the next-window comparison and prior work visible at the first request. Section 10 reports the comparison restricted to sessions where the presence of a draft changed. |
| **§4.3** What happened between the reply and the next request? | Sections 5, 7 and 10 of the analysis tables compare typing and timing, including the comparison holding typing under 50 characters. The [NIRVANA editor measures](analysis/derived/timing_nirvana.csv) give the numeric observations for each window. |
| **§4.4** What did the two proposed feedback signals flag? | Sections 9 and 10 of the analysis tables give the individual and combined signals. The two signals together fired on 140 of the 347 NIRVANA windows. Recall was 63.3% of windows labeled surrender-leaning. Precision was 55.9% among flagged windows labeled surrender-leaning or support. |
| How were papers found and how did the analysis change? | The [search protocol](lit/protocol.md), [search log](lit/search_log.csv), [screening prompt](lit/scripts/screening_prompt.md), and [source register](lit/papers.csv) record the literature work. The [freeze record](inference/FROZEN.md), [codebook decisions](codebook/decisions.tsv), and [checks on the findings](analysis/SKEPTIC_T.md) document changes and challenges during the research. |

## Reproducing the results

From the extracted archive root, run `sh analysis/scripts/run_all.sh` with Python and the packages in [analysis/requirements.txt](analysis/requirements.txt). The scripts use the saved labels, the frozen rules and numeric editor and essay measures. The raw conversations and essay texts stay with the source datasets. The window-level labels support inspection of behavioral classifications. The ownership ratings were collected after the writing task and apply to whole essays.
