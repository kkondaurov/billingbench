#!/usr/bin/env python3
"""Build a single-revision comparison. Never borrow a case outcome from the input release."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from export_v1 import compact_result

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'benchmark/v1'
sys.path[:0] = [str(PACKAGE), str(PACKAGE / 'evaluation/0.5')]
from billing_eval.selection import SELECTED
from session_protocol import file_hashes

VERSION = '1.16.1'
PRIOR = ROOT / 'site/archive/v1.15.0'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def inventory(data):
    jobs = set()
    for r in data['runs'] + data['supplementary_runs']:
        jobs.add((r['id'], 'retained', 5))
        for s in r['releases']:
            jobs.add((s.get('evaluation_lane', r['id']), 'api', s['release']))
            if s.get('initial_evaluation_lane'):
                jobs.add((s['initial_evaluation_lane'], 'api', s['release']))
    return jobs


def select_complete(data, missing):
    """Keep whole trajectories, never individual scores or fresh-only controls."""
    for section in ('runs', 'supplementary_runs'):
        data[section] = [
            r for r in data[section]
            if all(f"{s.get('evaluation_lane', r['id'])}/{s['release']}" not in missing
                   for s in r['releases'])
        ]
    selected = data['runs'] + data['supplementary_runs']
    ids = {r['id'] for r in selected}
    models = {r['model'] for r in selected}
    data['comparable_costs'] = {k:v for k,v in data['comparable_costs'].items() if k in ids}
    pricing = data['pricing']
    pricing['rates'] = {k:v for k,v in pricing['rates'].items() if k in models}
    if 'deepseek/deepseek-v4.1-flash-1017' not in models:
        pricing.pop('deepseek_comparison', None)
        pricing.pop('deepseek_verified_on', None)
        pricing['sources'] = [s for s in pricing['sources'] if '/deepseek/' not in s]
        pricing['terra_comparison']['scope'] = (
            'All Terra max and xhigh request mixes repriced at one Standard quote. Dated Terra quotes are identical.')
    if 'amazon/ergo-1.0' not in models:
        pricing.pop('ergo', None)


def load_job(root, lane, kind, m, mode, inputs):
    tag = f'api-m{m}' if kind == 'api' else ('fresh' if mode == 'fresh' else 'retained')
    job = root / ('scores' if kind == 'api' else 'paired') / lane / tag
    result = job / 'output'
    raw = read(job / 'receipt.json')
    assert (raw['lane'], raw['kind'], raw['milestone'], raw['mode']) == (lane, kind, m, mode)
    assert raw['exit_code'] == 0 and sha(result/'summary.json') == raw['summary_sha256']
    summary = read(result / 'summary.json')
    if kind == 'api':
        assert summary['status'] == 'completed' and summary['milestone'] == m
        records = summary['results']
        case_dir = result / 'cases'
        expected = {k for k, c in SELECTED.items() if c.milestone <= m}
        script = result / 'evaluator-source/evaluate.py'
        evaluator = script.parent / 'billing_eval'
        assert sha(script) == sha(PACKAGE/'evaluate_v05.py')
    else:
        records = summary
        case_dir = result
        expected = history_keys(mode)
        evaluator = result / 'evaluator-source'
        assert sha(result/'evaluate_retained.py') == sha(PACKAGE/'evaluate_retained_v05.py')
    tree = root/('freeze' if kind=='api' else 'freeze-paired')/'evaluation/0.5/billing_eval'
    assert file_hashes(evaluator) == file_hashes(tree)
    assert len(records) == len(expected) and {c['key'] for c in records} == expected == set(raw['cases'])
    counts = Counter(c['status'] for c in records)
    assert counts == raw['counts'] and set(counts) <= {'passed', 'failed', 'error'}
    omissions = []
    for c in records:
        trace = case_dir / (c['key']+'.json')
        assert sha(trace) == raw['cases'][c['key']]
        if c['status'] != 'error':
            continue
        # A wrapper exception alone is not evidence that the program failed.
        endpoint, field = {"KeyError: 'source'": ('applications', 'source'),
                           "KeyError: 'overage_minor'": ('rated-charges', 'overage_minor')}[c['error']]
        last = read(trace)['trace'][-1]
        assert last['status'] == 200 and last['method'] == 'GET'
        assert last['path'].split('?')[0].endswith('/' + endpoint)
        rows = last['response']['data']
        assert len(rows) == 1 and isinstance(rows[0], dict) and field not in rows[0]
        omissions.append(dict(key=c['key'], endpoint=endpoint, missing_field=field,
                              classification='candidate_required_response_field_missing',
                              case_sha256=raw['cases'][c['key']]))
    reps = {c['key']: [a['status'] for a in c['repetitions']] for c in records if 'repetitions' in c}
    cases = [compact_result(c) for c in records]
    stages = range(1,6) if kind == 'retained' and mode == 'full' else [m]
    hashes = {str(n): inputs[f'{lane}/{n}'] for n in stages}
    receipt = {key:raw[key] for key in ('lane','kind','milestone','mode','summary_sha256','exit_code','counts')}
    receipt.update(input_digests=hashes, repeatability=reps, candidate_contract_errors=omissions,
                   errors=[c['key'] for c in records if c['status']=='error'],
                   results_sha256=canonical(cases))
    return receipt, cases


def history_keys(mode):
    variants = [f'm{i}-to-m5-{state}' for i in range(1,5) for state in ('draft','settled')]
    variants += ['policy-evolution', 'metering-evolution']
    kinds = ['fresh'] if mode == 'fresh' else ['fresh','upgrade']
    return {f'{kind}-{v}' for kind in kinds for v in variants}


def canonical(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',',':')).encode()).hexdigest()


def update_run(run, jobs, disputed):
    lane = run['id']
    for key in ('changes','previous_counts','retained_changes','retained_previous_counts'):
        run.pop(key, None)
    for stage in run['releases']:
        m = stage['release']
        stage.pop('changes', None)
        stage.pop('previous_counts', None)
        job, cases = jobs[stage.get('evaluation_lane',lane),'api',m]
        stage.update(cases=cases, passed=job['counts'].get('passed',0),
                     summary_sha256=job['summary_sha256'], repeatability=job['repeatability'],
                     evaluation_status='completed')
        if stage.get('initial_evaluation_lane'):
            initial, before = jobs[stage['initial_evaluation_lane'],'api',m]
            stage.update(initial_cases=before, initial_summary_sha256=initial['summary_sha256'],
                         initial_passed=initial['counts'].get('passed',0))
            changed = lambda a,b: sorted({c['key'] for c in a if c['status']=='passed'} -
                                         {c['key'] for c in b if c['status']=='passed'})
            stage['gained_cases'] = changed(cases,before)
            stage['lost_cases'] = changed(before,cases)
    final = run['releases'][-1]
    history, retained = jobs[lane,'retained',5]
    assert len(final['cases']) == 123 and final['passed'] is not None
    groups = {}
    for c in final['cases']:
        groups.setdefault(c['family'], Counter())[c['status']] += 1
    run.update(cases=final['cases'], passed=final['passed'], families=groups, repeatability=final['repeatability'],
               uncontested_passed=sum(c['status']=='passed' and c['key'] not in disputed for c in final['cases']),
               retained=retained, retained_passed=history['counts'].get('passed',0), retained_total=len(retained),
               history_mode=history['mode'],
               evidence=dict(final_summary_sha256=final['summary_sha256'],
                             retained_summary_sha256=history['summary_sha256'], snapshot_files=final['snapshot_files']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--site', type=Path, default=ROOT/'site')
    args = parser.parse_args()
    root = args.root
    site = args.site
    data = read(PRIOR/'results.json')
    assert sha(PRIOR/'results.json') == read(PRIOR/'RELEASE_SHA256.json')['results.json']
    frozen = read(root/'freeze.json')
    assert file_hashes(root/'freeze') == frozen
    history = read(root/'freeze-paired.json')
    assert file_hashes(root/'freeze-paired') == history and history.keys() == frozen.keys()
    fixture = 'evaluation/0.5/billing_eval/history.py'
    assert {k for k in frozen if frozen[k] != history[k]} == {fixture}
    assert frozen[fixture] == read(PACKAGE/'SOURCE_MANIFEST.json')['api_bundle_extras'][fixture]
    for name, digest in read(PACKAGE/'SOURCE_MANIFEST.json')['sha256'].items():
        if name.endswith(('.py', '.cjs')) or name.startswith(('candidate/', 'scaffold/')):
            assert history[name] == sha(PACKAGE/name) == digest
    staged = read(root/'inputs.json')
    if (root/'recovered.json').exists():
        staged.update(read(root/'recovered.json'))
    plan = inventory(data)
    assert len(plan) == 288
    expected = set(read(root/'missing.json')) - staged.keys()
    inputs, missing, jobs = {}, [], {}
    for lane, kind, m in sorted(plan):
        if kind != 'api':
            continue
        key = f'{lane}/{m}'
        if key not in staged:
            assert m < 5
            missing.append(key)
            continue
        hashes = file_hashes(root/'inputs'/lane/'snapshots'/f'milestone-{m}')
        assert hashes == staged[key]['files']
        inputs[key] = canonical(hashes)
    assert set(missing) == expected
    for r in data['runs'] + data['supplementary_runs']:
        for s in r['releases']:
            key = f"{s.get('evaluation_lane', r['id'])}/{s['release']}"
            if key in staged:
                files = staged[key]['files']
                assert files.items() <= s['snapshot_files'].items()
                assert all(n in ('.gitignore','erl_crash.dump') or n.startswith('requests/') or n.endswith('.md')
                           for n in s['snapshot_files'].keys() - files.keys())
                assert all(files[f['path']] == f['sha256'] for f in s['code']['files'])
            if s.get('initial_evaluation_lane'):
                first = f"{s['initial_evaluation_lane']}/{s['release']}"
                if first in staged:
                    assert all(staged[first]['files'][f['path']]==f['sha256'] for f in s['initial_code']['files'])
        shared = f"{r['id']}/1"
        if shared in staged and shared not in inputs:
            assert staged[shared]['files'] == r['releases'][0]['snapshot_files']
            inputs[shared] = canonical(staged[shared]['files'])
    select_complete(data, set(missing))
    # Rebuild dependencies after filtering: assisted M1 still needs its initial delivery.
    for lane,kind,m in sorted(inventory(data)):
        jobs[lane,kind,m] = load_job(root,lane,kind,m,'full',inputs)
    receipts = [j for j,_ in jobs.values()]
    data.pop('incremental_publication', None)
    data.update(version=VERSION, date='2026-12-12', evaluator='R5',
                qualification=dict(regression_tests=107, jobs=len(jobs), execution_failures=0,
                    evaluator_exceptions=sum(len(j['errors']) for j in receipts),
                    scenario_outcomes=sum(len(rows) for _,rows in jobs.values()),
                    full_history_suites=sum(j['kind']=='retained' and j['mode']=='full' for j in receipts),
                    unavailable_api=[]))
    for r in data['runs'] + data['supplementary_runs']:
        update_run(r,jobs,data['disputed_cases'])
    write(site/'results.json',data)
    (site/'data.js').write_text('window.BILLING_RESULTS = '+json.dumps(data,separators=(',',':'))+';\n')
    write(site/'EVALUATION_R5.json', dict(version=VERSION, evaluator='R5',
          source_manifest_sha256=sha(PACKAGE/'SOURCE_MANIFEST.json'), jobs=receipts))
    print(data['qualification'])


if __name__ == '__main__':
    main()
