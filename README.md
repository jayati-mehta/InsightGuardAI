# InsightGuard AI
Compare two AI responses with the same reference and save a human decision for each sentence. This local prototype needs no model key. It does not generate answers or automatically decide truth.

## Run locally
Use Python 3.12 and Node 22. From this folder, in an activated Python virtual environment, run

    python -m pip install -r requirements.txt
    npm ci
    npm run build
    python -m pytest -q
    python -m uvicorn main:app

Open http://127.0.0.1:8000 and select **Compare answers**. The sample changes a return window from 30 to 60 days and drops “not” from a shipping policy. Mark the first two claims unsupported, then check Recent reviews. The other answer repeats the reference.

## Compare prompts
Give a model the same non-sensitive policy twice. Try “Summarize this policy” and “Summarize this policy using only the reference. Preserve numbers and exceptions. Say when information is missing.” Paste the outputs in A and B. Verify the matched evidence against the full source before judging each sentence. Record the number of unsupported and unclear sentences separately. Check omissions manually as short responses can leave out important details.

## Implementation
React and TypeScript send the reference and two answers to FastAPI. POST /compare takes a JSON object with source, a and b strings. The server splits sentences, chooses the reference sentence sharing the most distinct tokens (first on ties), and highlights low overlap, number changes and negations. Exact matches still require review. Paraphrases, multi-sentence evidence, dates, contractions and reversed relationships can defeat these rules. Treat every flag as a reason to inspect the source.

PATCH /claims/{id} accepts a verdict of supported, unsupported or unclear. GET /claims returns the latest 100 claims across runs. History mixes runs and should not be used as a per-prompt benchmark. See /docs for the interactive schema.

SQLite stores claims, matched excerpts and verdicts in reviews.db. Stop the server and remove that file to clear history. No authentication is provided. Keep this single-user demo on loopback and avoid private data.

## Container option
    docker build -t insightguard .
    docker run --rm -p 127.0.0.1:8000:8000 insightguard

Container history is temporary. The included GitHub Actions workflow builds the UI and runs the Python tests on pushes and pull requests. Docker and hosted CI have not been run locally.
