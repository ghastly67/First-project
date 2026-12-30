# Project ORION
**Open Research & Intelligent Operations Network**

ORION is a safety-bounded personal research assistant starter. Its first version is a mobile-friendly installable web app with push-to-talk voice input, spoken responses, a small local API, public life-sciences search, and a measurable feedback loop.

## What this repository contains

- **Phone interface:** a Progressive Web App (PWA) designed for Android Chrome. It uses speech recognition while the page is open and Android text-to-speech for replies.
- **Research:** public PubMed and ClinicalTrials.gov search endpoints.
- **Learning loop:** stores task outcomes and feedback, detects repeated weaknesses, and proposes prompt improvements for evaluation.
- **Testing:** unit tests and a GitHub Actions quality workflow.
- **Integration plan:** GitHub versioning, YouTube publishing after channel authorization and human review, PayPal read-only reporting, and read-only market research through the available Robinhood connector.

## Current limits

This repository is a **starter build**, not an installed phone app or a deployed backend. The GitHub Pages workflow can host the static PWA after Pages is enabled in repository settings. The backend must run on a computer or server that the phone can securely reach.

The current voice interaction is tap-to-talk while the app is visible. It does not secretly listen in the background. Android background microphone access requires a visible, user-started foreground service and additional platform permissions.

ORION does not rewrite its own executable code, alter model weights, place trades, move money, create PayPal charges, or publish videos without a separate human approval step. Its improvement loop records feedback, creates candidate prompt changes, evaluates them, and leaves code changes for review.

## Quick start: backend

Requires Python 3.11 or newer.

```bash
cd server
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

The API health endpoint is `http://127.0.0.1:8000/health`.

For a phone on the same Wi-Fi, use the computer's LAN address as the backend URL in the PWA. Prefer HTTPS for any network beyond a trusted home LAN. Do not expose the development server directly to the public internet.

## Quick start: phone interface

Open `index.html` through a static HTTPS host, or serve the repository root locally. In Android Chrome, open the page and choose **Add to Home screen**. Open ORION, enter the backend URL, and use the microphone button. Speech recognition availability depends on the browser and installed speech service.

The PWA uses browser speech services. It does not include an always-on wake word.

## Research sources

- PubMed through NCBI E-utilities: https://www.ncbi.nlm.nih.gov/home/develop/api/
- ClinicalTrials.gov API v2: https://clinicaltrials.gov/data-api/about-api
- NCBI E-utilities request guidance: https://eutilities.github.io/site/API_Key/usageandkey/

The initial client is rate-limited and requests only a small number of records. Research summaries should preserve article or trial links and publication/status dates. Search results are not medical advice and should not be treated as evidence of a cure.

## Connected-service boundaries

| Service | First-version role | Boundary |
|---|---|---|
| GitHub | Source code, issues and version history | This repository is public. Never commit tokens, personal records or payment data. |
| YouTube | Publish reviewed research videos | Channel authorization is pending. Uploads require explicit approval. |
| PayPal | Read-only transaction reporting | No charge, transfer, refund or payout actions. Credentials are never stored in GitHub. |
| Robinhood | Read-only market quotes/research through the ChatGPT connector | No trading, order placement or portfolio scraping. The ChatGPT connector is not automatically available to a separate local app. |
| Life-sciences databases | PubMed and ClinicalTrials.gov | Public APIs; respect rate limits and source licensing. |
| Data / Workflow Automation | Metrics, outcome tracking and approval flow design | The workflow recipe is a design, not a live connection to every provider. |

## Improvement model

1. Record a task, answer and user rating.
2. Look for repeated failure themes.
3. Draft a candidate instruction or strategy change.
4. Run regression tests against saved examples.
5. Require human approval before promoting the candidate.
6. Keep the prior version available for rollback.

This is workflow-level learning, not autonomous changes to the underlying GPT model.

## Security

- Keep secrets in environment variables or a local secrets manager.
- Do not put API keys, OAuth refresh tokens, PayPal credentials or YouTube client-secret files in this repository.
- Keep the backend private and protected before remote use.
- Require human approval before external publication or financial actions.
- Use read-only scopes wherever possible.
