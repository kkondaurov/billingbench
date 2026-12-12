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
assert (data['version'], data['evaluator'], data['protocol']) == ('1.15.0', 'R4', 'fresh-session-per-release')
assert data['qualification']['jobs'] == 288 and data['qualification']['evaluator_exceptions'] == 13
assert data['qualification']['execution_failures'] == 0
expected = {'astra-low-01': 110, 'astra-low-02': 117, 'astra-low-03': 105,
            'sol6-xhigh-01': 88, 'sol6-xhigh-02': 78, 'sol6-xhigh-03': 71,
            'luna6-xhigh-01': 43, 'luna6-xhigh-02': 30, 'luna6-xhigh-03': 47,
            'opus55-xhigh-01': 107, 'sol61-xhigh-01': 109, 'sol61-xhigh-02': 111, 'sol61-xhigh-03': 110, 'opus55-xhigh-02': 105,
            'deepseek41-high-01': 50, 'deepseek41-high-02': 12, 'deepseek41-high-03': 58}
for n, score in enumerate((102, 112, 109), 1):
    expected[f'terra61-strict-xhigh-{n:02}'] = 1
    expected[f'terra61-assisted-xhigh-{n:02}'] = score
for n, score in enumerate((114, 101, 111), 1):
    expected[f'terra61-max-{n:02}'] = score
for n, score in enumerate((110, 107, 104), 1):
    expected[f'sol62-xhigh-{n:02}'] = score
for n, score in enumerate((121, 119, 117), 1):
    expected[f'astra62-low-{n:02}'] = score
for n, score in enumerate((117, 120, 116), 1):
    expected[f'astra63-low-{n:02}'] = score
for n, score in enumerate((119, 121, 121), 1):
    expected[f'astra63-medium-{n:02}'] = score
for n, score in enumerate((122, 113, 119), 1):
    expected[f'astra63-high-{n:02}'] = score
expected['neon-xhigh-01'] = 111
expected['carbon-high-01'] = 118
expected['ergo-xhigh-01'] = 51
assert set(r['id'] for r in data['runs']) == set(expected)
all_runs = data['runs'] + data['supplementary_runs']
for n, score in enumerate((37,43,35),1): expected[f'terra61-m1-assisted-xhigh-{n:02}'] = score
receipts = json.loads((ROOT / 'site/EVALUATION_R4.json').read_text())
assert (receipts['version'], receipts['evaluator']) == ('1.15.0', 'R4')
assert receipts['source_manifest_sha256'] == hashlib.sha256((package / 'SOURCE_MANIFEST.json').read_bytes()).hexdigest()
jobs = {(j['lane'], j['kind'], j['milestone']): j for j in receipts['jobs']}
assert len(jobs) == len(receipts['jobs']) == 288
assert set(jobs) == ({(r['id'], 'api', n) for r in data['runs'] for n in range(1,6)} |
    {(r['id'], 'retained', 5) for r in all_runs} |
    {(r['id'], 'api', n) for r in data['supplementary_runs'] for n in range(2,6)} |
    {(f'terra61-before-r{n}-{i:02}', 'api', n) for i in range(1,4) for n in (3,4,5)})
checksums = json.loads((ROOT / 'site/RELEASE_SHA256.json').read_text())
for name in ('results.json', 'EVALUATION_R4.json'):
    assert checksums[name] == hashlib.sha256((ROOT / 'site' / name).read_bytes()).hexdigest()
prior = json.loads((ROOT / 'site/archive/v1.14.0/results.json').read_text())
for original in prior['runs']:
    current = dict(next(r for r in data['runs'] if r['id'] == original['id']))
    assert current == original, 'Previously published evidence changed'
assert data['supplementary_runs'] == prior['supplementary_runs']
old_receipts = json.loads((ROOT / 'site/archive/v1.14.0/EVALUATION_R4.json').read_text())
assert receipts['jobs'][:270] == old_receipts['jobs'], 'Previously published scoring receipts changed'
outcomes = Counter()
for run in all_runs:
    assert checksums[run['source_archive']['file']] == run['source_archive']['sha256']
    assert run['passed'] == expected[run['id']]
    assert {c['key'] for c in run['cases']} == set(SELECTED)
    assert sum(c['status']=='passed' for c in run['cases']) == run['passed']
    assert len(run['retained']) == 20
    assert sum(c['status']=='passed' for c in run['retained']) == run['retained_passed']
    history_job = jobs[run['id'], 'retained', 5]
    assert history_job['counts'] == Counter(c['status'] for c in run['retained'])
    assert history_job['summary_sha256'] == run['evidence']['retained_summary_sha256']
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
    outcomes.update(c['status'] for c in run['retained'])
    for category in ('production', 'test'):
        assert sum(f['lines'] for f in run['code']['files'] if f['category']==category) == run['code'][category]
    assert run['usage']['boundary_verified']
    assert run['usage']['cached_input_tokens'] <= run['usage']['input_tokens']
    price_in, price_cache, price_out = run.get('pricing_rates', data['pricing']['rates'][run['model']])
    for stage in run['releases']:
        job = jobs[stage.get('evaluation_lane',run['id']), 'api', stage['release']]
        assert job['summary_sha256'] == stage['summary_sha256']
        assert job['counts'] == Counter(c['status'] for c in stage['cases'])
        errors = [c for c in stage['cases'] if c['status'] == 'error']
        if errors:
            assert run['id'] == 'deepseek41-high-03'
            assert job['exit_code'] == 0 and job['complete_case_inventory']
            assert job['supervisor_status'] == 'execution_failure'
            assert len(errors) == job['exceptions'] == len(job['candidate_contract_errors'])
            assert {c['key'] for c in errors} == {c['key'] for c in job['candidate_contract_errors']}
            assert all(c['classification'] == 'candidate_required_response_field_missing'
                       and len(c['case_sha256']) == 64 for c in job['candidate_contract_errors'])
        assert job['changes'] == stage['changes']
        outcomes.update(c['status'] for c in stage['cases'])
        assert stage['total'] == [34, 51, 71, 87, 123][stage['release'] - 1]
        assert stage['passed'] == sum(c['status'] == 'passed' for c in stage['cases'])
        assert set(c['key'] for c in stage['cases']) == {k for k,c in SELECTED.items() if c.milestone <= stage['release']}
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
assert set(outcomes) == {'passed', 'failed', 'error'} and sum(outcomes.values()) == 18883, outcomes
assert outcomes['error'] == 13
replicate = next(r for r in data['runs'] if r['id'] == 'opus55-xhigh-02')
assert [s['passed'] for s in replicate['releases']] == [30, 47, 64, 79, 105]
assert replicate['retained_passed'] == 20 and replicate['usage']['requests'] == 457
assert sum(len(s['usage']['attempts']) for s in replicate['releases']) == 9
assert len(replicate['repeatability']) == 4
assert abs(replicate['quota_idle_seconds'] - 153914.0994091034) < .001
assert abs(replicate['usage']['api_equivalent_usd'] - 82.2077218) < 1e-7
deepseek = next(r for r in data['runs'] if r['id'] == 'deepseek41-high-01')
assert [s['passed'] for s in deepseek['releases']] == [21, 31, 39, 43, 50]
assert (deepseek['retained_passed'], deepseek['usage']['requests']) == (3, 1028)
assert (deepseek['code']['production'], deepseek['code']['test']) == (20478, 4745)
assert deepseek['usage']['input_tokens'] == 227443334
assert deepseek['usage']['output_tokens'] == 1021431
assert abs(deepseek['usage']['api_equivalent_usd'] - 1.40029566) < 1e-8
assert jobs['deepseek41-high-01', 'retained', 5]['exit_code'] is None
for identifier, scores, histories, production, tests, dated, common in (
        ('deepseek41-high-02', [7, 8, 9, 12, 12], 2, 21033, 4743, 1.209844448, 15.73209384),
        ('deepseek41-high-03', [21, 33, 47, 47, 58], 18, 25013, 5553, 17.82166208, 17.82166208)):
    run = next(r for r in data['runs'] if r['id'] == identifier)
    assert [s['passed'] for s in run['releases']] == scores
    assert (run['retained_passed'], run['code']['production'], run['code']['test']) == (histories, production, tests)
    assert abs(run['usage']['api_equivalent_usd'] - dated) < 1e-8
    assert abs(data['comparable_costs'][identifier]['api_equivalent_usd'] - common) < 1e-8
assert set(data['comparable_costs']) == ({f'deepseek41-high-0{n}' for n in (1, 2, 3)} |
    {r['id'] for r in all_runs if r['model'] in ('gpt-6.1-terra', 'gpt-6.2-astra', 'gpt-6.3-astra')})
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
assert len(checksums) == 49
neon = next(r for r in data['runs'] if r['id'] == 'neon-xhigh-01')
assert neon['agy_cli_version'] == '1.5.12' and neon['independent_fresh_m1']
assert neon['effort'] == 'xhigh' and neon['completion_nudges'] == 0
assert [s['passed'] for s in neon['releases']] == [29, 45, 64, 80, 111]
assert (neon['retained_passed'], neon['code']['production'], neon['code']['test']) == (19, 44331, 12964)
assert data['pricing']['rates'][neon['model']] == [3, .15, 15]
assert abs(neon['seconds'] - 17315.13344311714) < .001
assert abs(neon['usage']['api_equivalent_usd'] - 64.6225119) < 1e-8
carbon = next(r for r in data['runs'] if r['id'] == 'carbon-high-01')
assert carbon['model'] == 'gemini-4-carbon-high' and carbon['effort'] == 'high'
assert carbon['agy_cli_version'] == '1.5.12' and carbon['independent_fresh_m1']
assert carbon['completion_nudges'] == 0
assert [s['passed'] for s in carbon['releases']] == [33, 49, 69, 83, 118]
assert (carbon['retained_passed'], carbon['code']['production'], carbon['code']['test']) == (19, 42563, 19145)
assert data['pricing']['rates'][carbon['model']] == [2, .10, 10]
assert abs(carbon['seconds'] - 25644.427079200745) < .001
assert abs(carbon['usage']['api_equivalent_usd'] - 45.9499022) < 1e-8
ergo = next(r for r in data['runs'] if r['id'] == 'ergo-xhigh-01')
assert (ergo['model'], ergo['effort'], ergo['provider'], ergo['opencode_version']) == (
    'amazon/ergo-1.0', 'xhigh', 'Amazon Bedrock Global', '1.18.31')
assert ergo['independent_fresh_m1'] and ergo['completion_nudges'] == 0
assert ergo['length_continuations'] == 1
assert [s['length_continuations'] for s in ergo['releases']] == [1, 0, 0, 0, 0]
assert [s['passed'] for s in ergo['releases']] == [15, 27, 37, 41, 51]
assert (ergo['retained_passed'], ergo['code']['production'], ergo['code']['test']) == (15, 30846, 5209)
assert ergo['cache_write_30m_rate'] == 1.25 and ergo['usage']['cache_write_30m_tokens'] == 3436120
assert sum(s['usage']['cache_write_30m_tokens'] for s in ergo['releases']) == ergo['usage']['cache_write_30m_tokens']
assert abs(ergo['seconds'] - 15558.815082073212) < .001
assert abs(ergo['usage']['api_equivalent_usd'] - 28.9496781) < 1e-8
assert data['pricing']['rates']['gpt-6.2-astra'] == [8, .4, 40]
for n, scores, history, production, tests, seconds, cost in (
        (1, [33,50,70,85,121], 20, 9276, 1364, 6974.2882606983185, 24.1204224),
        (2, [33,50,70,85,119], 17, 8691, 1897, 7302.979749679565, 25.0927408),
        (3, [31,48,67,82,117], 20, 9571, 1211, 6845.043945074081, 25.2395136)):
    run = next(r for r in data['runs'] if r['id'] == f'astra62-low-{n:02}')
    assert run['model'] == 'gpt-6.2-astra' and run['effort'] == 'low'
    assert run['codex_cli_version'] == '0.169.0' and run['independent_fresh_m1']
    assert run['completion_nudges'] == run['reused_seconds'] == 0
    assert [s['passed'] for s in run['releases']] == scores
    assert (run['retained_passed'], run['code']['production'], run['code']['test']) == (history, production, tests)
    assert abs(run['seconds'] - seconds) < .001
    assert abs(run['usage']['api_equivalent_usd'] - cost) < 1e-8
    assert all(not any(s['usage']['receipt_delta'].values()) for s in run['releases'])
    if n == 2:
        workers = [f for f in run['code']['files'] if f['path'].startswith('priv/billing/') and f['path'].endswith('.py')]
        assert sum(f['lines'] for f in workers) == 8354
        assert all(f['category'] == 'production' for f in workers)
assert data['pricing']['rates']['gpt-6.2-sol'] == data['pricing']['rates']['gpt-6.1-sol'] == [2, .1, 10]
for n, scores, history, production, tests, cost in (
        (1, [33,49,68,75,110], 17, 14622, 4356, 9.8732444),
        (2, [31,48,65,75,107], 18, 14515, 3730, 10.9354392),
        (3, [30,47,64,71,104], 18, 16005, 3906, 11.1303752)):
    run = next(r for r in data['runs'] if r['id'] == f'sol62-xhigh-{n:02}')
    assert run['model'] == 'gpt-6.2-sol' and run['effort'] == 'xhigh'
    assert run['codex_cli_version'] == '0.169.0' and run['independent_fresh_m1']
    assert run['completion_nudges'] == run['reused_seconds'] == 0
    assert [s['passed'] for s in run['releases']] == scores
    assert (run['retained_passed'], run['code']['production'], run['code']['test']) == (history, production, tests)
    assert abs(run['usage']['api_equivalent_usd'] - cost) < 1e-8
    assert all(not any(s['usage']['receipt_delta'].values()) for s in run['releases'])
for n, scores, history, production, tests, seconds, cost in (
        (1,[30,46,66,82,114],20,16121,8708,14887.93509888649,16.325005),
        (2,[31,45,60,69,101],20,17269,8397,14098.206951141357,16.7343262),
        (3,[32,47,67,79,111],18,16516,8290,15681.398327350616,22.2528628)):
    run = next(r for r in data['runs'] if r['id'] == f'terra61-max-{n:02}')
    assert run['group_id'] == 'terra61-max' and run['effort'] == 'max'
    assert run['protocol'] == 'autonomous-delivery-gated-handoff' and run['completion_nudges'] == 0
    assert run['independent_fresh_m1'] and run['declared_incomplete'] == (n == 2)
    assert 'paired_strict_run' not in run
    assert [s['passed'] for s in run['releases']] == scores
    assert all(s['completion_nudges'] == 0 for s in run['releases'])
    assert (run['retained_passed'],run['code']['production'],run['code']['test']) == (history,production,tests)
    assert abs(run['seconds'] - seconds) < 1e-6
    assert abs(run['usage']['api_equivalent_usd'] - cost) < 1e-8
for n, final, history in ((1,102,15),(2,112,20),(3,109,20)):
    strict=next(r for r in data['runs'] if r['id']==f'terra61-strict-xhigh-{n:02}')
    assisted=next(r for r in data['runs'] if r['id']==f'terra61-assisted-xhigh-{n:02}')
    assert (strict['passed'],strict['retained_passed'])==(1,0)
    assert (assisted['passed'],assisted['retained_passed'])==(final,history)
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
for n, m4, prod, test, usd in (
        (1, 82, 7687, 1986, 15.8795104), (2, 84, 7888, 1508, 17.1150816), (3, 81, 7305, 2283, 13.7998032)):
    run = next(r for r in data['runs'] if r['id'] == f'astra63-low-{n:02}')
    assert (run['model'], run['effort'], run['codex_cli_version']) == ('gpt-6.3-astra', 'low', '0.177.1')
    assert [s['passed'] for s in run['releases']] == [32, 49, 69, m4, run['passed']]
    assert run['retained_passed'] == 18 and run['independent_fresh_m1'] and not run['completion_nudges']
    assert (run['code']['production'], run['code']['test']) == (prod, test)
    assert abs(run['usage']['api_equivalent_usd'] - usd) < 1e-7
for n, scores, history, prod, test, usd in (
        (1, [32, 49, 69, 84, 119], 19, 7819, 2226, 16.3193952),
        (2, [34, 51, 71, 86, 121], 19, 7928, 1984, 19.7675808),
        (3, [32, 49, 69, 85, 121], 14, 8356, 2308, 18.9425776)):
    run = next(r for r in data['runs'] if r['id'] == f'astra63-medium-{n:02}')
    assert (run['model'], run['effort'], run['codex_cli_version']) == ('gpt-6.3-astra', 'medium', '0.177.1')
    assert run['runtime'] == next(r for r in data['runs'] if r['id'] == 'astra63-low-01')['runtime']
    assert [s['passed'] for s in run['releases']] == scores
    assert run['retained_passed'] == history and run['independent_fresh_m1'] and not run['completion_nudges']
    assert (run['code']['production'], run['code']['test']) == (prod, test)
    assert abs(run['usage']['api_equivalent_usd'] - usd) < 1e-7
for n, scores, history, prod, test, seconds, usd in (
        (1, [33, 50, 70, 86, 122], 18, 9041, 3083, 4803.40793, 23.3751712),
        (2, [32, 49, 69, 83, 113], 19, 9408, 3243, 4860.40581, 25.804448),
        (3, [33, 50, 70, 84, 119], 19, 9343, 2953, 4991.19930, 23.298864)):
    run = next(r for r in data['runs'] if r['id'] == f'astra63-high-{n:02}')
    assert (run['model'], run['effort'], run['codex_cli_version']) == ('gpt-6.3-astra', 'high', '0.177.1')
    assert run['runtime'] == next(r for r in data['runs'] if r['id'] == 'astra63-low-01')['runtime']
    assert [s['passed'] for s in run['releases']] == scores
    assert run['retained_passed'] == history and run['independent_fresh_m1'] and not run['completion_nudges']
    assert (run['code']['production'], run['code']['test']) == (prod, test)
    assert abs(run['seconds'] - seconds) < .001
    assert abs(run['usage']['api_equivalent_usd'] - usd) < 1e-7
print(f'Verified {len(manifest["sha256"])} source hashes, 44 headline runs, 3 supplementary paired branches, 18883 outcomes, 288 unique scoring receipts, preserved errors, provenance, code, timing and prices.')
