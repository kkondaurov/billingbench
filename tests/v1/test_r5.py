"""Representation controls for the same published v1 contracts."""
import copy
import unittest
from unittest.mock import patch

from billing_eval.checks import Mismatch, effect_integrity
from billing_eval.client import API
from billing_eval.history import concession_target, retained_statement
from test_review_repairs import Response


def pair(prefix, amount, refs=()):
    common = dict(key='transfer', kind='position_transfer', currency='USD', economic_date='2028-01-01',
                  posting_date='2028-02-01', configuration_id='chart', source={'kind':'amendment','id':'a'})
    return [
        dict(common, id=prefix+'a', scope_key='A', amount_minor=-amount,
             corrects_ids=[refs[0]] if refs else [], legs=[
                 dict(function='deferred', scope_key='A', debit_minor=amount, credit_minor=0),
                 dict(function='deferred', scope_key='B', debit_minor=0, credit_minor=amount)]),
        dict(common, id=prefix+'b', scope_key='B', amount_minor=amount,
             corrects_ids=[refs[1]] if refs else [], legs=[])]


class R5(unittest.TestCase):
    def test_paid_concession(self):
        for amounts in ((0,800), (800,0), (800,)):
            allocations = [dict(document_id='d', item_key=str(i), amount_minor=a)
                           for i,a in enumerate(amounts) if a]
            self.assertEqual(concession_target(allocations, 800, capacity=True),
                             dict(document_id='d',item_key=str(amounts.index(800))))
        for amounts in ((), (0,), (100,), (400,400)):
            with self.assertRaises(Mismatch):
                concession_target([dict(document_id='d',item_key=str(i),amount_minor=a)
                                   for i,a in enumerate(amounts)], 800, capacity=True)

    def test_split_agreement_concession(self):
        def target(*amounts):
            return concession_target([dict(document_id='d', item_key=str(i), amount_minor=a)
                                      for i, a in enumerate(amounts)], 3000, capacity=False)
        self.assertEqual(target(1500, 1500), dict(document_id='d', item_key='0'))
        self.assertEqual(target(3000), dict(document_id='d', item_key='0'))
        self.assertEqual(target(100, 2900), dict(document_id='d', item_key='1'))
        for amounts in ((1500,), (1500, 1600), (100,) * 30):
            with self.assertRaises(Mismatch):
                target(*amounts)

    def test_contributors_survive_restart(self):
        before = dict(document_ids=['d1','d2'], fund_ids=['f1','f2'], ar_minor=0, ordered=[1,2])
        after = dict(before, document_ids=['d2','d1'], fund_ids=['f2','f1'])
        retained_statement(after, before)
        self.assertEqual(after['document_ids'], ['d2','d1'])
        for changes in (dict(document_ids=['d1']), dict(fund_ids=['f1','f1']),
                        dict(document_ids=['d1','d3']), dict(fund_ids=None),
                        dict(ar_minor=1), dict(ordered=[2,1])):
            with self.assertRaises(Mismatch):
                retained_statement(dict(after, **changes), before)

    def test_error_codes_are_paired(self):
        api = API('http://unused', 'secret', tenant='tenant')
        allowed = {400:'invalid_request',422:'invalid_domain'}
        def check(status, code, issues):
            response = Response(status,dict(error=dict(code=code,issues=issues)))
            with patch('billing_eval.client.urlopen',return_value=response):
                api.error('POST','/receipts',{},tuple(allowed),allowed)
        for status, code in allowed.items():
            check(status,code,[])
            with self.assertRaises(Mismatch):
                check(status,code,None)
            with self.assertRaises(Mismatch):
                check(status,'invalid_domain' if status == 400 else 'invalid_request',[])
        with self.assertRaises(Mismatch):
            check(201,'invalid_request',[])

    def test_scope_specific_ancestry(self):
        rows = pair('base',100) + pair('rev',40,('basea','baseb')) + pair('again',10,('reva','revb'))
        effect_integrity(rows[::-1])
        shared = copy.deepcopy(rows)
        shared[-1]['corrects_ids'] = shared[-2]['corrects_ids'] = ['reva','revb']
        effect_integrity(shared)
        for bad in ['missing','basea','baseb','againb']:
            broken = copy.deepcopy(rows)
            broken[-1]['corrects_ids'] = [bad]
            with self.assertRaises(Mismatch):
                effect_integrity(broken)
        for changes in (dict(currency='JPY'),dict(source={'id':'unrelated'}),dict(posting_date='2028-03-01')):
            broken = copy.deepcopy(rows)
            for row in broken[:2]:
                row.update(changes)
            with self.assertRaises(Mismatch):
                effect_integrity(broken)
        with self.assertRaises(Mismatch):
            effect_integrity(pair('x',10,('ya','yb'))+pair('y',20,('xa','xb')))
