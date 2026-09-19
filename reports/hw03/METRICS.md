# HW3 Retrieval Metrics

## Configuration

- Domain: Municipal Transit Incidents
- Embedding model: `sentence-transformers/all-MiniLM-L6-v2`
- Embedding dimension: 384
- Retrieval depth: Top 3
- Index type: LlamaIndex `VectorStoreIndex`
- Vector store: In-memory `SimpleVectorStore`
- Questions: 5 committed evaluation questions
- Corpus: 2 VTA PDF snapshots totaling 811,293 bytes
- Generation: None; this was retrieval-only evaluation

## Results

| Strategy | Chunks | Avg. chunk length | Mean top-1 cosine | Mean cosine@3 | Source Recall@3 | Evidence Recall@3 | Mean latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| Token | 63 | 884.08 | 0.6730 | 0.6303 | 1.00 | 0.80 | 7.53 ms |
| Semantic | 56 | 905.20 | 0.6597 | 0.6317 | 1.00 | 0.60 | 7.59 ms |
| Sentence window | 310 | 163.52 | 0.6851 | 0.6455 | 1.00 | 0.40 | 9.15 ms |

## Metric Definitions

- **Chunks:** Number of searchable units created by the strategy.
- **Average chunk length:** Mean number of characters in each searchable chunk.
- **Mean top-1 cosine:** Average cosine similarity of the first-ranked result.
- **Mean cosine@3:** Average cosine similarity across the three retrieved results for all questions.
- **Source Recall@3:** Fraction of questions for which at least one top-three result came from the expected PDF.
- **Evidence Recall@3:** Fraction of questions for which all expected answer keywords appeared in the combined top-three retrieved text.
- **Mean latency:** Average time used by the LlamaIndex retriever.

## Observations

### Token splitting

Token splitting produced 63 moderately sized chunks and achieved the highest
Evidence Recall@3 at 0.80. Its chunks preserved enough surrounding information
to retrieve complete evidence for four of the five committed questions.

### Semantic splitting

Semantic splitting created the fewest chunks and had the largest average chunk
length. Its mean cosine@3 was slightly higher than token splitting, but its
Evidence Recall@3 was lower at 0.60. Several results were related to the
question without containing all expected answer details.

### Sentence-window splitting

Sentence-window splitting created 310 short sentence-level nodes. It achieved
the highest mean top-1 cosine and mean cosine@3 but the lowest Evidence Recall@3
at 0.40. Individual sentences were often strongly related to a question while
omitting surrounding details required for a complete answer.

The LlamaIndex store score and the explicitly calculated cosine score sometimes
differed because the index can include node metadata in its stored
representation, while the explicit cosine calculation used the returned chunk
text. Reporting both values makes this difference visible.

## Confident False Positive

The unsupported question asked:

> What is VTA's official procedure for investigating a bus collision caused
> by brake failure?

The corpus does not contain this procedure, but every strategy returned a
result:

| Strategy | Store score | Retrieved evidence |
|---|---:|---|
| Token | 0.4578 | General monitoring sources including incident reports |
| Semantic | 0.4654 | An unrelated short numbered fragment |
| Sentence window | 0.5006 | A list mentioning investigations and complaints |

Sentence-window retrieval produced the most confident false positive with a
store score of 0.5006. Words such as “investigating,” “collision,” and
“procedure” are semantically related to investigations, safety, and incident
reports even though the retrieved passage does not answer the question.

## Conclusion

Token splitting is the best technique for this corpus because it achieved the
highest Evidence Recall@3 while maintaining competitive similarity and
latency. Sentence-window retrieval produced the highest similarity values, but
its short nodes frequently lacked complete answer evidence. A production
system should use an evidence threshold or abstention rule for unsupported
questions.

The preferred configuration is `TokenTextSplitter` with a 256-token chunk size
and 32-token overlap.