"use strict";

// Closure that preserves the private submission count.
const createSubmissionCounter = () => {
    let count = 0;

    return () => {
        count += 1;
        return count;
    };
};

const countSuccessfulSubmission = createSubmissionCounter();

// Arrow function required by the assignment.
const validateIncidentForm = () => {
    const description = document
        .getElementById("incidentDescription")
        .value
        .trim();

    const termsAccepted = document
        .getElementById("termsAccepted")
        .checked;

    // The description must contain more than 25 characters.
    if (description.length <= 25) {
        alert(
            "The incident description must contain more than 25 characters."
        );

        return false;
    }

    if (!termsAccepted) {
        alert("You must agree to the terms and conditions.");

        return false;
    }

    return true;
};

const incidentForm = document.getElementById("incidentForm");

incidentForm.addEventListener("submit", (event) => {
    // Prevent the browser from reloading after submission.
    event.preventDefault();

    if (!validateIncidentForm()) {
        return;
    }

    const incidentData = {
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

        incidentDescription: document
            .getElementById("incidentDescription")
            .value
            .trim(),

        incidentCategory: document
            .getElementById("incidentCategory")
            .value,

        termsAccepted: document
            .getElementById("termsAccepted")
            .checked
    };

    // Convert the submitted form object into a JSON string.
    const incidentJson = JSON.stringify(incidentData);

    console.log("Form data as a JSON string:");
    console.log(incidentJson);

    // Convert the JSON string back into a JavaScript object.
    const parsedIncident = JSON.parse(incidentJson);

    // Object destructuring required by the assignment.
    const { incidentTitle, submitterEmail } = parsedIncident;

    console.log("Destructured primary field:", incidentTitle);
    console.log("Destructured email field:", submitterEmail);

    // Spread operator adds the required submissionDate field.
    const updatedIncident = {
        ...parsedIncident,
        submissionDate: new Date().toISOString()
    };

    console.log("Updated object with submissionDate:");
    console.log(updatedIncident);

    console.log("Updated object as formatted JSON:");
    console.log(JSON.stringify(updatedIncident, null, 2));

    const submissionCount = countSuccessfulSubmission();

    console.log("Successful submission count:", submissionCount);

    document.getElementById("successMessage").style.display = "block";
});