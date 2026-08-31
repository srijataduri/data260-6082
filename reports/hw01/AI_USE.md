# Homework 1 AI Use Disclosure

## 1. What did I use an AI assistant for, and what did I do myself?

I used an AI assistant to interpret the assignment requirements, organize the repository structure, draft portions of the HTML, JavaScript, Python, Docker, and documentation, and troubleshoot errors. I personally created and edited the files, ran every command, tested the form, built the Docker image, operated Ollama, completed the 40-run experiment, inspected the outputs, and captured the evidence screenshots.

## 2. What AI-produced output was wrong or unsuitable?

The initial HTML version marked the terms-and-conditions checkbox with the `required` attribute. This caused Chrome's built-in validation message to run before the required JavaScript arrow-function validation.

## 3. How did I detect or verify the problem?

I tested the form with the checkbox unchecked. Instead of the expected JavaScript alert, Chrome displayed “Please check this box if you want to proceed.” The screenshot and the saved HTML confirmed that the `required` attribute was intercepting submission before the JavaScript handler executed.

## 4. What did I change, and why does it work now?

I removed the `required` attribute from the checkbox while keeping the JavaScript validation. The submit event can now reach `validateIncidentForm()`, which checks `termsAccepted` and displays the required alert: “You must agree to the terms and conditions.” I rebuilt the Docker image and verified the corrected behavior at `http://localhost:8682`.