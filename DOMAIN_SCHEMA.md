## Personal Configuration

- SID4: 6082
- PORT_BASE: 8682
- PREFIX: s6082
- SEED: 6082
- VERIFY_SEED: 266082
- DOMAIN_ID: 2
- Assigned domain: Municipal transit incidents

## Entity

The application entity is a municipal transit incident. The form allows a user to report a delay, breakdown, collision, or safety incident involving municipal transit service.

## Entity Fields

| Field | HTML ID | Type | Required | Description |
|---|---|---|---|---|
| Incident title | `incidentTitle` | Text | Yes | Primary field containing a short title for the incident |
| Route number | `routeNumber` | Text | Yes | Secondary field identifying the affected transit route |
| Submitter email | `submitterEmail` | Email | Yes | Email address of the person submitting the incident |
| Incident description | `incidentDescription` | Text area | Yes | Detailed description of the transit incident |
| Incident category | `incidentCategory` | Dropdown | Yes | Classification of the transit incident |
| Terms accepted | `termsAccepted` | Checkbox | Yes | Confirms agreement to the terms and conditions |
| Submission date | `submissionDate` | ISO date-time string | Added after submission | Date and time added by JavaScript after successful validation |

## Category Values

The `incidentCategory` dropdown contains exactly four domain-appropriate options:

1. Service Delay
2. Vehicle Breakdown
3. Traffic Collision
4. Safety Incident

## Validation Rules

- `incidentTitle` must not be empty.
- `routeNumber` must not be empty.
- `submitterEmail` must contain a valid email address.
- `incidentDescription` must contain more than 25 characters.
- `incidentCategory` must be selected.
- `termsAccepted` must be checked.
- `submissionDate` is added after successful validation using the current date and time.

## Example Entity

```json
{
  "incidentTitle": "Route 22 Service Delay",
  "routeNumber": "22",
  "submitterEmail": "srija.taduri@sjsu.edu",
  "incidentDescription": "Route 22 buses are delayed near downtown because of road construction.",
  "incidentCategory": "Service Delay",
  "termsAccepted": true,
  "submissionDate": "2026-08-30T12:00:00.000Z"
}