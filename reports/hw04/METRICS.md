## Database Index Experiment

The index experiment evaluated this query:

```sql
SELECT *
FROM incidents
WHERE category = 'Service Delay';
```

Before adding the index, MySQL used an `ALL` access type and estimated
that it would examine 4,996 rows. No possible or selected index was
reported, so the query required a full table scan.

I added the following index:

```sql
CREATE INDEX idx_incidents_category
ON incidents (category);
```

After adding the index, MySQL changed the access type from `ALL` to
`ref`, selected `idx_incidents_category`, and reduced the estimated
number of examined rows from 4,996 to 1,249.

| Measurement | Before index | After index |
|---|---:|---:|
| Access type | `ALL` | `ref` |
| Possible index | None | `idx_incidents_category` |
| Selected index | None | `idx_incidents_category` |
| Estimated rows | 4,996 | 1,249 |
| Filtered | 10.00% | 100.00% |

The index improves category filtering because MySQL can locate records
with the requested category instead of scanning every incident row.

### Index Evidence

- `reports/hw04/raw/explain_before_index.txt`
- `reports/hw04/raw/explain_before_index.json`
- `reports/hw04/raw/explain_after_index.txt`
- `reports/hw04/raw/explain_after_index.json`

## RAG Evaluation

### Configuration

- Corpus documents: 5
- Domain: Municipal transit incidents
- Chunk size: 500 tokens
- Chunk overlap: 50 tokens
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Embedding dimension: 384
- Generation model: `qwen3:8b`
- Default retrieval depth: `top_k=3`
- Evaluation questions: 6
- Completed model calls: 30

### Variant Comparison at Top K = 3

| Variant | Answer accuracy | Grounded rate | Refusal behavior | Source recall | Evidence recall | Mean latency | Mean tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| A: No RAG | 0/6 (0.00%) | N/A | 5/6 (83.33%) | N/A | N/A | 41,254.83 ms | 506.83 |
| B: Basic RAG | 5/6 (83.33%) | 5/6 (83.33%) | 5/6 (83.33%) | 5/5 (100%) | 5/5 (100%) | 41,626.15 ms | 1,151.67 |
| C: Engineered RAG | 5/6 (83.33%) | 5/6 (83.33%) | 6/6 (100%) | 5/5 (100%) | 5/5 (100%) | 60,848.64 ms | 1,329.83 |

### Engineered RAG Top-K Sweep

| Top K | Answer accuracy | Grounded rate | Refusal behavior | Source recall | Evidence recall | Mean latency | Mean tokens |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5/6 (83.33%) | 5/6 (83.33%) | 6/6 (100%) | 4/5 (80%) | 5/5 (100%) | 28,683.95 ms | 608.67 |
| 3 | 5/6 (83.33%) | 5/6 (83.33%) | 6/6 (100%) | 5/5 (100%) | 5/5 (100%) | 60,848.64 ms | 1,329.83 |
| 5 | 6/6 (100%) | 6/6 (100%) | 6/6 (100%) | 5/5 (100%) | 5/5 (100%) | 66,046.68 ms | 1,849.17 |

### Analysis

Variant A answered without retrieved documents and achieved zero measured
answer accuracy. It hallucinated multiple unsupported values, including
a 15-minute major-delay threshold, a 30-minute replacement-vehicle
target, and a possible $0.50 passenger refund. The committed corpus
instead defines a major delay as 20 minutes or longer and gives a
25-minute replacement target. No refund amount appears in the corpus.

Variants B and C both achieved 83.33% answer accuracy at `top_k=3`.
Their retrieval results achieved 100% source recall and evidence recall
for the five answerable questions. This shows that retrieval successfully
located the required information even when answer generation was not
perfect. Variant C improved refusal behavior to 100% because its
engineered prompt instructed the model to use only the supplied documents
and return an exact refusal when the evidence was insufficient. It
correctly refused the unsupported passenger-refund question.

The remaining Variant C failure at `top_k=3` occurred on the
multi-document question. Retrieval found both expected documents and all
six expected evidence keywords. However, the generated answer omitted
the transfer option and abbreviated its citations as `[01, 05]` rather
than using the complete filenames. This was an answer-generation and
citation-format failure, not a retrieval failure.

The top-k sweep demonstrates a quality, latency, and token tradeoff.
`top_k=1` was fastest and used the fewest tokens, but source recall was
only 80% because the multi-document question required two sources.
`top_k=3` achieved complete source and evidence recall with fewer tokens
than `top_k=5`, although the multi-document answer remained incomplete.
`top_k=5` achieved 100% answer accuracy and grounding, but it also had
the highest mean latency and token consumption.

For this small five-document corpus, `top_k=5` produced the strongest
measured quality because it included every available document. However,
that result may not generalize to a larger corpus, where retrieving five
chunks could introduce irrelevant context. I retained `top_k=3` as the
default because it recovered all expected sources and evidence at a lower
context cost. The experiment also demonstrates that retrieval success
does not guarantee a fully correct answer: prompt design, refusal rules,
citation requirements, and answer evaluation remain necessary.

### RAG Evidence

- `reports/hw04/questions.yaml`
- `reports/hw04/raw/rag_retrieval_demo.txt`
- `reports/hw04/raw/rag_variants_demo.txt`
- `reports/hw04/raw/rag_evaluation.json`
- `reports/hw04/raw/rag_evaluation_summary.json`
- `reports/hw04/raw/rag_evaluation_console.txt`
- `reports/hw04/raw/rag_evaluation_rescore.txt`