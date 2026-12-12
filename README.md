# Billing Bench

Can a coding agent build a B2B billing backend, then evolve it through five
releases without losing the financial history?

**[Results dashboard](https://kkondaurov.github.io/billingbench/)**

Seventeen completed trajectories: three each of GPT-6 Astra low, GPT-6.1 Sol
xhigh, GPT-6 Sol xhigh and GPT-6 Luna xhigh, plus two Claude Opus 5.5 xhigh
and three DeepSeek V4.1 Flash high.
Terra xhigh adds three strict one-turn runs and three completion-assisted follow-ups
from those same starts. These are separate protocol cohorts, not six independent
samples. Three independent Terra max runs form a separate zero-nudge cohort.
Three independent runs each of GPT-6.2 Sol xhigh, GPT-6.2 Astra low, and
GPT-6.3 Astra low, medium and high form separate cohorts. One run each of Gemini 4 Neon xhigh,
Gemini 4 Carbon high, and Amazon Ergo 1.0 xhigh brings the total to 44 headline rows, plus three earlier
M1-only-assisted supplementary branches.
Each release starts a fresh conversation. OpenAI models use Codex CLI; Opus
uses Claude Code; DeepSeek uses OpenCode 1.18.31 with Reka on OpenRouter;
Neon and Carbon use Antigravity CLI 1.5.12; Ergo uses OpenCode 1.18.31
through OpenRouter pinned to Bedrock Global.

## Results

| Model / effort | Runs | Mean API /123 | Mean histories /20 | Mean time | Mean API cost | Median prod LOC | Median test LOC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6.3 Astra high | 3 | 118.0 | 18.7 | 1h 21m | $24.16 | 9,343 | 3,083 |
| GPT-6.3 Astra medium | 3 | 120.3 | 17.3 | 1h 03m | $18.34 | 7,928 | 2,226 |
| GPT-6.3 Astra low | 3 | 117.7 | 18.0 | 54m | $15.60 | 7,687 | 1,986 |
| GPT-6.2 Astra low | 3 | 119.0 | 19.0 | 1h 57m | $24.82 | 9,276 | 1,364 |
| Gemini 4 Carbon high | 1 | 118 | 19 | 7h 07m | $45.95 | 42,563 | 19,145 |
| Gemini 4 Neon xhigh | 1 | 111 | 19 | 4h 49m | $64.62 | 44,331 | 12,964 |
| GPT-6 Astra low | 3 | 110.7 | 18.0 | 2h 59m | $54.29 | 10,419 | 4,850 |
| GPT-6.1 Sol xhigh | 3 | 110.0 | 16.3 | 5h 20m | $13.63 | 13,266 | 6,527 |
| GPT-6.2 Sol xhigh | 3 | 107.0 | 17.7 | 2h 24m | $10.65 | 14,622 | 3,906 |
| GPT-6.1 Terra max, no nudges | 3 | 108.7 | 19.3 | 4h 08m | $18.44 | 16,516 | 8,397 |
| Claude Opus 5.5 xhigh | 2 | 106.0 | 19.5 | 3h 34m | $79.88 | 21,610 | 7,756 |
| GPT-6.1 Terra xhigh, completion-assisted | 3 paired | 107.7 | 18.3 | 3h 29m | $45.00 | 20,415 | 12,622 |
| GPT-6 Sol xhigh | 3 | 79.0 | 18.0 | 5h 21m | $46.12 | 14,282 | 7,137 |
| Amazon Ergo 1.0 xhigh | 1 | 51 | 15 | 4h 19m | $28.95 | 30,846 | 5,209 |
| DeepSeek V4.1 Flash high | 3 | 40.0 | 7.7 | 3h 54m | $17.52 | 21,033 | 4,745 |
| GPT-6 Luna xhigh | 3 | 40.0 | 5.7 | 7h 12m | $3.08 | 16,880 | 4,038 |
| GPT-6.1 Terra xhigh, strict one-turn | 3 | 1.0 | 0.0 | 0h 09m | $0.88 | 2,666 | 1,094 |

Astra 6.3 high set a best single-run API score of 122/123, with an observed
range of 113–122. Compared with medium it averaged 2.3 fewer API passes,
1.3 more retained histories, 29% more time, and 32% higher API-equivalent
cost at matching rates.

Astra 6.3 medium passed 119–121 API cases and 14–19 retained histories.
It averaged 2.7 more final API passes than low, with 18% more implementation
time and 18% higher API-equivalent cost at matching rates. The CLI, runtime
images, and evaluator were unchanged.

Astra 6.3 low reached 116–120 API passes and 18 retained histories on each run.
It averaged 54% less implementation time and 37% lower API-equivalent cost than
Astra 6.2 on matching Standard rates. The scoring runtime and evaluator were
the same; the candidate CLI changed from 0.169.0 to 0.177.1.

Astra 6.2 reached 117–121 API passes and 17–20 retained histories. Compared
with the earlier Astra low cohort, it averaged 8.3 more passes, 35% less
implementation time and 54% lower API-equivalent cost at dated model prices.
Both use low effort; the cohorts differ in CLI, runtime and R1 reuse.
Run #2's production LOC includes its Python billing code behind the Elixir API.

Sol 6.2 averaged three fewer final API passes and 1.3 more retained histories
than Sol 6.1, at 55% less implementation time and 22% lower API-equivalent cost.
The two versions use the same Standard rate card but different CLI/runtime
setups, so the time difference is not attributable to the model alone.

Sol 6.1 approaches Astra's final API correctness at a much lower API-equivalent
cost; Astra finishes faster. Sol 6.1 passes 109-111 cases versus Astra's 105-117
and Sol 6's 71-88. Opus's two results are within Astra's range, at a higher
cost. Luna is much cheaper but substantially less correct. No run passes the
entire API suite. Terra effort cohorts differ in date and delivery protocol, so
their comparison does not isolate effort alone.
DeepSeek scores 50, 12 and 58 API cases and 3, 2 and 18 histories. Times span
3h 06m-4h 50m; production/test LOC span 20,478-25,013 / 4,743-5,553.
The three token mixes cost $15.73-$19.01 at one common Reka quote. This observed
spread does not establish stable population variance. Run #3's four final
candidate response-contract errors remain non-passes, not missing evaluations.

DeepSeek headline costs use $0.08/M uncached input, $0.08/M cached input and
$0.80/M output, verified 24 October 2026 at 01:14 UTC. Other models retain
their dated verified quotes. The report preserves each original SDK estimate
and reprices all three DeepSeek token mixes at every dated quote.

Time and cost include all five releases, including reused R1 for Astra, Sol 6
and Opus #1. Luna, Sol 6.1, Opus #2 and DeepSeek implement all five releases in new trajectories,
carrying their code forward between releases. The dashboard
separates reused and new work. Sol 6.1 uses CLI 0.159.0 versus 0.155.1 for the
older OpenAI runs, so this is not an isolated model-only comparison.
Costs are standard API equivalents, not subscription bills. LOC counts physical
lines including comments/blanks. Shared-host build time is not a controlled
latency benchmark. Two disputed API checks are also reported separately.

Terra max scores 114, 101 and 111/123 with histories 20, 20 and 18/20, without
completion nudges. Times span 3h 55m-4h 21m, API equivalents $16.33-$22.25,
production LOC 16,121-17,269 and test LOC 8,290-8,708. Run #2 explicitly left
M5 unfinished; its submission remains in the comparison. All three started
independently, not from the xhigh runs. Timing excludes the host readout recovery
wait after M1; the recovery preserved completed sessions without extra model turns.

Terra's strict xhigh runs explicitly stopped incomplete at every release, without a
runner timeout, context exhaustion or usage cutoff. One generic same-session
completion request per release raised final scores to 102, 112 and 109/123 and
histories to 15, 20 and 20/20. Assisted time spans 3h 15m-3h 38m, costs
$43.97-$46.26, production LOC 19,491-25,148 and test LOC 6,320-22,712.
Time/cost include initial work and all five nudges. The intermediate M1-only
branches score 37,43,35/123 with 8/20 histories each; they are not in these means.
These observed three-run ranges are not stable estimates of population variance.
Terra uses Codex CLI 0.164.0 and the rebuilt VZ runtime; comparisons with older
CLI/runtime cohorts do not isolate model weights. Parallel work shared the host,
with no measured contention penalty or provider/host time split.

Terra Standard API rates were verified at launch on 26 October and again on
27 October and 8 November: $1/M uncached input, $0.05/M cached input and $5/M output, with
2x input/cache and 1.5x output on actual requests above 272K input. Dated and
common comparison rates are identical across max and xhigh; resumed cumulative counters are never added twice,
and reasoning is already included in output. These are archived-request API
equivalents, not subscription bills; unrecorded interrupted usage may be missing.

Ergo resumed M1 once in the same session after hitting the output cap.
Time and cost include both M1 attempts; the estimate includes Bedrock cache writes.

## Publication v1.15.0

- [Full report, per-run metrics and limitations](REPORT.md)
- [Benchmark definition and commands](benchmark/v1/README.md)
- [Candidate packets](benchmark/v1/candidate/0.5/manifest.json)
- [Evaluator audit and controls](benchmark/v1/AUDIT_R4.md)
- [Machine-readable results, tokens, hashes and per-case outcomes](site/results.json)
- [Release and final application sources](https://github.com/kkondaurov/billingbench/releases/tag/v1.15.0)
- [Previous Astra 6.3 medium report](https://kkondaurov.github.io/billingbench/archive/v1.14.0/)
- [Previous Astra 6.3 low report](https://kkondaurov.github.io/billingbench/archive/v1.13.0/)
- [Previous Ergo report](https://kkondaurov.github.io/billingbench/archive/v1.12.0/)
- [Previous Carbon report](https://kkondaurov.github.io/billingbench/archive/v1.11.0/)
- [Previous Neon report](https://kkondaurov.github.io/billingbench/archive/v1.10.0/)
- [Previous Astra 6.2 report](https://kkondaurov.github.io/billingbench/archive/v1.9.0/)
- [Previous Sol 6.2 report](https://kkondaurov.github.io/billingbench/archive/v1.8.0/)
- [Previous Terra max report](https://kkondaurov.github.io/billingbench/archive/v1.7.0/)
- [Previous Terra xhigh report](https://kkondaurov.github.io/billingbench/archive/v1.6.0/)
- [Previous seventeen-run report](https://kkondaurov.github.io/billingbench/archive/v1.5.0/)
- [Previous fifteen-run report](https://kkondaurov.github.io/billingbench/archive/v1.4.0/)
- [Previous fourteen-run report](https://kkondaurov.github.io/billingbench/archive/v1.3.0/)
- [Previous thirteen-run R4 report](https://kkondaurov.github.io/billingbench/archive/v1.2.0/)
- [Previous ten-run report](https://kkondaurov.github.io/billingbench/archive/v1.1.0/)
- [Archived continuous-session report](https://kkondaurov.github.io/billingbench/archive/v1.0.0/)

All 65 release snapshots and thirteen retained-history suites were rescored
with one frozen R4 evaluator. No candidate implementation changed. The
five-release requirements are unchanged; historical tags and cohorts remain
preserved separately. Opus #2 adds six completed evaluations under the same R4
sources, with zero exceptions; the original 78 jobs were not rerun.
Actual Claude Code versions were 2.1.283 (#1) and 2.1.285 (#2). The second run
starts fresh at R1 and passes 105/123 API cases and 20/20 histories. Its time
includes all nine invocation attempts and excludes 42h 45m of quota waits.
Its archive estimate of $82.21 includes $0.12 in observed interrupted-request
usage absent from the $82.08 CLI counters; final interrupted output is unknown.

DeepSeek adds eighteen complete evaluations under unchanged frozen R4 sources,
bringing the comparison to 102 jobs and 6,562 scenario outcomes. Run #3 has 13
preserved candidate-contract error occurrences across R2-R5. All its evaluation
processes exited zero with complete inventories. Run #1's readout recovered a
post-scoring supervisor parsing failure; no candidate or evaluator was rerun.
The run-start Reka quote was $0.15/M uncached input, $0.003/M cached input and
$0.60/M output, including reasoning; #2 froze $0.08/$0.004/$0.40 and #3
$0.08/$0.08/$0.80. Pricing changed during #2; its exact bill needs receipts.
The SDK estimate is not native billing and
can miss unarchived interrupted-request usage. Its rebuilt VZ/aarch64 runtime
uses Elixir 1.20.2 / OTP 29.0.4: the older QEMU image was no longer available.
Harness, runtime and requested reasoning differences are not controlled away.

Terra xhigh adds 60 unique scoring jobs, including each before/after submission and
all three sets of histories; max adds 18 jobs. Sol 6.2 and Astra 6.2 each add 18
jobs; Neon, Carbon and Ergo add six each. There are 234 jobs and 15,409 outcomes overall. Reused R1
receipts are counted once. All Terra jobs have complete case inventories and
zero case errors; the 13 earlier DeepSeek contract errors remain unchanged.
The R4 evaluator, previous 34 headline rows, three supplementary branches and
228 receipts were not changed or
rerun. All original, intermediate and assisted artifacts are retained separately.

## Verify

```sh
python3 -B scripts/verify_v1.py
PYTHONPATH=benchmark/v1/evaluation/0.5 python3 -B -m unittest discover -s tests/v1
node scripts/check_site.cjs # requires Playwright and Chromium
```

The static report is `site/index.html` and opens directly from disk. GitHub Pages
deploys the same files. Export scripts read preserved local evidence and publish
sanitized application sources, not raw sessions, credentials or workspaces.

Original container image IDs and prerequisites are documented in
[runtime/README.md](benchmark/v1/runtime/README.md); images are not distributed.
Earlier `docs/0.1/` design notes are historical, not the v1 contract. This is an
independent synthetic benchmark, not a claim of accounting-standard compliance.
