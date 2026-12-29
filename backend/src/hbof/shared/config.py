"""Application settings from environment variables (tasks T071; FR-035; research R-09).

Standard library only (no pydantic-settings, research R-17): environment variables are
parsed into a frozen dataclass that validates itself at construction, so the process
refuses to start on an unsafe configuration. Error messages name the offending variable
but never echo its value.

Variables (all optional):

- `HBOF_ENV`: `development` | `test` | `production` (default `production`: secure by
  default, constitution VII).
- `HBOF_CORS_ALLOWED_ORIGINS`: comma-separated full origins. `*` or any wildcard, paths,
  query, fragment or user info are rejected; only `https` is accepted in production,
  while development and test also accept explicit `http` origins such as
  `http://localhost:5173`. Empty means no cross-origin access.
- `HBOF_TRUSTED_PROXIES`: comma-separated IPv4/IPv6 addresses or CIDR networks of the
  reverse proxies whose `X-Forwarded-*` headers are trusted (SPEC-004). Empty trusts
  nobody; `/0` networks are rejected as wildcards.
- `HBOF_RATE_LIMIT_PER_MINUTE` / `HBOF_RATE_LIMIT_BURST`: token-bucket refill rate and
  capacity per client (defaults 60 and 20, OD-10).
- `HBOF_MAX_BODY_BYTES`: default request-body limit (64 KiB). Calendar and BaZi
  prefixes stay locked at 4 KiB (SPEC-013, OD-08).
- `HBOF_WARMUP_YEARS`: optional `START-END` year range to pre-compute at start-up
  (SPEC-011); disabled when empty.
- `HBOF_EPHEMERIS_PATH`: path of the local DE440s file (quickstart).

AI explanation (003 data-model §2). `HBOF_AI_ENABLED=true` switches it on; otherwise
none of the following is read, so switching it off always works:

- `HBOF_AI_PROVIDER`, `HBOF_AI_MODEL`: required, must be listed in
  `hbof.shared.llm.profiles`. The API key is read from the variable the profile names.
  `mock` with model `mock-1` needs no key and is accepted in development only.
- `HBOF_AI_MONTHLY_CAP_USD` (100), `HBOF_AI_HOURLY_CAP_USD` (10, at most the monthly
  cap): site-wide spending caps.
- `HBOF_AI_RATE_PER_MINUTE` (60), `HBOF_AI_RATE_BURST` (20): per client.
- `HBOF_AI_SOURCE_CONCURRENCY` (4), `HBOF_AI_TOTAL_CONCURRENCY` (16): at least 2,
  because a report takes two slots at once. `HBOF_AI_QUEUE_LIMIT` (16).
- `HBOF_DATABASE_URL`: `postgresql://…` for the usage records (secret).
"""

from __future__ import annotations

import ipaddress
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from ipaddress import IPv4Network, IPv6Network
from pathlib import Path
from urllib.parse import urlsplit

from hbof.shared.llm.profiles import (
    MOCK_PROFILE,
    PROFILES,
    ModelProfile,
    ProviderProfile,
    check_terms_ids,
    terms_id,
)

DEFAULT_RATE_LIMIT_PER_MINUTE = 60
DEFAULT_RATE_LIMIT_BURST = 20
DEFAULT_MAX_BODY_BYTES = 64 * 1024
CALENDAR_API_PREFIX = "/api/v1/calendar/"
CALENDAR_MAX_BODY_BYTES = 4 * 1024
BAZI_API_PREFIX = "/api/v1/bazi/"
BAZI_MAX_BODY_BYTES = 4 * 1024
EXPLAIN_API_PREFIX = "/api/v1/explain/"
DEFAULT_AI_RATE_PER_MINUTE = 60
DEFAULT_AI_RATE_BURST = 20
#: The two halves of a report run at the same time (003 research R-16).
MIN_AI_CONCURRENCY = 2
# Gregorian years supported by the calendar foundation (spec FR-031 range checks).
WARMUP_MIN_YEAR = 1900
WARMUP_MAX_YEAR = 2100
MICROUSD_PER_USD = 1_000_000

type ProxyNetwork = IPv4Network | IPv6Network

_ENV = "HBOF_ENV"
_CORS = "HBOF_CORS_ALLOWED_ORIGINS"
_PROXIES = "HBOF_TRUSTED_PROXIES"
_RATE_PER_MINUTE = "HBOF_RATE_LIMIT_PER_MINUTE"
_RATE_BURST = "HBOF_RATE_LIMIT_BURST"
_MAX_BODY = "HBOF_MAX_BODY_BYTES"
_WARMUP = "HBOF_WARMUP_YEARS"
_EPHEMERIS = "HBOF_EPHEMERIS_PATH"
_AI_ENABLED = "HBOF_AI_ENABLED"
_AI_PROVIDER = "HBOF_AI_PROVIDER"
_AI_MODEL = "HBOF_AI_MODEL"
_AI_MONTHLY_CAP = "HBOF_AI_MONTHLY_CAP_USD"
_AI_HOURLY_CAP = "HBOF_AI_HOURLY_CAP_USD"
_AI_RATE_PER_MINUTE = "HBOF_AI_RATE_PER_MINUTE"
_AI_RATE_BURST = "HBOF_AI_RATE_BURST"
_AI_SOURCE_CONCURRENCY = "HBOF_AI_SOURCE_CONCURRENCY"
_AI_TOTAL_CONCURRENCY = "HBOF_AI_TOTAL_CONCURRENCY"
_AI_QUEUE_LIMIT = "HBOF_AI_QUEUE_LIMIT"
_DATABASE_URL = "HBOF_DATABASE_URL"

_DIGITS = re.compile(r"^[0-9]+$")
_USD_AMOUNT = re.compile(r"^[0-9]{1,6}(\.[0-9]{1,6})?$")
_WARMUP_RANGE = re.compile(r"^([0-9]{4})-([0-9]{4})$")
_HOST_LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_HOSTNAME = re.compile(rf"^{_HOST_LABEL}(?:\.{_HOST_LABEL})*$")
_DEFAULT_PORTS = {"https": 443, "http": 80}


class ConfigError(ValueError):
    """Invalid start-up configuration (the message never echoes the rejected value)."""


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


@dataclass(frozen=True, slots=True)
class WarmupYears:
    start: int
    end: int

    def __post_init__(self) -> None:
        if not WARMUP_MIN_YEAR <= self.start <= self.end <= WARMUP_MAX_YEAR:
            raise ConfigError(
                f"{_WARMUP} must be START-END with "
                f"{WARMUP_MIN_YEAR} <= START <= END <= {WARMUP_MAX_YEAR}"
            )


@dataclass(frozen=True, slots=True)
class AiSettings:
    """Settings of the AI explanation; they exist only while it is switched on.

    Without `api_key`, or without a usable usage store, it stays unavailable.
    """

    provider: ProviderProfile
    model: ModelProfile
    monthly_cap_microusd: int
    hourly_cap_microusd: int
    rate_per_minute: int
    rate_burst: int
    source_concurrency: int
    total_concurrency: int
    queue_limit: int
    api_key: str | None = field(default=None, repr=False)
    database_url: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.hourly_cap_microusd > self.monthly_cap_microusd:
            raise ConfigError(f"{_AI_HOURLY_CAP} must not exceed {_AI_MONTHLY_CAP}")

    @property
    def terms_id(self) -> str:
        return terms_id(self.provider, self.model)


@dataclass(frozen=True, slots=True)
class AppSettings:
    env: Environment = Environment.PRODUCTION
    cors_allowed_origins: tuple[str, ...] = ()
    trusted_proxies: tuple[ProxyNetwork, ...] = ()
    rate_limit_per_minute: int = DEFAULT_RATE_LIMIT_PER_MINUTE
    rate_limit_burst: int = DEFAULT_RATE_LIMIT_BURST
    max_body_bytes: int = DEFAULT_MAX_BODY_BYTES
    body_limit_overrides: tuple[tuple[str, int], ...] = (
        (CALENDAR_API_PREFIX, CALENDAR_MAX_BODY_BYTES),
        (BAZI_API_PREFIX, BAZI_MAX_BODY_BYTES),
    )
    warmup_years: WarmupYears | None = None
    ephemeris_path: Path | None = None
    ai: AiSettings | None = None

    def __post_init__(self) -> None:
        for origin in self.cors_allowed_origins:
            if normalize_origin(origin, self.env) != origin:
                raise ConfigError(f"{_CORS} entries must be canonical origins")
        for network in self.trusted_proxies:
            _check_proxy_network(network)
        _check_positive(self.rate_limit_per_minute, _RATE_PER_MINUTE)
        _check_positive(self.rate_limit_burst, _RATE_BURST)
        _check_positive(self.max_body_bytes, _MAX_BODY)
        _check_overrides(self.body_limit_overrides)
        if (
            self.ai is not None
            and self.ai.provider.api_key_env is None
            and self.env is not Environment.DEVELOPMENT
        ):
            raise ConfigError(f"{_AI_PROVIDER} is for development only")

    @property
    def is_production(self) -> bool:
        return self.env is Environment.PRODUCTION


def load_settings(environ: Mapping[str, str] | None = None) -> AppSettings:
    """Build validated settings from `environ` (defaults to `os.environ`)."""
    source: Mapping[str, str] = os.environ if environ is None else environ
    env = _parse_env(source.get(_ENV))
    ephemeris_raw = _clean(source.get(_EPHEMERIS))
    return AppSettings(
        env=env,
        cors_allowed_origins=parse_cors_origins(source.get(_CORS, ""), env),
        trusted_proxies=parse_trusted_proxies(source.get(_PROXIES, "")),
        rate_limit_per_minute=_parse_positive_int(
            source.get(_RATE_PER_MINUTE),
            _RATE_PER_MINUTE,
            DEFAULT_RATE_LIMIT_PER_MINUTE,
        ),
        rate_limit_burst=_parse_positive_int(
            source.get(_RATE_BURST), _RATE_BURST, DEFAULT_RATE_LIMIT_BURST
        ),
        max_body_bytes=_parse_positive_int(
            source.get(_MAX_BODY), _MAX_BODY, DEFAULT_MAX_BODY_BYTES
        ),
        warmup_years=_parse_warmup(source.get(_WARMUP)),
        ephemeris_path=Path(ephemeris_raw) if ephemeris_raw else None,
        ai=_parse_ai(source, env),
    )


def _parse_ai(source: Mapping[str, str], env: Environment) -> AiSettings | None:
    enabled = _clean(source.get(_AI_ENABLED))
    if enabled in {"", "false"}:
        return None
    if enabled != "true":
        raise ConfigError(f"{_AI_ENABLED} must be true or false")
    try:
        check_terms_ids(PROFILES)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    is_development = env is Environment.DEVELOPMENT
    profiles = (*PROFILES, MOCK_PROFILE) if is_development else PROFILES
    providers = {profile.code: profile for profile in profiles}
    provider = providers.get(_clean(source.get(_AI_PROVIDER)))
    if provider is None:
        raise ConfigError(f"{_AI_PROVIDER} must be one of: {', '.join(providers)}")
    models = {model.id: model for model in provider.models}
    model = models.get(_clean(source.get(_AI_MODEL)))
    if model is None:
        raise ConfigError(f"{_AI_MODEL} must be one of: {', '.join(models)}")

    def positive_int(name: str, default: int) -> int:
        return _parse_positive_int(source.get(name), name, default)

    def slots(name: str, default: int) -> int:
        count = positive_int(name, default)
        if count < MIN_AI_CONCURRENCY:
            raise ConfigError(f"{name} must be at least {MIN_AI_CONCURRENCY}")
        return count

    return AiSettings(
        provider=provider,
        model=model,
        monthly_cap_microusd=_parse_usd(source.get(_AI_MONTHLY_CAP), _AI_MONTHLY_CAP)
        or 100 * MICROUSD_PER_USD,
        hourly_cap_microusd=_parse_usd(source.get(_AI_HOURLY_CAP), _AI_HOURLY_CAP)
        or 10 * MICROUSD_PER_USD,
        rate_per_minute=positive_int(_AI_RATE_PER_MINUTE, DEFAULT_AI_RATE_PER_MINUTE),
        rate_burst=positive_int(_AI_RATE_BURST, DEFAULT_AI_RATE_BURST),
        source_concurrency=slots(_AI_SOURCE_CONCURRENCY, 4),
        total_concurrency=slots(_AI_TOTAL_CONCURRENCY, 16),
        queue_limit=positive_int(_AI_QUEUE_LIMIT, 16),
        api_key=_clean(source.get(provider.api_key_env or "")) or None,
        database_url=_parse_database_url(source.get(_DATABASE_URL)),
    )


def parse_cors_origins(raw: str, env: Environment) -> tuple[str, ...]:
    """Parse a comma-separated origin list; empty means no cross-origin access."""
    if not raw.strip():
        return ()
    origins: list[str] = []
    for item in raw.split(","):
        origin = normalize_origin(item.strip(), env)
        if origin not in origins:
            origins.append(origin)
    return tuple(origins)


def normalize_origin(origin: str, env: Environment) -> str:
    """Return the canonical `scheme://host[:port]` form or raise `ConfigError`."""
    allowed_schemes = {"https"} if env is Environment.PRODUCTION else {"https", "http"}
    if not origin or "*" in origin or any(ch.isspace() for ch in origin):
        raise ConfigError(f"{_CORS} entries must be explicit origins without wildcards")
    try:
        parts = urlsplit(origin)
        port = parts.port
    except ValueError as exc:
        raise ConfigError(f"{_CORS} contains an invalid origin") from exc
    scheme = parts.scheme
    host = parts.hostname or ""
    if scheme not in allowed_schemes:
        raise ConfigError(
            f"{_CORS} origins must use https (http only outside production)"
        )
    if f"{scheme}://{parts.netloc.lower()}" != origin.lower():
        raise ConfigError(f"{_CORS} origins must not contain a path, query or fragment")
    if "@" in parts.netloc or not _valid_host(host):
        raise ConfigError(f"{_CORS} contains an invalid origin host")
    if port is not None and not 1 <= port <= 65535:
        raise ConfigError(f"{_CORS} contains an invalid origin port")
    rendered_host = f"[{host}]" if ":" in host else host
    if port is None or port == _DEFAULT_PORTS[scheme]:
        return f"{scheme}://{rendered_host}"
    return f"{scheme}://{rendered_host}:{port}"


def parse_trusted_proxies(raw: str) -> tuple[ProxyNetwork, ...]:
    """Parse comma-separated IPs/CIDRs (IPv4/IPv6); empty trusts no proxy."""
    if not raw.strip():
        return ()
    networks: list[ProxyNetwork] = []
    for item in raw.split(","):
        try:
            network = ipaddress.ip_network(item.strip(), strict=True)
        except ValueError as exc:
            raise ConfigError(
                f"{_PROXIES} entries must be IP addresses or CIDRs"
            ) from exc
        _check_proxy_network(network)
        if network not in networks:
            networks.append(network)
    return tuple(networks)


def _check_proxy_network(network: ProxyNetwork) -> None:
    if network.prefixlen == 0:
        raise ConfigError(f"{_PROXIES} must not trust every address (/0)")


def _valid_host(host: str) -> bool:
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return _HOSTNAME.match(host) is not None and len(host) <= 253
    return True


def _check_positive(value: int, name: str) -> None:
    if isinstance(value, bool) or value <= 0:
        raise ConfigError(f"{name} must be a positive integer")


def _check_overrides(overrides: tuple[tuple[str, int], ...]) -> None:
    seen: set[str] = set()
    for prefix, limit in overrides:
        if not (prefix.startswith("/") and prefix.endswith("/")) or prefix in seen:
            raise ConfigError(
                "body limit path prefixes must be unique and '/'-delimited"
            )
        seen.add(prefix)
        _check_positive(limit, "body limit override")


def _clean(raw: str | None) -> str:
    return "" if raw is None else raw.strip()


def _parse_env(raw: str | None) -> Environment:
    if raw is None:
        return Environment.PRODUCTION
    try:
        return Environment(raw)
    except ValueError as exc:
        allowed = ", ".join(member.value for member in Environment)
        raise ConfigError(f"{_ENV} must be one of: {allowed}") from exc


def _parse_positive_int(raw: str | None, name: str, default: int) -> int:
    value = _clean(raw)
    if not value:
        return default
    if _DIGITS.match(value) is None:
        raise ConfigError(f"{name} must be a positive integer")
    number = int(value)
    _check_positive(number, name)
    return number


def _parse_usd(raw: str | None, name: str) -> int | None:
    """A dollar amount in whole micro-dollars; `None` when unset."""
    value = _clean(raw)
    if not value:
        return None
    if _USD_AMOUNT.match(value) is None:
        raise ConfigError(f"{name} must be a dollar amount such as 100 or 0.5")
    amount = int(Decimal(value) * MICROUSD_PER_USD)
    if amount == 0:
        raise ConfigError(f"{name} must be more than 0")
    return amount


def _parse_database_url(raw: str | None) -> str | None:
    value = _clean(raw)
    if value and not value.startswith("postgresql://"):
        raise ConfigError(f"{_DATABASE_URL} must start with postgresql://")
    return value or None


def _parse_warmup(raw: str | None) -> WarmupYears | None:
    value = _clean(raw)
    if not value:
        return None
    match = _WARMUP_RANGE.match(value)
    if match is None:
        raise ConfigError(f"{_WARMUP} must look like START-END, e.g. 1950-2030")
    return WarmupYears(start=int(match.group(1)), end=int(match.group(2)))
