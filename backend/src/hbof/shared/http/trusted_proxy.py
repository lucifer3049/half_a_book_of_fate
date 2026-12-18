"""Single reverse-proxy header layer (tasks T074a; SPEC-004, plan R3-04; research R-09).

The only place in the application that reads `X-Forwarded-For` / `X-Forwarded-Proto`
(Uvicorn's `--proxy-headers` stays disabled). When — and only when — the socket peer
belongs to `HBOF_TRUSTED_PROXIES`:

- `X-Forwarded-For` is walked right to left, skipping trusted proxies; the first
  untrusted address is the client. A forged left-most entry therefore never wins. If
  every hop is trusted the left-most one is used; if the candidate is not a valid IP the
  trusted hop that reported it is used instead.
- `X-Forwarded-Proto` (`http`/`https` only) sets the scheme: the entry aligned with the
  chosen hop when both lists have the same length, otherwise the right-most entry (the
  one set by the nearest trusted proxy).

Otherwise both headers are ignored and the socket peer and original scheme stand.
The result is written back to `scope["client"]` and `scope["scheme"]`, which inner
layers (`https_guard`, `rate_limit`) read without re-parsing any header. Pure ASGI.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable, Sequence
from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network

from starlette.types import ASGIApp, Receive, Scope, Send

type IPAddress = IPv4Address | IPv6Address

_FORWARDED_FOR = b"x-forwarded-for"
_FORWARDED_PROTO = b"x-forwarded-proto"
_SCHEMES = frozenset({"http", "https"})


def _parse_ip(value: str) -> IPAddress | None:
    try:
        address = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def _split(values: Sequence[str]) -> list[str]:
    return [item.strip() for value in values for item in value.split(",")]


class TrustedProxyMiddleware:
    """Resolve client address and scheme from trusted reverse-proxy headers only."""

    def __init__(
        self, app: ASGIApp, *, trusted_proxies: Iterable[IPv4Network | IPv6Network] = ()
    ) -> None:
        self.app = app
        self._trusted: tuple[IPv4Network | IPv6Network, ...] = tuple(trusted_proxies)

    def _is_trusted(self, address: IPAddress | None) -> bool:
        if address is None:
            return False
        return any(address in network for network in self._trusted)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and self._trusted:
            self._resolve(scope)
        await self.app(scope, receive, send)

    def _resolve(self, scope: Scope) -> None:
        client = scope.get("client")
        peer_host = client[0] if client else None
        peer = _parse_ip(peer_host) if isinstance(peer_host, str) else None
        if not self._is_trusted(peer):
            return
        forwarded_for: list[str] = []
        forwarded_proto: list[str] = []
        for name, value in scope.get("headers", []):
            if name == _FORWARDED_FOR:
                forwarded_for.append(value.decode("latin-1"))
            elif name == _FORWARDED_PROTO:
                forwarded_proto.append(value.decode("latin-1"))
        hops = _split(forwarded_for) if forwarded_for else []
        index, client_ip = self._select_client(hops)
        if client_ip is not None:
            scope["client"] = (str(client_ip), 0)
        scheme = self._select_scheme(_split(forwarded_proto), len(hops), index)
        if scheme is not None:
            scope["scheme"] = scheme

    def _select_client(self, hops: list[str]) -> tuple[int | None, IPAddress | None]:
        """Return (index in `hops`, address) of the client; (None, None) keeps peer."""
        chosen: tuple[int | None, IPAddress | None] = (None, None)
        for index in range(len(hops) - 1, -1, -1):
            address = _parse_ip(hops[index])
            if address is None:
                return chosen  # fall back to the trusted hop (or peer) that reported it
            chosen = (index, address)
            if not self._is_trusted(address):
                return chosen
        return chosen  # every hop trusted: the left-most one is the origin

    @staticmethod
    def _select_scheme(
        protos: list[str], hop_count: int, index: int | None
    ) -> str | None:
        if not protos:
            return None
        if index is not None and len(protos) == hop_count:
            candidate = protos[index]
        else:
            candidate = protos[-1]
        candidate = candidate.lower()
        return candidate if candidate in _SCHEMES else None
