# Homework 8 Metrics

## Part 1: Kafka Request/Response

### Configuration

| Item | Value |
|---|---|
| Domain | Municipal Transit Incidents |
| Primary entity | Incident |
| Prefix | `s6082` |
| API port | `8682` |
| Request topic | `s6082_entity_requests` |
| Response topic | `s6082_entity_responses` |
| Worker storage | In-memory Python dictionary |
| Entity ID | UUID |

### Results

| Check | Result |
|---|---|
| Kafka container healthy | Passed |
| Worker consumer ready | Passed |
| FastAPI service started | Passed |
| `CREATE_INCIDENT` | Passed |
| `GET_INCIDENT` | Passed |
| UUID generated | Passed |
| Entity retrieved | Passed |
| Correlation ID preserved | Passed |
| Missing entity rejected | Passed |
| Unknown operation rejected | Passed |
| Invalid data rejected | Passed |
| Offset committed after response | Passed |
| Complete message flow saved | Passed |

The same correlation ID was preserved for the complete
`CREATE_INCIDENT` and `GET_INCIDENT` demonstration. The worker
published its response before committing the consumed request offset.
