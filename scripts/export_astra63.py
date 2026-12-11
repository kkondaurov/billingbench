#!/usr/bin/env python3
"""Append the three Astra 6.3 runs from the locally frozen R4 batch."""
import argparse
import json
from pathlib import Path

from export_astra62 import measure_code
from export_sol62 import IMAGE as EVALUATOR_IMAGE, audit_fresh_runs
from export_terra import hashes
from export_v1 import read, sha, write

MODEL, EFFORT, CLI = 'gpt-6.3-astra', 'low', '0.177.1'
GROUP, BASELINE, VERSION, DATE = 'astra63-low', '1.12.0', '1.13.0', '2026-12-11'
RATES, LONG_RATES = [8, .4, 40], [16, .8, 60]
FIELDS = ('uncached_input', 'cached_input', 'output')
PRICE_URL = 'https://developers.openai.com/api/docs/models/gpt-6.3-astra'
FREEZE_SHA = '83eceb570fc96cfa6e04e6dc3c11df05bda621c71b545b85101c1f5fe8d79dad'
LABELS = [f'{GROUP}-{n:02}' for n in (1, 2, 3)]


def audit_batch(evidence, archives, baseline, manifest_sha256, *, effort, date):
    group = f'astra63-{effort}'
    labels = [f'{group}-{n:02}' for n in (1, 2, 3)]
    freeze = evidence/'frozen'
    source = freeze/'benchmark/v1'
    assert sha(evidence/'FROZEN.json') == FREEZE_SHA
    assert hashes(freeze) == read(evidence/'FROZEN.json')['files']
    manifest = source/'SOURCE_MANIFEST.json'
    assert sha(manifest) == manifest_sha256
    assert all(sha(source/p) == digest for p, digest in read(manifest)['sha256'].items())
    ready, screen, runtime, launch = (read(evidence/f'{n}.json')
        for n in ('READY', 'SCREEN', 'RUNTIME', 'LAUNCH_VERIFIED'))
    assert (ready['status'], ready['model'], ready['effort'], ready['cli_version']) == ('ready', MODEL, effort, CLI)
    assert ready['image'] == runtime['candidate_image']
    assert ready['evaluator_image'] == runtime['evaluator_image'] == EVALUATOR_IMAGE
    assert ready['runtime_sha256'] == sha(evidence/'RUNTIME.json') and runtime['single_added_layer']
    assert ready['dockerfile_sha256'] == runtime['dockerfile_sha256'] == sha(evidence/'image/Dockerfile')
    assert ready['frozen_manifest_sha256'] == FREEZE_SHA
    preflight = evidence/'preflight-cli177/PREFLIGHT.json'
    assert ready['preflight_sha256'] == sha(preflight)
    assert read(preflight)['turn_context'] == dict(model=MODEL, effort=effort)
    assert read(preflight)['status'] == 'verified'
    assert (ready['fresh_m1'], ready['protocol'], ready['completion_nudges']) == (True, 'handoff', 0)
    assert ready['labels'] == labels and ready['through'] == 5 and ready['scheduled_evaluations'] == 18
    assert all(sha(evidence/name) == digest for name, digest in ready['adapter_sha256'].items())
    assert screen['status'] == 'completed_pending_outcome_audit' and len(screen['evaluations']) == 18
    assert set(screen['candidates']) == set(launch['lanes']) == set(labels)
    assert screen['pid'] == launch['pid'] == read(evidence/'LAUNCH.json')['pid']
    assert launch['ready_sha256'] == sha(evidence/'READY.json')

    return audit_fresh_runs(evidence, source, baseline, archives,
        model=MODEL, effort=effort, labels=labels, group=group, rates=RATES, date=date,
        pricing_date=date, cli=CLI, image=ready['image'], launch_runs=launch['lanes'],
        metrics=measure_code, evaluator_image=EVALUATOR_IMAGE)


def export(base, evidence, output, archives):
    data, public = read(base/'results.json'), read(base/'EVALUATION_R4.json')
    assert data['version'] == public['version'] == BASELINE
    assert len(data['runs']) == 35 and len(public['jobs']) == 234
    runs, jobs = audit_batch(evidence, archives, data['runs'][0], public['source_manifest_sha256'],
                            effort=EFFORT, date=DATE)
    data['runs'].extend(runs)
    public['jobs'].extend(jobs)
    assert len({(j['lane'], j['kind'], j['milestone']) for j in public['jobs']}) == len(public['jobs']) == 252
    assert sum(sum(j['counts'].values()) for j in public['jobs']) == 16567

    prior = data['pricing']['astra62']
    assert [prior['short'][k] for k in FIELDS] == RATES and [prior['long'][k] for k in FIELDS] == LONG_RATES
    assert prior['long_context_above_input_tokens'] == 272000
    data['pricing']['rates'][MODEL] = RATES
    data['pricing']['astra63'] = dict(model=MODEL, verified_on=DATE, source=PRICE_URL, tier='Standard',
        basis='USD per million tokens, API equivalents only', long_context_above_input_tokens=272000,
        short=dict(zip(FIELDS, RATES)), long=dict(zip(FIELDS, LONG_RATES)))
    for r in data['runs']:
        if r['model'] in (MODEL, 'gpt-6.2-astra') and r['effort'] == EFFORT:
            data['comparable_costs'][r['id']] = dict(
                api_equivalent_usd=r['usage']['api_equivalent_usd'],
                reused_api_equivalent_usd=r['reused_usage']['api_equivalent_usd'],
                new_api_equivalent_usd=r['new_usage']['api_equivalent_usd'],
                releases=[s['usage']['api_equivalent_usd'] for s in r['releases']],
                rates=RATES, long_rates=LONG_RATES, verified_on=DATE,
                basis='Matching Astra 6.2 and 6.3 Standard short- and long-context rates')
    data['astra63_protocol'] = dict(independent_starts=3, completion_nudges=0, reused_m1=0, effort=EFFORT,
        candidate_cli=CLI, comparison_cli='0.169.0', evaluator_image=EVALUATOR_IMAGE,
        timing='Three concurrent candidates shared the host. No timing adjustment is applied.')
    data.update(version=VERSION, date=DATE)
    q = data['qualification']
    q.update(jobs=252, scenario_outcomes=16567, snapshot_count=q['snapshot_count']+15,
             incremental_jobs=18, main_snapshot_rows=190, unique_api_snapshot_jobs=211)
    data['incremental_publication'] = dict(baseline_version=BASELINE, evaluator_changed=False, old_jobs_rerun=False,
        completed_work_verified_from_raw_evidence=True, new_unique_jobs=18, main_comparison_runs=38,
        supplementary_paired_runs=len(data['supplementary_runs']))
    public['version'] = VERSION
    write(output/'results.json', data)
    write(output/'EVALUATION_R4.json', public)
    (output/'data.js').write_text('window.BILLING_RESULTS = '+json.dumps(data)+';\n')
    print('Verified 15 fresh sessions and runtimes, five snapshots per run, and all 18 Astra 6.3 jobs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'evidence', 'output', 'archives'):
        parser.add_argument('--'+name, type=Path, required=True)
    export(**vars(parser.parse_args()))
