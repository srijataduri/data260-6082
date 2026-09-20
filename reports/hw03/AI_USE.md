# HW3 AI Use Disclosure

## 1. What did I use an AI assistant for, and what did I do myself?

I used an AI assistant to review my code, clarify the homework requirements, and suggest checks that I could use to verify whether my implementation and results were correct. I used it for verification and guidance, not to write, correct, or remove errors from my code.

I wrote and edited the files in my repository, integrated the authentication functionality with my existing application, ran all commands locally, tested valid and invalid logins, tested session expiration, captured the screenshots, selected and inspected the corpus documents, ran the retrieval experiment, and reviewed the raw results and metrics myself.

## 2. What AI-produced output was wrong or unsuitable, or what did I independently verify?

An early authentication integration contained duplicated imports and an incomplete `SessionMiddleware` import. This version was unsuitable because Python could not compile it.

I independently verified the corrected Python code, application routes, login behavior, secure-cookie header, session timeout, PDF readability, corpus size and checksums, YAML questions, raw retrieval JSON, and reported metrics.

## 3. How did I detect the problem or verify the result?

I detected the authentication problem by running:

```text
python -m py_compile code/main.py code/routers/auth.py