"""Build the deterministic municipal-transit HW4 RAG corpus."""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIRECTORY = PROJECT_ROOT / "reports" / "hw04" / "corpus"

DOCUMENTS = {
    "01_service_delay_policy.md": """
        # Municipal Transit Service Delay Policy

        A service delay is recorded when a scheduled transit vehicle
        reaches a timing point at least 10 minutes later than its
        published schedule. Dispatchers classify delays from 10 through
        19 minutes as moderate delays. Delays of 20 minutes or longer
        are classified as major delays.

        For a moderate delay, the dispatcher records the route number,
        direction, location, estimated delay, and suspected cause in the
        incident system. The dispatcher then monitors the route until
        normal service resumes.

        For a major delay, the dispatcher must notify the operations
        supervisor within 5 minutes of confirming the delay. A passenger
        alert must be published within 10 minutes of confirmation. The
        alert should identify the affected route, direction, approximate
        duration, and available transfer options.

        When service returns to normal, the dispatcher records the
        restoration time and closes the incident. Road construction,
        traffic congestion, vehicle problems, and emergency activity
        should be recorded as separate causes rather than combined into
        one general description.
    """,
    "02_vehicle_breakdown_protocol.md": """
        # Transit Vehicle Breakdown Protocol

        When a transit vehicle cannot safely continue service, the
        operator must stop in a secure location, activate hazard lights,
        and contact dispatch. The operator reports the vehicle number,
        route number, location, passenger count, and visible symptoms.

        Dispatch assigns a maintenance response and creates a Vehicle
        Breakdown incident. If passengers are present, dispatch should
        arrange a replacement vehicle. The target arrival time for a
        replacement vehicle is 25 minutes after the breakdown is
        confirmed.

        Passengers should remain on the disabled vehicle only when the
        location is safe and the operator determines that remaining
        onboard presents less risk than unloading. Passengers must not
        stand in an active traffic lane.

        A maintenance employee records the suspected mechanical system,
        arrival time, and disposition of the vehicle. A vehicle that
        cannot return to service must be transported to the maintenance
        facility. Dispatch closes the incident only after passenger
        transfer is complete and the disabled vehicle is secured.
    """,
    "03_collision_reporting_standard.md": """
        # Traffic Collision Reporting Standard

        Every collision involving a municipal transit vehicle must be
        reported, even when no injury or visible vehicle damage is
        observed. The operator first checks for injuries and contacts
        emergency services when medical assistance is required.

        The operator must notify dispatch immediately and provide the
        route number, vehicle number, exact location, direction of
        travel, and number of involved vehicles. The operator must not
        admit fault or speculate about the cause.

        Dispatch creates a Traffic Collision incident and notifies the
        operations supervisor. When an injury is reported, the safety
        manager must also be notified immediately. Photographs, witness
        information, police report numbers, and operator statements
        should be attached when available.

        The operator submits a written collision report before the end
        of the work shift. The operations supervisor reviews the report
        within 24 hours. Records connected to a collision must be
        retained for seven years.
    """,
    "04_safety_incident_escalation.md": """
        # Passenger Safety Incident Escalation

        Safety incidents include threats, assaults, suspicious packages,
        fires, medical emergencies, and unsafe conditions at stops or
        stations. The first priority is protecting passengers and
        employees rather than maintaining the schedule.

        An operator facing an immediate threat contacts emergency
        services and dispatch. Dispatch creates a Safety Incident record
        and assigns severity level 1, 2, or 3. Level 1 represents an
        immediate threat to life. Level 2 represents a serious event
        without an immediate life threat. Level 3 represents a condition
        requiring documentation and monitoring.

        Level 1 incidents require immediate notification to the
        operations supervisor and safety manager. Level 2 incidents
        require supervisor notification within 15 minutes. Level 3
        incidents are reviewed during the normal end-of-shift process.

        Incident descriptions must use observable facts. Employees
        should record what was seen, heard, and done without making
        unsupported conclusions about a person’s intent.
    """,
    "05_passenger_communication_guide.md": """
        # Passenger Communication Guide

        Transit messages should be brief, specific, and written in plain
        language. A message should state the affected route, direction,
        location, expected duration, and recommended passenger action.

        For a major service delay, the initial passenger alert must be
        published within 10 minutes after confirmation. Updates should
        be issued every 15 minutes while the disruption continues. A
        final message should be published when normal service resumes.

        Employees must not publish passenger names, medical details,
        personal telephone numbers, or unconfirmed causes. Collision and
        safety messages may describe service impacts but must not
        identify injured passengers.

        When a replacement vehicle is arranged after a breakdown, the
        passenger message should state the expected replacement arrival
        time and a safe waiting location. If no reliable estimate is
        available, the message must say that the arrival time is still
        being determined instead of inventing an estimate.

        Messages should provide an alternate route or transfer option
        whenever one is available. Accessibility impacts, including
        elevator outages or unavailable accessible vehicles, must be
        stated explicitly.
    """,
}


def main() -> None:
    """Write all corpus documents using deterministic content."""

    CORPUS_DIRECTORY.mkdir(parents=True, exist_ok=True)

    for filename, content in DOCUMENTS.items():
        destination = CORPUS_DIRECTORY / filename
        destination.write_text(
            dedent(content).strip() + "\n",
            encoding="utf-8",
        )

        print(
            f"Created {destination.relative_to(PROJECT_ROOT)} "
            f"({destination.stat().st_size} bytes)"
        )

    print(f"Corpus documents: {len(DOCUMENTS)}")


if __name__ == "__main__":
    main()