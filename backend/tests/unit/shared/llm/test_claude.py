"""The Claude adapter on a fake HTTP transport (003 T031; FR-016 to FR-018, FR-021)."""

from __future__ import annotations

import asyncio
import json
import logging
import traceback
from collections.abc import Callable, Iterator, Mapping
from typing import Any, Final

import httpx2
import pytest

from hbof.explain.application.ai_review import REVIEW_PROMPT, REVIEW_SCHEMA
from hbof.explain.application.draft import OUTPUT_SCHEMA
from hbof.explain.application.prompt import REPORT_PROMPT, SYSTEM_PROMPT
from hbof.explain.application.report import REPORT_SCHEMA
from hbof.explain.domain.budget import actual_cost_microusd, max_cost_microusd
from hbof.shared.llm.claude import ClaudeProvider
from hbof.shared.llm.profiles import PROFILES
from hbof.shared.llm.provider import (
    FinishReason,
    LlmRequest,
    ProviderNotReachedError,
    ProviderOutcomeUnknownError,
    ProviderRejectedError,
    ProviderResult,
    TokenUsage,
)

KEY: Final = "synthetic-key-91c4"
OPUS: Final = "claude-opus-5-6"
HAIKU: Final = "claude-haiku-5-5"
SECRETS: Final = (KEY, "SYSTEM-TEXT", "USER-TEXT", "ANSWER-TEXT")
REQUEST: Final = LlmRequest(
    model=OPUS,
    system="SYSTEM-TEXT",
    user_content="USER-TEXT",
    output_schema=OUTPUT_SCHEMA,
    max_output_tokens=6_000,
)

type Handler = Callable[[httpx2.Request], httpx2.Response]


def message(
    stop_reason: str = "end_turn",
    *,
    content: list[dict[str, Any]] | None = None,
    usage: Mapping[str, Any] | None = None,
    model: str = OPUS,
) -> dict[str, Any]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [
            {"type": "thinking", "thinking": "", "signature": "s"},
            {"type": "text", "text": "ANSWER-TEXT"},
        ]
        if content is None
        else content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": usage or {"input_tokens": 1_000, "output_tokens": 500},
    }


def error(status: int) -> httpx2.Response:
    """An error that repeats the request, as a validation error may."""
    detail = {"type": "some_error", "message": "USER-TEXT " + KEY}
    return httpx2.Response(status, json={"type": "error", "error": detail})


def generate(handler: Handler, request: LlmRequest = REQUEST) -> ProviderResult:
    async def run() -> ProviderResult:
        client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        provider = ClaudeProvider(KEY, http_client=client)
        try:
            return await provider.generate(request)
        finally:
            await provider.close()
            assert client.is_closed

    return asyncio.run(run())


def answer(**fields: Any) -> ProviderResult:
    return generate(lambda _: httpx2.Response(200, json=message(**fields)))


def test_the_request_holds_only_the_agreed_fields() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json=message())

    generate(handler)
    (request,) = seen
    assert str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["authorization"] == f"Bearer {KEY}"
    assert "anthropic-beta" not in request.headers
    # No thinking, sampling, tools, streaming or fallback models.
    assert json.loads(request.content) == {
        "model": OPUS,
        "max_tokens": 6_000,
        "system": [
            {
                "type": "text",
                "text": "SYSTEM-TEXT",
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "messages": [{"role": "user", "content": "USER-TEXT"}],
        "output_config": {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
    }


def test_the_environment_cannot_redirect_the_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://elsewhere.invalid")
    hosts: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        hosts.append(request.url.host)
        return httpx2.Response(200, json=message())

    generate(handler)
    assert hosts == ["api.anthropic.com"]


def test_every_approved_model_is_supported() -> None:
    for model in PROFILES[0].models:
        for name in (model.id, model.review_model.id):
            request = LlmRequest(name, "s", "u", OUTPUT_SCHEMA, 100)
            result = generate(
                lambda _, name=name: httpx2.Response(200, json=message(model=name)),
                request,
            )
            assert result.model == name


def test_the_client_has_no_time_limit_of_its_own() -> None:
    limits: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        limits.append(request.extensions["timeout"])
        return httpx2.Response(200, json=message())

    generate(handler)
    assert limits == [dict.fromkeys(("connect", "read", "write", "pool"))]


def test_the_time_limit_of_the_caller_ends_the_request() -> None:
    ended: list[bool] = []

    async def handler(_: httpx2.Request) -> httpx2.Response:
        try:
            await asyncio.sleep(30)
        finally:
            ended.append(True)
        raise AssertionError

    async def run() -> None:
        client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        provider = ClaudeProvider(KEY, http_client=client)
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.05):
                await provider.generate(REQUEST)
        assert ended == [True]
        await provider.close()

    asyncio.run(run())


def test_a_complete_answer() -> None:
    assert answer() == ProviderResult(
        "ANSWER-TEXT", FinishReason.COMPLETED, TokenUsage(1_000, 500), OPUS
    )


@pytest.mark.parametrize(
    ("stop_reason", "expected"),
    [
        ("end_turn", FinishReason.COMPLETED),
        ("refusal", FinishReason.REFUSED),
        ("max_tokens", FinishReason.INCOMPLETE),
        ("model_context_window_exceeded", FinishReason.INCOMPLETE),
        ("schema_enforcement_failed", FinishReason.INCOMPLETE),
        ("a_future_reason", FinishReason.INCOMPLETE),
    ],
)
def test_stop_reasons(stop_reason: str, expected: FinishReason) -> None:
    result = answer(stop_reason=stop_reason, content=[])
    assert result.finish_reason is expected
    assert result.text == ""
    assert result.usage == TokenUsage(1_000, 500)


@pytest.mark.parametrize(
    ("model", "expected_input"),
    # 100 + 1,001 × 1.25 + 1,001 × 0.05 or 0.1, rounded up.
    [(OPUS, 1_402), (HAIKU, 1_452)],
)
def test_cached_tokens_count_at_their_price(model: str, expected_input: int) -> None:
    usage = {
        "input_tokens": 100,
        "cache_creation_input_tokens": 1_001,
        "cache_read_input_tokens": 1_001,
        "output_tokens": 7,
    }
    result = generate(
        lambda _: httpx2.Response(200, json=message(usage=usage, model=model)),
        LlmRequest(model, "s", "u", OUTPUT_SCHEMA, 100),
    )
    assert result.usage == TokenUsage(expected_input, 7)


def test_the_reserve_covers_writing_the_whole_prompt_to_the_cache() -> None:
    profile = PROFILES[0].models[0]
    for model, system in (
        (profile, SYSTEM_PROMPT),
        (profile, REPORT_PROMPT),
        (profile.review_model, REVIEW_PROMPT),
    ):
        request = LlmRequest(model.id, system, "", OUTPUT_SCHEMA, 100)
        # 1.5 tokens for every character is more than this Chinese text needs.
        written = round(len(system) * 1.5 * 1.25)
        actual = actual_cost_microusd(model, TokenUsage(written, 100))
        assert actual <= max_cost_microusd(model, request)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 413, 429, 529])
def test_an_explicit_error_was_not_billed_and_is_not_retried(status: int) -> None:
    calls: list[int] = []

    def handler(_: httpx2.Request) -> httpx2.Response:
        calls.append(1)
        return error(status)

    with pytest.raises(ProviderRejectedError):
        generate(handler)
    assert calls == [1]


def disconnect(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadError("USER-TEXT")


def time_out(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("USER-TEXT")


UNKNOWN: Final[dict[str, Handler]] = {
    "408": lambda _: error(408),
    "500": lambda _: error(500),
    "504": lambda _: error(504),
    "disconnected": disconnect,
    "timeout": time_out,
    "not JSON": lambda _: httpx2.Response(200, text="ANSWER-TEXT"),
    "no usage": lambda _: httpx2.Response(200, json=message() | {"usage": None}),
    "another model": lambda _: httpx2.Response(
        200, json=message(model="claude-opus-5-5")
    ),
}


@pytest.mark.parametrize("handler", UNKNOWN.values(), ids=UNKNOWN)
def test_an_unclear_outcome_may_have_been_billed(handler: Handler) -> None:
    calls: list[int] = []

    def counted(request: httpx2.Request) -> httpx2.Response:
        calls.append(1)
        return handler(request)

    with pytest.raises(ProviderOutcomeUnknownError):
        generate(counted)
    assert calls == [1]


@pytest.mark.parametrize(
    ("error", "was_sent"),
    [
        (httpx2.ConnectError, False),
        (httpx2.ConnectTimeout, False),
        (httpx2.ReadError, True),
        (httpx2.ReadTimeout, True),
        (httpx2.WriteError, True),
        (httpx2.RemoteProtocolError, True),
        (httpx2.ProxyError, True),
        (RuntimeError, True),
    ],
)
def test_only_without_a_connection_was_a_call_never_sent(
    error: type[Exception], was_sent: bool
) -> None:
    """The evaluation repeats such a call; for the site it stays an unknown outcome."""

    def fail(_: httpx2.Request) -> httpx2.Response:
        raise error("USER-TEXT")

    with pytest.raises(ProviderOutcomeUnknownError) as failure:
        generate(fail)
    assert isinstance(failure.value, ProviderNotReachedError) is not was_sent
    assert "USER-TEXT" not in str(failure.value)
    assert (failure.value.__cause__, failure.value.__context__) == (None, None)


@pytest.fixture
def sdk_debug_logging() -> Iterator[None]:
    """What `ANTHROPIC_LOG=debug` sets when the SDK is imported."""
    loggers = [logging.getLogger(name) for name in ("anthropic", "httpx2")]
    before = [logger.level for logger in loggers]
    for logger in loggers:
        logger.setLevel(logging.DEBUG)
    yield
    for logger, level in zip(loggers, before, strict=True):
        logger.setLevel(level)


@pytest.mark.usefixtures("sdk_debug_logging")
@pytest.mark.parametrize("handler", [lambda _: error(400), *UNKNOWN.values()])
def test_errors_and_logs_hold_no_content(
    handler: Handler, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    with pytest.raises(Exception) as caught:
        generate(handler)
    # Chained exceptions would keep the request, so there are none.
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    texts = [
        repr(caught.value),
        "".join(traceback.format_exception(caught.value)),
        *(record.getMessage() for record in caplog.records),
        *(str(record.__dict__) for record in caplog.records),
    ]
    for secret in SECRETS:
        assert not any(secret in text for text in texts)


#: Keywords that structured outputs accept, as the official schema rules list them.
SUPPORTED: Final = {
    "$defs",
    "$ref",
    "additionalProperties",
    "anyOf",
    "const",
    "description",
    "enum",
    "items",
    "properties",
    "required",
    "title",
    "type",
}


@pytest.mark.parametrize("schema", [OUTPUT_SCHEMA, REPORT_SCHEMA, REVIEW_SCHEMA])
def test_the_schemas_use_only_supported_keywords(schema: dict[str, Any]) -> None:
    def check(node: dict[str, Any]) -> None:
        assert node.keys() <= SUPPORTED
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node["properties"])
        for group in ("$defs", "properties"):
            for child in node.get(group, {}).values():
                check(child)
        if "items" in node:
            check(node["items"])
        if "anyOf" in node:
            # The documented form of a value that may be null; never next to `type`.
            assert node.keys() <= {"anyOf", "description", "title"}
            assert {"type": "null"} in node["anyOf"]
            for branch in node["anyOf"]:
                check(branch)

    check(schema)
