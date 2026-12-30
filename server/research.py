"""Small, rate-conscious clients for public biomedical research APIs."""
from __future__ import annotations

import asyncio
from typing import Any

import httpx

NCBI_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TRIALS_BASE = "https://clinicaltrials.gov/api/v2/studies"
TIMEOUT = httpx.Timeout(20.0)


async def search_pubmed(query: str, limit: int = 5) -> list[dict[str, Any]]:
    query = query.strip()
    if not query:
        raise ValueError("query is required")
    limit = max(1, min(limit, 10))
    headers = {"User-Agent": "ORION-Research-Starter/0.1 (public API client)"}
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=headers) as client:
        search = await client.get(
            f"{NCBI_BASE}/esearch.fcgi",
            params={"db": "pubmed", "term": query, "retmode": "json", "retmax": limit},
        )
        search.raise_for_status()
        ids = search.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return []
        # NCBI asks ordinary clients to remain at or below three requests per second.
        await asyncio.sleep(0.36)
        summary = await client.get(
            f"{NCBI_BASE}/esummary.fcgi",
            params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
        )
        summary.raise_for_status()
        result = summary.json().get("result", {})
        records = []
        for pmid in ids:
            item = result.get(pmid, {})
            if not item:
                continue
            records.append({
                "source": "PubMed",
                "id": pmid,
                "title": item.get("title", ""),
                "date": item.get("pubdate", ""),
                "journal": item.get("fulljournalname", ""),
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            })
        return records


async def search_trials(query: str, limit: int = 5) -> list[dict[str, Any]]:
    query = query.strip()
    if not query:
        raise ValueError("query is required")
    limit = max(1, min(limit, 10))
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.get(
            TRIALS_BASE,
            params={"query.term": query, "pageSize": limit, "format": "json"},
            headers={"User-Agent": "ORION-Research-Starter/0.1"},
        )
        response.raise_for_status()
        studies = response.json().get("studies", [])
    records = []
    for study in studies:
        protocol = study.get("protocolSection", {})
        identification = protocol.get("identificationModule", {})
        status = protocol.get("statusModule", {})
        design = protocol.get("designModule", {})
        records.append({
            "source": "ClinicalTrials.gov",
            "id": identification.get("nctId", ""),
            "title": identification.get("briefTitle", ""),
            "status": status.get("overallStatus", ""),
            "study_type": design.get("studyType", ""),
            "start_date": (status.get("studyFirstPostDateStruct") or {}).get("date", ""),
            "url": f"https://clinicaltrials.gov/study/{identification.get('nctId', '')}",
        })
    return records
