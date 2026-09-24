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