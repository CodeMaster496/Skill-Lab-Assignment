# Relay â€¢ Support ticket triage

Relay accepts a message or a CSV and saves a category, priority, sentiment, team and draft reply for each ticket. An agent reviews the draft. The app never sends replies.

## Run on Windows

This package extends the Skill Assignment project. Keep the original python files/database.py, compose.yaml, .env and requirements.txt. Extract the ZIP in the project root, replacing empty main.py and README.md. The existing database.py must expose get_connection() with dict_row and create_tables(). For a new clone of the combined repository, copy .env.example to .env, set a private password and match the port to compose.yaml. Keep existing database credentials if already initialized.

```powershell
py -m pip install fastapi "pydantic>=2" uvicorn "psycopg[binary]" python-dotenv
docker compose up -d
py -m uvicorn main:app --app-dir "python files" --reload
```

Skip installation and Docker startup if already done. Open http://127.0.0.1:8000 and /docs for the API. The app creates the table at startup. Keep this unauthenticated teaching demo on localhost.

## Demo and tests

1. Submit "I was charged twice and I am furious". Offline rules produce Billing, P2, Negative and Payments. Review the draft.
2. Import evaluation.csv once. Only ticket_text goes into classification. Extra columns are ignored. Use UTF-8 CSV, quote commas, max 50 messages of 1â€“3000 characters each. Re-importing adds duplicates.
3. Filter by P1 and Bug, then clear filters. Counts always describe the entire queue. Edit a message to reclassify it. Delete only demo records. Refresh to show persistence.
4. In another PowerShell terminal run `py smoke_test.py` to create, read, update and remove a temporary record through the running server.
5. Run `py ".\python files\evaluate.py"` for category and priority accuracy without writing records. Offline rules scored 19/20 on each on these synthetic examples. They missed the white-screen bug and understated the OTP issue. This small development set cannot establish real-world accuracy. Run again in LLM mode for separate AI results.

## Enable AI

Offline mode uses ordered keyword rules and reply templates. For live AI add the following settings to the existing local .env, supply your own API key privately, then stop and restart Uvicorn. The key stays on the backend. This sends ticket text to Groq and can incur charges. Use synthetic messages. Evaluation sends 20 requests plus any retries.

```
TRIAGE_MODE=llm
GROQ_API_KEY=
TRIAGE_MODEL=openai/gpt-oss-20b
```

Verify the header reads LLM. A failed request or malformed response gets one retry, then HTTP 502. No silent fallback. Use TRIAGE_MODE=offline and restart to return to rules. The header shows current mode. The original table does not store past modes. Bulk calls run sequentially and can take time.

## API and viva notes

- POST /triage takes {"ticket_text":"I was charged twice"}. POST /bulk takes {"csv_text":"ticket_text\nExample"} as JSON. GET /tickets lists newest first. GET, PUT and DELETE /tickets/{id} read, reclassify and remove one record. GET /mode shows the classifier.
- Python keeps the classifier and backend in one language. FastAPI generates Swagger docs and Pydantic validates inputs and model output. Plain JavaScript fetches same-origin JSON without a build step.
- PostgreSQL provides persistent IDs, timestamps and transactions. Psycopg binds values separately from SQL. All classification finishes before opening the batch transaction. An insert error rolls it back. The UI uses textContent for customer and model text.
- Teams follow a fixed mapping so the model cannot invent a department. Billing goes to Payments, Account to Account Support, Bug to Engineering and Other to General Support.
- P1 covers outages or compromise, P2 blocked access or duplicate charges, P3 routine issues, P4 guidance and feedback. Sentiment measures tone separately. Rules can miss paraphrases. A valid JSON response can still be wrong, so review drafts.
- Before public hosting add authentication, authorization, request limits, pagination and audit logging. Today the browser filters all returned rows locally.

## GitHub submission

Use explicit paths. Check that .gitignore covers .env, .venv/ and __pycache__/. Inspect compose.yaml and requirements.txt for private values. The first command below must print nothing. If it lists secrets or virtual environment files, stop and remove those from tracking before publishing. Review prior commits for secrets too.

```powershell
git ls-files -- .env "python files/.venv"
git add .gitignore .env.example README.md compose.yaml evaluation.csv smoke_test.py "python files/database.py" "python files/main.py" "python files/triage.py" "python files/evaluate.py" "python files/requirements.txt" static/index.html static/style.css static/script.js
git diff --cached
git commit -m "Build support ticket triage with PostgreSQL, CSV import and evaluation"
git remote -v
git push -u origin HEAD
```

The push assumes origin points to your intended GitHub repository. If missing, create an empty public repository and run `git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git` with your actual URL first. Confirm the public URL opens while signed out.


## AI Evaluation Results

Model used - OpenAI GPT-OSS 20B hosted on Groq

Dataset - 20 manually labelled synthetic support tickets

| Metric | Rule-Based | LLM |
|--------|------------|-----|
| Category Accuracy | 95% | 90% |
| Priority Accuracy | 95% | 75% |

The LLM generates contextual responses and interprets
unstructured customer complaints. Priority classification
showed greater variation due to ambiguous urgency levels.

## Future Improvements

- Improve priority classification through few-shot prompting.
- Expand the evaluation dataset.
- Implement authentication and role-based access.
- Add confidence-based human review.
- Implement ticket resolution tracking.
