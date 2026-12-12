# Billing Bench

Can a coding agent build a B2B billing backend, then evolve it through five
releases without losing the financial history?

[Dashboard](https://kkondaurov.github.io/billingbench/) · [All runs](REPORT.md) · [Requirements and evaluator](benchmark/v1/) · [Source downloads](https://github.com/kkondaurov/billingbench/releases/tag/v1.16.0)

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

## Verify

```sh
python3 -B scripts/verify_v1.py
PYTHONPATH=benchmark/v1/evaluation/0.5 python3 -B -m unittest discover -s tests/v1
```

[Audit](benchmark/v1/AUDIT_R5.md) · [Results and usage](site/results.json) · [Scoring receipts](site/EVALUATION_R5.json) · [Download hashes](site/RELEASE_SHA256.json) · [Runtime prerequisites](benchmark/v1/runtime/README.md)
