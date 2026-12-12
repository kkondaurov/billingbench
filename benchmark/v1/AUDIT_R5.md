# Billing Bench: evaluator R5

R5 applies to the five-release v1 benchmark. It changes no candidate requests,
scenario IDs, economic targets, time limits, or model submissions. All results in
the current comparison use this revision. An implementation time or token count
describes the archived development session, not the cost of running tests.

## Contract checks

* Paid capacity: the retained M3 settlement scenario creates one $8 sale and
  fully covered usage. A zero-priced line may appear before the sale or be
  omitted. Select the sole paid allocation, verify its full face amount, and
  post the $2 concession to its document and item with the original group
  scope. Verify the 50-cent refund and remaining credit through a cold start
  or a database upgrade. Array position is not business identity. The separate
  $30 agreement fixture accepts a single line or two $15 allocations. Its
  concession uses a paid item large enough to back the $2 credit.
* Statement continuity: compare per-currency document and fund IDs by
  membership, with unique IDs. Their order can change across a cold restart.
  Missing, duplicate or substituted IDs still fail. This does not change
  order-sensitive replay, operation results or monetary comparisons.
* Rejected receipt: the API defines both 400 invalid_request and 422
  invalid_domain. The negative amount in the mutation replay test can be
  classified either way. Check the exact status/code pair and issues list;
  success, a different rejection, consuming the key or changing cash all fail.
* Joint transfer: a legless effect still needs an unused opposite journal with
  both exact scope totals, common source, dates and currency. Shared correction
  IDs may be in different orders. Where each side instead corrects its own
  preceding member, walk the two links together and require a reconstructible
  prior pair, same respective scopes, source and currency, and nondecreasing
  posting dates. Missing, cyclic, unrelated or misdirected paired links fail.
  This allowance does not infer a relationship from equal amounts alone.

See [API](candidate/0.5/01-api.md), [foundation](candidate/0.5/01-foundation.md),
[sharing](candidate/0.5/03-sharing.md) and [regressions](../../tests/v1/test_r5.py).
Rounding and reclassification, reversal lineage and installment economics
remain part of the test. The additional 121-case sensitivity column excludes
the same two disputed expectations identified in [R4](AUDIT_R4.md).

## Scope

All final applications run the 123-case API suite. Four cases require eight
successful attempts. A full history result requires ten cold-start controls
on final code and ten corresponding scenarios seeded on the actual earlier
submissions, preserving the database across upgrades. The fresh-only option
runs just the controls and cannot produce an upgrade score. Missing source
is never replaced with later code or a score from another evaluator.

The [receipts](../../site/EVALUATION_R5.json) identify the input files by
digest, test inventory, outcome counts, repetition results and summary
hashes. Each unique job contributes once. The two Terra assisted paths share
the same first assisted delivery. The earlier attempts in the paired table
were scored on the same prefix as the corresponding completion attempt.
The three M1-only branches are supplementary, not independent samples.

The API executable and all of its imported evaluator code were frozen once.
Its source copy includes an unused history module recorded in the source
manifest under `api_bundle_extras`. The retained runner uses the final version
of that module. During qualification, a capacity-only single-payment condition
also rejected valid split agreements. All preliminary history results were
discarded from the comparison. Every published history suite ran in full
on the final fixtures, including split-agreement and statement ID controls.

Scores include failed setup caused by the submitted application. Test-level
exceptions are shown separately and never earn credit. Infrastructure
interruptions cannot supply a complete receipt. Repeating an evaluation can
also expose nondeterministic application behavior; not every change in a
test outcome can be attributed to a change in the evaluator.
