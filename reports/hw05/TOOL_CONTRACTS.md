# HW5 Tool Contracts Under Stress

## Standard Response Envelope

All three `s6082_rel` domain tools return the same response structure.

### Successful Response

```json
{
  "ok": true,
  "data": {},
  "error": null
}
```

### Rejected Response

```json
{
  "ok": false,
  "data": {},
  "error": "Description of the rejected input"
}
```

---

## 1. Incident Search Contract

Tool name: `search_incidents`

### Expected JSON Input Schema

```json
{
  "query": "string containing at least one non-space character",
  "limit": "integer from 1 through 50"
}
```

### Example Valid Input

```json
{
  "query": "Service Delay",
  "limit": 2
}
```

### Rejected JSON Input

```json
{
  "query": "Service Delay",
  "limit": 0
}
```

### Returned Error Output

```json
{
  "ok": false,
  "data": {},
  "error": "limit must be between 1 and 50"
}
```

### Rejection Reason

The value `0` is outside the accepted range of 1 through 50. The bounded
limit prevents unexpectedly large database responses and protects the
tool from excessive resource use.

Evidence:

`reports/hw05/screenshots/part2_domain_search_invalid.png`

---

## 2. Incident Detail Contract

Tool name: `incident_detail`

### Expected JSON Input Schema

```json
{
  "incident_id": "positive integer"
}
```

### Example Valid Input

```json
{
  "incident_id": 1
}
```

### Rejected JSON Input

```json
{
  "incident_id": -1
}
```

### Returned Error Output

```json
{
  "ok": false,
  "data": {},
  "error": "incident_id must be a positive integer"
}
```

### Rejection Reason

Database identifiers begin at 1. A negative identifier cannot represent
a stored incident, so the request is rejected before performing the
database query.

Evidence:

`reports/hw05/screenshots/part2_domain_detail_invalid.png`

---

## 3. Incident Aggregate Contract

Tool name: `aggregate_incidents`

### Expected JSON Input Schema

```json
{
  "group_by": "category or agency"
}
```

### Example Valid Input

```json
{
  "group_by": "category"
}
```

### Rejected JSON Input

```json
{
  "group_by": "route"
}
```

### Returned Error Output

```json
{
  "ok": false,
  "data": {},
  "error": "group_by must be either 'category' or 'agency'"
}
```

### Rejection Reason

The aggregate tool exposes only two approved grouping operations:
`category` and `agency`. The value `route` is not part of the tool
contract, so it is rejected instead of being converted into an
uncontrolled database query.

Evidence:

`reports/hw05/screenshots/part2_domain_aggregate_invalid.png`

---

## Contract Conclusion

The three domain tools validate their inputs before performing database
work. Invalid requests return predictable JSON responses instead of
raising uncaught exceptions.

The rejected-call evidence demonstrates that each tool follows this
standard response envelope:

```json
{
  "ok": false,
  "data": {},
  "error": "Clear explanation of the invalid input"
}
```

These same contracts and the `{ok, data, error}` response format will be
reused by the safe `execute_tool` entry point in Part 4.