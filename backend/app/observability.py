"""Day 18: logs, traces and request metrics.

- Structured logs: LOG_FORMAT=json prints one JSON object per line, with the trace id, so a log line
  can be matched to its trace.
- Traces: OpenTelemetry. With OTEL_EXPORTER_OTLP_ENDPOINT set (Jaeger in Compose) every request
  is a span, and every AI call is a child span carrying the model, latency and token counts.
  Without it the tracer is a no-op (tests, plain `uvicorn` runs).
- Request metrics: one request_log row per API call (route, status, ms) for the ops dashboard.
"""
import json
import logging
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, Request
from opentelemetry import trace
from opentelemetry.trace import Span, Status, StatusCode
from starlette.concurrency import run_in_threadpool

from app import config

tracer = trace.get_tracer("ticket-desk")
log = logging.getLogger("app.http")
SKIP_ROUTES = {"/health", "/ops/summary", "/docs", "/openapi.json"}


# ---------- logs ----------


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ctx = trace.get_current_span().get_span_context()
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if ctx.is_valid:
            entry["trace_id"] = format(ctx.trace_id, "032x")
            entry["span_id"] = format(ctx.span_id, "016x")
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logging() -> None:
    if config.LOG_FORMAT != "json":
        return
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    for name in ("app", "uvicorn.error"):
        lg = logging.getLogger(name)
        lg.handlers = [handler]
        lg.setLevel(logging.INFO)
        lg.propagate = False
    logging.getLogger("uvicorn.access").disabled = True  # our own access line replaces it


# ---------- traces ----------


def setup_tracing(app: FastAPI) -> bool:
    """Export spans to OTLP/HTTP when an endpoint is configured. Returns True when tracing is on."""
    if not config.OTEL_EXPORTER_OTLP_ENDPOINT:
        return False
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = TracerProvider(resource=Resource.create({"service.name": config.OTEL_SERVICE_NAME}))
    endpoint = config.OTEL_EXPORTER_OTLP_ENDPOINT.rstrip("/") + "/v1/traces"
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(provider)
    # Only the request span itself; the per-chunk "http send/receive" spans are noise in Jaeger.
    FastAPIInstrumentor.instrument_app(app, excluded_urls="health", exclude_spans=["receive", "send"])
    return True


def _system(model: str | None) -> str:
    return "gemini" if model and model.startswith("gemini") else "fake"


@contextmanager
def llm_span(operation: str, model: str | None, feature: str) -> Iterator[Span]:
    """Child span for one AI call, named like OpenTelemetry's GenAI conventions ("chat gemini-…")."""
    started = time.perf_counter()
    with tracer.start_as_current_span(f"{operation} {model or 'unknown'}") as span:
        span.set_attribute("gen_ai.operation.name", operation)
        span.set_attribute("gen_ai.system", _system(model))
        span.set_attribute("gen_ai.request.model", model or "unknown")
        span.set_attribute("app.feature", feature)
        try:
            yield span
        except Exception as exc:
            span.set_status(Status(StatusCode.ERROR, type(exc).__name__))
            raise
        finally:
            span.set_attribute("llm.latency_ms", int((time.perf_counter() - started) * 1000))


def start_llm_span(operation: str, model: str | None, feature: str) -> Span:
    """Like llm_span, for streamed answers: the span stays open until the last chunk is sent."""
    span = tracer.start_span(f"{operation} {model or 'unknown'}")
    span.set_attribute("gen_ai.operation.name", operation)
    span.set_attribute("gen_ai.system", _system(model))
    span.set_attribute("gen_ai.request.model", model or "unknown")
    span.set_attribute("app.feature", feature)
    return span


def end_llm_span(span: Span, latency_ms: int, input_tokens: int | None, output_tokens: int | None,
                 error: str | None = None) -> None:
    span.set_attribute("llm.latency_ms", latency_ms)
    record_usage(span, input_tokens, output_tokens)
    if error:
        record_error(span, error)
    span.end()


def record_usage(span: Span, input_tokens: int | None, output_tokens: int | None) -> None:
    if input_tokens is not None:
        span.set_attribute("gen_ai.usage.input_tokens", input_tokens)
    if output_tokens is not None:
        span.set_attribute("gen_ai.usage.output_tokens", output_tokens)


def record_error(span: Span, code: str) -> None:
    span.set_attribute("error.type", code)
    span.set_status(Status(StatusCode.ERROR, code))


# ---------- request metrics ----------


def save_request(method: str, route: str, status: int, duration_ms: int) -> None:
    """Default writer: one row in request_log. Tests replace it (see tests/conftest.py)."""
    from app.database import SessionLocal
    from app.models import RequestLog

    with SessionLocal() as db:
        db.add(RequestLog(created_at=datetime.now(UTC).replace(tzinfo=None), method=method,
                          route=route[:120], status=status, duration_ms=duration_ms))
        db.commit()


request_recorder: Callable[[str, str, int, int], None] = save_request


def add_request_metrics(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_metrics(request: Request, call_next):
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            duration_ms = int((time.perf_counter() - started) * 1000)
            route_obj = request.scope.get("route")
            route = getattr(route_obj, "path", None) or "unmatched"
            if route not in SKIP_ROUTES and request.method != "OPTIONS":
                log.info("request method=%s route=%s status=%s duration_ms=%s",
                         request.method, route, status, duration_ms)
                try:
                    await run_in_threadpool(request_recorder, request.method, route, status, duration_ms)
                except Exception:  # metrics must never break a request
                    log.exception("request_log write failed")
