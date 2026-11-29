# LLM_USAGE.md

Required by the course brief (PDF §6): *"Record each significant use in `LLM_USAGE.md`: the tool, what you
asked, and how you used or changed the answer."*

This log is also the evidence for the brief's harder rule: *"You must be able to explain every line of your
submission. Work you cannot explain in the Q&A is treated as not your own."* An entry here is a promise that the
named member can defend that output — not a permission slip.

**What counts as significant.** Any use that produced text, code, a number or a decision that ended up in the
repository, in an issue, or in the analysis. Questions about syntax or error messages are not logged
individually; anything that shaped the project is.

**Reverse-chronological.** New entries at the top. Each entry names its owner so the two members' work does not
blur. **Two owners:** an entry is written by the member who directed the work, and the format below is
self-contained, so the second owner adds entries without editing anyone else's.

**Per-member numbering.** Entries are numbered independently by each member (D-003…D-011 for Dat,
K-001…K-005 for Khoi) so the two numbering sequences never collide. Within each member's block, entries
are reverse-chronological (newest first). Cross-references use the owner prefix (e.g. Entry D-006,
Entry K-004).

## Entry D-011 — 2026-11-29 — Q3: charging density vs adoption, and owning the verdict flip (PR #48)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** (a) Implement Q3 in `notebooks/02_analysis.ipynb`: does charging density predict EV adoption
once country and year effects are absorbed? (b) Respond to Khoi's blocking review on the wild cluster
bootstrap. (c) Apply the post-approval wording and structure fixes. Work spanned 2026-11-25 (initial
implementation) → 2026-11-29 (post-approval fix).

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Q3 section, `cafaf2a` (2026-11-25) | PR #48, initial | 6 countries, 90 country-years → 64 after a 1-year lag. PanelOLS with country + year FE; outcome `EV sales share` (cars); regressor lagged charging points per 1,000 population; control log GDP per capita. Lag coef 21.5129, clustered SE 3.5654, 95% CI [14.3226, 28.7032], p < 0.0001. Percentile-of-refits wild bootstrap (Rademacher, 2,000 reps, 0 failures) CI [15.2544, 27.7714]. Lead coef 13.0513, clustered p = 0.0001. Verdict per ADR-006 D.5: "Không xác định". |
| Studentized bootstrap + lead bootstrap, `9aac020` (2026-11-28) | PR #48, review fix | Studentized bootstrap-t (t_crit 2.7398) CI [11.7443, 31.2814] — wider than the clustered CI, as it should be with six clusters. Lead bootstrap p = 0.1870 using restricted residuals under H₀ (Cameron–Gelbach–Miller), alongside clustered p = 0.0001. Verdict flips to "Có đóng góp" because ADR-006 D.9 pre-registers the bootstrap. |
| Post-approval fixes, `1bad449` (2026-11-29) | PR #48, re-review fix | Cell 18 now states that the two p-values disagree instead of implying agreement. Cell 21 moves the between-R² above the verdict, replaces "conservative" with "neither method is reliable at six clusters; the fragility is the honest headline", and adds the pre-registration gap (D.9 mandates the bootstrap for SEs; D.4/D.5 do not specify the lead's inference). The leftover mid-sentence fragment is removed. |
| Cache validation + verdict correction, `d07d9ca` (2026-11-29) | PR #48, review fix | `_cache_covers_years()` validates 2010-2024 for both GDP and pop before using the cache; refetch if incomplete. Re-run with correctly sourced controls: lag coef 21.5670, clustered CI [14.8538, 28.2802], bootstrap-t CI [12.1221, 31.0119], lead coef 13.2213, clustered p = 0.0000, bootstrap p = 0.0290. Verdict returns to "Không xác định" (lead significant under both methods). Cell 18/21 prose derived from computed values (no hard-coded labels). R² label fixed (model 0.6217 / within 0.7571 / between -24.5156). Percentile note corrected. Sample line clarified (90/70/64). |

**Where the AI was wrong, and what caught it.**

1. **The first "wild cluster bootstrap" was a percentile-of-refits bootstrap, and it was narrower than the
   clustered CI** (width 12.52 vs 14.38; SD 2.97 vs SE 3.57). With six clusters a wild cluster bootstrap
   should widen the interval, not narrow it; percentile-of-refits under-covers. Khoi's blocking review caught
   it and asked for a studentized bootstrap-t. Lesson: ADR-006 D.9 names an estimator, not just a resampling
   scheme — check that the interval can widen before calling it the pre-registered method.
2. **The lead test used only the clustered p-value** while the lag used the bootstrap. The one number the
   verdict hinged on was the one not bootstrapped. Same review. Lesson: apply the pre-registered inference to
   every coefficient the decision rule touches, not just the headline one.
3. **The verdict flip was first presented as agreement.** Cell 18 said "clustered p = 0.0001 also
   significant", which reads as corroboration when the two methods disagree by three orders of magnitude;
   "conservative" mislabelled the bootstrap, and the negative between-R² sat below the verdict. Khoi's
   post-approval review caught all three. Lesson: when two estimators disagree, the notebook must say so in
   the same sentence as the verdict.
4. **The R² label was wrong.** Cells 15 and 21 printed `res_main.rsquared` (0.6199) under the label
   "R-squared (Within)"; linearmodels' within R² is `rsquared_within` (0.7571), and 0.6199 is the model R².
   The PR body inherited the mislabel. Caught during the pre-submission log audit by reading the attribute
   definitions, after both reviews had passed; corrected in `d07d9ca`. Lesson: a label is a
   claim — verify the attribute name against the library's definition, not against the number's plausibility.
5. **The "Có đóng góp" verdict was based on stale World Bank data.** The cache (`world_bank_q1.json`)
   only had 2024 population (not 2010-2024), so `charging_density = points / pop_2024` for all years and
   `log_gdp` was back-filled from 2018. The lead wild-cluster p was 0.1870 (not significant) with stale
   data but 0.0290 (significant) with correct data, flipping the verdict back to "Không xác định".
   Khoi's review caught it (BLOCKER 1). This is the same class of bug as #41 item 10 (WB fetch not
   pinned): a cache short-circuit without coverage validation is a silent data bug. Lesson: always
   validate that a cached series covers the required year range before using it — a short-circuit
   that skips validation is worse than no cache at all.

**Verification performed.** 64 observations, 6 clusters, 2,000 bootstrap reps with 0 failures; studentized
CI [12.1221, 31.0119] is wider than clustered [14.8538, 28.2802] and excludes 0; lead bootstrap p = 0.0290 vs
clustered 0.0000 (both significant); R² model 0.6217, within 0.7571, between −24.5156, overall −0.6530;
robustness window 2014–2024 (coef 21.4028, CI [13.8174, 28.9883], n = 57); cache validated (GDP + pop
2010-2024); notebook re-executed end-to-end on the `min_ds` kernel, Q1 cells untouched,
`nbformat.validate` clean.

**What the AI did not do.** No raw data was modified; ADR-006 was not edited to fit the result; the verdict
follows the pre-registered rule on correctly sourced controls (lead significant under both methods →
"Không xác định"), not a preference; Q3b (US tax-credit event study) was not implemented;
nothing was merged.

---

## Entry D-010 — 2026-11-29 — Independent review of six open PRs (#43, #44, #45, #46, #47, #49)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** Review Khoi's six open PRs — Q2 (#43), Q4 (#44), repo structure (#45), README (#46), proposal
(#47), slides (#49) — by recomputing the numbers from the merged CSVs or the diff rather than reading stored
outputs, checking every brief §3/§4 claim, and posting APPROVE or CHANGES_REQUESTED. Work spanned
2026-11-27 → 2026-11-29.

**Produced and how it was used.**

| PR | Review | What was checked |
| --- | --- | --- |
| #43 Q2 | APPROVED 2026-11-27 | 78 observations = 54 train / 24 test; 6 countries × (9 + 4); train origins 2011–2019 → targets 2012–2020; test origins 2020–2023 → targets 2021–2024; 16 charger NaN in train, 0 in test; 5 models; verdict NOT MET (bar 6.2423 pp, best 9.2175 pp); CV–test rank reversal (hist_gb CV 1.3053, test 13.6825; Ridge test 9.52); D4 gain +0.3021 pp for Ridge and +0.008 pp for HGB; error monotone from 1.2 pp (targets < 5 pp) to 30.7 pp (targets > 30 pp); charger permutation importance −0.0058. The `OriginFolds` correction was verified: it splits on unique origin years and `check_folds` asserts strict separation. |
| #45 repo structure | APPROVED 2026-11-27 | Output hashes unchanged (`D742524F…` / `7F8A6885…`); `git mv` for `prepare_data.py` → `src/` and `environment.yml`; ADR-003 D.1 now names `data/raw/`; `conda activate min_ds-env` matches `name:` in the yml; atomic write leaves no `.tmp` on injected failure; `python -O` still fails closed; `ruff check` clean. |
| #46 README | APPROVED 2026-11-27 | Brief §4 checklist complete; EDGAR is open (CC BY 4.0) and only IEA is gated; "48 entities" corrected to 62 sales share / 48 stock share; key-findings table states the computed result, the pre-registered threshold and the verdict. |
| #47 proposal | APPROVED 2026-11-27, re-approved 2026-11-29 | Brief §4 checklist complete; re-derived 0.6245 / 24.7 = 2.53% ("a fortieth"), bar 6.2423 pp, dummy gain 0.3021 pp; §6 "What did not go to plan" and §8 scope/future work verified; PDF 4 pages with the regeneration command in the header. The first review was dismissed when the PR was rebased onto `main`; re-approved after confirming the head content was unchanged. |
| #49 slides | APPROVED with notes 2026-11-28 | 19 pages (14 presented + 5 appendix), 720 × 405 pt = 16:9; Vietnamese names render; headline numbers ρ −0.5714, 7.2423, 21.513, 0.4204, 16.17 present; `figures.py` ruff-clean and asserts pass; slide 4 spine; Q1/Q2/Q4/appendix structure verified. Flagged Q3 staleness: F3 and appendix A3 used the percentile CI [15.2544, 27.7714] and lead p = 0.0001. Superseded by Entry D-011: the cache fix (commit d07d9ca) moved the lead bootstrap p to 0.0290 and the verdict back to "Khong xac dinh" (undetermined), which matches the deck's existing wording. No slide change needed. |
| #44 Q4 | APPROVED 2026-11-29 | 2024 band 0.4204 / 0.6245 / 0.8647 Mt = 0.109 / 0.161 / 0.223%; joint envelope 0.3174 / 0.6078 / 0.9196 Mt = 0.082 / 0.157 / 0.238%; counterfactual 16.17–33.26 Mt = 4.18–8.59%; "2.6% of potential" = 0.6245 / 24.7 = 2.53%; ADR-008 D.4 factors labelled data vs assumption; road = 100% explicit ceiling; base-rate critique (17.0% vs 9.4% sales, 4.6% vs 2.6% stock in 2024; ~22:1 fleet ratio → ~12× more electric bikes); intensity 1.81× vs 1.60×. |

**Where the AI was wrong, and what caught it.**

1. **The #49 review first treated Q3 as merely "stale numbers".** The deck's F3 and appendix A3 needed the
   new CI and p-value, but its decision-table row also still marked "significant → undetermined"; the
   bootstrap made the lead non-significant and the verdict "contributes". Re-reading ADR-006 D.9 and #48's
   cell 18 caught it. Lesson: a stale number can hide a flipped decision, not just an outdated figure —
   re-derive the decision, not only the statistic.
2. **The first #47 approval was posted against `khoi/4-readme` as the base.** When the PR was rebased onto
   `main`, GitHub dismissed the review. Re-approval was safe only because the head content was unchanged;
   recording the reviewed head SHA at review time would have made that check explicit rather than assumed.
   Lesson: a review is attached to a commit, not a PR number.

**Verification performed.** Every number in the six PR bodies was recomputed from the merged CSVs, the
notebook diff, or the GitHub API; no stored notebook output was trusted. Brief §4 coverage was checked item
by item for #46/#47; brief §3 ML requirements for #43; ADR-008 D.4 factor labels for #44; figure/caption
consistency for #49. No code or prose in Khoi's PRs was modified.

**What the AI did not do.** No merge was performed; no review item was invented — each is traceable to a line
in the PR, a recomputation, or a brief requirement; no changes were made to Khoi's PR branches or to the ADRs
he owns.

---

## Entry D-009 — 2026-11-27 — Q1: transport share vs adoption pace (PR #40)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** Implement Q1 end-to-end in `notebooks/02_analysis.ipynb`: is a country's transport share of CO₂
associated with the pace of EV adoption? Work spanned 2026-11-24 (implementation) → 2026-11-27 (merge).

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Q1 section, `4f50bb6` (2026-11-24) | PR #40, merged 2026-11-27 | Setup, load/audit (61 emissions rows, 496 EV rows), EDGAR transport and sector shares (8 countries, sparse-table aware, no zero-fill), IEA adoption pace 2018→2024 (7 countries, Singapore excluded by design), World Bank controls (GDP 2018/2024, population 2024, income group; API, cached, access 2026-11-24, CC BY 4.0). Three-source merge audit: 8 → 7, `edgar_set − iea_set == {"Singapore"}`, `merged_set == iea_set`. |
| Primary result | Notebook cells 7–9 | Spearman ρ = −0.5714 (n = 7); exact permutation p = 0.2000 (5,040 reps; asymptotic 0.1802 shown alongside); bootstrap 95% CI [−1.0000, 0.3725] (10,000 resamples). Pre-registered rule \|ρ\| ≥ 0.7857 and CI excludes 0 → **NOT MET**. |
| Income control | Notebook cell 9 | OLS `pace_pp ~ transport_share + log_gdp_2018`: transport coef −0.4615, 95% CI [−1.6224, 0.6994], p = 0.3317; income-group subgroups high n = 4 vs upper-middle n = 3, descriptive only. |
| Robustness | Notebook cells 11–12 | EDGAR 2024 ρ = −0.5714 (bit-identical; see mistake 1); 2&3 wheelers ρ = −0.7500, CI [−1.0000, 0.0590]; 2015→2024 window n = 6. |
| Plots and interpretation | Notebook cells 10, 13 | Scatter with country labels, OLS fit at mean `log_gdp_2018`, 95% CI; adoption-pace bar chart with China highlighted. Null reported as a null, "not evidence of no relationship", no causal language. |

**Where the AI was wrong, and what caught it.**

1. **The EDGAR-2024 robustness check cannot, by construction, change the answer.** Spearman sees only ranks;
   the year swap moves transport shares (NZ 52.73 → 50.18; max shift 2.55 pp) but preserves the ranking, so ρ
   is bit-identical at −0.5714. The notebook presented this as D6 robustness without saying it is
   rank-invariant. Khoi's review caught it and requested a leave-one-out jackknife. Deferred to follow-up #41
   rather than silently dropped. Lesson: a robustness check whose only moving part cannot move the statistic
   is not a robustness check.
2. **The two bootstrap implementations disagreed on NaN handling.** Cell 8 appended every resample; the
   `spearman_with_ci` helper in cell 11 guarded with `if np.isnan(r)`;
   `warnings.filterwarnings("ignore", category=ConstantInputWarning)` would have made a constant-input
   resample silent and poisoned `np.percentile`. It did not happen in this run, but the guard was
   inconsistent. Caught by Khoi's review; deferred to #41. Lesson: guard every resample path the same way, and
   do not let a warning filter hide the only signal.
3. **The robustness path bypassed the data contract.** `edgar_transport_share` read the raw `.xlsx` directly —
   no NaN gate, no sector-coverage check, no input-hash verification — so the alternative was less validated
   than the primary. Khoi's review caught it; deferred to #41. Lesson: a robustness path must clear the same
   gates as the primary, or it is measuring a different dataset.

**Verification performed.** All numbers recomputed from the merged CSVs; row counts 61 / 496; merge sets
checked; threshold 0.7857 is the exact α = 0.05 critical value at n = 7 (SPECIFICATION §5's 0,786 is the
rounded display, flagged to Khoi); Germany +17.0000 pp and Vietnam +16.9984 pp differ by 0.0016 pp — a
two-significant-figure rounding artifact, not a finding; notebook executed end-to-end on `min_ds`, outputs
saved; no causal language.

**What the AI did not do.** No raw data was modified; no causal claim was added; the jackknife and the six
minor review items were not silently dropped — they were deferred to #41 after the result had been
independently reproduced; nothing was merged without Khoi's approval.

---

## Entry D-008 — 2026-11-24 — `prepare_data.py`: implementing the ADR-003 contract (PR #38)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** Implement ADR-003 as a single conversion script: read the two raw `.xlsx` files, verify their
SHA-256 against the ADR-002 pins, and write the tidy long CSVs to `data/processed/`. Then respond to three
review rounds on PR #38.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| `prepare_data.py` (root, later `src/` via #45), `d7c476d` (2026-11-23) | PR #38, merged 2026-11-24 | Single entry point per ADR-003 D.1. EDGAR → `emissions_long.csv`: `Substance = CO2`, year 2025, 8 countries, 6 columns, **61 rows** (sparse cells: Singapore `Agriculture`; Germany and the US `Waste`), no zero-fill. IEA → `ev_long.csv`: `category = Historical`, three parameters only, **496 rows**, 7 columns; per-parameter filter (shares `powertrain = EV`, `mode ∈ {Cars, 2 and 3 wheelers}`; charging `mode = EV`, `powertrain ∈ {Publicly available fast, Publicly available slow}`); `mode`/`powertrain`/`unit` verbatim. |
| Validation D.6 | Script gates | Input SHA-256; row counts 61 / 496; country coverage 8 / 7 (Singapore = 0 EV rows); exact sector coverage with the three sparse-cell exceptions; EV per-(country, parameter) coverage 182 / 184 / 130; NaN checks; duplicate-key checks. Any mismatch aborts. |
| Determinism | Script output | UTF-8 without BOM, LF, fixed column order, sorted by D.5 keys, no index; re-run byte-identical. Logs rows, countries, per-(country, parameter), per-parameter totals, `Singapore: 0 rows`, and both output SHA-256. |
| Review round 1, `1d97d37` (2026-11-23) | PR #38 | ADR-003 D.4 amended to match the implementation: only the 8 canonical names are kept; out-of-scope region names are dropped by design; fail-fast applies to missing target countries. Removed the dead `len(sectors) < 7` check; IEA `year` validated 2010–2024; sanity checks for `SECTOR_GROUP` (8) and `EV_COVERAGE_PIN` total (496). |
| Review round 2, `3e86a9c` (2026-11-24) | PR #38 | D.4 wording aligned to the reviewer's option (a); `sector_group` NaN check added on the final DataFrame. |
| Review round 3, `2b73157` (2026-11-24) | PR #38 | `assert` → `raise ValidationError` for both sanity checks (`python -O` safe); `sector_group` NaN re-checked before the string cast; dropped-name count logged (`204 out-of-scope region names (212 distinct, 8 target)`). |

**Where the AI was wrong, and what caught it.**

1. **The first version used `assert` for the sanity gates.** `python -O` strips asserts, so the fail-fast
   contract would have disappeared under optimisation — exactly the silent pass the ADR forbids. Khoi's
   review caught it. Lesson: a validation gate must be a `raise`, not an `assert`, if the script can run with
   `-O`.
2. **The ADR and the implementation disagreed on D.4.** The ADR said fail-fast on any unknown name; the
   script intentionally kept only the 8 canonical names and dropped the other 204 regions, because the sheets
   contain many out-of-scope regions. The mismatch was resolved by amending the ADR to the implemented
   behaviour, not by weakening the script. Caught by Khoi's review. Lesson: when the contract and the code
   disagree, decide which one is right and record the decision — do not leave two truths.
3. **The `sector_group` NaN path was unchecked.** An unknown sector would have produced a NaN group and
   flowed into the CSV; the first check covered only the pre-cast frame. Caught in review rounds 2–3. Lesson:
   check the final frame, not only the intermediate one.

**Verification performed.** Input hashes match ADR-002; emissions 61 rows / 8 countries; EV 496 rows / 7
countries; 0 NaN; 0 duplicate keys; second run byte-identical; output SHA-256
`D742524F6FE5F2F63D497C16F329BA14FF85088B022D22C47B4A6880159A91BD` and
`7F8A68858032A1C541C12D62E39A9DC58CBF8382401E73BB47AB7E175F3D7A72`; `ruff` clean.

**What the AI did not do.** No raw `.xlsx` was modified; `data/processed/` stayed gitignored; no schema was
changed without amending ADR-003 first; no notebook was run (the script is the data layer, not the analysis).

---

## Entry D-007 — 2026-11-23 — ADR files, CONTRIBUTING.md, and notebook skeletons (PRs #31/#32/#33/#35/#36)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** (a) Turn the ADR-005, ADR-007 and CONTRIBUTING.md drafts from Entry D-005 into repository files,
apply the review revisions, and open the PRs. (b) Write ADR-003 to file after the review round recorded in
Entry D-006. (c) Create the three notebook skeletons with the section structure the brief requires. Work
spanned 2026-11-20 (CONTRIBUTING.md) → 2026-11-23 (ADRs and skeletons).

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| `CONTRIBUTING.md`, PR #35 | Merged 2026-11-20 | Branch naming, Conventional Commits, PR process, merge order, five-gate review checklist, environment, language convention, authority rule. English per convention; mirrors ADR-005. |
| ADR-003 file, PR #31 | Merged 2026-11-23 | The contract from Entry D-006 written to `docs/decisions/ADR-003-conversion-method-for-csv-files.md`: 61-row EDGAR grid with the three sparse cells, 496-row IEA output, per-parameter filter, D.6 validation table, C.6 partial amendment of ADR-002 D.2. |
| ADR-005 file, PR #32 | Merged 2026-11-23 | Collaboration model: branch naming, merge commits, review gate, merge order (ADRs → data → analysis → ML → integration), five-gate checklist, attribution. Vietnamese per convention. |
| ADR-007 file, PR #33 | Merged 2026-11-23 | Working environment: conda env, three missing packages (`statsmodels=0.14`, `linearmodels=6.1`, `pyfixest=0.60`), `seaborn` 0.13.0 → 0.13.2 because pyfixest requires ≥0.13.2, setup steps, `major.minor` pinning, environment check. Vietnamese. |
| Notebook skeletons, PR #36 | Merged 2026-11-23 | `01_collection_exploration.ipynb`, `02_analysis.ipynb`, `03_ml_question.ipynb`; Markdown section headers and empty code cells matching brief §3; Q-terms only (no M1/M2/M3); owner annotated (Dat: Q1/Q3; Khoi: Q2/Q4); `nbformat 4.5`; data loaded from `data/processed/` per ADR-003; Q3b placeholder marked deferred. |

**Where the AI was wrong, and what caught it.**

1. **The setup steps told readers to run `conda activate min_ds`, but the yml declares `name: min_ds-env`.** A
   clean clone would have failed at the first command. Caught later, during the #45 review, and fixed there.
   Lesson: an environment name in prose is a dependency on the yml — check it against `name:`, not against the
   directory or the kernel name.
2. **ADR-007's status was written as accepted before the PR had a review.** All ADRs are "Đề xuất" until both
   members agree; the first draft jumped the gate. Khoi's review caught it. Lesson: a status field is a
   process claim, not a label — do not mark a decision accepted before the review gate.
3. **The first skeleton followed issue #12's old module labels (`M1/M2/M2b/M3`).** The repository had already
   renumbered to Q1–Q4/Q3b in ADR-001; the issue text was stale. Caught by cross-checking ADR-001 C.4 and the
   Q-renumber hand-off. Lesson: an issue written before a renumbering is not the authority — the ADR is.

**Verification performed.** ADR cross-checks against ADR-001/002/004/006/008 (ownership, hashes, country
sample, missing packages, reconciliation); `grep` for `M1/M2/M3/M2b` clean except explanatory parentheticals;
`CONTRIBUTING.md` mirrors ADR-005 D.1–D.6; notebook metadata `nbformat 4.5`; all five PRs merged with Khoi's
approval.

**What the AI did not do.** No analysis code was written in the skeletons; no ADR content was changed beyond
the reviewed drafts; no dependency was added outside ADR-007's three packages plus the seaborn bump; no data
file was touched.

---

## Entry D-006 — 2026-11-20 — Authoring ADR-003 (CSV contract) and ADR-004 (country sample)

**Owner:** Dat
**Tool:** OpenCode · model `deepseek-v4.1-flash-free`, reasoning effort high.

**Asked.** (a) Draft ADR-003, the conversion contract for `emissions_long.csv` and `ev_long.csv` (schema, filters,
row counts, units, hash policy). (b) Draft ADR-004, the 8-country sample with a role for each country across
Q1–Q4. (c) Then respond to Khoi's review threads on both ADRs. Work spanned 2026-10-20 (ADR-004 initial) →
2026-11-19 (ADR-003 review fix); this entry was written on 2026-11-20 when the gap was found during the PR #30
review.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| ADR-003 — conversion contract | PR #31: initial `1407a80` (2026-11-08), fixed `4593235` (2026-11-19) | EDGAR: **61 rows**, not 64 — sparse sheet (Singapore −`Agriculture`; Germany and US −`Waste`); absent cells are not filled with 0; Q1 denominator = sum of present rows. IEA: **3 parameters** only (`EV sales share`, `EV stock share`, `EV charging points`); `EV sales`/`EV stock` dropped because no question uses them. Per-parameter filter replaces the single `powertrain = EV` (share rows: `powertrain = EV`, `mode ∈ {Cars, 2 and 3 wheelers}`; charging rows: `mode = EV`, `powertrain ∈ {Publicly available fast, slow}`). Added `mode` column; `unit` kept verbatim (`percent`, `charging points`). Coverage pinned at **496 rows** (182 sales share / 184 stock share / 130 charging). |
| ADR-004 — country sample | PR #14: initial `5f1d8fc` (2026-10-20) → `795331e` (2026-11-10); approved 2026-11-19 | 8 countries with a role each. Vietnam = policy base and **only participates in Q1 and Q4** (clause added in `795331e`). Review response in `dd42c39` (5 threads) + knock-ons `6470070` (Q2 is 6 countries) and `cae93a2` (Q1/Q2/Q3 relabel, Singapore scope note). 29 eligible pool countries − 6 in-pool selections = 23 not selected; the table lists the 20 most representative; Vietnam and Singapore are selected outside the pool. |
| ADR-003 C.6 — partial amendment of ADR-002 D.2 | Recorded in ADR-003 | ADR-002's `powertrain = EV` filter is correct only for the share series; the charging series uses `mode = EV` with fast/slow. File choice, hashes and licences in ADR-002 are unchanged. |

**Where the AI was wrong, and what caught it.**

1. **ADR-003 first pinned `8 × 8 = 64` EDGAR rows.** The sheet is sparse: three sector cells are simply absent
   (Singapore `Agriculture`; Germany and the US `Waste`), so the real total is **61**. Caught by recomputing from
   the workbook instead of trusting the grid arithmetic. Lesson: for sparse tables, verify row-level presence —
   row × column is not a row count.
2. **ADR-003 first applied `powertrain = EV` to every parameter.** That silently drops all charging rows, which
   use `mode = EV` and `powertrain = fast/slow`; it would have removed the Q3 variable. Caught by Khoi's review
   (MAJOR). Lesson: one filter condition does not fit all parameters — filter per parameter, not per file.
3. **ADR-003 first kept `EV sales` and `EV stock`** even though no question uses them, which would have forced a
   BEV/PHEV/FCEV grouping decision nobody needed. Caught by tracing each parameter back to a question. Lesson:
   a CSV contract should carry only what a question consumes.

**Verification performed.** EDGAR: 61 rows, 0 NaN; five countries have all 8 sectors, Singapore/Germany/US have 7.
IEA: 496 rows, 0 NaN, 0 duplicate keys; per-country coverage China 74, Germany 82, Japan 70, New Zealand 75,
Thailand 76, US 81, Vietnam 38, Singapore 0. Charging country-years carry only one type (China slow ×4, US slow
×5, Japan fast ×4, New Zealand fast ×1) — the fast+slow add rule is therefore explicit, not implicit. ADR-004:
29 − 6 = 23 not selected; table lists 20; Vietnam and Singapore selected outside the pool.

**What the AI did not do.** No data file was modified; no CSV was written — ADR-003 is a contract, and
`prepare_data.py` is issue #13 (separate). No analysis was run. No question was renumbered beyond what the review
required.

---

## Entry D-005 — 2026-11-11 — ADR-005, ADR-007, CONTRIBUTING.md drafts

**Owner:** Dat
**Tool:** OpenCode · model `beam-free`, reasoning effort high.

**Asked.** (a) Draft ADR-005 (collaboration model: branch naming, merge commits, review gate, merge order,
review checklist, attribution). (b) Draft ADR-007 (working environment: conda env, missing packages,
setup steps, version pinning). (c) Draft `CONTRIBUTING.md` (user-facing guide mirroring ADR-005). For each,
also draft the PR body.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| ADR-005 structure (D.1–D.6, A.1–A.4, C.1–C.5) | Drafted, not yet written to file | Branch naming `khoi/*`/`dat/*`; merge commits (not rebase/squash); review gate; merge order ADRs → data → analysis → ML → integration; 5-point review checklist; attribution rule. Issues #9. |
| ADR-007 structure (D.1–D.5, A.1–A.4, C.1–C.4) | Drafted, not yet written to file | Add `statsmodels`, `linearmodels`, `pyfixest` to `min_ds-env.yml`; setup steps; version pinning `major.minor`; env check. Closes ADR-006 D.9 gap. Issues #11. |
| `CONTRIBUTING.md` (full content) | Drafted, not yet written to file | User-facing mirror of ADR-005: branch naming, Conventional Commits, PR process, merge order, review checklist, environment (ADR-007), language convention, authority rule. Closes issue #3. |
| PR body for ADR-005 | Drafted | `Closes #9`; Notes: empty CONTRIBUTING.md/README.md, merge order is living rule. |
| PR body for ADR-007 | Drafted | `Closes #11`; Notes: only ADR + env file changed, no ADR-005 dependency. |
| PR body for CONTRIBUTING.md | Drafted | `Closes #3`; Notes: complements ADR-005, README still empty. |

**Where the AI was wrong, and what caught it.**

1. **ADR-007 was initially scoped to documentation only.** The issue's acceptance criteria explicitly require
   `min_ds-env.yml` to include `statsmodels`, `linearmodels`, `pyfixest`, so the ADR alone is insufficient —
   the env file must be edited in the same PR. Caught by re-reading the issue's acceptance criteria.
   Lesson: check acceptance criteria for file-level requirements, not just "ADR is written".

**Verification performed.** All three drafts cross-checked against existing ADRs for consistency (ADR-001 ownership,
ADR-002 D.1/D.2 hashes, ADR-004 country sample, ADR-006 D.9 missing packages, ADR-008 D.5 reconciliation).
Language convention applied: ADRs in Vietnamese, CONTRIBUTING.md in English per the team convention.

**What the AI did not do.** No file was written; no PR was opened; no analysis was run. All three ADRs/CONTRIBUTING.md
remain drafts pending the member's review and the switch to build mode.

---

## Entry D-004 — 2026-11-08 — Review of PRs #26, #27, #28 (ADR-001, ADR-008, SPECIFICATION.md)

**Owner:** Dat
**Tool:** OpenCode · model `beam-free`, reasoning effort high.

**Asked.** Review the three open PRs from Khoi's branch (`khoi/adr-001-research-topic`,
`khoi/adr-008-q4-two-wheelers`, `khoi/specification-preregistration`) against the repository, verify every
factual claim, and post review comments.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| PR #26 review (ADR-001) | Drafted, not yet posted | 4 items: ownership note factually wrong (issue #5 is assigned to `TanKhoiTV`, not `@aFlyingSeal`); C.6 "6/6 criteria" claim unverified (suggested a criteria→question table); stale "M3 cũ" in A.4; notebook filenames `01_collection_exploration`/`02_analysis` unverified against the brief. |
| PR #27 review (ADR-008) | Posted — review + 3 inline threads + 1 top-level note | Verified: 7-country `2 and 3 wheelers` coverage, 4/7 flat/reversing series, Vietnam 0 training rows, Q1 endpoints 0.0016%/17.0%, commit `829e08d`. Inline: line 88 `M1` → `Q2`; line 71 clarify "mức điện khí hoá" in the D.4 formula; line 102 confirm depth count (D1/D3/D6). Top-level note: ADR-004 follow-up (Vietnam Q1/Q4-only) was noted in #27's body but never applied. |
| PR #28 review (SPECIFICATION.md) | Posted — review + 3 inline threads | Verified: sample sizes 7/84/70→64/11; issue refs #23/#21/#22/#24; Spearman critical value 0.714 at n=7; charging-row quirk (`mode = EV` vs `mode = Cars`); EDGAR 2024 vs 2025 NZ shift 2.55 pp; Q4 = 3×3 = 9 combos. Inline: line 152 notebook filenames; line 103 Spearman precision; line 109 RMSE unit clarity. |

**Where the AI was wrong, and what caught it.**

1. **Initial review of PR #26 repeated the ownership claim without checking the API.** The PR body said #5 was
   assigned to `@aFlyingSeal`; the API showed `TanKhoiTV`. Caught by re-querying the issue before posting.
   Lesson: verify assignee/label claims against the API, not against the PR author's note.

**Verification performed.** All numeric claims in the three ADRs re-derived against `SPECIFICATION.md` §2,
ADR-004, ADR-006 D.2, and the GitHub issue/PR/comment APIs. ADR-008 D.4 formula and D.5 reconciliation
checked against ADR-001 and ADR-006. No M-terms remain in `SPECIFICATION.md` (grep clean).

**What the AI did not do.** No analysis was run; no ADR text was modified; no review was posted without the
member seeing the draft first.

---

## Entry D-003 — 2026-11-08 — ADR-002 / ADR-004 / ADR-006 review response, Q-renumbering, language restore

**Owner:** Dat
**Tool:** OpenCode · model `beam-free`, reasoning effort high.

**Asked.** (a) Apply Khoi's review comments to ADR-002, ADR-004 and ADR-006 — ten threads in total. (b) Apply the
question renumbering (`M3→Q1`, `M1→Q2`, `M2→Q3`, `M2b→Q3b`) to the same three ADRs. (c) Put the three ADRs back
into Vietnamese after they had been rewritten in English, without losing (a) or (b).

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| ADR-004 review response | PR #14 | 5 threads: the 29−6=23 reconciliation, the `(?)` placeholder, Japan = East Asia not Southeast Asia, the `nền kinh tả` typo, and the EDGAR 2025-vs-2026 naming collision. Plus a knock-on fix from ADR-006's review (Q2 runs on 6 countries, not 7) and a scope note limiting the "NZ–China bracket" claim to the eligible pool. Every count re-derived from the raw workbook before accepting. |
| ADR-006 review response | PR #15 | 3 threads: the 70-vs-64 lag distinction, the two possible lead/lag designs (chose two separate regressions), and the missing provenance record for the three Q3b sources. |
| ADR-002 review response | PR #16 | 2 threads: the false "already in `data/`" claim, and the never-enumerated 8-sector denominator. |
| Question renumbering | PRs #14/#15/#16 | `grep` for `M1/M2/M3/M2b` returns one explanatory parenthetical in ADR-004's Context bullet and nothing else. |
| Vietnamese restore | `f657ca2`+`eb1d71b` (ADR-004), `e47bd15` (ADR-006), `c429ac6` (ADR-002) | Translated from the *current English* text, not from the old Vietnamese commits — see mistake 2. 0 `U+FFFD`; Vietnamese diacritics present in all three files. |
| PR bodies #14/#15/#16 | Rewritten in English | Matches Khoi's own PR bodies (#26/#27/#28), which are English; only the design records are Vietnamese. |
| Issue #22/#23 replacement text | Supplied, not applied | Dat applies them himself; Khoi's log already records the drafts as left unapplied. |

**Where the AI was wrong, and what caught it.**

1. **The three ADRs were rewritten into English without checking the team's convention that ADRs are Vietnamese.**
   Dat caught it. Lesson: check the document-language convention *before* a wholesale rewrite — a convention is
   invisible in the diff, so a correct edit can still be the wrong change.
2. **The obvious rollback — reset to the last Vietnamese commit — would have silently destroyed all ten review
   fixes and the renumbering,** because those commits predate every fix. Restoring by translation from the current
   text was the only option that kept both. Lesson: "go back to the last good version" is only safe once you know
   what landed after it.

**Verification performed.** 0 `U+FFFD` and Vietnamese diacritics present in all three files, checked by a UTF-8
read in WSL rather than the Windows console. 0 stale module ids. ADR-004: 29 eligible − 6 in-pool = 23 not
selected; table lists 20; Vietnam and Singapore selected outside the pool. ADR-006: 6 countries, 90 country-year cells built (2010-2024), 70 with non-null charging data, 64 after 1-year lag, 6 clusters. ADR-002: 8 EDGAR sector labels enumerated; both SHA-256 pins unchanged.

**What the AI did not do.** No analysis was run; no data file was modified; no review item was invented — each of
the ten is traceable to a thread on #14/#15/#16.

---

## Entry K-005 — 2026-11-29 — board review, re-execution of Q2/Q4, merge, and the Q3 cache finding

**Owner:** Khoi
**Tool:** Pi-Bolt (coding-agent harness) · model `deepseek-v4.1-flash` (provider `opencode-go`), reasoning effort
high. Read from this session's `PI_MODEL` / `PI_PROVIDER` rather than inherited from Entry K-003's string — the
mistake Entry K-004 records.

**Asked.** (a) Review all open issues and PRs. (b) Re-run the notebooks that carry no stored outputs, then commit
them. (c) Merge what is approved and make Q3 reviewable. (d) Update this log.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Board review of 8 open issues and 4 open PRs | Findings posted as a blocking review on #48 and a closing comment on #24 | Checked against files, not PR prose: per-cell `execution_count` / `outputs`, `git ls-tree` for repo layout, `origin/main` vs branch tips |
| Re-executed `03_ml_question.ipynb` (13/13 cells) — `4b56d61` | Pushed to #43; merged as `de23a99` | `data/processed` rebuilt from the two pinned `.xlsx` files; both CSV hashes match their pins (`D742524F…9A91BD`, `7F8A6885…3D7A72`) before any number was trusted. The markdown reproduces: persistence 7.2423 pp, pooled Ridge 9.5196, dummied Ridge 9.2175, `hist_gb` 13.6825, China bias 27.027, value bands 1.219 / 5.725 / 11.255 / 30.685 |
| Re-executed the Q4 section of `02_analysis.ipynb` (19/19 cells) — `2028b78`, re-applied as `5df0168` after the author rebased | Pushed to #44; merged as `d360519` | Band 0.4204 / 0.6245 / 0.8647 Mt, envelope 0.3174 / 0.6078 / 0.9196 Mt, ceiling 16.17–33.26 Mt; Q1 unchanged at ρ = −0.5714, exact p = 0.2000 |
| Q3 cache finding | Blocking review on #48 with three inline comments — not an edit to Dat's branch, since Q3 is his | Reproduced from an empty `data/processed`; before/after numbers pasted into the review |
| Merge of #43 and #44; closed #24; restored #48 to Dat's original commits plus a merge commit (`baaa910`) | `main`, board and PR state | See corrections 2 and 3 below |

**The Q3 finding, recorded because the verdict moves.** The committed Q3 outputs came from a World Bank cache
holding only 2018–2024 GDP and a **2024-only population** — the cell's own output says
`Population years available: ['2024']` — because it short-circuits on `if WB_CACHE.exists()`. `wb_long["pop"]` was
therefore one value repeated across years. Re-running with the full 2010–2024 fetch keeps the panel at 6 countries
/ 90 cells / 64 after the lag, but moves the lead wild-cluster p from 0.1870 to 0.0430, which flips the ADR-006
D.5 verdict from *Có đóng góp* to *Không xác định*. Dat owns Q3, so the fix was requested, not applied.

**Where the AI was wrong, and what caught it.**

1. **The first review quoted the notebooks' markdown as if it were evidence.** `03_ml_question.ipynb` had 0 of 13
   cells executed and the Q4 section 0 of 6. Caught by counting `execution_count` / `outputs` per cell, not by
   reading the prose. Lesson: *markdown in a notebook is a claim, not a result.*
2. **#43 and #44 were squash-merged and self-merged**, against ADR-005 D.2 ("merge commits, không rebase/squash")
   and the rule "no self-merge". Caught only when re-reading ADR-005 afterwards, and deliberately left unrepaired:
   rewriting `main` hours before the deadline is worse than recording it. This entry is the record.
3. **Dat's branch was rebased and force-pushed**, against ADR-005 D.3. Repaired: reset to his original commits
   (`cafaf2a`, `9aac020`, `1bad449`, original SHAs) and `origin/main` merged in instead (`baaa910`).
4. **The Q3 verdict was first explained as a specification ambiguity** — which standard error the lead test uses.
   That gap is real, but the decisive cause was the cache short-circuit, found by executing the notebook instead of
   reviewing the diff. Lesson: *run it before explaining it.*

Every number in this entry was produced by re-running the code, not copied from notebook markdown.

---

## Entry K-004 — 2026-11-20 — review round 2: verify Dat's fixes, address Dat's review items

**Owner:** Khoi
**Tool:** Pi-Bolt (coding-agent harness) · model `glm-5.3` (provider `opencode-go` — id do harness báo qua biến
môi trường `PI_PROVIDER`; catalog id `opencode` là id upstream của cùng nguồn).

**Asked.** (a) Check updates on the 10 open PRs. (b) Verify Dat's fix commits against the source files.
(c) Apply Dat's review items on the four `khoi/` PRs.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Verification of Dat's ADR-003 fix (#31) | Reviewer confidence, no further change request | Recomputed the pinned coverage table from the raw file: all 7 per-country rows match, total **496** ✓; 0 NaN, 0 duplicate keys ✓; partial fast/slow coverage (CN ×4, US ×5 slow-only; JP ×4, NZ ×1 fast-only) matches ✓. |
| Verification of Dat's ADR-007 env fix (#33) | Reviewer confidence | `statsmodels=0.14`, `linearmodels=6.1`, `pyfixest=0.60` pinned + mandatory `seaborn` 0.13.0→0.13.2 bump (pyfixest 0.60 requires ≥0.13.2) — a dependency conflict neither reviewer caught in round 1. |
| Notebook-filename verification (Dat's #28 item) | Commit `41d31d2` on PR #28 | Extracted the text of `CSC17104_2026_Final_Project.pdf` (the 5-page brief, not the 16-page slide deck): all three notebook names match the deliverable tree **verbatim**. |
| Fix commits for Dat's review items | `04b6110` (#26: PR-body ownership note, A.4 reword, C.6 criteria→question table), `0bf6172` (#27: electrification = fleet share `EV stock share`, stale `M1` reword), `41d31d2` (#28: Spearman 0.714, Q2 threshold unit, filename verification note) | AI drafted; member reviewed each diff before push. |
| Repo-structure alignment issue | Issue #37 filed; `@aFlyingSeal` tagged | AI drafted the issue from the brief §4 deliverable-tree verification (`environment.yml` vs `min_ds-env.yml`; `data/raw/` vs files in `data/`); member reviewed before filing. |
| Round-2 close-out: Spearman correction, approvals, merges | Commit `2569407` on #28; APPROVE reviews on #31/#32/#33/#36; merges of #26/#27 (#30 approved, still open — it is this PR) | Member chose Option A (α = 0.05, threshold 0.786) after `@aFlyingSeal`'s exact-permutation finding; AI brute-forced 5,040 permutations independently to confirm (0.7857 → p = 0.048; 0.7143 → p = 0.088) before applying. |

**Where the AI was wrong, and what caught it.**

1. **Entry K-003 originally recorded this session's model as `deepseek-v4.1-flash`** — copied from the earlier
   entries instead of reading the session's own environment. The actual value was `glm-5.3` (corrected in the
   same pass as this entry). Lesson: *metadata about the current session is read from the session, not
   inherited from a template.*
2. **The round-1 review verified the spec's Spearman threshold "|ρ| ≈ 0.714 at α = 0.05" as correct** — from
   memory of printed critical-value tables, without computing the exact permutation distribution. `@aFlyingSeal`
   computed it exactly: at n = 7, 0.714 is the **α = 0.10** threshold (p = 0.088); the α = 0.05 value is
   **0.786** (p = 0.048). Reproduced independently by brute force (5,040 permutations) before correcting the
   spec (commit `2569407`). Lesson: *for small-n rank statistics, compute the exact permutation — a printed
   table is a secondary source.*

---

## Entry K-003 — 2026-11-19 — review pass on all 10 open PRs, fix commits on the four `khoi/` PRs

**Owner:** Khoi
**Tool:** Pi-Bolt (coding-agent harness) · model `glm-5.3` (provider `opencode-go`), reasoning effort high.
*(Model string corrected 2026-11-20 — see Entry K-004.)*

**Asked.** (a) Review all 10 open PRs. (b) Verify every checkable number against the two source `.xlsx` files.
(c) Post the reviews, then apply fix commits to the four `khoi/` PRs.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Formal reviews on the six `dat/` PRs (#14 APPROVE, #31/#32/#33 CHANGES_REQUESTED, #35/#36 APPROVE) | Posted as `TanKhoiTV` on GitHub | Every count re-derived from the raw files before posting: ADR-004 tables (8/8 countries, pool 29, 25 exclusions), ADR-008 values, SPECIFICATION's sparse-table claims and the NZ 2.55 pp shift. |
| Two CHANGES_REQUESTED findings on ADR-003 (#31) | Review comment | Verified in the file: the CO₂-2025 slice is **61 rows, not 64** (Singapore lacks `Agriculture`, Germany/US lack `Waste`); the pinned `powertrain = EV` filter drops all charging, sales and stock rows. |
| One CHANGES_REQUESTED finding on ADR-007 (#33) | Review comment | The PR body claims three packages were added to `min_ds-env.yml`, but the PR changes only the ADR; env file confirmed untouched on the branch. |
| Q2 sample recomputation for SPECIFICATION.md | Commit `7493e00` on PR #28 | Lag-2 feature priced in from the raw file: **78 observations (train 54 / test 24), 16 charger-NaN rows in train**. Policy chosen by the member: keep lag-2, impute NaN inside the train-only Pipeline. |
| Fix commits on ADR-001 (status wording; China reversal claim), ADR-008 (status wording; series minimums), SPECIFICATION.md (Q2 count, charger-NaN policy, World Bank source note), this file | Commits `4b58c25`, `afa3754`, `7493e00`, `87d3109` | AI drafted; member reviewed each diff before push. |
| Issue-board cleanup | Issues #1, #13, #18 edited; #5 reassigned to TanKhoiTV | #1: stale M1/M2/M2b/M3 labels replaced with Q1–Q4 (missed by the earlier renumbering pass). #13/#18: aligned with ADR-003 (root-level script path, long no-pivot schema, ADR-003 as the schema authority, ADR-003 added to the merge order) and annotated with the two PR #31 review findings that must be fixed first. #5: reassigned per ADR-005 D.6 since Khoi wrote ADR-001. Member reviewed each edit before push. |

**Where the AI was wrong, and what caught it.**

1. **The 84-observation Q2 sample survived a hand recomputation** — because the hand check reused the ADR-004 coverage table, which does not encode the lag-2 loss. Lesson: *recompute from the raw file, not from a summary table; a summary inherits its source's blind spots.*
2. **The first IEA query in this session used `United States` and briefly reported no US charging data.** The ADR-002 D.6 mapping (IEA key `USA`) caught it. Lesson: *the same name-mapping failure the ADR-003 fail-fast rule exists to prevent happens to reviewers too.*

---

## Entry K-002 — 2026-11-07 — `SPECIFICATION.md`, `LLM_USAGE.md`, ADR-001, ADR-008

**Owner:** Khoi
**Tool:** Pi-Bolt (coding-agent harness) · model `deepseek-v4.1-flash` (provider `opencode-go`), reasoning effort
high.

**Asked.** Draft the pre-registration, the LLM usage log, and the two ADRs that were still empty
(`ADR-001`, `ADR-008`); fix the question numbering to narrative order.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| `ADR-001` (research topic, four questions in narrative order) | PR #26, `Closes #5` | AI drafted; member reviewed and accepted. The data limits it records were re-checked by re-reading the output of the coverage script. |
| `ADR-008` (Q4, avoided-emissions band) | PR #27, `Closes #17` | AI drafted. One AI statement was **wrong and corrected by the AI itself in a follow-up commit** (`829e08d`): it had let Vietnam use the `2 and 3 wheelers` series inside Q1, repeating the definitional inconsistency the same ADR rejects for Q2. |
| `SPECIFICATION.md` | PR #28, `Closes #2` | AI drafted the whole document from the ADRs. Every number in §2 and §3 (70 / 64 / 7 / 6 / 11 observations) was recomputed by hand from the ADR-004 coverage table before merging. The Q2 count was first recomputed as 84 (one lag) — **wrong, caught in review**: the two-year lag feature removes two more rows per country. Corrected to 78 (train 54 / test 24) in commit `7493e00`; see Entry K-003. |
| Question renumbering (`M3→Q1`, `M1→Q2`, `M2→Q3`, `M2b→Q3b`) | Issues #17, #19, #21, #25 edited | AI performed the edit; member authorised it. Drafts for the other member's issues (#22, #23) were left unapplied, for that member to accept. |
| This file | PR for #29 | AI drafted. Member reviewed. |

**Judgement calls the member made, not the AI.** Dropping the US tax-credit event study (Q3b) to future work;
accepting that Q2 excludes Vietnam; accepting that "grid" is not a standalone question. The AI proposed each; the
member decided each.

---

## Entry K-001 — 2026-11-07 — orientation, verification, licence, question redesign

**Owner:** Khoi
**Tool:** Pi-Bolt · model `deepseek-v4.1-flash` (provider `opencode-go`), reasoning effort high.

**Asked.** (a) Catch up on the project's state. (b) Review the three open ADR pull requests. (c) Verify the data
files and the tables recorded in the ADRs. (d) Determine the IEA licence. (e) Evaluate whether the four questions
and their narrative hold up against the course rubric.

**Produced and how it was used.**

| Output | Used as | Change / verification |
| --- | --- | --- |
| Board audit (state of 22 issues, 3 PRs, why they were blocked) | Discussion only | Verified by direct `gh` queries; the AI initially reported "no sub-issue links" and was **wrong** — native sub-issues existed. Corrected in conversation. |
| Review threads on PR #14 (5), #15 (3), #16 (2) | Posted as `CHANGES_REQUESTED` | Every count claim was re-derived by hand before posting: the eligible-pool arithmetic (29 pool countries − 6 in-pool selections = 23 remaining, not 21), and the Q3 panel size (70 cells = 6 countries, not 7). |
| SHA-256 verification of both data files | Accepted as fact | Reproducible: `sha256sum` against the pins in ADR-002 D.1/D.2. Both matched exactly. |
| Reproduction of ADR-004's two tables from the raw files | Used to justify accepting ADR-004 as accurate | Sector table matched 8/8 countries, charging table 7/7, NZ 2024→2025 shift +2.55 pp. Scripts re-run and output compared row by row. |
| EDGAR sector list and sparse-table structure | Requested as a change on PR #16 | Read from the file's own `info` and `Citations and references` sheets. |
| Licence finding: GEVO is **CC BY 4.0**, EDGAR's IEA-CO2 slice is **CC BY-NC-ND 4.0** | Requested as a change on PR #16 (D.3) | AI could not fetch `iea.org` (Cloudflare 403); it relied on a browser-saved copy supplied by the member. The EDGAR half was read directly from the file's citation sheet, including the instruction to contact `compliance@iea.org`. |
| GEVO parameter coverage analysis | Basis for ADR-001's Context and for rejecting three candidate questions | Reproducible from the file: `Battery demand` and `Oil displacement` exist only for 6 aggregate entities; `Electricity demand` exists only under `Projection-STEPS`. |
| Proposal to re-angle the third question and renumber the set | Accepted; applied to issues | AI proposed; member decided. |

**Where the AI was wrong, and what caught it.**

1. **Licence advice was initially wrong.** The AI advised against committing the IEA file on licence grounds,
   because it inherited the "terms unconfirmed" status recorded in ADR-002 D.3 instead of checking the primary
   source. The product page states CC BY 4.0 plainly. Lesson applied: *a summary in our own ADR is not a source.*
2. **A grid-intensity question built on GEVO would have been impossible.** The AI's first suggestion used
   `Electricity demand` as the EV electricity input. The coverage check killed it before any work was done, because
   that parameter has zero historical rows. Lesson: *check coverage before designing the question, not after.*
3. **Native sub-issue links were misreported as missing.** Lesson: *verify against the API, not against the
   absence of a text pattern.*

---

## Sessions not yet written up

Rule 4 says log the same day. That was not done for the week before submission, so the gap is listed rather than
papered over. These sessions produced repository content. Dat's entries (D-007–D-011) now cover the work he directed;
Khoi's entries for the remaining items are still pending:

| Window | Artifacts | Dat | Khoi |
| --- | --- | --- | --- |
| 2026-11-20 → 11-23 | ADR files, CONTRIBUTING.md, notebook skeletons (#31/#32/#33/#35/#36) | ✅ Logged — Entry D-007 | — (outside #29 scope) |
| 2026-11-21 → 11-23 | Q1 notebook section (#40), notebook skeleton (#36) | ✅ Logged — Entries D-007, D-009 | — (outside #29 scope) |
| 2026-11-24 → 11-26 | `prepare_data.py` (#38), SPECIFICATION §9 reconciliation (#42), Q2/Q3/Q4 commits (#43/#44/#48) | ✅ Logged — Entries D-008, D-009, D-011 | Khoi: not logged (outside #29 scope) |
| 2026-11-27 → 11-28 | README + ADR index (#46), proposal (#47), slides + `figures.py` (#49) | ✅ Reviewed — Entry D-010 | Khoi: not logged (outside #29 scope) |
| 2026-11-29 | Q3 cache fix (#48), Q2/Q4 prose, reviews, LLM log update | ✅ Logged — Entries D-010, D-011 | Khoi: not logged (outside #29 scope) |

Each is to be written by the member who directed it, in the format above. The assistant did not reconstruct them
from commit messages: *"what was asked"* cannot be recovered from a diff, and guessing it would make the log worth
less than the gap it hides.

## What the AI did not do

- **Up to 2026-11-20, no analysis had been run.** That is no longer the state of the repository: Q1–Q4 now have
  results (`README.md`, Key findings), and the figures in Entry K-005 come from re-running the notebooks. What still
  holds: no decision rule was changed after seeing results, and no result was edited by hand.
- **No raw data was modified.** The two `.xlsx` files are byte-identical to the official releases, per hash.
- **The research direction was not invented by the tool.** The topic, the eight-country sample, and the
  identification strategy for Q3 were decided earlier by the team and are recorded in ADR-002/004/006, written
  before this session.

## Rules we apply

1. Nothing AI-drafted merges without a named member reading it. If a member cannot explain a sentence in the Q&A,
   the sentence comes out — regardless of whether it is correct.
2. Numbers produced with AI help are accepted only if reproducible by re-running a command (hash, count, table).
   Reproduction beats plausibility.
3. AI drafts structure, code and prose. **The members own the judgements**: which question to ask, which sample is
   defensible, and what a null result means.
4. Log the same day, not at the end. The log is the thing being graded alongside the work.
