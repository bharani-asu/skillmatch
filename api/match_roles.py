from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi import Request
from pydantic import BaseModel


APP_DIR = Path.cwd()
JOB_DESCRIPTIONS_MODULE_PATH = APP_DIR / "career-system" / "backend" / "job_descriptions.py"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("match_roles_function")


class MatchRolesRequest(BaseModel):
    skills: list[str]
    top_k: int = 10


def _load_job_descriptions() -> list[dict[str, Any]]:
    spec = importlib.util.spec_from_file_location("skillmatch_job_descriptions", JOB_DESCRIPTIONS_MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load job descriptions module from {JOB_DESCRIPTIONS_MODULE_PATH}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return list(module.JOB_DESCRIPTIONS)


def _basic_match_roles(skills: list[str], top_k: int) -> list[dict[str, Any]]:
    cand_skills = set(skills)
    results: list[dict[str, Any]] = []

    for jd in _load_job_descriptions():
        req = set(jd.get("required_skills", []))
        pref = set(jd.get("preferred_skills", []))
        req_match = cand_skills & req
        pref_match = cand_skills & pref

        req_score = len(req_match) / max(len(req), 1)
        pref_score = len(pref_match) / max(len(pref), 1)
        score = 0.7 * req_score + 0.3 * pref_score

        results.append(
            {
                "jd_id": jd["id"],
                "title": jd["title"],
                "company": jd.get("company", ""),
                "category": jd.get("category", ""),
                "score": round(score, 4),
                "matched_required": sorted(req_match),
                "matched_preferred": sorted(pref_match),
                "missing_required": sorted(req - cand_skills),
            }
        )

    results.sort(key=lambda item: (-item["score"], item["title"]))
    return results[:top_k]


app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(
        "match_roles_function: request method=%s path=%s content_length=%s cwd=%s job_desc_exists=%s",
        request.method,
        request.url.path,
        request.headers.get("content-length", "unknown"),
        Path.cwd(),
        JOB_DESCRIPTIONS_MODULE_PATH.exists(),
    )
    response = await call_next(request)
    logger.info(
        "match_roles_function: response status=%s path=%s",
        response.status_code,
        request.url.path,
    )
    return response


@app.get("/")
def healthcheck() -> dict[str, Any]:
    return {
        "ok": True,
        "job_descriptions_exists": JOB_DESCRIPTIONS_MODULE_PATH.exists(),
        "job_descriptions_path": str(JOB_DESCRIPTIONS_MODULE_PATH),
        "count": len(_load_job_descriptions()) if JOB_DESCRIPTIONS_MODULE_PATH.exists() else 0,
    }


@app.post("/")
def match_roles(req: MatchRolesRequest) -> dict[str, Any]:
    logger.info(
        "match_roles_function: skills_count=%s top_k=%s sample_skills=%s",
        len(req.skills),
        req.top_k,
        req.skills[:8],
    )
    return {"matches": _basic_match_roles(req.skills, req.top_k)}
