#!/usr/bin/env python3
"""Append the Astra 6.3 medium cohort to the published low comparison."""
import argparse
import json
from pathlib import Path

from export_astra63 import CLI, FIELDS, LONG_RATES, MODEL, RATES, audit_batch
from export_v1 import read, write

BASELINE, VERSION, DATE = '1.13.0', '1.14.0', '2026-12-11'


def export(base, evidence, output, archives):
    data, public = read(base/'results.json'), read(base/'EVALUATION_R4.json')
    assert data['version'] == public['version'] == BASELINE
    assert len(data['runs']) == 38 and len(public['jobs']) == 252
    low = [r for r in data['runs'] if r['model'] == MODEL and r['effort'] == 'low']
    assert len(low) == 3 and all(r['codex_cli_version'] == CLI for r in low)
    runs, jobs = audit_batch(evidence, archives, low[0], public['source_manifest_sha256'],
                            effort='medium', date=DATE)
    assert all(r['runtime'] == low[0]['runtime'] for r in low + runs)
    previous_sessions = {s['session_sha256'] for r in low for s in r['releases']}
    assert all(s['session_sha256'] not in previous_sessions for r in runs for s in r['releases'])
    data['runs'].extend(runs)
    public['jobs'].extend(jobs)
    assert len({(j['lane'], j['kind'], j['milestone']) for j in public['jobs']}) == len(public['jobs']) == 270
    assert sum(sum(j['counts'].values()) for j in public['jobs']) == 17725
    quote = data['pricing']['astra63']
    assert quote['model'] == MODEL and quote['tier'] == 'Standard'
    assert quote['long_context_above_input_tokens'] == 272000
    assert [quote['short'][k] for k in FIELDS] == RATES and [quote['long'][k] for k in FIELDS] == LONG_RATES
    for r in runs:
        data['comparable_costs'][r['id']] = dict(
            api_equivalent_usd=r['usage']['api_equivalent_usd'],
            reused_api_equivalent_usd=0, new_api_equivalent_usd=r['usage']['api_equivalent_usd'],
            releases=[s['usage']['api_equivalent_usd'] for s in r['releases']],
            rates=RATES, long_rates=LONG_RATES, verified_on=DATE,
            basis='Matching Astra 6.3 low and medium Standard short- and long-context rates')
    data['astra63_medium_protocol'] = dict(independent_starts=3, completion_nudges=0, reused_m1=0,
        effort='medium', candidate_cli=CLI, comparison_group='astra63-low',
        evaluator_image=data['astra63_protocol']['evaluator_image'],
        timing='Three concurrent candidates shared the host in each cohort. No timing adjustment is applied.')
    data.update(version=VERSION, date=DATE)
    q = data['qualification']
    q.update(jobs=270, scenario_outcomes=17725, snapshot_count=q['snapshot_count']+15,
             incremental_jobs=18, main_snapshot_rows=205, unique_api_snapshot_jobs=226)
    data['incremental_publication'] = dict(baseline_version=BASELINE, evaluator_changed=False, old_jobs_rerun=False,
        completed_work_verified_from_raw_evidence=True, new_unique_jobs=18, main_comparison_runs=41,
        supplementary_paired_runs=len(data['supplementary_runs']))
    public['version'] = VERSION
    write(output/'results.json', data)
    write(output/'EVALUATION_R4.json', public)
    (output/'data.js').write_text('window.BILLING_RESULTS = '+json.dumps(data)+';\n')
    print('Verified 15 fresh sessions and runtimes, five snapshots per run, and all 18 Astra 6.3 medium jobs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'evidence', 'output', 'archives'):
        parser.add_argument('--'+name, type=Path, required=True)
    export(**vars(parser.parse_args()))
