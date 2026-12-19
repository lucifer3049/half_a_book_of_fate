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
"""

from __future__ import annotations

import ipaddress
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from ipaddress import IPv4Network, IPv6Network
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_RATE_LIMIT_PER_MINUTE = 60
DEFAULT_RATE_LIMIT_BURST = 20
DEFAULT_MAX_BODY_BYTES = 64 * 1024
CALENDAR_API_PREFIX = "/api/v1/calendar/"
CALENDAR_MAX_BODY_BYTES = 4 * 1024
BAZI_API_PREFIX = "/api/v1/bazi/"
BAZI_MAX_BODY_BYTES = 4 * 1024
# Gregorian years supported by the calendar foundation (spec FR-031 range checks).
WARMUP_MIN_YEAR = 1900
WARMUP_MAX_YEAR = 2100

type ProxyNetwork = IPv4Network | IPv6Network

_ENV = "HBOF_ENV"
_CORS = "HBOF_CORS_ALLOWED_ORIGINS"
_PROXIES = "HBOF_TRUSTED_PROXIES"
_RATE_PER_MINUTE = "HBOF_RATE_LIMIT_PER_MINUTE"
_RATE_BURST = "HBOF_RATE_LIMIT_BURST"
_MAX_BODY = "HBOF_MAX_BODY_BYTES"
_WARMUP = "HBOF_WARMUP_YEARS"
_EPHEMERIS = "HBOF_EPHEMERIS_PATH"

_DIGITS = re.compile(r"^[0-9]+$")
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


def _parse_warmup(raw: str | None) -> WarmupYears | None:
    value = _clean(raw)
    if not value:
        return None
    match = _WARMUP_RANGE.match(value)
    if match is None:
        raise ConfigError(f"{_WARMUP} must look like START-END, e.g. 1950-2030")
    return WarmupYears(start=int(match.group(1)), end=int(match.group(2)))
