"""T060: `hbof.shared.config` (FR-035; OD-10; SPEC-004, SPEC-011, SPEC-013; R-09).

Standard-library env parsing into a frozen dataclass, validated at start-up.
"""

from __future__ import annotations

import dataclasses
import ipaddress
from pathlib import Path

import pytest

from hbof.shared.config import (
    CALENDAR_API_PREFIX,
    CALENDAR_MAX_BODY_BYTES,
    DEFAULT_MAX_BODY_BYTES,
    AppSettings,
    ConfigError,
    Environment,
    WarmupYears,
    load_settings,
)

# --- defaults -------------------------------------------------------------------------


def test_defaults_without_any_variable() -> None:
    settings = load_settings({})
    # Secure by default (constitution VII): an unset HBOF_ENV means production.
    assert settings.env is Environment.PRODUCTION
    assert settings.is_production is True
    assert settings.cors_allowed_origins == ()
    assert settings.trusted_proxies == ()
    assert settings.warmup_years is None
    assert settings.ephemeris_path is None


def test_rate_limit_defaults_are_60_per_minute_burst_20() -> None:
    settings = load_settings({})
    assert settings.rate_limit_per_minute == 60  # OD-10
    assert settings.rate_limit_burst == 20  # OD-10
    assert AppSettings().rate_limit_per_minute == 60
    assert AppSettings().rate_limit_burst == 20


def test_settings_are_frozen() -> None:
    settings = load_settings({})
    field_name = "rate_limit_burst"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(settings, field_name, 1)


def test_load_settings_reads_process_environment_when_no_mapping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HBOF_ENV", "development")
    monkeypatch.setenv("HBOF_CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    settings = load_settings()
    assert settings.env is Environment.DEVELOPMENT
    assert settings.cors_allowed_origins == ("http://localhost:5173",)


# --- HBOF_ENV -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("development", Environment.DEVELOPMENT),
        ("test", Environment.TEST),
        ("production", Environment.PRODUCTION),
    ],
)
def test_env_legal_values(raw: str, expected: Environment) -> None:
    settings = load_settings({"HBOF_ENV": raw})
    assert settings.env is expected
    assert settings.is_production is (expected is Environment.PRODUCTION)


@pytest.mark.parametrize("raw", ["prod", "dev", "Production", "staging", " ", "*"])
def test_env_illegal_values_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_ENV": raw})


# --- HBOF_CORS_ALLOWED_ORIGINS --------------------------------------------------------


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_cors_means_no_cross_origin_allowed(raw: str) -> None:
    settings = load_settings({"HBOF_CORS_ALLOWED_ORIGINS": raw})
    assert settings.cors_allowed_origins == ()


def test_production_accepts_explicit_https_origins() -> None:
    settings = load_settings(
        {
            "HBOF_ENV": "production",
            "HBOF_CORS_ALLOWED_ORIGINS": (
                "https://app.example.com, https://www.example.org:8443"
            ),
        }
    )
    assert settings.cors_allowed_origins == (
        "https://app.example.com",
        "https://www.example.org:8443",
    )


def test_default_https_port_and_host_case_are_normalised() -> None:
    settings = load_settings(
        {"HBOF_CORS_ALLOWED_ORIGINS": "https://App.Example.com:443"}
    )
    assert settings.cors_allowed_origins == ("https://app.example.com",)


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.example.com",
        "https://example.com:*",
        "https://exa*mple.com",
        "https://example.com/",
        "https://example.com/path",
        "https://example.com?x=1",
        "https://example.com#frag",
        "https://user@example.com",
        "http://example.com",
        "http://localhost:5173",
        "ftp://example.com",
        "example.com",
        "null",
        "https://",
        "https://example.com:0",
        "https://example.com:99999",
        "https://exa mple.com",
    ],
)
def test_production_rejects_wildcards_paths_and_non_https(origin: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_ENV": "production", "HBOF_CORS_ALLOWED_ORIGINS": origin})


def test_development_accepts_explicit_full_http_origin() -> None:
    settings = load_settings(
        {
            "HBOF_ENV": "development",
            "HBOF_CORS_ALLOWED_ORIGINS": "http://localhost:5173",
        }
    )
    assert settings.cors_allowed_origins == ("http://localhost:5173",)


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "http://localhost:*",
        "http://*:5173",
        "http://localhost:5173/",
        "http://localhost:5173/app",
        "localhost:5173",
        "null",
    ],
)
def test_development_still_rejects_any_wildcard_or_path(origin: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_ENV": "development", "HBOF_CORS_ALLOWED_ORIGINS": origin})


def test_one_bad_origin_in_a_list_rejects_start_up() -> None:
    with pytest.raises(ConfigError):
        load_settings(
            {
                "HBOF_CORS_ALLOWED_ORIGINS": (
                    "https://app.example.com,https://*.example.com"
                )
            }
        )


def test_empty_item_in_a_non_empty_origin_list_is_rejected() -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_CORS_ALLOWED_ORIGINS": "https://app.example.com,,"})


def test_direct_construction_is_validated_too() -> None:
    with pytest.raises(ConfigError):
        AppSettings(cors_allowed_origins=("*",))
    with pytest.raises(ConfigError):
        AppSettings(
            env=Environment.PRODUCTION, cors_allowed_origins=("http://localhost:5173",)
        )


def test_config_error_does_not_echo_the_rejected_value() -> None:
    marker = "https://canary-9f3a.example.com/secret-path"
    with pytest.raises(ConfigError) as excinfo:
        load_settings({"HBOF_CORS_ALLOWED_ORIGINS": marker})
    assert "canary-9f3a" not in str(excinfo.value)
    assert "HBOF_CORS_ALLOWED_ORIGINS" in str(excinfo.value)


# --- HBOF_TRUSTED_PROXIES (SPEC-004) --------------------------------------------------


def test_empty_trusted_proxies_trusts_nobody() -> None:
    assert load_settings({"HBOF_TRUSTED_PROXIES": ""}).trusted_proxies == ()


def test_trusted_proxies_accept_single_ips_and_cidrs_v4_and_v6() -> None:
    settings = load_settings(
        {
            "HBOF_TRUSTED_PROXIES": (
                "203.0.113.7, 10.0.0.0/8,2001:db8::1 , 2001:db8:abcd::/48"
            )
        }
    )
    assert settings.trusted_proxies == (
        ipaddress.ip_network("203.0.113.7/32"),
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("2001:db8::1/128"),
        ipaddress.ip_network("2001:db8:abcd::/48"),
    )


@pytest.mark.parametrize(
    "raw",
    [
        "*",
        "proxy.internal",
        "10.0.0.1/8",  # host bits set: almost certainly a typo
        "10.0.0.0/33",
        "0.0.0.0/0",  # trusting every peer is a wildcard
        "::/0",
        "10.0.0.1,,10.0.0.2",
        "300.1.1.1",
    ],
)
def test_invalid_trusted_proxies_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_TRUSTED_PROXIES": raw})


# --- rate limit overrides -------------------------------------------------------------


def test_rate_limit_can_be_tuned() -> None:
    settings = load_settings(
        {"HBOF_RATE_LIMIT_PER_MINUTE": "120", "HBOF_RATE_LIMIT_BURST": "5"}
    )
    assert settings.rate_limit_per_minute == 120
    assert settings.rate_limit_burst == 5


@pytest.mark.parametrize("raw", ["0", "-1", "abc", "1.5", "+3"])
def test_invalid_rate_limit_values_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_RATE_LIMIT_PER_MINUTE": raw})
    with pytest.raises(ConfigError):
        load_settings({"HBOF_RATE_LIMIT_BURST": raw})


# --- request size limits (SPEC-013) ---------------------------------------------------


def test_body_limit_defaults_and_calendar_override() -> None:
    settings = load_settings({})
    assert settings.max_body_bytes == DEFAULT_MAX_BODY_BYTES == 64 * 1024
    assert CALENDAR_API_PREFIX == "/api/v1/calendar/"
    assert CALENDAR_MAX_BODY_BYTES == 4 * 1024
    assert settings.body_limit_overrides == (
        (CALENDAR_API_PREFIX, CALENDAR_MAX_BODY_BYTES),
        ("/api/v1/bazi/", 4096),
    )


def test_default_body_limit_is_configurable_but_calendar_stays_locked() -> None:
    settings = load_settings({"HBOF_MAX_BODY_BYTES": "262144"})
    assert settings.max_body_bytes == 262144
    assert dict(settings.body_limit_overrides)[CALENDAR_API_PREFIX] == 4096


@pytest.mark.parametrize("raw", ["0", "-5", "64k", ""])
def test_invalid_default_body_limit_is_rejected(raw: str) -> None:
    if raw == "":
        # Empty means "unset": the default applies.
        assert load_settings({"HBOF_MAX_BODY_BYTES": raw}).max_body_bytes == 65536
        return
    with pytest.raises(ConfigError):
        load_settings({"HBOF_MAX_BODY_BYTES": raw})


@pytest.mark.parametrize(
    "overrides",
    [
        (("api/v1/x/", 1024),),  # must start with "/"
        (("/api/v1/x", 1024),),  # must end with "/" (no accidental "/api/v1/xyz" match)
        (("/api/v1/x/", 0),),
        (("/api/v1/x/", 1024), ("/api/v1/x/", 2048)),  # duplicate prefix
    ],
)
def test_invalid_path_overrides_are_rejected(
    overrides: tuple[tuple[str, int], ...],
) -> None:
    with pytest.raises(ConfigError):
        AppSettings(body_limit_overrides=overrides)


# --- HBOF_WARMUP_YEARS (SPEC-011) -----------------------------------------------------


def test_warmup_years_parsed_when_set() -> None:
    settings = load_settings({"HBOF_WARMUP_YEARS": "1950-2030"})
    assert settings.warmup_years == WarmupYears(start=1950, end=2030)


@pytest.mark.parametrize("raw", ["", "  "])
def test_warmup_disabled_by_default(raw: str) -> None:
    assert load_settings({"HBOF_WARMUP_YEARS": raw}).warmup_years is None


@pytest.mark.parametrize(
    "raw", ["2030-1950", "1800-1950", "1950-2200", "1950", "abc", "1950-", "1950:2030"]
)
def test_invalid_warmup_years_are_rejected(raw: str) -> None:
    with pytest.raises(ConfigError):
        load_settings({"HBOF_WARMUP_YEARS": raw})


# --- HBOF_EPHEMERIS_PATH (quickstart) -------------------------------------------------


def test_ephemeris_path_is_optional_and_parsed_as_path() -> None:
    settings = load_settings({"HBOF_EPHEMERIS_PATH": "/data/de440s.bsp"})
    assert settings.ephemeris_path == Path("/data/de440s.bsp")
