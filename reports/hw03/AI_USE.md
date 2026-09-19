# HW3 AI Use Disclosure

## 1. What did I use an AI assistant for, and what did I do myself?

I used an AI assistant to review my code, clarify the homework requirements,
and suggest checks that I could use to verify whether my implementation and
results were correct. I treated its suggestions as guidance and made the final
edits and decisions myself.

I wrote and edited the files in my repository, integrated the authentication
functionality with my existing application, ran all commands locally, tested
valid and invalid logins, tested session expiration, captured the screenshots,
selected and inspected the corpus documents, ran the retrieval experiment, and
reviewed the raw results and metrics myself.

## 2. What AI-produced output was wrong or unsuitable, or what did I independently verify?

An early authentication integration contained duplicated imports and an
incomplete `SessionMiddleware` import. This version was unsuitable because
Python could not compile it.

I independently verified the corrected Python code, application routes, login
behavior, secure-cookie header, session timeout, PDF readability, corpus size
and checksums, YAML questions, raw retrieval JSON, and reported metrics.

## 3. How did I detect the problem or verify the result?

I detected the authentication problem by running
`python -m py_compile code/main.py code/routers/auth.py`.

Python reported a `SyntaxError` at the incomplete import. After correcting it,
the same command completed without output. I also imported the FastAPI
application and printed its registered routes to confirm that the home, login,
dashboard, logout, incident, and API routes were available.

For Part 2, I examined the retrieved text and machine-readable results instead
of relying only on similarity scores. I confirmed that all three strategies
ran and compared their evidence recall, cosine similarity, chunk sizes, and
latency.

## 4. What did I change, and why does it work now?

During integration, I accidentally added duplicate imports and left the
`SessionMiddleware` import incomplete. An AI-assisted review helped identify
the duplicated and incomplete lines. I manually removed the duplicate imports
and corrected the statement to
`from starlette.middleware.sessions import SessionMiddleware`.

I then ran the compilation and route checks again. The application compiled
successfully, started normally, displayed the expected routes, rejected
invalid credentials, created a session after a valid login, and blocked access
after the session expired.

For the retrieval comparison, I reviewed the measurements and selected token
splitting as the preferred strategy because it achieved the highest
Evidence Recall@3 on the questions committed before the experiment.