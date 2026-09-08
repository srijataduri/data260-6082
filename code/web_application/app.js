const API_URL = "/api/incidents";

const loadingState = document.getElementById("loadingState");
const emptyState = document.getElementById("emptyState");
const errorState = document.getElementById("errorState");
const successState = document.getElementById("successState");
const tableBody = document.getElementById("incidentTableBody");

const hideStatusStates = () => {
    loadingState.classList.add("hidden");
    emptyState.classList.add("hidden");
    errorState.classList.add("hidden");
    successState.classList.add("hidden");
};

const showLoading = () => {
    hideStatusStates();
    loadingState.classList.remove("hidden");
};

const showError = (message) => {
    hideStatusStates();
    errorState.textContent = message;
    errorState.classList.remove("hidden");
};

const showSuccess = (message) => {
    hideStatusStates();
    successState.textContent = message;
    successState.classList.remove("hidden");
};

const getErrorMessage = async (response) => {
    try {
        const data = await response.json();

        if (Array.isArray(data.detail)) {
            return data.detail
                .map((item) => item.msg)
                .join("; ");
        }

        return data.detail || "The request failed.";
    } catch {
        return "The request failed.";
    }
};

const displayIncidents = (incidents) => {
    tableBody.innerHTML = "";

    incidents.forEach((incident) => {
        const row = document.createElement("tr");

        const values = [
            incident.id,
            incident.incidentTitle,
            incident.routeNumber,
            incident.incidentCategory,
        ];

        values.forEach((value) => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        tableBody.appendChild(row);
    });
};

const loadIncidents = async (
    searchTerm = "",
    successMessage = "",
) => {
    showLoading();

    try {
        const query = new URLSearchParams();

        if (searchTerm) {
            query.set("search", searchTerm);
        }

        const url = query.toString()
            ? `${API_URL}?${query.toString()}`
            : API_URL;

        const response = await fetch(url);

        if (!response.ok) {
            throw new Error(await getErrorMessage(response));
        }

        const incidents = await response.json();
        displayIncidents(incidents);
        hideStatusStates();

        if (incidents.length === 0) {
            emptyState.classList.remove("hidden");
        } else if (successMessage) {
            showSuccess(successMessage);
        }
    } catch (error) {
        tableBody.innerHTML = "";
        showError(`Unable to load incidents: ${error.message}`);
    }
};

document
    .getElementById("incidentForm")
    .addEventListener("submit", async (event) => {
        event.preventDefault();

        const description = document
            .getElementById("incidentDescription")
            .value
            .trim();

        const termsAccepted = document
            .getElementById("termsAccepted")
            .checked;

        if (description.length <= 25) {
            showError(
                "Incident description must contain more than 25 characters.",
            );
            return;
        }

        if (!termsAccepted) {
            showError(
                "You must agree to the terms and conditions.",
            );
            return;
        }

        const payload = {
            incidentTitle: document
                .getElementById("incidentTitle")
                .value
                .trim(),
            routeNumber: document
                .getElementById("routeNumber")
                .value
                .trim(),
            submitterEmail: document
                .getElementById("submitterEmail")
                .value
                .trim(),
            incidentDescription: description,
            incidentCategory: document
                .getElementById("incidentCategory")
                .value,
            termsAccepted,
        };

        try {
            const response = await fetch(API_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                throw new Error(await getErrorMessage(response));
            }

            const created = await response.json();
            event.target.reset();

            history.replaceState(null, "", "/");
            window.scrollTo({ top: 0, behavior: "smooth" });

            await loadIncidents(
                "",
                `Incident ID ${created.id} was added successfully.`,
            );
        } catch (error) {
            showError(`Unable to add incident: ${error.message}`);
        }
    });

document
    .getElementById("updateForm")
    .addEventListener("submit", async (event) => {
        event.preventDefault();

        const payload = {
            incidentTitle: document
                .getElementById("updateTitle")
                .value
                .trim(),
            routeNumber: document
                .getElementById("updateRoute")
                .value
                .trim(),
        };

        try {
            const response = await fetch(`${API_URL}/1`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                throw new Error(await getErrorMessage(response));
            }

            event.target.reset();

            history.replaceState(null, "", "/");
            window.scrollTo({ top: 0, behavior: "smooth" });

            await loadIncidents(
                "",
                "Incident ID 1 was updated successfully.",
            );
        } catch (error) {
            showError(`Unable to update incident: ${error.message}`);
        }
    });

document
    .getElementById("deleteHighestButton")
    .addEventListener("click", async () => {
        try {
            const response = await fetch(
                `${API_URL}/highest`,
                { method: "DELETE" },
            );

            if (!response.ok) {
                throw new Error(await getErrorMessage(response));
            }

            const deleted = await response.json();

            history.replaceState(null, "", "/");
            window.scrollTo({ top: 0, behavior: "smooth" });

            await loadIncidents(
                "",
                `Incident ID ${deleted.id} was deleted successfully.`,
            );
        } catch (error) {
            showError(`Unable to delete incident: ${error.message}`);
        }
    });

document
    .getElementById("searchForm")
    .addEventListener("submit", async (event) => {
        event.preventDefault();

        const searchTerm = document
            .getElementById("searchInput")
            .value
            .trim();

        await loadIncidents(searchTerm);
    });

document
    .getElementById("clearSearchButton")
    .addEventListener("click", async () => {
        document.getElementById("searchInput").value = "";
        await loadIncidents();
    });

setTimeout(() => {
    loadIncidents();
}, 1200);