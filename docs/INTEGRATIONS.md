# ORION integration boundaries

## GitHub
The source of truth is this repository. A later automation may open a pull request with candidate code or prompt changes. Do not commit secrets, research subject personal data, transaction records or OAuth files. Human review is required before merge.

## YouTube
The current ChatGPT/vidIQ connection flow is awaiting channel authorization. The user must open the authorization handoff and approve Google's permission screen. Once connected, use channel analytics and video tooling only within granted permissions.

Publishing rules:
- Generate a script and a review copy first.
- Verify every scientific claim against the cited source and date.
- Get explicit approval for each public upload.
- Never publish private data or imply medical certainty.
- YouTube Data API uploads require OAuth authorization with an upload-capable scope. See https://developers.google.com/youtube/data/reference/rest/v3/videos/insert

## PayPal
The PayPal connector is available in the ChatGPT environment. That connector is not automatically callable from this separate local PWA or backend. A future local adapter would need PayPal developer credentials and transaction-search permission stored outside the repository.

First version policy: reporting/read-only only. No payment links, invoices, charges, transfers, refunds, payouts or withdrawals are automated. Financial records stay local and are never included in public GitHub commits or YouTube content.

## Robinhood
The Robinhood connector is available in ChatGPT for market research. The separate local app cannot directly call ChatGPT's private connector tools. Use only supported read-only quote/research outputs provided in ChatGPT or an officially authorized provider interface. Do not reverse-engineer private endpoints, scrape the brokerage website, store brokerage passwords, or place orders.

## Life-sciences research
Initial public data sources:
- PubMed / NCBI E-utilities: https://www.ncbi.nlm.nih.gov/home/develop/api/
- ClinicalTrials.gov API v2: https://clinicaltrials.gov/data-api/about-api

Keep title, identifier, date/status and direct URL with each result. Check the study type, population, limitations and publication date before drawing conclusions. Search results do not prove a treatment works.
