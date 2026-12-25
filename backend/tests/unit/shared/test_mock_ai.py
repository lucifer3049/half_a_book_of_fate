"""The mock AI for a local trial (003 T022): development only, no key, no real money."""

from __future__ import annotations

import pytest

from hbof.explain.infrastructure.usage import MemoryUsageStore, open_usage_store
from hbof.shared.config import AppSettings, ConfigError, Environment, load_settings
from hbof.shared.llm.profiles import MOCK_PROFILE, PROFILES

TRIAL = {
    "HBOF_ENV": "development",
    "HBOF_AI_ENABLED": "true",
    "HBOF_AI_PROVIDER": "mock",
    "HBOF_AI_MODEL": "mock-1",
}


def test_the_mock_is_not_an_approved_provider() -> None:
    assert MOCK_PROFILE not in PROFILES


def test_development_can_select_the_mock() -> None:
    ai = load_settings(TRIAL).ai
    assert ai is not None
    assert ai.provider is MOCK_PROFILE
    assert ai.terms_id.startswith("mock/")


@pytest.mark.parametrize("env", ["production", "test", None])
def test_other_environments_refuse_to_start_with_the_mock(env: str | None) -> None:
    environ = {key: value for key, value in TRIAL.items() if key != "HBOF_ENV"}
    if env is not None:
        environ["HBOF_ENV"] = env
    with pytest.raises(ConfigError, match="HBOF_AI_PROVIDER"):
        load_settings(environ)


@pytest.mark.parametrize("env", [Environment.PRODUCTION, Environment.TEST])
def test_settings_built_by_hand_refuse_the_mock_too(env: Environment) -> None:
    with pytest.raises(ConfigError, match="HBOF_AI_PROVIDER"):
        AppSettings(env=env, ai=load_settings(TRIAL).ai)


def test_the_variant_with_a_replaced_section_is_for_development_too() -> None:
    variant = TRIAL | {"HBOF_AI_MODEL": "mock-replaced"}
    ai = load_settings(variant).ai
    assert ai is not None
    assert ai.model.retention_code == "MOCK_NOTHING_SENT"
    with pytest.raises(ConfigError, match="HBOF_AI_PROVIDER"):
        load_settings(variant | {"HBOF_ENV": "production"})


def test_the_mock_needs_explicit_settings() -> None:
    assert load_settings({"HBOF_ENV": "development"}).ai is None
    with pytest.raises(ConfigError, match="HBOF_AI_PROVIDER"):
        load_settings({"HBOF_ENV": "development", "HBOF_AI_ENABLED": "true"})


def test_mock_spending_never_enters_the_database() -> None:
    url = "postgresql://hbof_app:synthetic@127.0.0.1:1/hbof"
    settings = load_settings({**TRIAL, "HBOF_DATABASE_URL": url})
    assert isinstance(open_usage_store(settings), MemoryUsageStore)
