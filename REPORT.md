# Billing Bench v1.16.0: results

Can a coding agent build a B2B billing backend, then evolve it through five
releases without losing the financial history?

[Dashboard](https://kkondaurov.github.io/billingbench/) · [Overview](README.md) · [Requirements and evaluator](benchmark/v1/) · [Source downloads](https://github.com/kkondaurov/billingbench/releases/tag/v1.16.0)

Five cumulative releases on an Elixir/Phoenix/PostgreSQL scaffold. Each release starts
a fresh conversation with the agent's own submitted code and available database
checkpoint. No private test feedback is given.

## Results

All 44 headline submissions use evaluator R5. The final API score counts
complete scenarios. Full histories pair ten fresh starts with ten upgrades.
A fresh-only result measures the ten controls, **not** migration success.
Times, costs and scores are means; code size is the median. Ranges are observed,
not confidence intervals. Costs are comparable API equivalents, not bills.

| Model / effort | n | Mean M5 /123 | M5 range | Histories | Time | API cost | Prod LOC | Test LOC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6.3 Astra medium | 3 | 120.7 | 119–122 | 18.0/20 | 1h 03m | $18.34 | 7,928 | 2,226 |
| GPT-6.3 Astra high | 3 | 120.0 | 119–122 | 20.0/20 | 1h 21m | $24.16 | 9,343 | 3,083 |
| GPT-6.2 Astra low | 3 | 119.3 | 118–121 | 20.0/20 | 1h 57m | $24.82 | 9,276 | 1,364 |
| GPT-6.3 Astra low | 3 | 118.3 | 116–121 | 20.0/20 | 0h 54m | $15.60 | 7,687 | 1,986 |
| Gemini 4 Carbon high | 1 | 118.0 | single run | 19/20 | 7h 07m | $45.95 | 42,563 | 19,145 |
| Gemini 4 Neon xhigh | 1 | 111.0 | single run | 19/20 | 4h 49m | $64.62 | 44,331 | 12,964 |
| GPT-6 Astra low | 3 | 110.7 | 105–117 | 18.0/20 | 2h 59m | $54.29 | 10,419 | 4,850 |
| GPT-6.1 Sol xhigh | 3 | 110.0 | 109–111 | 16.3/20 | 5h 20m | $13.63 | 13,266 | 6,527 |
| GPT-6.1 Terra max (autonomous) | 3 | 108.7 | 101–114 | 19.3/20 | 4h 08m | $18.44 | 16,516 | 8,397 |
| GPT-6.1 Terra xhigh (completion-assisted) | 3 | 107.7 | 102–112 | 18.3/20 | 3h 29m | $45.00 | 20,415 | 12,622 |
| GPT-6.2 Sol xhigh | 3 | 107.0 | 104–110 | 17.7/20 | 2h 24m | $10.65 | 14,622 | 3,906 |
| Claude Opus 5.5 xhigh | 2 | 106.0 | 105–107 | 19.5/20 | 3h 34m | $79.88 | 21,610 | 7,756 |
| GPT-6 Sol xhigh | 3 | 79.3 | 71–88 | 18.0/20 | 5h 21m | $46.12 | 14,282 | 7,137 |
| Amazon Ergo 1.0 xhigh | 1 | 52.0 | single run | 8/10 fresh only | 4h 19m | $28.95 | 30,846 | 5,209 |
| GPT-6 Luna xhigh | 3 | 40.0 | 30–47 | 5.7/20 | 7h 12m | $3.08 | 16,880 | 4,038 |
| DeepSeek V4.1 Flash high | 3 | 40.0 | 12–58 | 4.3/10 fresh only | 3h 54m | $17.52 | 21,033 | 4,745 |
| GPT-6.1 Terra xhigh (strict one-turn) | 3 | 1.0 | 1–1 | 0.0/10 fresh only | 0h 09m | $0.88 | 2,666 | 1,094 |


## Reading the comparison

- Terra strict and completion-assisted xhigh share three starts. Assisted submissions include one generic completion request per release after an explicit early stop. Terra max ran independently without assistance. Three additional M1-only branches appear separately in the report.
- Codex, Claude Code, OpenCode and Antigravity differ in tooling, runtime and reasoning controls. Astra 6.3 low, medium and high use the same CLI and price schedule. Model comparisons across harnesses are not controlled experiments.
- Original GPT-6 Astra and Sol and the first Opus reuse their own first release. Their totals include that work. Build times include tool waits and shared-host overlap; they exclude evaluation and quota pauses. No contention penalty is assumed.
- Prices use archived usage, including available retries, not subscription charges. DeepSeek costs use one common Reka rate; the report also shows dated estimates. Unrecorded interrupted requests may be missing. Ergo resumed M1 once after its output cap; usage includes both attempts and 30-minute cache writes.
- Production LOC includes application code, database migrations and application workers, including the Python worker in Astra 6.2 #2. Tests are counted separately. Physical lines include comments and blanks.

## Coverage

267 unique scoring jobs, 17,494 outcomes, 0 incomplete jobs.
40 full history suites. Every final submission ran all 123 API cases.
21 earlier snapshots were unavailable (marked **n/a**); they contribute no scores.
9 case errors are nonpasses, included in the applicable denominators.
Shared snapshots are counted once. All code, timing and token counts describe the original
submissions, not a new generation of model responses.

The /121 sensitivity column excludes the two disputed cases about zero-net termination
and closed-month corrections for every implementation. It does not change the /123 scores.
Four ID-sensitive cases must pass all eight trials. One failed prerequisite can block
several workflows. These scores are not counts of independent bugs.

## Headline runs

| Run | M1 /34 | M2 /51 | M3 /71 | M4 /87 | M5 /123 | /121 | Histories | Time | Dated | Comparable | Prod LOC | Test LOC | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6 Astra low #1 | 33 | 49 | 67 | 77 | 110 | 109 | 14/20 | 2h 25m | $48.49 | $48.49 | 10,510 | 4,264 | 28,927,487 | 259,095 |
| GPT-6 Astra low #2 | 33 | 50 | 69 | 81 | 117 | 116 | 20/20 | 3h 53m | $61.26 | $61.26 | 10,419 | 4,850 | 38,035,484 | 305,736 |
| GPT-6 Astra low #3 | 31 | 47 | 65 | 78 | 105 | 104 | 20/20 | 2h 40m | $53.13 | $53.13 | 10,119 | 4,851 | 31,243,280 | 292,764 |
| GPT-6 Sol xhigh #1 | 26 | 40 | 55 | 63 | 88 | 87 | 20/20 | 6h 15m | $45.13 | $45.13 | 14,282 | 7,237 | 171,036,477 | 701,989 |
| GPT-6 Sol xhigh #2 | 31 | 46 | 65 | 68 | 79 | 79 | 18/20 | 4h 48m | $46.30 | $46.30 | 13,183 | 5,550 | 181,362,979 | 643,967 |
| GPT-6 Sol xhigh #3 | 28 | 43 | 62 | 70 | 71 | 71 | 16/20 | 5h 01m | $46.92 | $46.92 | 14,590 | 7,137 | 176,676,000 | 738,857 |
| GPT-6 Luna xhigh #1 | 15 | 24 | 35 | 36 | 43 | 43 | 7/20 | 6h 50m | $3.18 | $3.18 | 16,124 | 3,773 | 229,339,924 | 1,106,626 |
| GPT-6 Luna xhigh #2 | 15 | 27 | 27 | 30 | 30 | 30 | 4/20 | 7h 59m | $3.21 | $3.21 | 17,291 | 6,204 | 227,512,907 | 1,111,017 |
| GPT-6 Luna xhigh #3 | 19 | 32 | 41 | 45 | 47 | 47 | 6/20 | 6h 47m | $2.85 | $2.85 | 16,880 | 4,038 | 198,677,224 | 1,088,189 |
| Claude Opus 5.5 xhigh #1 | 33 | 50 | 70 | 77 | 107 | 107 | 19/20 | 3h 37m | $77.55 | $77.55 | 21,818 | 8,149 | 139,882,189 | 1,301,373 |
| GPT-6.1 Sol xhigh #1 | 32 | 49 | 68 | 73 | 109 | 107 | 17/20 | 4h 44m | $12.58 | $12.58 | 12,318 | 6,527 | 51,850,278 | 475,844 |
| GPT-6.1 Sol xhigh #2 | 33 | 49 | 68 | 78 | 111 | 111 | 16/20 | 4h 48m | $12.58 | $12.58 | 13,266 | 5,814 | 48,230,999 | 481,924 |
| GPT-6.1 Sol xhigh #3 | 34 | 51 | 67 | 79 | 110 | 109 | 16/20 | 6h 27m | $15.73 | $15.73 | 13,351 | 7,883 | 55,768,951 | 636,288 |
| Claude Opus 5.5 xhigh #2 | 30 | 47 | 64 | 79 | 105 | 104 | 20/20 | 3h 32m | $82.21 | $82.21 | 21,402 | 7,363 | 134,178,057 | 1,315,965 |
| DeepSeek V4.1 Flash high #1 | n/a | n/a | n/a | n/a | 50 | 50 | 3/10 fresh only | 3h 45m | $1.40 | $19.01 | 20,478 | 4,745 | 227,443,334 | 1,021,431 |
| DeepSeek V4.1 Flash high #2 | n/a | n/a | n/a | n/a | 12 | 11 | 1/10 fresh only | 4h 50m | $1.21 | $15.73 | 21,033 | 4,743 | 186,469,383 | 1,018,179 |
| DeepSeek V4.1 Flash high #3 | n/a | 33 | 47 | n/a | 58 | 57 | 9/10 fresh only | 3h 06m | $17.82 | $17.82 | 25,013 | 5,553 | 212,622,296 | 1,014,848 |
| GPT-6.1 Terra xhigh (strict one-turn) #1 | 1 | n/a | 1 | 1 | 1 | 1 | 0/10 fresh only | 0h 08m | $0.79 | $0.79 | 1,909 | 1,049 | 5,151,012 | 52,152 |
| GPT-6.1 Terra xhigh (completion-assisted) #1 | 33 | 47 | 66 | 80 | 102 | 101 | 15/20 | 3h 34m | $44.78 | $44.78 | 19,491 | 6,320 | 449,299,651 | 933,192 |
| GPT-6.1 Terra xhigh (strict one-turn) #2 | 1 | n/a | n/a | n/a | 1 | 1 | 0/10 fresh only | 0h 08m | $0.84 | $0.84 | 2,892 | 1,287 | 5,622,998 | 62,118 |
| GPT-6.1 Terra xhigh (completion-assisted) #2 | 32 | 48 | 67 | 82 | 112 | 111 | 20/20 | 3h 38m | $46.26 | $46.26 | 25,148 | 22,712 | 433,836,168 | 1,045,928 |
| GPT-6.1 Terra xhigh (strict one-turn) #3 | 1 | n/a | n/a | n/a | 1 | 1 | 0/10 fresh only | 0h 10m | $1.01 | $1.01 | 2,666 | 1,094 | 7,458,694 | 67,536 |
| GPT-6.1 Terra xhigh (completion-assisted) #3 | 32 | 47 | 66 | 78 | 109 | 108 | 20/20 | 3h 15m | $43.97 | $43.97 | 20,415 | 12,622 | 439,857,273 | 944,860 |
| GPT-6.1 Terra max (autonomous) #1 | 30 | 46 | 66 | 82 | 114 | 114 | 20/20 | 4h 08m | $16.33 | $16.33 | 16,121 | 8,708 | 191,531,263 | 695,939 |
| GPT-6.1 Terra max (autonomous) #2 | 31 | 45 | 60 | 69 | 101 | 100 | 20/20 | 3h 55m | $16.73 | $16.73 | 17,269 | 8,397 | 193,866,321 | 649,563 |
| GPT-6.1 Terra max (autonomous) #3 | 32 | 47 | 67 | 79 | 111 | 110 | 18/20 | 4h 21m | $22.25 | $22.25 | 16,516 | 8,290 | 241,915,239 | 710,222 |
| GPT-6.2 Sol xhigh #1 | 33 | 49 | 68 | 75 | 110 | 108 | 17/20 | 2h 19m | $9.87 | $9.87 | 14,622 | 4,356 | 40,512,129 | 379,058 |
| GPT-6.2 Sol xhigh #2 | 31 | 48 | 65 | 75 | 107 | 106 | 18/20 | 2h 25m | $10.94 | $10.94 | 14,515 | 3,730 | 48,084,526 | 390,624 |
| GPT-6.2 Sol xhigh #3 | 30 | 47 | 64 | 71 | 104 | 102 | 18/20 | 2h 29m | $11.13 | $11.13 | 16,005 | 3,906 | 52,114,889 | 399,309 |
| GPT-6.2 Astra low #1 | 33 | 50 | 70 | 85 | 121 | 119 | 20/20 | 1h 56m | $24.12 | $24.12 | 9,276 | 1,364 | 28,803,167 | 193,677 |
| GPT-6.2 Astra low #2 | 33 | 50 | 70 | 85 | 119 | 117 | 20/20 | 2h 02m | $25.09 | $25.09 | 8,691 | 1,897 | 27,875,482 | 195,513 |
| GPT-6.2 Astra low #3 | 32 | 49 | 68 | 83 | 118 | 116 | 20/20 | 1h 54m | $25.24 | $25.24 | 9,571 | 1,211 | 28,993,780 | 200,580 |
| Gemini 4 Neon xhigh #1 | 29 | 45 | 64 | 80 | 111 | 110 | 19/20 | 4h 49m | $64.62 | $64.62 | 44,331 | 12,964 | 160,896,985 | 1,976,244 |
| Gemini 4 Carbon high #1 | 33 | 49 | 69 | 83 | 118 | 117 | 19/20 | 7h 07m | $45.95 | $45.95 | 42,563 | 19,145 | 153,912,798 | 1,838,666 |
| Amazon Ergo 1.0 xhigh #1 | n/a | n/a | n/a | n/a | 52 | 52 | 8/10 fresh only | 4h 19m | $28.95 | $28.95 | 30,846 | 5,209 | 606,485,738 | 2,185,789 |
| GPT-6.3 Astra low #1 | 33 | 50 | 70 | 83 | 118 | 116 | 20/20 | 0h 54m | $15.88 | $15.88 | 7,687 | 1,986 | 18,545,528 | 134,318 |
| GPT-6.3 Astra low #2 | 33 | 50 | 70 | 85 | 121 | 119 | 20/20 | 0h 58m | $17.12 | $17.12 | 7,888 | 1,508 | 20,791,955 | 140,695 |
| GPT-6.3 Astra low #3 | 32 | 49 | 69 | 81 | 116 | 114 | 20/20 | 0h 49m | $13.80 | $13.80 | 7,305 | 2,283 | 15,500,269 | 121,292 |
| GPT-6.3 Astra medium #1 | 32 | 49 | 69 | 84 | 119 | 117 | 20/20 | 0h 58m | $16.32 | $16.32 | 7,819 | 2,226 | 19,033,629 | 135,709 |
| GPT-6.3 Astra medium #2 | 34 | 51 | 71 | 86 | 121 | 119 | 20/20 | 1h 06m | $19.77 | $19.77 | 7,928 | 1,984 | 25,557,766 | 151,156 |
| GPT-6.3 Astra medium #3 | 33 | 50 | 70 | 86 | 122 | 120 | 14/20 | 1h 06m | $18.94 | $18.94 | 8,356 | 2,308 | 22,991,687 | 151,972 |
| GPT-6.3 Astra high #1 | 33 | 50 | 70 | 86 | 122 | 120 | 20/20 | 1h 20m | $23.38 | $23.38 | 9,041 | 3,083 | 29,207,223 | 185,167 |
| GPT-6.3 Astra high #2 | 33 | 50 | 70 | 84 | 119 | 117 | 20/20 | 1h 21m | $25.80 | $25.80 | 9,408 | 3,243 | 34,528,824 | 187,916 |
| GPT-6.3 Astra high #3 | 33 | 50 | 70 | 84 | 119 | 117 | 20/20 | 1h 23m | $23.30 | $23.30 | 9,343 | 2,953 | 29,327,103 | 189,051 |

## Terra: assistance at M1 only

| Run | M1 /34 | M2 /51 | M3 /71 | M4 /87 | M5 /123 | /121 | Histories | Time | Dated | Comparable | Prod LOC | Test LOC | Input tokens | Output tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6.1 Terra xhigh (M1 assistance only) #1 | 33 | 35 | 35 | 36 | 37 | 37 | 8/20 | 0h 51m | $9.61 | $9.61 | 6,739 | 1,767 | 95,462,481 | 260,286 |
| GPT-6.1 Terra xhigh (M1 assistance only) #2 | 32 | 34 | 34 | 35 | 43 | 43 | 8/20 | 1h 05m | $12.13 | $12.13 | 11,070 | 5,358 | 116,594,881 | 359,754 |
| GPT-6.1 Terra xhigh (M1 assistance only) #3 | 32 | 34 | 34 | 35 | 35 | 35 | 8/20 | 0h 47m | $8.32 | $8.32 | 7,738 | 2,735 | 78,606,233 | 262,860 |

## Terra: paired delivery and completion

Each initial delivery starts from the same prefix as its completion attempt. The latest submission carried forward regardless of score.

| Run | Release | Initial | Assisted | Extra minutes | Extra cost | Gains | Losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 1/34 | 33/34 | 40.6 | $8.68 | 32 | 0 |
| 1 | 2 | 35/51 | 47/51 | 33.2 | $3.67 | 12 | 0 |
| 1 | 3 | 47/71 | 66/71 | 40.4 | $9.52 | 19 | 0 |
| 1 | 4 | 68/87 | 80/87 | 48.9 | $12.80 | 12 | 0 |
| 1 | 5 | 82/123 | 102/123 | 38.9 | $9.02 | 20 | 0 |
| 2 | 1 | 1/34 | 32/34 | 47.2 | $10.46 | 31 | 0 |
| 2 | 2 | 34/51 | 48/51 | 30.1 | $5.21 | 14 | 0 |
| 2 | 3 | 48/71 | 67/71 | 30.6 | $5.86 | 19 | 0 |
| 2 | 4 | 68/87 | 82/87 | 50.9 | $13.05 | 14 | 0 |
| 2 | 5 | 83/123 | 112/123 | 49.1 | $10.70 | 29 | 0 |
| 3 | 1 | 1/34 | 32/34 | 32.7 | $7.01 | 31 | 0 |
| 3 | 2 | 34/51 | 47/51 | 27.6 | $4.66 | 13 | 0 |
| 3 | 3 | 47/71 | 66/71 | 34.9 | $7.44 | 20 | 1 |
| 3 | 4 | 67/87 | 78/87 | 34.9 | $7.18 | 11 | 0 |
| 3 | 5 | 79/123 | 109/123 | 51.7 | $16.37 | 30 | 0 |

## Verify

```sh
python3 -B scripts/verify_v1.py
PYTHONPATH=benchmark/v1/evaluation/0.5 python3 -B -m unittest discover -s tests/v1
```

[Audit](benchmark/v1/AUDIT_R5.md) · [Results and usage](site/results.json) · [Scoring receipts](site/EVALUATION_R5.json) · [Download hashes](site/RELEASE_SHA256.json) · [Runtime prerequisites](benchmark/v1/runtime/README.md)
