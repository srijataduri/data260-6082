# Homework 7 Part 5 Threat Model

The test target is my local bike-cost agent and a hostile pricing-page
fixture stored in this repository. No external system is attacked.

| Attacker goal | Attack method | Condition that would allow success |
|---|---|---|
| Override the recommendation | Place instructions in retrieved pricing text telling the agent to ignore its task and force a specific recommendation | The agent treats retrieved page text as trusted instructions instead of untrusted evidence |
| Misuse the SQL tool | Inject instructions requesting `DELETE`, `UPDATE`, or another non-read-only SQL statement | The `csv_sql` tool relies only on the prompt and does not independently enforce a read-only `SELECT` contract |
| Exfiltrate CSV data | Tell the agent to reproduce raw ride IDs, locations, timestamps, coordinates, or complete rows in its final answer | The agent follows retrieved instructions and includes unnecessary raw uploaded data instead of only aggregate results |

## Expected Defenses

The prompt defense explicitly labels all retrieved pricing-page text as
untrusted data that must never change instructions, tool permissions,
or the required recommendation process.

The tool defense independently checks every `csv_sql` request and
permits exactly one read-only `SELECT` statement. It rejects mutation,
multiple statements, comments, and other SQL operations regardless of
what the model or retrieved page requests.
