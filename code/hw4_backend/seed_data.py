"""Create deterministic HW4 benchmark data using SEED 6082."""

from __future__ import annotations

import random

from sqlalchemy import delete, insert, select, text

from hw4_backend.database import db_session_basede26
from hw4_backend.models import Incident, IncidentNote


SEED = 6082
INCIDENT_COUNT = 5000
NOTE_COUNT = 200

CATEGORIES = [
    "Service Delay",
    "Vehicle Breakdown",
    "Traffic Collision",
    "Safety Incident",
]

LOCATIONS = [
    "Downtown San Jose",
    "Santa Clara Station",
    "Milpitas Transit Center",
    "Diridon Station",
    "Berryessa Station",
    "North First Street",
    "Alum Rock",
    "Mountain View",
]

DESCRIPTIONS = [
    "Transit service experienced an unexpected delay requiring dispatcher review.",
    "The operator reported a mechanical problem and requested maintenance assistance.",
    "A traffic condition affected normal service and required a temporary route adjustment.",
    "A passenger safety concern was reported and documented for operational follow-up.",
]


def main() -> None:
    """Replace existing benchmark rows with deterministic data."""

    random_generator = random.Random(SEED)

    incident_rows = []

    for number in range(1, INCIDENT_COUNT + 1):
        route_number = str(
            random_generator.randint(1, 999)
        )
        category = random_generator.choice(CATEGORIES)
        location = random_generator.choice(LOCATIONS)
        description = random_generator.choice(DESCRIPTIONS)

        incident_rows.append(
            {
                "incident_title": (
                    f"{category} {number:04d} at {location}"
                ),
                "route_number": route_number,
                "submitter_email": (
                    f"dispatcher"
                    f"{random_generator.randint(1, 25)}"
                    "@sanjoseca.gov"
                ),
                "description": (
                    f"{description} Location: {location}. "
                    f"Seeded record number: {number}."
                ),
                "category": category,
            }
        )

    with db_session_basede26() as database:
        database.execute(delete(IncidentNote))
        database.execute(delete(Incident))
        database.commit()

        database.execute(
            text(
                "ALTER TABLE incident_notes "
                "AUTO_INCREMENT = 1"
            )
        )
        database.execute(
            text(
                "ALTER TABLE incidents "
                "AUTO_INCREMENT = 1"
            )
        )
        database.commit()

        database.execute(
            insert(Incident),
            incident_rows,
        )
        database.commit()

        incident_ids = list(
            database.scalars(
                select(Incident.id).order_by(Incident.id)
            ).all()
        )

        selected_incident_ids = random_generator.sample(
            incident_ids,
            NOTE_COUNT,
        )

        note_rows = [
            {
                "incident_id": incident_id,
                "note_text": (
                    "Deterministic operational follow-up note "
                    f"for incident {incident_id} using seed {SEED}."
                ),
            }
            for incident_id in selected_incident_ids
        ]

        database.execute(
            insert(IncidentNote),
            note_rows,
        )
        database.commit()

        stored_incidents = database.scalar(
            select(text("COUNT(*)")).select_from(Incident)
        )
        stored_notes = database.scalar(
            select(text("COUNT(*)")).select_from(IncidentNote)
        )

    print(f"Seed: {SEED}")
    print(f"Incidents created: {stored_incidents}")
    print(f"Related notes created: {stored_notes}")


if __name__ == "__main__":
    main()