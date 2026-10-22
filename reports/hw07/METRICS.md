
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
