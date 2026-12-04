#!/usr/bin/env python3
"""Verify and append the Ergo xhigh run from archived local evidence."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from export_r3 import DISPUTED, FIELDS
from export_sol62 import FREEZE_HASH
from export_terra import TOTALS, hashes
from export_terra_max import checked_job
from export_v1 import archive, code_metrics, compact_result, read, sha, write

LANE, MODEL = 'ergo-xhigh-01', 'amazon/ergo-1.0'
PROVIDER = 'amazon-bedrock/global'
BASELINE, VERSION, DATE = '1.11.0', '1.12.0', '2026-12-04'
PRICE_URL = 'https://aws.amazon.com/products/ergo/pricing/'
RATES, CACHE_WRITE_RATE = (1, .03, 3), 1.25
USAGE_FIELDS = (*FIELDS[:6], 'cache_write_30m_tokens', 'api_equivalent_usd')


def session_usage(session_path):
    rows = [m['info'] for m in read(session_path)['messages'] if m['info']['role'] == 'assistant']
    assert rows and len({m['id'] for m in rows}) == len(rows)
    uncached = cached = written = generated = reasoning = 0
    for row in rows:
        assert (row['providerID'], row['modelID'], row['variant']) == ('openrouter', MODEL, 'xhigh')
        t = row['tokens']
        uncached += t['input']
        cached += t['cache']['read']
        written += t['cache']['write']
        generated += t['output']
        reasoning += t['reasoning']
    subtotal = (uncached + cached * Decimal('.03') + 3 * (generated + reasoning)) / 1_000_000
    assert abs(float(subtotal) - sum(m['cost'] for m in rows)) < 1e-8
    estimate = subtotal + (written * Decimal('1.25')) / 1_000_000
    return dict(input_tokens=uncached+cached+written, cached_input_tokens=cached,
                cache_write_5m_tokens=0, cache_write_1h_tokens=0, cache_write_30m_tokens=written,
                output_tokens=generated+reasoning, reasoning_output_tokens=reasoning,
                requests=None, api_equivalent_usd=float(estimate), boundary_verified=True,
                source_sha256={'opencode_archive': sha(session_path)})


def sum_usage(stages):
    return {**{k: sum(s['usage'][k] for s in stages) for k in USAGE_FIELDS},
            'requests': None if stages else 0, 'boundary_verified': True}


def export(base, evidence, freeze, output, archives):
    data, public = read(base/'results.json'), read(base/'EVALUATION_R4.json')
    assert data['version'] == public['version'] == BASELINE
    assert len(data['runs']) == 34 and len(public['jobs']) == 228
    assert sha(freeze/'MANIFEST.json') == FREEZE_HASH
    assert hashes(freeze/'harness') == read(freeze/'MANIFEST.json')['harness_sha256']
    source = freeze/'harness/benchmark/v1'
    packet, frozen = hashes(source/'candidate/0.5'), hashes(source/'evaluation/0.5/billing_eval')
    root = evidence/'run'
    state, screen, ready = read(root/'status.json'), read(evidence/'SCREEN.json'), read(evidence/'READY.json')
    assert (state['status'], screen['status'], ready['status']) == ('completed', 'completed', 'ready')
    assert screen['scope_stop_reached'] and len(screen['evaluations']) == 6 and not state['delegation']
    assert (state['model'], state['effort'], state['harness'], state['protocol']) == (
        'openrouter/'+MODEL, 'xhigh', 'opencode', 'handoff')
    assert hashes(root/'inputs') == packet
    stages = state['completed']
    assert len(stages) == len({s['session_id'] for s in stages}) == len({s['runtime_container_id'] for s in stages}) == 5
    prov = [json.loads(line) for line in (root/'provisioning.jsonl').read_text().splitlines()]
    assert {p['container_id'] for p in prov} == {s['runtime_container_id'] for s in stages}
    for p in prov:
        assert (p['model'], p['effort'], p['opencode_version']) == ('openrouter/'+MODEL, 'xhigh', '1.18.31')
        options = p['config']['provider']['openrouter']['models'][MODEL]['options']
        assert options['reasoning'] == {'effort': 'xhigh'}
        assert options['provider'] == {'only': [PROVIDER], 'allow_fallbacks': False, 'require_parameters': True}

    checkpoint = evidence/'length-checkpoints/1'
    assert screen['length_continuations'] == {'1': 1}
    interrupted, original_runtime = read(checkpoint/'status.json'), read(checkpoint/'runtime.json')
    original, = interrupted['attempts']
    assert interrupted['session_id'] == stages[0]['session_id']
    assert original_runtime['container_id'] == stages[0]['runtime_container_id']
    assert (interrupted['milestone'], interrupted['status'], original['finish_reason']) == (1, 'failed', 'length')
    original_log = Path(original['log'])
    assert original_log.parent == root/'logs' and sha(original_log) == sha(checkpoint/'logs'/original_log.name)
    last = json.loads(original_log.read_text().splitlines()[-1])
    assert last['type'] == 'step_finish'
    assert last['part']['reason'] == 'length'
    cap = ready['output_environment']['OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX']
    assert int(cap) == last['part']['tokens']['output'] + last['part']['tokens']['reasoning'] == 131072
    assert all(a['log'] != original['log'] for a in stages[0]['attempts'])

    def job(name, n, expected):
        path = root/'evaluation'/name
        retained = name == 'retained'
        rows = checked_job(path, expected, retained)
        assert hashes(path/('evaluator-source' if retained else 'evaluator-source/billing_eval')) == frozen
        destination = path/('evaluate_retained.py' if retained else 'evaluator-source/evaluate.py')
        assert sha(destination) == sha(source/('evaluate_retained_v05.py' if retained else 'evaluate_v05.py'))
        counts = dict(Counter(r['status'] for r in rows))
        receipt = screen['evaluations'][name]
        assert (receipt['status'], receipt['case_counts'], receipt['exit_code']) == ('completed', counts, 0)
        repeatability = {r['key']: [p['status'] for p in r['repetitions']] for r in rows if 'repetitions' in r}
        meta = dict(lane=LANE, kind='retained' if retained else 'api', milestone=n,
                    summary_sha256=sha(path/'summary.json'), counts=counts, old_counts=None, changes=[],
                    uncontested_counts=dict(Counter(r['status'] for r in rows if r['key'] not in DISPUTED)),
                    repeatability=repeatability, exceptions=0, complete_case_inventory=True,
                    evaluation_basis='Unchanged frozen R4', exit_code=0)
        public['jobs'].append(meta)
        cases = [compact_result(r) for r in rows]
        for case in cases:
            if case['key'] in DISPUTED:
                case['interpretation'] = 'disputed-contract-expectation'
        return cases, meta

    releases, baseline = [], data['runs'][0]
    for n, stage in enumerate(stages, 1):
        snapshot = root/'snapshots'/f'milestone-{n}'
        assert stage['milestone'] == n and Path(stage['snapshot']) == snapshot and hashes(snapshot) == stage['sha256']
        assert all(sha(snapshot/name) == digest for name, digest in stage['input_receipt']['sha256'].items())
        runtime = read(root/('runtime.json' if n == 5 else f'runtimes/milestone-{n}.json'))
        assert runtime['container_id'] == stage['runtime_container_id'] and runtime['image_id'] == ready['image']
        checkpoint_entries = read(root/f'databases/milestone-{n}/manifest.json')
        assert {db['database'] for db in checkpoint_entries} == {'field_desk', 'field_desk_test'}
        for db in checkpoint_entries:
            db_path = root/f'databases/milestone-{n}'/(db['database']+'.dump')
            assert db_path == Path(db['path']) and sha(db_path) == db['sha256']
        if n == 5:
            end = read(root/'FINAL_RUNTIME.json')
            assert end['stopped'] and end['runtime_container_id'] == runtime['container_id']
            assert end['database_checkpoint'] == checkpoint_entries
        assert Path(read(root/f'evaluation/api-m{n}/summary.json')['snapshot']) == snapshot
        cases, meta = job(f'api-m{n}', n, baseline['releases'][n-1]['cases'])
        usage = session_usage(root/'sessions'/(stage['session_id']+'.json'))
        releases.append(dict(release=n, seconds=stage['seconds']+(original['seconds'] if n == 1 else 0),
            length_continuations=int(n == 1), reused=False, completion_nudges=0, usage=usage, code=code_metrics(snapshot),
            snapshot_files=stage['sha256'], session_sha256=hashlib.sha256(stage['session_id'].encode()).hexdigest(),
            cases=cases, passed=meta['counts']['passed'], total=TOTALS[n-1], summary_sha256=meta['summary_sha256'],
            previous_counts=None, changes=[], repeatability=meta['repeatability']))
    retained, history = job('retained', 5, baseline['retained'])
    final = releases[-1]
    families = {}
    for case in final['cases']:
        families.setdefault(case['family'], Counter()).update([case['status']])
    file = LANE+'-m5-source.tar.gz'
    archive(root/'snapshots/milestone-5', archives/file)
    seconds, usage = sum(r['seconds'] for r in releases), sum_usage(releases)
    data['runs'].append(dict(id=LANE, model=MODEL, effort='xhigh', sample=1, group_id='ergo-xhigh',
        protocol='fresh-session-per-release', harness='OpenCode', opencode_version='1.18.31', cohort=DATE,
        provider='Amazon Bedrock Global', independent_fresh_m1=True, completion_nudges=0,
        length_continuations=1, pricing_rates=list(RATES), cache_write_30m_rate=CACHE_WRITE_RATE,
        pricing_verified_on=DATE, runtime=dict(image=ready['image'], virtualization='VZ/aarch64',
            elixir='1.20.2', otp='29.0.4', postgres='17.11', candidate_memory_gib=8),
        releases=releases, seconds=seconds, reused_seconds=0, new_seconds=seconds,
        usage=usage, reused_usage=sum_usage([]), new_usage=usage, code=final['code'], passed=final['passed'], total=123,
        retained_passed=history['counts']['passed'], retained_total=20,
        uncontested_passed=sum(c['status']=='passed' and c['key'] not in DISPUTED for c in final['cases']),
        uncontested_total=121, cases=final['cases'], families=families, retained=retained, repeatability=final['repeatability'],
        previous_counts=None, changes=[], retained_changes=[], retained_previous_counts=None,
        source_archive=dict(file=file, sha256=sha(archives/file)), evidence=dict(final_summary_sha256=final['summary_sha256'],
            retained_summary_sha256=history['summary_sha256'], snapshot_files=final['snapshot_files']),
        cost_limitation='Archived OpenCode tokens at Bedrock Global rates, including cache writes; not an invoice.'))
    jobs = public['jobs']
    assert len({(j['lane'], j['kind'], j['milestone']) for j in jobs}) == len(jobs) == 234
    outcomes = sum(sum(j['counts'].values()) for j in jobs)
    assert outcomes == 15409
    data['pricing']['rates'][MODEL] = list(RATES)
    data['pricing']['ergo'] = dict(verified_on=DATE, source=PRICE_URL, api_token_rates=list(RATES),
                                   cache_write_30m_rate=CACHE_WRITE_RATE)
    data.update(version=VERSION, date=DATE)
    q = data['qualification']
    q.update(jobs=len(jobs), scenario_outcomes=outcomes, snapshot_count=q['snapshot_count']+5,
             incremental_jobs=6, main_snapshot_rows=175, unique_api_snapshot_jobs=sum(j['kind']=='api' for j in jobs))
    data['incremental_publication'] = dict(baseline_version=BASELINE, evaluator_changed=False, old_jobs_rerun=False,
        completed_work_verified_from_raw_evidence=True, new_unique_jobs=6, main_comparison_runs=35,
        supplementary_paired_runs=len(data['supplementary_runs']))
    public['version'] = VERSION
    write(output/'results.json', data)
    write(output/'EVALUATION_R4.json', public)
    (output/'data.js').write_text('window.BILLING_RESULTS = '+json.dumps(data)+';\n')
    print('Verified Ergo xhigh: five releases, one same-session continuation, and six R4 jobs.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'evidence', 'freeze', 'output', 'archives'):
        parser.add_argument('--'+name, type=Path, required=True)
    export(**vars(parser.parse_args()))
