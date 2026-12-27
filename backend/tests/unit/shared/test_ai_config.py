"""AI settings and provider profiles (003 T007; data-model §2; FR-018, FR-019)."""

from __future__ import annotations

import dataclasses
from datetime import date
from typing import Any

import pytest

from hbof.shared import config
from hbof.shared.config import AppSettings, ConfigError, load_settings
from hbof.shared.llm.profiles import (
    OUTBOUND_FIELDS_VERSION,
    PROFILES,
    ModelProfile,
    ProviderProfile,
    ReviewModel,
    check_terms_ids,
    terms_id,
)

KEY = "synthetic-key-7c1e"
PASSWORD = "synthetic-password-5b2d"  # noqa: S105
DATABASE_URL = f"postgresql://hbof_app:{PASSWORD}@127.0.0.1:1/hbof"
ENABLED = {
    "HBOF_AI_ENABLED": "true",
    "HBOF_AI_PROVIDER": "anthropic",
    "HBOF_AI_MODEL": "claude-opus-5-6",
}


def ai_settings(**environ: str) -> config.AiSettings:
    ai = load_settings({**ENABLED, **environ}).ai
    assert ai is not None
    return ai


# --- switched off -------------------------------------------------------------------


@pytest.mark.parametrize("raw", [None, "", " ", "false"])
def test_ai_is_off_by_default(raw: str | None) -> None:
    environ = {} if raw is None else {"HBOF_AI_ENABLED": raw}
    assert load_settings(environ) == AppSettings()
    assert load_settings(environ).ai is None


def test_switching_ai_off_ignores_every_other_ai_variable() -> None:
    # The switch must always bring the site back, whatever else is misconfigured.
    broken = {
        "HBOF_AI_ENABLED": "false",
        "HBOF_AI_PROVIDER": "nobody",
        "HBOF_AI_MONTHLY_CAP_USD": "lots",
        "HBOF_DATABASE_URL": "not a url",
    }
    assert load_settings(broken).ai is None


@pytest.mark.parametrize("raw", ["yes", "1", "TRUE", "on"])
def test_other_switch_values_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError, match="HBOF_AI_ENABLED"):
        load_settings({**ENABLED, "HBOF_AI_ENABLED": raw})


# --- defaults and overrides ---------------------------------------------------------


def test_enabled_defaults() -> None:
    ai = ai_settings()
    assert (ai.provider.code, ai.model.id) == ("anthropic", "claude-opus-5-6")
    assert ai.monthly_cap_microusd == 100_000_000
    assert ai.hourly_cap_microusd == 10_000_000
    assert (ai.rate_per_minute, ai.rate_burst) == (60, 20)
    assert (ai.source_concurrency, ai.total_concurrency, ai.queue_limit) == (4, 16, 16)
    assert ai.api_key is None
    assert ai.database_url is None


def test_every_value_can_be_overridden() -> None:
    ai = ai_settings(
        HBOF_AI_MONTHLY_CAP_USD="50.5",
        HBOF_AI_HOURLY_CAP_USD="0.000001",
        HBOF_AI_RATE_PER_MINUTE="1",
        HBOF_AI_RATE_BURST="2",
        HBOF_AI_SOURCE_CONCURRENCY="3",
        HBOF_AI_TOTAL_CONCURRENCY="5",
        HBOF_AI_QUEUE_LIMIT="6",
        ANTHROPIC_API_KEY=f" {KEY} ",
        HBOF_DATABASE_URL=DATABASE_URL,
    )
    assert ai.monthly_cap_microusd == 50_500_000
    assert ai.hourly_cap_microusd == 1
    assert (ai.rate_per_minute, ai.rate_burst) == (1, 2)
    assert (ai.source_concurrency, ai.total_concurrency, ai.queue_limit) == (3, 5, 6)
    assert ai.api_key == KEY
    assert ai.database_url == DATABASE_URL


# --- refused start-up ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HBOF_AI_PROVIDER", "nobody"),
        ("HBOF_AI_PROVIDER", ""),
        ("HBOF_AI_MODEL", "claude-unknown"),
        ("HBOF_AI_MODEL", ""),
        ("HBOF_AI_MONTHLY_CAP_USD", "0"),
        ("HBOF_AI_MONTHLY_CAP_USD", "-1"),
        ("HBOF_AI_MONTHLY_CAP_USD", "1e3"),
        ("HBOF_AI_MONTHLY_CAP_USD", "NaN"),
        ("HBOF_AI_MONTHLY_CAP_USD", "10.0000001"),
        ("HBOF_AI_HOURLY_CAP_USD", "ten"),
        ("HBOF_AI_HOURLY_CAP_USD", "100.01"),  # above the monthly cap
        ("HBOF_AI_RATE_PER_MINUTE", "0"),
        ("HBOF_AI_RATE_BURST", "-1"),
        ("HBOF_AI_SOURCE_CONCURRENCY", "x"),
        ("HBOF_AI_TOTAL_CONCURRENCY", "0"),
        ("HBOF_AI_QUEUE_LIMIT", "1.5"),
        ("HBOF_DATABASE_URL", "mysql://localhost/hbof"),
    ],
)
def test_invalid_value_refuses_to_start(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match=name):
        load_settings({**ENABLED, name: value})


@pytest.mark.parametrize(
    "name", ["HBOF_AI_SOURCE_CONCURRENCY", "HBOF_AI_TOTAL_CONCURRENCY"]
)
def test_a_report_must_fit_into_the_slots(name: str) -> None:
    """It takes two at once, so with a single one it would wait for ever (R-16)."""
    with pytest.raises(ConfigError, match=f"{name} must be at least 2"):
        load_settings({**ENABLED, name: "1"})
    assert load_settings({**ENABLED, name: "2"}).ai is not None


def test_hourly_cap_may_equal_the_monthly_cap() -> None:
    ai = ai_settings(HBOF_AI_MONTHLY_CAP_USD="10")
    assert ai.hourly_cap_microusd == ai.monthly_cap_microusd


# --- secrets ------------------------------------------------------------------------


def test_secrets_are_not_in_the_settings_repr() -> None:
    settings = load_settings(
        {**ENABLED, "ANTHROPIC_API_KEY": KEY, "HBOF_DATABASE_URL": DATABASE_URL}
    )
    assert settings.ai is not None
    assert settings.ai.api_key == KEY
    assert KEY not in repr(settings)
    assert PASSWORD not in repr(settings)


@pytest.mark.parametrize("name", ["HBOF_AI_PROVIDER", "HBOF_AI_MODEL"])
def test_errors_do_not_echo_a_key_pasted_into_the_wrong_variable(name: str) -> None:
    with pytest.raises(ConfigError) as excinfo:
        load_settings({**ENABLED, name: KEY, "ANTHROPIC_API_KEY": KEY})
    assert KEY not in str(excinfo.value)


def test_a_bad_database_url_is_not_echoed() -> None:
    with pytest.raises(ConfigError) as excinfo:
        load_settings({**ENABLED, "HBOF_DATABASE_URL": f"user:{PASSWORD}@host"})
    assert PASSWORD not in str(excinfo.value)


# --- terms_id -----------------------------------------------------------------------


REVIEWER = ReviewModel("reviewer-a", 1, 1, date(2026, 12, 25))


def model(**changes: Any) -> ModelProfile:
    base = ModelProfile(
        id="model-a",
        input_price=1,
        output_price=1,
        price_checked_on=date(2026, 12, 25),
        retention_code="R",
        training_code="T",
        terms_version="1",
        review_model=REVIEWER,
    )
    return dataclasses.replace(base, **changes)


def provider(*models: ModelProfile, code: str = "one") -> ProviderProfile:
    return ProviderProfile(code, "One", "ONE_KEY", models)


def test_terms_id_changes_with_provider_model_terms_and_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = provider(model())
    ids = {
        terms_id(first, model()),
        terms_id(provider(model(), code="two"), model()),
        terms_id(first, model(id="model-b")),
        terms_id(first, model(terms_version="2")),
        terms_id(
            first, model(review_model=dataclasses.replace(REVIEWER, id="reviewer-b"))
        ),
    }
    monkeypatch.setattr("hbof.shared.llm.profiles.OUTBOUND_FIELDS_VERSION", "changed")
    ids.add(terms_id(first, model()))
    assert len(ids) == 6


def test_duplicate_terms_ids_are_rejected() -> None:
    check_terms_ids([provider(model(), model(id="model-b"))])
    with pytest.raises(ValueError, match="terms_id"):
        check_terms_ids([provider(model()), provider(model())])


def test_duplicate_terms_ids_refuse_to_start(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "PROFILES", PROFILES * 2, raising=False)
    with pytest.raises(ConfigError, match="terms_id"):
        load_settings(ENABLED)


def test_settings_expose_the_current_terms_id() -> None:
    ai = ai_settings()
    assert ai.terms_id == terms_id(ai.provider, ai.model) != ""


#: What a reader agreed to while no reading of the chart was sent.
BEFORE_THE_READINGS = "anthropic/claude-opus-5-6/claude-haiku-5-5/2026-12-25/1"


def test_the_readings_that_leave_ask_everyone_for_consent_again() -> None:
    # FR-006, FR-007; research R-16: the readings of ten years, among them those on
    # family and health, now leave as well, so the version of the fields is 2.
    assert OUTBOUND_FIELDS_VERSION == "2"
    now = ai_settings().terms_id
    assert now != BEFORE_THE_READINGS
    # Provider, models and the day the terms were checked are the same as before.
    assert now.split("/")[:-1] == BEFORE_THE_READINGS.split("/")[:-1]


# --- shipped profiles ---------------------------------------------------------------


def test_first_provider_is_claude_at_the_documented_price() -> None:
    assert [profile.code for profile in PROFILES] == ["anthropic"]
    claude = PROFILES[0]
    assert claude.api_key_env == "ANTHROPIC_API_KEY"
    (opus,) = claude.models
    # research R-01: US$4 and US$20 per million tokens, in micro-dollars.
    assert (opus.id, opus.input_price, opus.output_price) == (
        "claude-opus-5-6",
        4_000_000,
        20_000_000,
    )
    # research R-07a.
    reviewer = opus.review_model
    assert (reviewer.id, reviewer.input_price, reviewer.output_price) == (
        "claude-haiku-5-5",
        100_000,
        500_000,
    )
