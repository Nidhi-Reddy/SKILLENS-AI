import os
import time
from fastapi import APIRouter, Depends
from backend import telemetry
from backend.auth.security import get_current_user
from backend.database.models import UserDB
from backend.metrics.software_metrics import SoftwareMetricsCalculator
from backend.metrics import external_tools, measurements

router = APIRouter(prefix="/metrics", tags=["Quality Lab: Software Metrics"])
_cache = {}


@router.get("/codebase")
def get_codebase_metrics(refresh: bool = False, user: UserDB = Depends(get_current_user)):
    """LOC, McCabe CC, Halstead, Maintainability Index, CK object-oriented metrics, coupling and duplication of this project's own source."""
    if refresh or "codebase" not in _cache:
        _cache["codebase"] = SoftwareMetricsCalculator.calculate_codebase_metrics()
    return _cache["codebase"]


@router.get("/evaluation")
def get_ranking_evaluation(user: UserDB = Depends(get_current_user)):
    """Keyword vs TF-IDF vs SkillLens ranking quality, computed on the labelled demo dataset."""
    if "eval" not in _cache:
        from ml.evaluation.benchmark import run_benchmark
        t0 = time.perf_counter()
        res = run_benchmark()
        res["runtime_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        _cache["eval"] = res
    return _cache["eval"]


@router.get("/system-health")
def get_system_health(user: UserDB = Depends(get_current_user)):
    out = {"status": "HEALTHY", **telemetry.snapshot()}
    try:
        import psutil
        proc = psutil.Process(os.getpid())
        out["memory_mb"] = round(proc.memory_info().rss / (1024 * 1024), 1)
        out["cpu_percent"] = proc.cpu_percent(interval=0.05)
    except Exception:
        out["memory_mb"] = None
        out["cpu_percent"] = None
    return out


@router.get("/validation")
def validate_against_established_tools(user: UserDB = Depends(get_current_user)):
    """Cross-checks the custom metrics engine against Radon, and reports Flake8 lint results."""
    if "validation" not in _cache:
        _cache["validation"] = {"radon": external_tools.compare_with_radon(), "flake8": external_tools.run_flake8()}
    return _cache["validation"]


@router.post("/run")
def run_measurements(user: UserDB = Depends(get_current_user)):
    """Runs every measurement (code metrics, Radon, pytest + coverage, ranking benchmark, runtime), saves JSON/CSV/charts/report."""
    return measurements.run_all()


@router.get("/latest")
def latest_measurements(user: UserDB = Depends(get_current_user)):
    res = measurements.load_latest()
    if res is None:
        return {"available": False, "reason": "No measurement run saved yet. Press Run measurements."}
    return res
