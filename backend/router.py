from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Dict, Any, List
import os

from .collector import Collector, GitHubAPIError, RepositoryNotFoundError
from .aggregator import Aggregator


app = FastAPI(title="GitHub Repo Dashboard API")

static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

collector = Collector()
aggregator = Aggregator()


@app.get("/")
async def read_root():
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/api/commits", response_model=Dict[str, int])
async def get_commits_frequency(
    owner: str = Query(..., description="Repository owner"),
    repo: str = Query(..., description="Repository name")
) -> Dict[str, int]:
    try:
        commits = await collector.fetch_commits(owner, repo)
        return aggregator.aggregate_commits_by_week(commits)
    except RepositoryNotFoundError:
        raise HTTPException(status_code=404, detail="Repository not found")
    except GitHubAPIError as e:
        raise HTTPException(status_code=503, detail=f"GitHub API error: {str(e)}")


@app.get("/api/issues", response_model=Dict[str, int])
async def get_issues_ratio(
    owner: str = Query(..., description="Repository owner"),
    repo: str = Query(..., description="Repository name")
) -> Dict[str, int]:
    try:
        issues_count = await collector.fetch_issues_count(owner, repo)
        return aggregator.aggregate_issues_ratio(issues_count)
    except RepositoryNotFoundError:
        raise HTTPException(status_code=404, detail="Repository not found")
    except GitHubAPIError as e:
        raise HTTPException(status_code=503, detail=f"GitHub API error: {str(e)}")


@app.get("/api/prs", response_model=List[Dict[str, Any]])
async def get_pr_merge_times(
    owner: str = Query(..., description="Repository owner"),
    repo: str = Query(..., description="Repository name")
) -> List[Dict[str, Any]]:
    try:
        prs = await collector.fetch_recent_prs(owner, repo)
        return aggregator.aggregate_pr_merge_times(prs)
    except RepositoryNotFoundError:
        raise HTTPException(status_code=404, detail="Repository not found")
    except GitHubAPIError as e:
        raise HTTPException(status_code=503, detail=f"GitHub API error: {str(e)}")
