---
name: nirvana-writing-coding
description: Code a NIRVANA writing exchange from its workbook trace and apply the study's fixed inference rules. Includes coder and adjudicator prompts, the coding manual and scripts.
---

# Code a NIRVANA writing exchange

Use this kit to trace one writing request from the writer's preceding draft through the AI reply and the next observable action. Two independent coders label visible behavior. An adjudicator settles disputed fields when the manual supports a decision. A fixed script then assigns a category, a strength and the rule that fired. The category describes evidence in the interaction. A writer can still weigh a claim silently.

## Inspect the original study results

From this directory, run the following with Python 3 (standard library only).

```sh
python3 kit.py replay /tmp/nirvana-replay
```

Open `window_categories.csv` in the new output directory. For each of the 347 NIRVANA windows it gives the window ID, coverage, rule, category and strength. `session_measures.json` groups the windows into 71 writing sessions. `summary.json` gives the counts. Replay uses the saved behavior labels and checks the published inference script and manual against the study freeze. [Rule definitions and alternative readings](study/inference_codebook.md)

## Code a supplied workbook

1. Install `openpyxl==3.1.5` in the Python environment used for `prepare`. Supply the released NIRVANA workbook with its **Essay Data** and **Participants** sheets. Store all generated prompts, responses and work directories privately. They can contain student prose. Program commands operate locally. Choose a model environment appropriate for the dataset before sending it a prompt.
2. Prepare one session or the full workbook. The following example selects session e01. Omit `--session e01` to prepare all sessions. The output directory must be new.

   ```sh
   umask 077
   python3 kit.py prepare /path/to/dataset.xlsx /tmp/nirvana-work --session e01
   python3 kit.py prompt /tmp/nirvana-work NIRVANA-e01-t01 > /tmp/nirvana-work/window-prompt.txt
   ```

   See `index.json` in the work directory for IDs and coverage. The extractor pairs each request with its reply after removing duplicated log events. It supplies prior parts of the same session, the editor at the request, the request and reply, and the editor actions and next request, when available. Each target prompt stops before any later reply. The index lists unusable CX windows separately.

3. Send the complete prompt to each of two independent coder sessions. Give each only its prompt. Keep the inference rules, saved labels and other coder's answers outside their view. Save each JSON answer in a separate file. Preserve the model names, dates and settings for your run, and record the raw responses locally. Process windows in order, saving each response before opening the next window. [Coder prompt](prompts/coder.md) · [Coding manual](prompts/behavior_codebook.md)

4. Compare the two answers.

   ```sh
   python3 kit.py reconcile /tmp/nirvana-work NIRVANA-e01-t01 coder_a.json coder_b.json > /tmp/nirvana-work/adjudication.txt
   ```

   For matching behavioral fields the command records the decision immediately and leaves the redirected file empty. Where fields differ, send the contents of `adjudication.txt` to a third independent adjudicator. Record the returned JSON as `rulings.json`, then run:

   ```sh
   python3 kit.py reconcile /tmp/nirvana-work NIRVANA-e01-t01 coder_a.json coder_b.json --rulings rulings.json
   ```

   The command validates the vocabulary and coverage, retains disagreements that cannot be settled, and applies the study's text-survival check to distinguish direct from surface-edited pastes. Saved decisions contain the chosen codes and the adjudicator's rationale. Evidence notes and rulings should paraphrase the source. [Adjudicator prompt](prompts/adjudicator.md)

5. After all usable windows in the prepared session or workbook have decisions, run:

   ```sh
   python3 kit.py classify /tmp/nirvana-work /tmp/nirvana-fresh-results
   ```

   The output includes `final_labels.csv` plus the same three inference files as replay. Historical annotation combined two phases, including 52 windows that retained earlier labels from a shorter history. Fresh coding uses the full visible history for every selected window. Model choices, judgments and results can differ between runs.

## Try the workflow with one invented example

From the kit directory, run:

```sh
python3 example/smoke_test.py
```

This creates a temporary workbook, builds a coder prompt, reconciles two deliberately different sample answers using an adjudicator's ruling, and verifies that the agreed observations yield R09, surrender-leaning, strong. The sample answers are hand-constructed fixtures. No model call, participant record or account is needed.

## Source files

The kit includes the study's behavior manual, the full inference manual and the frozen rule script. The workbook extractor follows `data/scripts/01_nirvana_windows.py`; its summary also accepts a session with no editing latencies. Rendering, label checks and the text-survival check use functions from the study's `data/scripts/05_build_outputs.py`, `codebook/scripts/views.py`, `coding/scripts/build_views.py`, `sessions/scripts/build_parts.py`, `coding/scripts/check_labels.py` and `codebook/scripts/overlap.py`. The portable coder and adjudicator prompts adapt the study briefs in `sessions/` to accept JSON responses without access to the original research checkout. The saved-label table carries numeric IDs and behavioral codes from `sessions/results/final_labels_nirvana.csv`.
