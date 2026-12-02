# Author review of 30 writing exchanges

This review asks which final behavioral labels the author endorses and whether the inferred category follows from the recorded exchange. It is one author's label-visible review. Independent model-to-model agreement remains a separate measure.

## Completed review, November 27, 2026

The author returned a table of ratings and notes for all 30 sampled exchanges. The [reviewed windows](reviewed_windows.csv) preserve the two ratings, disputed fields, and original category and rule for each case. The final column contains English paraphrases of the author's Chinese notes prepared with AI assistance. It records the reviewer's reading of the exchange. The study's analysis uses the original codes and rules.

| Judgment | Fully agree | Partly agree | Disagree | Insufficient evidence |
| --- | ---: | ---: | ---: | ---: |
| Behavioral codes for the window | 25 | 5 | 0 | 0 |
| Category inferred from the codes | 23 | 4 | 3 | 0 |

Two chat-only writers moved to a new request without showing whether they used the reply. The author fully endorsed both behavioral descriptions and partly endorsed both surrender-leaning classifications. The three disputed categories concern selective use of an introduction and two indeterminate outcomes triggered by an unsettled field. All three are identified in the review sheet.

## Reviewing

Open `private/Review_30_Windows.html` in a browser. Read the request, response, next action and any prior context needed to judge content origin. Rate the behavioral labels and the rule-based category separately as **agree, partly agree, disagree, or insufficient evidence**. For a disputed behavioral label, mark the relevant fields. For a partial endorsement or disagreement on either question, record the reason in your own words. Confirm each reviewed item; editing a confirmed answer returns it to draft.

Use the JSON export to back up or return the review, including partial progress. The form also attempts to save in the local browser. The JSON contains IDs and the reviewer's entries. Keep raw passages out of the notes if those notes will be shared. The HTML contains actual research records and belongs in the ignored `private/` directory.

## Sample

The sampling frame is the 498 windows in the 106 sessions used for the primary session analysis. The 30 earlier WildChat windows used in coding alone are outside that frame. The quotas below deliberately give coverage to rare categories and both datasets. The observed endorsement proportions describe this diagnostic sample.

| Dataset | Offloading | Augmenting | Neutral-mechanical | Indeterminate | Surrender-leaning, request only | Surrender-leaning, behavioral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NIRVANA | 4 | 4 | 4 | 4 | 2 | 2 |
| WildChat | 2 | 1 | 2 | 2 | 2 | 1 |

Each window comes from a different session. The generator processes strata with fewer source sessions first and ranks candidates by a fixed SHA-256 key within each stratum. It selects cases before opening their text. The private form shows the original context available for retained early NIRVANA labels and the full preceding parts for the other cases, along with the adjudicated behavioral codes and the rule used to assign a category.

## Building and reporting

- Build the private packet from the local study data with `python3 Final_Project/author_review/review.py`.
- From the project directory or extracted evidence archive, run `python3 author_review/review.py --summarize author_review/reviewed_windows.csv` to check the window IDs, original classifications, rating counts and disputed fields against the sample. In the course checkout, run this command from `Final_Project/`. The same command accepts a browser JSON export as its input.
