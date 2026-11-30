# Full-run cost: pre-run estimate

Written before the run, as an authorisation figure. The study was executed on 16-17 November 2026.
**Actual tracked spend for the run: £15.66** (1,999 paid calls: attacker £15.43, answers £0.24; from `logs/spend.csv`),
inside the £15-19 band projected from the pilots. The £14.80 below is the pre-run estimate, kept as written.

## Call architecture

`scripts/run_study.py --execute` would make, if nothing is cached and nothing fails:

- 800 answer calls (one per cell; both attacker views reuse that log)
- 800 cumulative attacker calls
- 800 single-question attacker calls
- 2400 calls in total

No automatic retry inside one run. A later `--execute` retries a failed or refused call.
An unusable reply (`max_tokens`, refusal, empty) is paid, logged, and not cached
(`src/cloud/client.py`), so that retry is a new paid call. How many of those happen is unknown.

A cache hit costs £0 and still writes a log line. The cache key is the request body
(provider, model, effort, max tokens, system, user, schema), not the session id.
The pilot used session ids `pilot-...`. This runner uses `study-...`. Identical answer text
can still hit the cache. The single-question attacker prompt was never sent by the pilot, so
those 800 calls cannot be cache hits. Mode 4 sends different context from Modes 1–3, so its
answer and attacker calls are not hits on the Mode 1–3 pilots.

Possible hits, only if the bytes still match: P01–P03 × modes 1–3 × 10 questions = 90 answer
calls and 90 cumulative attacker calls. That is an assumption, not a check of the cache.

## Measured pilot quantities

From `docs/pilot_results.md` (Mode 1, deepseek-v4-pro, tracker at peak cache-miss prices):

| | Calls | Tracked cost | Mean output tokens |
|---|---|---|---|
| Answer | 30 | £0.015 | about 90 |
| Cumulative attacker | 30 | £0.270 | about 2,600 |
| Total | 60 | £0.284 | |

The vendor charged US$0.32 for that run (about £0.24 at the rate the write-up used).
The tracker overestimated. Tracked unit costs from that table:

- answer £0.015 / 30 = £0.0005
- cumulative attacker £0.270 / 30 = £0.009

Input-token totals for that pilot are not in the write-up. Mode 4 token use is not measured.
The single-question view is not measured. The figures below price every attacker call at the
measured cumulative average of £0.009. A single-question prompt is often shorter, so its input
cost is often lower, but output length varied with reasoning and is not capped by that average.
£14.80 is an empirical assumption, not an upper bound.

## Price source

Official DeepSeek API docs, Models & Pricing, read 2026-11-08:
<https://api-docs.deepseek.com/quick_start/pricing/>

`deepseek-v4-pro`, USD per 1M tokens:

| | Peak cache-miss | Peak cache-hit input | Off-peak |
|---|---|---|---|
| Input | $1.32 | $0.044 | half of the peak rate |
| Output | $3.96 | — | half of the peak rate |

Peak hours on that page: 01:00–04:00 and 06:00–10:00 UTC, Monday–Friday, excluding Chinese public holidays.
These peak cache-miss numbers are the same as `config.py` (`PRICES_USD_PER_MTOK`, comment dated 2026-10-08).
The tracker does not apply the cache-hit input price or the off-peak half. It always uses peak cache-miss,
then multiplies by `GBP_PER_USD = 0.75`. That 0.75 is the repository constant. It was not checked against
a market rate on 2026-11-08. GBP figures below are tracker pounds, not a new conversion.

## Extrapolation

No cache, every attacker call priced at the measured cumulative unit cost:

- 800 × £0.0005 = £0.40 answers
- 1600 × £0.009 = £14.40 attacker views
- **£14.80** tracked

If the 90 + 90 Mode 1–3 P01–P03 calls hit the cache and everything else is paid at those unit costs:
£14.80 − 90 × £0.0005 − 90 × £0.009 = **£13.95** tracked.

If the whole paid portion runs off-peak, the vendor's token price is half the peak rate.
The tracker would still record the peak figure. Cash could be about half the tracked bill,
which is the direction the Mode 1 pilot already showed ($0.32 cash versus £0.284 tracked).
That half is a band, not a quote: the run's clock is unknown, and cache-hit input is cheaper
than half when the prompt repeats.

Mode 4 is included in that assumption at Mode 1 unit costs. Shorter Mode 4 context would
change input tokens, which were the smaller part of the measured attacker bill. No Mode 4
token count is invented here. Output can also run longer than the measured mean, so the
cash bill can land above £14.80 even with no retries.

`docs/pilot_results.md` already said about £7.3 for 800 answers + 800 cumulative calls after
subtracting the 30 cached Mode 1 calls, and about £14.5 once the 800 single-question calls are
added at the same attacker unit cost. This runner's band is the same arithmetic, with the
Mode 2 and Mode 3 P01–P03 calls treated as possible extra cache hits.

This does not authorise `--execute`.
