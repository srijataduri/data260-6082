# DATA 260 HW6 Memory Metrics

**Student:** Srija Taduri (019166082)
**SID4:** 6082
**Domain:** Municipal Transit Incidents
**Model:** qwen3:8b
**Repository:** https://github.com/srijataduri/data260-6082

## Measurement Method

Every `POST /api/chat` request records the following values:

- Prompt tokens
- Completion tokens
- System-primer tokens
- Long-term-summary tokens
- Short-term-window tokens
- Episodic-fact tokens
- Current-message tokens
- Prompt-overhead tokens
- Model latency
- Full request latency

Ollama's `prompt_eval_count` and `eval_count` provide the exact total prompt and completion token counts. Component-level prompt tokens are estimated by proportionally allocating the exact prompt total using deterministic text-token weights. Therefore, the component values always sum to the exact Ollama prompt-token count.

Full request latency includes memory retrieval, the main model response, episodic-fact extraction, embedding storage, and any triggered summary generation.

Raw request records are stored in:

`reports/hw06/raw/chat_request_metrics.jsonl`

## Fixed Experiment Design

The same 30-turn municipal-transit conversation was run in fresh user sessions with these short-term window sizes:

- `SHORT_TERM_N = 4`
- `SHORT_TERM_N = 12`
- `SHORT_TERM_N = 30`

After each conversation, the same five fixed memory probes were asked. Probe answers were scored using the 1–5 rubric in:

`reports/hw06/memory_probes.yaml`

## Short-Term Window Results

| Window size | Mean prompt tokens per turn | Mean completion tokens per turn | Mean request latency (ms) | Mean probe score |
|---:|---:|---:|---:|---:|
| 4 | 564.27 | 339.60 | 121,534.04 | 5.0 |
| 12 | 993.60 | 325.27 | 99,240.90 | 4.4 |
| 30 | 1,550.60 | 366.37 | 139,733.12 | 4.4 |

The four-message window used the fewest prompt tokens and achieved the highest probe score. Increasing the window to 12 or 30 messages increased prompt size without improving measured recall quality. Window 30 had the largest prompt and the slowest mean request latency.

Latency did not increase perfectly with window size because full request latency also includes local model generation, fact extraction, embedding work, and periodically triggered summarization. These operations vary by turn.

## Memory-Saving Policy

The implemented policy is `recent_four_eviction`.

The policy begins with a configured 12-message short-term window, evicts older short-term messages, and retains only the newest four messages. Session summaries, lifetime summaries, and episodic facts remain available.

| Setting | Mean prompt tokens | Mean request latency (ms) | Mean probe score |
|---|---:|---:|---:|
| Window 12 baseline | 993.60 | 99,240.90 | 4.4 |
| Window 12 with recent-four eviction | 564.27 | 91,094.82 | 5.0 |

Measured policy effects:

- Prompt-token savings: **43.21%**
- Mean latency change: **−8,146.08 ms**
- Probe-quality change: **+0.6**
- Effective short-term messages retained: **4**

The eviction policy reduced prompt tokens and measured latency while improving probe quality in this controlled run. The result suggests that summaries and episodic facts preserved the durable information even after older short-term messages were evicted.

## Cost Assumptions

The assignment-specified prices are:

- Input: **$1 per 1,000,000 tokens**
- Output: **$5 per 1,000,000 tokens**

The projected workload is:

- 10,000 conversations
- 30 turns per conversation
- 300,000 total turns

## Projected Cost

| Setting | Projected cost |
|---|---:|
| Baseline window 4 | $678.68 |
| Baseline window 12 | $785.99 |
| Baseline window 30 | $1,014.74 |
| Window 12 with recent-four eviction | $678.68 |

## Best and Worst Settings

The best baseline setting is **window 4** because it has the lowest projected cost, the lowest mean prompt-token count, and the highest observed probe score. The recent-four eviction policy ties its projected cost and probe score while producing a lower measured latency in the separate compression run.

The worst setting is **window 30** because it has the highest projected cost, the largest mean prompt, the slowest measured request latency, and no probe-quality advantage over the smaller settings.

## Evidence Files

- `reports/hw06/raw/part3_short_term_results.json`
- `reports/hw06/raw/part3_probe_results.json`
- `reports/hw06/raw/part3_compression_results.json`
- `reports/hw06/raw/part3_cost_estimate.json`
- `reports/hw06/raw/chat_request_metrics.jsonl`