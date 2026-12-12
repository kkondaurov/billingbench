#!/usr/bin/env python3
"""Verify packaged sources and published results without running candidates."""
import ast
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class AssetReferences(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and 'src' in attrs:
            self.assets.append(attrs['src'])
        elif tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.assets.append(attrs['href'])


references = AssetReferences()
references.feed((ROOT / 'site/index.html').read_text())
assert {urlsplit(url).path for url in references.assets} == {'data.js', 'report.js', 'style.css'}
for url in references.assets:
    asset = urlsplit(url)
    digest = hashlib.sha256((ROOT / 'site' / asset.path).read_bytes()).hexdigest()[:12]
    assert parse_qs(asset.query).get('v') == [digest], f'Update index.html asset URL to {asset.path}?v={digest}'

package = ROOT / 'benchmark/v1'
manifest = json.loads((package / 'SOURCE_MANIFEST.json').read_text())
for relative, expected in manifest['sha256'].items():
    assert hashlib.sha256((package / relative).read_bytes()).hexdigest() == expected, relative
for path in package.rglob('*.py'):
    ast.parse(path.read_text(), filename=str(path))
sys.path.insert(0, str(package / 'evaluation/0.5'))
from billing_eval.selection import SELECTED
assert len(SELECTED) == 123
assert set(c.milestone for c in SELECTED.values()) == {1, 2, 3, 4, 5}
data = json.loads((ROOT / 'site/results.json').read_text())
script = (ROOT / 'site/data.js').read_text()
assert json.loads(script.removeprefix('window.BILLING_RESULTS = ').rstrip(';\n')) == data
from export_r5 import PRIOR, VERSION, canonical, history_keys, inventory, read, sha

assert (data['version'], data['evaluator'], data['protocol']) == (VERSION, 'R5', 'fresh-session-per-release')
assert manifest['version'] == '1.16.0'  # The R5 evaluator is unchanged in the dashboard patch.
assert sha(PRIOR/'results.json') == '15b7b0fff6dcb8105429e04cb63f3bf1c6807c8d4071ea2e436219f3ff375e0d'
prior = read(PRIOR/'results.json')
excluded = {'ergo-xhigh-01'} | {f'{prefix}-0{i}' for prefix in ('terra61-strict-xhigh','deepseek41-high')
                                for i in (1, 2, 3)}
assert len(data['runs']) == 37 and len(data['supplementary_runs']) == 3
all_runs = data['runs'] + data['supplementary_runs']
assert len({r['id'] for r in all_runs}) == 40
receipts = read(ROOT/'site/EVALUATION_R5.json')
assert (receipts['version'], receipts['evaluator']) == (VERSION, 'R5')
assert receipts['source_manifest_sha256'] == sha(package/'SOURCE_MANIFEST.json')
jobs = {(j['lane'], j['kind'], j['milestone']): j for j in receipts['jobs']}
q = data['qualification']
assert q['unavailable_api'] == [] and q['evaluator_exceptions'] == 0
assert len(jobs) == len(receipts['jobs']) == q['jobs'] == 249 and set(jobs) == inventory(data)
assert all(j['exit_code'] == 0 for j in jobs.values()) and q['execution_failures'] == 0
assert q['full_history_suites'] == len(all_runs) == sum(j['kind']=='retained' and j['mode']=='full' for j in jobs.values())
checksums = read(ROOT/'site/RELEASE_SHA256.json')
for name in ('results.json', 'EVALUATION_R5.json'):
    assert checksums[name] == sha(ROOT/'site'/name)
for name in ('results.json', 'EVALUATION_R4.json'):
    assert read(PRIOR/'RELEASE_SHA256.json')[name] == sha(PRIOR/name)


def metadata(d, omit):
    return {k:v for k,v in d.items() if k not in omit.split()}


# The new evaluator must not change any development or pricing evidence.
assert all(data[key] == prior[key] for key in prior if key not in (
    'runs','supplementary_runs','version','date','qualification','evaluator','incremental_publication',
    'pricing','comparable_costs'))
assert data['comparable_costs'] == {k:v for k,v in prior['comparable_costs'].items() if k not in excluded}
assert data['pricing']['rates'] == {r['model']:prior['pricing']['rates'][r['model']] for r in all_runs}
assert data['pricing']['sources'] == [s for s in prior['pricing']['sources'] if '/deepseek/' not in s]
for key in prior['pricing'].keys() - {'rates','sources','deepseek_comparison','deepseek_verified_on','ergo','terra_comparison'}:
    assert data['pricing'][key] == prior['pricing'][key]
terra = prior['pricing']['terra_comparison']
assert data['pricing']['terra_comparison'] == dict(terra, scope=terra['scope'].split(';')[0] + '.')
run_omit = ('releases evidence families cases passed retained retained_passed retained_total history_mode '
            'changes previous_counts repeatability retained_changes retained_previous_counts uncontested_passed')
stage_omit = ('cases passed summary_sha256 changes previous_counts evaluation_status repeatability '
              'initial_cases initial_passed initial_summary_sha256 gained_cases lost_cases')
for section in ('runs', 'supplementary_runs'):
    included = [r for r in prior[section] if r['id'] not in excluded]
    for old, run in zip(included, data[section], strict=True):
        assert metadata(old, run_omit) == metadata(run, run_omit), run['id']
        for before, after in zip(old['releases'], run['releases'], strict=True):
            assert metadata(before, stage_omit) == metadata(after, stage_omit), run['id']
            assert 'changes' not in after and 'previous_counts' not in after
        assert 'changes' not in run and 'previous_counts' not in run


def verify_cases(job, cases, score, summary_hash):
    k, m = job['kind'], job['milestone']
    keys = history_keys(job['mode']) if k == 'retained' else {k for k,c in SELECTED.items() if c.milestone <= m}
    assert len(cases) == len(keys) and {c['key'] for c in cases} == keys
    assert job['summary_sha256'] == summary_hash and len(summary_hash) == 64
    assert job['results_sha256'] == canonical(cases)
    assert job['counts'] == Counter(c['status'] for c in cases)
    assert job['counts'].get('passed', 0) == score
    assert job['errors'] == [c['key'] for c in cases if c['status']=='error']
    assert [o['key'] for o in job['candidate_contract_errors']] == job['errors']
    for omission in job['candidate_contract_errors']:
        assert omission['classification'] == 'candidate_required_response_field_missing'
        assert (omission['endpoint'], omission['missing_field']) in {
            ('applications','source'), ('rated-charges','overage_minor')}
        assert len(omission['case_sha256']) == 64
    assert set(job['counts']) <= {'passed', 'failed', 'error'}
    repeats = job['repeatability']
    assert len(repeats) == (0 if k == 'retained' else [0,0,0,1,4][m-1])
    for key, trials in repeats.items():
        assert len(trials) == 8 and set(trials) <= {'passed', 'failed', 'error'}
        assert (next(c for c in cases if c['key']==key)['status']=='passed') == all(v=='passed' for v in trials)
    if k == 'api':
        assert job['mode'] == 'full' and set(job['input_digests']) == {str(m)}
        for c in cases:
            assert c['milestone'] == SELECTED[c['key']].milestone and c['family'] == SELECTED[c['key']].family


for run in all_runs:
    assert checksums[run['source_archive']['file']] == run['source_archive']['sha256']
    final = run['releases'][-1]
    assert run['total'] == run['passed'] + sum(c['status'] != 'passed' for c in run['cases']) == 123
    assert (run['passed'],run['cases'],run['repeatability']) == (final['passed'],final['cases'],final['repeatability'])
    assert run['evidence']['final_summary_sha256'] == final['summary_sha256']
    assert run['evidence']['snapshot_files'] == final['snapshot_files']
    families = {}
    for c in run['cases']:
        families.setdefault(c['family'], Counter())[c['status']] += 1
    assert run['families'] == families
    hist = jobs[run['id'],'retained',5]
    assert hist['mode'] == run['history_mode'] == 'full'
    assert run['retained_total'] == len(run['retained']) == 20
    verify_cases(hist, run['retained'], run['retained_passed'], run['evidence']['retained_summary_sha256'])
    assert set(hist['input_digests']) == set('12345')
    assert abs(sum(r['seconds'] for r in run['releases']) - run['seconds']) < .001
    assert abs(run['reused_seconds'] + run['new_seconds'] - run['seconds']) < .001
    assert len({s['session_sha256'] for s in run['releases']}) == 5
    assert [s['release'] for s in run['releases']] == [1, 2, 3, 4, 5]
    reused_m1 = run['model'] in ('gpt-6-astra', 'gpt-6-sol', 'claude-opus-5-5') and run['id'] != 'opus55-xhigh-02'
    assert [s['reused'] for s in run['releases']] == [reused_m1, False, False, False, False]
    assert run['uncontested_total'] == 121
    assert sum(c['status'] == 'passed' and c['key'] not in data['disputed_cases'] for c in run['cases']) == run['uncontested_passed']
    for key, attempts in run['repeatability'].items():
        assert len(attempts) == 8
        result = next(c for c in run['cases'] if c['key'] == key)
        assert (result['status'] == 'passed') == all(s == 'passed' for s in attempts)
    for category in ('production', 'test'):
        assert sum(f['lines'] for f in run['code']['files'] if f['category']==category) == run['code'][category]
    assert run['usage']['boundary_verified']
    assert run['usage']['cached_input_tokens'] <= run['usage']['input_tokens']
    price_in, price_cache, price_out = run.get('pricing_rates', data['pricing']['rates'][run['model']])
    for stage in run['releases']:
        m = stage['release']
        key = (stage.get('evaluation_lane',run['id']), 'api', m)
        assert stage['total'] == [34, 51, 71, 87, 123][m-1]
        assert stage['evaluation_status'] == 'completed'
        job = jobs[key]
        verify_cases(job, stage['cases'], stage['passed'], stage['summary_sha256'])
        assert job['repeatability'] == stage['repeatability']
        digest = job['input_digests'][str(m)]
        assert digest in (canonical(stage['snapshot_files']), canonical({f['path']:f['sha256'] for f in stage['code']['files']}))
        assert hist['input_digests'][str(m)] == digest
        if stage.get('initial_evaluation_lane'):
            initial = jobs[stage['initial_evaluation_lane'],'api',m]
            verify_cases(initial,stage['initial_cases'],stage['initial_passed'],stage['initial_summary_sha256'])
            old = {c['key'] for c in stage['initial_cases'] if c['status']=='passed'}
            new = {c['key'] for c in stage['cases'] if c['status']=='passed'}
            assert sorted(new-old)==stage['gained_cases'] and sorted(old-new)==stage['lost_cases']
        for f in stage['code']['files']:
            assert stage['snapshot_files'][f['path']] == f['sha256']
        u = stage['usage']
        assert u['boundary_verified'] and u['source_sha256']
        if run['model'].startswith('gpt-'):
            usd = 0
            for kind, b in u['pricing_buckets'].items():
                usd += ((b.get('input_tokens', 0) - b.get('cached_input_tokens', 0)) * price_in +
                        b.get('cached_input_tokens', 0) * price_cache) * (2 if kind == 'long' else 1) / 1e6
                usd += b.get('output_tokens', 0) * price_out * (1.5 if kind == 'long' else 1) / 1e6
            for field in ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens'):
                assert sum(b.get(field, 0) for b in u['pricing_buckets'].values()) == u[field]
        elif run['model'].startswith('deepseek/'):
            usd = ((u['input_tokens'] - u['cached_input_tokens']) * price_in +
                   u['cached_input_tokens'] * price_cache + u['output_tokens'] * price_out) / 1e6
            assert u['cache_write_5m_tokens'] == u['cache_write_1h_tokens'] == 0
            assert u['reasoning_output_tokens'] <= u['output_tokens']
            assert run['provider'] == 'Reka' and run['independent_fresh_m1']
        elif run['model'] == 'amazon/ergo-1.0':
            cached, written = u['cached_input_tokens'], u['cache_write_30m_tokens']
            uncached = u['input_tokens'] - cached - written
            assert uncached >= 0 and u['cache_write_5m_tokens'] == u['cache_write_1h_tokens'] == 0
            usd = (uncached*price_in + cached*price_cache + written*run['cache_write_30m_rate']
                   + u['output_tokens']*price_out) / 1e6
        elif run['model'] in ('gemini-4-neon-xhigh', 'gemini-4-carbon-high'):
            raw = u['cli_cumulative_receipt']
            assert u['input_tokens'] == raw['input_tokens'] + raw['cache_read_tokens']
            assert u['cached_input_tokens'] == raw['cache_read_tokens']
            assert u['output_tokens'] == raw['output_tokens']
            assert u['reasoning_output_tokens'] == raw['thinking_tokens'] <= raw['output_tokens']
            assert u['requests'] is None
            usd = (raw['input_tokens']*price_in + raw['cache_read_tokens']*price_cache
                   + raw['output_tokens']*price_out) / 1e6
        else:
            usd = ((u['input_tokens'] - u['cached_input_tokens'] - u['cache_write_5m_tokens'] - u['cache_write_1h_tokens']) * price_in +
                   u['cached_input_tokens'] * price_cache + u['output_tokens'] * price_out +
                   u['cache_write_5m_tokens'] * 5 + u['cache_write_1h_tokens'] * 8) / 1e6
            assert abs(usd-u['cli_cost_usd']-u.get('archive_minus_cli_cost_usd', 0)) < 1e-7
            if run['id'] == 'opus55-xhigh-02':
                assert abs(u['archive_minus_cli_cost_usd'] - (0.1230792 if stage['release'] == 5 else 0)) < 1e-7
                assert u['requests'] > 0
                assert run['independent_fresh_m1'] and run['claude_cli_version'] == '2.1.285'
            assert abs(sum(a['seconds'] for a in u['attempts']) - stage['seconds']) < .001
        assert abs(usd-u['api_equivalent_usd']) < 1e-7
    for field in ('input_tokens', 'cached_input_tokens', 'cache_write_5m_tokens', 'cache_write_1h_tokens',
                  'output_tokens', 'reasoning_output_tokens', 'api_equivalent_usd'):
        assert abs(sum(s['usage'][field] for s in run['releases']) - run['usage'][field]) < 1e-7
        assert abs(run['reused_usage'][field] + run['new_usage'][field] - run['usage'][field]) < 1e-7
    assert not any('/Users/' in str(v) for v in run.values())
for path in (ROOT / 'site').rglob('*'):
    if path.is_file() and path.suffix in ('.js', '.json', '.html', '.css'):
        text = path.read_text()
        assert '/Users/' not in text and 'Bearer eyJ' not in text, path
outcomes = Counter()
for job in receipts['jobs']: outcomes.update(job['counts'])
assert sum(outcomes.values()) == q['scenario_outcomes']
assert outcomes['error'] == q['evaluator_exceptions']
assert set(data['comparable_costs']) == {
    r['id'] for r in all_runs if r['model'] in ('gpt-6.1-terra', 'gpt-6.2-astra', 'gpt-6.3-astra')}
for run in all_runs:
    if run['id'] not in data['comparable_costs']:
        continue
    if run['model'] == 'gpt-6.1-terra':
        expected_cost = 0
        for stage in run['releases']:
            for kind, b in stage['usage']['pricing_buckets'].items():
                expected_cost += ((b.get('input_tokens', 0) - b.get('cached_input_tokens', 0) + b.get('cached_input_tokens', 0) * .05) *
                    (2 if kind == 'long' else 1) + b.get('output_tokens', 0) * 5 * (1.5 if kind == 'long' else 1)) / 1e6
        assert abs(expected_cost - run['usage']['api_equivalent_usd']) < 1e-8
    elif run['model'].startswith('deepseek/'):
        expected_cost = (run['usage']['input_tokens'] * .08 + run['usage']['output_tokens'] * .80) / 1e6
    else:
        u = run['usage']
        assert u['long_requests'] == 0
        expected_cost = ((u['input_tokens'] - u['cached_input_tokens']) * 8 +
                         u['cached_input_tokens'] * .40 + u['output_tokens'] * 40) / 1e6
    comparison = data['comparable_costs'][run['id']]
    assert abs(comparison['api_equivalent_usd'] - expected_cost) < 1e-8
    assert abs(sum(comparison['releases']) - expected_cost) < 1e-8
assert set(checksums) == {r['source_archive']['file'] for r in all_runs} | {'results.json','EVALUATION_R5.json'}
for n in (1, 2, 3):
    strict=next(r for r in prior['runs'] if r['id']==f'terra61-strict-xhigh-{n:02}')
    assisted=next(r for r in data['runs'] if r['id']==f'terra61-assisted-xhigh-{n:02}')
    assert strict['independent_fresh_m1'] and not assisted['independent_fresh_m1']
    assert assisted['protocol']=='completion-assisted-handoff' and assisted['paired_strict_run']==strict['id']
    assert assisted['completion_nudges']==5 and assisted['initial_seconds']+assisted['additional_seconds']==assisted['seconds']
    for s in assisted['releases']:
        assert s['completion_nudges']==1 and len(s['usage_phases'])==2
        assert abs(s['initial_seconds']+s['additional_seconds']-s['seconds'])<1e-6
        assert jobs[s['initial_evaluation_lane'],'api',s['release']]['summary_sha256']==s['initial_summary_sha256']
        for key in ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','requests','api_equivalent_usd'):
            assert abs(s['initial_usage'][key]+s['additional_usage'][key]-s['usage'][key])<1e-7
astra_rates = data['pricing']['astra63']
for tier in ('short', 'long'):
    assert all(astra_rates[tier][k] == data['pricing']['astra62'][tier][k]
               for k in ('uncached_input', 'cached_input', 'output'))
assert astra_rates['long_context_above_input_tokens'] == 272000
for run in data['runs']:
    if run['model'] in ('gpt-6.2-astra', 'gpt-6.3-astra'):
        assert run['usage']['long_requests'] == 0
        assert data['comparable_costs'][run['id']]['api_equivalent_usd'] == run['usage']['api_equivalent_usd']
print(f'Verified {len(manifest["sha256"])} source hashes, {len(all_runs)} submissions, {sum(outcomes.values())} outcomes, {len(jobs)} scoring receipts, histories, code, timing and prices.')
