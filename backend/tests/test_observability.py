"""Spec 007 (Day 18): health check, request metrics, ops summary, JSON logs and LLM spans."""
import json
import logging
from datetime import timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app import config
from app.database import get_db
from app.deps import get_current_user
from app.llm import LLMError, get_llm
from app.main import app
from app.models import AgentRun, AgentRunStatus, RequestLog, TriageKind, TriageOutcome, TriageSource
from app.models import TriageSuggestion
from app.observability import JsonFormatter, llm_span, record_usage
from app.routers import triage as triage_router
from app.routers.ops import percentile
from app.triage import service
from tests.fake_llm import ScriptedLLM

EXPORTER = InMemorySpanExporter()
PROVIDER = TracerProvider()
PROVIDER.add_span_processor(SimpleSpanProcessor(EXPORTER))
trace.set_tracer_provider(PROVIDER)  # once per test process; spans stay in memory


@pytest.fixture(autouse=True)
def fresh_spans(monkeypatch):
    monkeypatch.setattr(service, "RETRY_DELAY_SECONDS", 0)
    EXPORTER.clear()
    yield
    EXPORTER.clear()


# --- health ------------------------------------------------------------------------------------


def test_health_checks_the_database(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "database": "ok"}


def test_health_is_503_when_database_is_down(client):
    class DeadSession:
        def execute(self, *_):
            raise ConnectionError("db down")

    app.dependency_overrides[get_db] = lambda: DeadSession()
    r = client.get("/health")
    assert r.status_code == 503 and r.json()["database"] == "unreachable"


# --- request metrics ---------------------------------------------------------------------------


def test_each_request_is_logged_with_its_route_template(client, ada, session_factory):
    t = client.post("/tickets", json={"title": "Printer jam", "description": "x"}, headers=ada.headers).json()
    client.get(f"/tickets/{t['id']}", headers=ada.headers)
    client.get("/tickets/999999", headers=ada.headers)
    client.get("/health")  # not counted
    with session_factory() as db:
        rows = [(r.method, r.route, r.status) for r in db.query(RequestLog).order_by(RequestLog.id)]
    assert ("GET", "/tickets/{ticket_id}", 200) in rows  # template, not the raw id
    assert ("GET", "/tickets/{ticket_id}", 404) in rows
    assert not any(route == "/health" for _, route, _ in rows)


def test_request_log_never_holds_ticket_text_or_tokens(client, ada, session_factory):
    client.post("/tickets", json={"title": "secret-title-xyz", "description": "x"}, headers=ada.headers)
    with session_factory() as db:
        dumped = " ".join(f"{r.method} {r.route}" for r in db.query(RequestLog))
    assert "secret-title-xyz" not in dumped and "Bearer" not in dumped


# --- ops summary -------------------------------------------------------------------------------


def test_percentile_nearest_rank():
    assert percentile([], 95) is None
    assert percentile([5], 50) == 5
    data = list(range(1, 101))  # 1..100
    assert percentile(data, 50) == 50 and percentile(data, 95) == 95


def test_ops_summary_is_agents_only(client, ada, agent):
    assert client.get("/ops/summary").status_code == 401
    assert client.get("/ops/summary", headers=ada.headers).status_code == 403
    assert client.get("/ops/summary", headers=agent.headers).status_code == 200


def test_ops_summary_errors_latency_and_llm_cost_per_day(client, agent, clock, session_factory, monkeypatch):
    monkeypatch.setattr(config, "LLM_PRICE_INPUT_PER_M", 1.0)
    monkeypatch.setattr(config, "LLM_PRICE_OUTPUT_PER_M", 4.0)
    today = clock.now
    yesterday = today - timedelta(days=1)
    with session_factory() as db:
        db.query(RequestLog).delete()
        for ms, status in [(10, 200), (20, 200), (30, 200), (40, 404), (500, 500)]:
            db.add(RequestLog(created_at=today, method="GET", route="/tickets", status=status, duration_ms=ms))
        db.add(RequestLog(created_at=yesterday, method="GET", route="/tickets/{ticket_id}", status=200,
                          duration_ms=7))
        db.add(TriageSuggestion(kind=TriageKind.SUGGEST, requested_by=agent.id, source=TriageSource.AI,
                                outcome=TriageOutcome.PENDING, prompt_version="v", model="m",
                                input_tokens=1_000_000, output_tokens=0, latency_ms=1, attempts=1,
                                created_at=today))
        db.add(AgentRun(user_id=agent.id, channel="api", status=AgentRunStatus.OK, steps=1, model="m",
                        prompt_version="v", latency_ms=1, created_at=today,
                        input_tokens=0, output_tokens=500_000))
        db.add(AgentRun(user_id=agent.id, channel="api", status=AgentRunStatus.FALLBACK, steps=0,
                        model=None, prompt_version="v", latency_ms=0, created_at=today))  # no AI call
        db.commit()

    body = client.get("/ops/summary?days=2", headers=agent.headers).json()
    day_y, day_t = body["days"]
    assert day_y["day"] == yesterday.date().isoformat() and day_y["requests"] == 1
    assert day_t["requests"] == 5 and day_t["errors_5xx"] == 1 and day_t["errors_4xx"] == 1
    assert day_t["error_rate"] == 0.2
    assert day_t["p50_ms"] == 30 and day_t["p95_ms"] == 500
    assert day_t["llm_calls"] == 2
    assert day_t["llm_input_tokens"] == 1_000_000 and day_t["llm_output_tokens"] == 500_000
    assert day_t["llm_cost_usd"] == 3.0  # 1M in × $1 + 0.5M out × $4
    assert body["slowest_routes"][0]["route"] == "/tickets"


# --- logs --------------------------------------------------------------------------------------


def test_json_log_line_carries_the_trace_id():
    record = logging.LogRecord("app.http", logging.INFO, __file__, 1, "request status=%s", (200,), None)
    with trace.get_tracer("t").start_as_current_span("req") as span:
        line = json.loads(JsonFormatter().format(record))
        trace_id = format(span.get_span_context().trace_id, "032x")
    assert line["message"] == "request status=200" and line["level"] == "INFO"
    assert line["trace_id"] == trace_id


# --- traces ------------------------------------------------------------------------------------


def test_llm_span_records_model_tokens_and_latency():
    with llm_span("chat", "gemini-test", "triage") as span:
        record_usage(span, 120, 30)
    (s,) = EXPORTER.get_finished_spans()
    assert s.name == "chat gemini-test"
    assert s.attributes["gen_ai.usage.input_tokens"] == 120
    assert s.attributes["gen_ai.usage.output_tokens"] == 30
    assert s.attributes["app.feature"] == "triage" and s.attributes["llm.latency_ms"] >= 0


def test_llm_span_marks_errors():
    with pytest.raises(LLMError), llm_span("chat", "m", "triage"):
        raise LLMError("timeout")
    (s,) = EXPORTER.get_finished_spans()
    assert s.status.status_code == trace.StatusCode.ERROR


def _traced_app(session_factory, llm, user):
    """A small app with the triage routes and OpenTelemetry's FastAPI middleware, like Compose runs."""
    traced = FastAPI()
    traced.include_router(triage_router.router)
    FastAPIInstrumentor.instrument_app(traced, tracer_provider=PROVIDER)

    def db():
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    traced.dependency_overrides[get_db] = db
    traced.dependency_overrides[get_llm] = lambda: llm
    traced.dependency_overrides[get_current_user] = lambda: user
    return traced


def test_one_trace_covers_the_request_and_the_llm_call(client, ada, session_factory):
    from app.models import User

    with session_factory() as db:
        user = db.get(User, ada.id)
        db.expunge(user)
    with TestClient(_traced_app(session_factory, ScriptedLLM(), user)) as c:
        r = c.post("/triage/suggest", json={"title": "Can't log in", "description": "reset mail missing"})
    assert r.status_code == 200, r.text

    spans = EXPORTER.get_finished_spans()
    llm = next(s for s in spans if s.name == "chat scripted-test-model")
    server = next(s for s in spans if s.name == "POST /triage/suggest")
    assert llm.context.trace_id == server.context.trace_id  # same trace
    assert llm.attributes["gen_ai.usage.input_tokens"] == 100
    assert llm.attributes["gen_ai.usage.output_tokens"] == 20
    assert "reset mail" not in json.dumps({k: str(v) for s in spans for k, v in s.attributes.items()})


def test_streamed_reply_span_closes_after_the_last_chunk(client, agent, session_factory):
    t = client.post("/tickets", json={"title": "VPN drops", "description": "x"}, headers=agent.headers).json()
    with session_factory() as db:
        from app.models import User

        user = db.get(User, agent.id)
        db.expunge(user)
    with TestClient(_traced_app(session_factory, ScriptedLLM(stream=("Hi ", "there.")), user)) as c:
        r = c.post(f"/tickets/{t['id']}/triage/reply/stream")
    assert r.text == "Hi there."
    llm = next(s for s in EXPORTER.get_finished_spans() if s.name == "chat scripted-test-model")
    assert llm.attributes["app.feature"] == "reply_stream"
    assert llm.attributes["gen_ai.usage.output_tokens"] == 2


def test_agent_run_saves_tokens_and_has_one_span(client, ada, session_factory):
    from app.routers.agent import get_agent_model
    from tests.fake_agent_model import ScriptedAgentModel

    app.dependency_overrides[get_agent_model] = lambda: ScriptedAgentModel(
        ("tool", "search_tickets", {"query": "laptop", "status": None}),
        ("say", "No laptop tickets."),
    )
    body = client.post("/agent/ask", json={"question": "laptop?"}, headers=ada.headers).json()
    with session_factory() as db:
        run = db.get(AgentRun, body["run_id"])
        assert (run.input_tokens, run.output_tokens) == (80, 20)  # 2 model turns × (40, 10)
    span = next(s for s in EXPORTER.get_finished_spans() if s.name.startswith("invoke_agent"))
    assert span.attributes["gen_ai.usage.input_tokens"] == 80 and span.attributes["app.agent.steps"] == 1


def test_tracing_is_off_without_an_endpoint_and_on_with_one(monkeypatch):
    from app import observability

    monkeypatch.setattr(config, "OTEL_EXPORTER_OTLP_ENDPOINT", "")
    assert observability.setup_tracing(FastAPI()) is False
    monkeypatch.setattr(config, "OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:4318")
    assert observability.setup_tracing(FastAPI()) is True  # nothing is sent until a span ends


def test_json_logging_is_switched_on_by_log_format(monkeypatch):
    from app import observability

    lg = logging.getLogger("app")
    saved = (lg.handlers[:], lg.level, lg.propagate)
    try:
        monkeypatch.setattr(config, "LOG_FORMAT", "json")
        observability.setup_logging()
        assert isinstance(lg.handlers[0].formatter, JsonFormatter)
    finally:
        lg.handlers, lg.level, lg.propagate = saved
        logging.getLogger("uvicorn.error").handlers = []
        logging.getLogger("uvicorn.error").propagate = True
        logging.getLogger("uvicorn.access").disabled = False


def test_default_recorder_writes_a_request_log_row(session_factory, monkeypatch):
    from app import database, observability

    monkeypatch.setattr(database, "SessionLocal", session_factory)
    observability.save_request("GET", "/tickets", 200, 12)
    with session_factory() as db:
        row = db.query(RequestLog).one()
    assert (row.method, row.route, row.status, row.duration_ms) == ("GET", "/tickets", 200, 12)
