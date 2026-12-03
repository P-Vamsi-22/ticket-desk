"""Day 18: ops dashboard data — errors, latency and LLM cost per day (agents only).

Computed in Python so the same code works on SQLite (dev/tests) and Postgres (Compose).
"""
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.clock import get_now
from app.database import get_db
from app.deps import require_agent
from app.models import AgentRun, RequestLog, TriageSuggestion, User
from app.schemas import OpsDay, OpsRoute, OpsSummary

router = APIRouter(prefix="/ops", tags=["ops"])


def percentile(values: list[int], pct: float) -> int | None:
    """Nearest-rank percentile (p50 = median). None when there is no data."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * pct // 100))  # ceil(n * pct / 100)
    return ordered[int(rank) - 1]


def cost_usd(tokens_in: int, tokens_out: int) -> float:
    return round(
        tokens_in / 1e6 * config.LLM_PRICE_INPUT_PER_M + tokens_out / 1e6 * config.LLM_PRICE_OUTPUT_PER_M, 6
    )


@router.get("/summary", response_model=OpsSummary)
def ops_summary(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
    _: User = Depends(require_agent),
    now: datetime = Depends(get_now),
):
    start_day = (now - timedelta(days=days - 1)).date()
    since = datetime.combine(start_day, datetime.min.time())

    durations: dict[str, list[int]] = defaultdict(list)
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    route_ms: dict[str, list[int]] = defaultdict(list)
    route_5xx: dict[str, int] = defaultdict(int)
    for created, route, status, ms in db.execute(
        select(RequestLog.created_at, RequestLog.route, RequestLog.status, RequestLog.duration_ms)
        .where(RequestLog.created_at >= since)
    ):
        day = created.date().isoformat()
        durations[day].append(ms)
        counts[day]["requests"] += 1
        counts[day]["5xx"] += status >= 500
        counts[day]["4xx"] += 400 <= status < 500
        route_ms[route].append(ms)
        route_5xx[route] += status >= 500

    # Every AI call that reached the model: triage/summary suggestions + agent runs.
    llm: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # calls, tokens in, tokens out
    for table in (TriageSuggestion, AgentRun):
        for created, t_in, t_out in db.execute(
            select(table.created_at, table.input_tokens, table.output_tokens).where(
                table.created_at >= since, table.model.is_not(None)
            )
        ):
            if t_in is None and t_out is None:
                continue  # fallback / no model call
            row = llm[created.date().isoformat()]
            row[0] += 1
            row[1] += t_in or 0
            row[2] += t_out or 0

    out_days = []
    for i in range(days):
        day = (start_day + timedelta(days=i)).isoformat()
        c, (calls, t_in, t_out) = counts[day], llm[day]
        out_days.append(OpsDay(
            day=day,
            requests=c["requests"],
            errors_5xx=c["5xx"],
            errors_4xx=c["4xx"],
            error_rate=round(c["5xx"] / c["requests"], 4) if c["requests"] else 0.0,
            p50_ms=percentile(durations[day], 50),
            p95_ms=percentile(durations[day], 95),
            llm_calls=calls,
            llm_input_tokens=t_in,
            llm_output_tokens=t_out,
            llm_cost_usd=cost_usd(t_in, t_out),
        ))

    slowest = sorted(
        (OpsRoute(route=r, requests=len(v), errors_5xx=route_5xx[r], p95_ms=percentile(v, 95))
         for r, v in route_ms.items()),
        key=lambda r: r.p95_ms or 0, reverse=True,
    )[:5]
    return OpsSummary(days=out_days, slowest_routes=slowest,
                      price_input_per_m=config.LLM_PRICE_INPUT_PER_M,
                      price_output_per_m=config.LLM_PRICE_OUTPUT_PER_M)
