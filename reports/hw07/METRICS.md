
## Part 1: JWT and RBAC

- Configured roles: 3
- Configured test users: 3
- JWT algorithm: HS256
- JWT lifetime: 60 minutes
- Unauthenticated `/auth/me`: HTTP 401
- Authenticated `/auth/me`: HTTP 200 for all three roles
- Reader create attempt: HTTP 403
- Writer create attempt: HTTP 201
- Writer delete attempt: HTTP 403
- Moderator delete attempt: HTTP 200
- Ruff lint: passed
- Ruff format check: passed
- Pre-commit hooks: 2/2 passed

## Part 2: Handwritten Agent Loop

### Verification Tasks

| Task | Required sequence | Tool calls | Result |
|---|---|---:|---|
| A | Search, then detail first result | 2 | Passed |
| B | Aggregate, then find supporting example | 2 | Passed |
| C | Search, then two distinct detail lookups | 3 | Passed |

### Error Recovery

| Test | Tool result | Agent result |
|---|---|---|
| Incident ID 999999 | Incident was not found | Completed without crashing |

### Tool-Call Reliability

| Metric | Result |
|---|---:|
| Attempts | 20 |
| Total tool calls | 46 |
| Well-formed before repair | 20/20 (100.0%) |
| Well-formed after repair | 20/20 (100.0%) |
| Malformed arguments | 0 |
| Unknown tool | 0 |
| Text when tool required | 0 |
| Lost multi-step chain | 0 |
| Runtime | 7 minutes 5 seconds |

All attempts used `qwen3:8b`, temperature `0.0`, context size
`4096`, and extended thinking disabled.
