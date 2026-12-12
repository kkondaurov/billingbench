#!/usr/bin/env python3
"""Render the two public Markdown views from the verified R5 dataset."""
from collections import defaultdict
from statistics import mean, median
from export_r5 import ROOT, VERSION, read


def time(seconds):
    h, m = divmod(round(seconds / 60), 60)
    return f'{h}h {m:02}m'


def name(run):
    model = {'claude-opus-5-5':'Claude Opus 5.5', 'gemini-4-neon-xhigh':'Gemini 4 Neon',
             'gemini-4-carbon-high':'Gemini 4 Carbon', 'amazon/ergo-1.0':'Amazon Ergo 1.0',
             'deepseek/deepseek-v4.1-flash-1017':'DeepSeek V4.1 Flash'}.get(run['model'])
    if model is None:
        _, version, family = run['model'].split('-')
        model = f'GPT-{version} {family.title()}'
    suffix = f" ({run['cohort_label']})" if run.get('cohort_label') else ''
    return f"{model} {run['effort']}{suffix}"


def histories(rows):
    cells = []
    for total in (20, 10):
        scores = [r['retained_passed'] for r in rows if r['retained_total'] == total]
        if scores:
            result = f'{mean(scores):.1f}' if len(scores) > 1 else str(scores[0])
            cells.append(f'{result}/{total}' + (' fresh only' if total == 10 else ''))
    return '; '.join(cells)


def main():
    data = read(ROOT/'site/results.json')
    assert data['evaluator'] == 'R5' and data['version'] == VERSION
    q = data['qualification']
    groups = defaultdict(list)
    for r in data['runs']:
        groups[name(r)].append(r)

    def cost(r):
        return data['comparable_costs'].get(r['id'], r['usage'])['api_equivalent_usd']

    average = lambda rows: mean(r['passed'] for r in rows)
    table = ['| Model / effort | n | Mean M5 /123 | M5 range | Histories | Time | API cost | Prod LOC | Test LOC |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label, rows in sorted(groups.items(), key=lambda item:-average(item[1])):
        scores = [r['passed'] for r in rows]
        spread = f'{min(scores)}–{max(scores)}' if len(rows) > 1 else 'single run'
        table.append(f'| {label} | {len(rows)} | {average(rows):.1f} | {spread} | {histories(rows)} | '
                     f'{time(mean(r["seconds"] for r in rows))} | ${mean(map(cost, rows)):.2f} | '
                     f'{median(r["code"]["production"] for r in rows):,.0f} | {median(r["code"]["test"] for r in rows):,.0f} |')
    intro = f"""# Billing Bench

Can a coding agent build a B2B billing backend, then evolve it through five
releases without losing the financial history?

[Dashboard](https://kkondaurov.github.io/billingbench/) · [All runs](REPORT.md) · [Requirements and evaluator](benchmark/v1/) · [Source downloads](https://github.com/kkondaurov/billingbench/releases/tag/v{VERSION})

Five cumulative releases on an Elixir/Phoenix/PostgreSQL scaffold. Each release starts
a fresh conversation with the agent's own submitted code and available database
checkpoint. No private test feedback is given.

## Results

All {len(data['runs'])} headline submissions use evaluator R5. The final API score counts
complete scenarios. Full histories pair ten fresh starts with ten upgrades.
A fresh-only result measures the ten controls, **not** migration success.
Times, costs and scores are means; code size is the median. Ranges are observed,
not confidence intervals. Costs are comparable API equivalents, not bills.

"""
    overview = intro + '\n'.join(table) + '\n'
    notes = """
## Reading the comparison

- Terra strict and completion-assisted xhigh share three starts. Assisted submissions include one generic completion request per release after an explicit early stop. Terra max ran independently without assistance. Three additional M1-only branches appear separately in the report.
- Codex, Claude Code, OpenCode and Antigravity differ in tooling, runtime and reasoning controls. Astra 6.3 low, medium and high use the same CLI and price schedule. Model comparisons across harnesses are not controlled experiments.
- Original GPT-6 Astra and Sol and the first Opus reuse their own first release. Their totals include that work. Build times include tool waits and shared-host overlap; they exclude evaluation and quota pauses. No contention penalty is assumed.
- Prices use archived usage, including available retries, not subscription charges. DeepSeek costs use one common Reka rate; the report also shows dated estimates. Unrecorded interrupted requests may be missing. Ergo resumed M1 once after its output cap; usage includes both attempts and 30-minute cache writes.
- Production LOC includes application code, database migrations and application workers, including the Python worker in Astra 6.2 #2. Tests are counted separately. Physical lines include comments and blanks.
"""
    verify = """
## Verify

```sh
python3 -B scripts/verify_v1.py
PYTHONPATH=benchmark/v1/evaluation/0.5 python3 -B -m unittest discover -s tests/v1
```

[Audit](benchmark/v1/AUDIT_R5.md) · [Results and usage](site/results.json) · [Scoring receipts](site/EVALUATION_R5.json) · [Download hashes](site/RELEASE_SHA256.json) · [Runtime prerequisites](benchmark/v1/runtime/README.md)
"""
    (ROOT/'README.md').write_text(overview + notes + verify)
    details = [overview.replace('# Billing Bench', f'# Billing Bench v{VERSION}: results', 1).replace('[All runs](REPORT.md)', '[Overview](README.md)'), notes,
               f"""## Coverage

{q['jobs']} unique scoring jobs, {q['scenario_outcomes']:,} outcomes, {q['execution_failures']} incomplete jobs.
{q['full_history_suites']} full history suites. Every final submission ran all 123 API cases.
{len(q['unavailable_api'])} earlier snapshots were unavailable (marked **n/a**); they contribute no scores.
{q['evaluator_exceptions']} case errors are nonpasses, included in the applicable denominators.
Shared snapshots are counted once. All code, timing and token counts describe the original
submissions, not a new generation of model responses.

The /121 sensitivity column excludes the two disputed cases about zero-net termination
and closed-month corrections for every implementation. It does not change the /123 scores.
Four ID-sensitive cases must pass all eight trials. One failed prerequisite can block
several workflows. These scores are not counts of independent bugs.
"""]
    for title, section in [('Headline runs', 'runs'), ('Terra: assistance at M1 only', 'supplementary_runs')]:
        details += [f'## {title}', '', '| Run | M1 /34 | M2 /51 | M3 /71 | M4 /87 | M5 /123 | /121 | Histories | Time | Dated | Comparable | Prod LOC | Test LOC | Input tokens | Output tokens |',
                    '|---|' + '---:|' * 14]
        for r in data[section]:
            grades = ' | '.join(str(s['passed']) if s['passed'] is not None else 'n/a' for s in r['releases'])
            u = r['usage']
            details.append(f'| {name(r)} #{r["sample"]} | {grades} | {r["uncontested_passed"]} | {histories([r])} | '
                           f'{time(r["seconds"])} | ${u["api_equivalent_usd"]:.2f} | ${cost(r):.2f} | '
                           f'{r["code"]["production"]:,} | {r["code"]["test"]:,} | {u["input_tokens"]:,} | {u["output_tokens"]:,} |')
        details.append('')
    details += ['## Terra: paired delivery and completion', '',
                'Each initial delivery starts from the same prefix as its completion attempt. The latest submission carried forward regardless of score.', '',
                '| Run | Release | Initial | Assisted | Extra minutes | Extra cost | Gains | Losses |', '|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in data['runs']:
        if r['protocol'] != 'completion-assisted-handoff':
            continue
        for s in r['releases']:
            details.append(f'| {r["sample"]} | {s["release"]} | {s["initial_passed"]}/{s["total"]} | {s["passed"]}/{s["total"]} | '
                           f'{s["additional_seconds"]/60:.1f} | ${s["additional_usage"]["api_equivalent_usd"]:.2f} | '
                           f'{len(s["gained_cases"])} | {len(s["lost_cases"])} |')
    (ROOT/'REPORT.md').write_text('\n'.join(details) + '\n' + verify)


if __name__ == '__main__':
    main()
