# HW5 Part 3 Retry Analysis

## Retry Policy

The retry implementation uses the following bounded policy:

- Verification seed: `266082`
- Maximum attempts: `3`
- Timeout per attempt: `0.25` seconds
- Initial backoff delay: `0.01` seconds
- Second backoff delay: `0.02` seconds
- Maximum backoff delay: `0.04` seconds
- Retryable errors: temporary operation failures and timeouts
- Non-retryable errors: returned immediately without additional retries

The policy returns the standard `{ok, data, error}` response instead of
allowing a temporary or persistent operation failure to crash the
application.

## Required Retry Demonstrations

Three controlled scenarios were executed:

1. Success on the first attempt completed with one attempt.
2. A temporary failure on the first attempt recovered on attempt two.
3. A persistent failure exhausted all three attempts and returned a
   clean error result.

The complete output is stored in:

`reports/hw05/raw/part3_retry_demonstrations.txt`

## Reproducible Failure Experiment

The experiment used `VERIFY_SEED = 266082`. It executed 50 calls for
each injected failure rate, for a total of 150 calls.

| Injected failure rate | Success rate | Mean latency (ms) | p99 latency (ms) |
|---:|---:|---:|---:|
| 0% | 100.00% | 0.003 | 0.025 |
| 20% | 100.00% | 2.854 | 32.241 |
| 50% | 88.00% | 11.165 | 33.029 |

Raw call-level data:

`reports/hw05/raw/part3_retry_calls.json`

Machine-readable metrics:

`reports/hw05/raw/part3_retry_metrics.json`

Experiment output:

`reports/hw05/raw/part3_retry_experiment_output.txt`

## Results Interpretation

At a 0% injected failure rate, every operation succeeded on its first
attempt. The mean and p99 latency remained very low because no retry
delays were required.

At a 20% injected failure rate, the retry policy recovered every
temporary failure. The success rate remained 100%, while mean and p99
latency increased because some calls waited for one or more backoff
delays.

At a 50% injected failure rate, the success rate decreased to 88%.
Retries recovered many temporary failures, but six of the 50 calls
failed on all three attempts. Mean and p99 latency were higher because
more calls used the complete retry sequence.

## Suitability for an Interactive Assistant

The policy is suitable for an interactive assistant when failures are
infrequent or moderate. It preserves a 100% observed success rate at
the 0% and 20% injected failure levels while keeping p99 latency near
32 milliseconds in this controlled experiment.

The bounded three-attempt policy also prevents the assistant from
waiting indefinitely. Persistent failures return a structured error
that the assistant can explain to the user.

The 50% experiment shows that retries cannot guarantee success when a
service is highly unreliable. In that situation, returning a clean
error after three attempts is preferable to continuously delaying the
interactive response.

## Batch-Processing Adjustment

For batch processing, longer delays are more acceptable. I would make
the following changes:

- Increase the maximum attempts from 3 to 5.
- Increase the timeout from 0.25 seconds to between 1 and 2 seconds.
- Start with a 0.05-second backoff delay.
- Cap the backoff delay at approximately 0.5 seconds.
- Add random jitter to prevent multiple workers from retrying at the
  same time.
- Record failed batch items for later replay instead of stopping the
  complete batch.

These settings would trade longer processing time for a higher recovery
rate, which is appropriate for offline batch work but less appropriate
for an interactive assistant.

## Reproducibility

The experiment was repeated twice for every injected failure rate. The
same seed reproduced the same random draws, success/failure sequence,
and number of attempts at 0%, 20%, and 50%.

Observed wall-clock latency can vary slightly between runs because it is
affected by operating-system scheduling, but the injected failure
sequence remains deterministic.