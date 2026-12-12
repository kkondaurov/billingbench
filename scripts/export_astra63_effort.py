#!/usr/bin/env python3
"""Append a completed Astra 6.3 effort cohort to its published comparison."""
import argparse
import json
from pathlib import Path

from export_astra63 import CLI, FIELDS, LONG_RATES, MODEL, RATES, audit_batch
from export_v1 import read, write

PUBLICATIONS = {
    'medium': ('1.13.0', '1.14.0', '2026-12-11', 38, 252, 16567),
    'high': ('1.14.0', '1.15.0', '2026-12-12', 41, 270, 17725),
}


def export(base, evidence, output, archives, *, effort):
    baseline, version, date, old_runs, old_jobs, old_outcomes = PUBLICATIONS[effort]
    data, public = read(base/'results.json'), read(base/'EVALUATION_R4.json')
    assert data['version'] == public['version'] == baseline
    assert len(data['runs']) == old_runs and len(public['jobs']) == old_jobs
    low = [r for r in data['runs'] if r['model'] == MODEL and r['effort'] == 'low']
    assert len(low) == 3 and all(r['codex_cli_version'] == CLI for r in low)
    audit = read(evidence/'private-final-audit/COMPLETION.json') if effort == 'high' else None
    if audit:
        assert audit['status'] == 'verified_scored_completion'
        assert audit['medium_publication'] == f'v{baseline}'
        assert audit['pricing'] == data['pricing']['astra63']
    runs, jobs = audit_batch(evidence, archives, low[0], public['source_manifest_sha256'],
                            effort=effort, date=audit['launch_date'] if audit else date)
    if audit:
        assert runs == audit['runs'] and jobs == audit['jobs']
    existing = [r for r in data['runs'] if r['model'] == MODEL]
    assert all(r['runtime'] == low[0]['runtime'] for r in existing + runs)
    previous_sessions = {s['session_sha256'] for r in existing for s in r['releases']}
    assert all(s['session_sha256'] not in previous_sessions for r in runs for s in r['releases'])
    data['runs'].extend(runs)
    public['jobs'].extend(jobs)
    job_count, outcomes = old_jobs+18, old_outcomes+1158
    assert len({(j['lane'], j['kind'], j['milestone']) for j in public['jobs']}) == len(public['jobs']) == job_count
    assert sum(sum(j['counts'].values()) for j in public['jobs']) == outcomes
    quote = data['pricing']['astra63']
    assert quote['model'] == MODEL and quote['tier'] == 'Standard'
    assert quote['long_context_above_input_tokens'] == 272000
    assert [quote['short'][k] for k in FIELDS] == RATES and [quote['long'][k] for k in FIELDS] == LONG_RATES
    for r in runs:
        data['comparable_costs'][r['id']] = dict(
            api_equivalent_usd=r['usage']['api_equivalent_usd'],
            reused_api_equivalent_usd=0, new_api_equivalent_usd=r['usage']['api_equivalent_usd'],
            releases=[s['usage']['api_equivalent_usd'] for s in r['releases']],
            rates=RATES, long_rates=LONG_RATES, verified_on=date,
            basis=f'Matching Astra 6.3 low and {effort} Standard short- and long-context rates')
    data[f'astra63_{effort}_protocol'] = dict(independent_starts=3, completion_nudges=0, reused_m1=0,
        effort=effort, candidate_cli=CLI, comparison_group='astra63-low',
        evaluator_image=data['astra63_protocol']['evaluator_image'],
        timing='Three concurrent candidates shared the host in each cohort. No timing adjustment is applied.')
    data.update(version=version, date=date)
    q = data['qualification']
    q.update(jobs=job_count, scenario_outcomes=outcomes, snapshot_count=q['snapshot_count']+15,
             incremental_jobs=18, main_snapshot_rows=5*len(data['runs']),
             unique_api_snapshot_jobs=sum(j['kind']=='api' for j in public['jobs']))
    data['incremental_publication'] = dict(baseline_version=baseline, evaluator_changed=False, old_jobs_rerun=False,
        completed_work_verified_from_raw_evidence=True, new_unique_jobs=18, main_comparison_runs=len(data['runs']),
        supplementary_paired_runs=len(data['supplementary_runs']))
    public['version'] = version
    write(output/'results.json', data)
    write(output/'EVALUATION_R4.json', public)
    (output/'data.js').write_text('window.BILLING_RESULTS = '+json.dumps(data)+';\n')
    print(f'Verified 15 fresh sessions and runtimes, five snapshots per run, and all 18 Astra 6.3 {effort} jobs.')


def main(effort=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'evidence', 'output', 'archives'):
        parser.add_argument('--'+name, type=Path, required=True)
    if effort is None:
        parser.add_argument('--effort', choices=PUBLICATIONS, required=True)
    else:
        parser.set_defaults(effort=effort)
    export(**vars(parser.parse_args()))


if __name__ == '__main__':
    main()
