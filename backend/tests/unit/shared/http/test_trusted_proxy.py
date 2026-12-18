"""T063a: `TrustedProxyMiddleware` — the single reverse-proxy header layer.

SPEC-004, plan R3-04, research R-09: only when the socket peer is a trusted proxy are
`X-Forwarded-For` (stripped right-to-left) and `X-Forwarded-Proto` honoured; otherwise
both headers are ignored and the socket peer and original scheme are used.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable

import pytest

from hbof.shared.http.trusted_proxy import TrustedProxyMiddleware
from tests.unit.shared.support import SpyApp, http_scope, run_asgi

ATTACKER_SPOOF = "6.6.6.6"
REAL_CLIENT = "198.51.100.23"


def _networks(*raw: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    return tuple(ipaddress.ip_network(item) for item in raw)


def _resolve(
    trusted: Iterable[str],
    *,
    peer: str | None,
    headers: Iterable[tuple[str, str]] = (),
    scheme: str = "http",
) -> tuple[str | None, str]:
    spy = SpyApp()
    middleware = TrustedProxyMiddleware(spy, trusted_proxies=_networks(*trusted))
    client = (peer, 41000) if peer is not None else None
    result = run_asgi(
        middleware,
        http_scope(method="GET", headers=headers, client=client, scheme=scheme),
    )
    assert result.status == 200
    assert spy.calls == 1
    seen = spy.seen_scopes[0]
    seen_client = seen["client"]
    host = seen_client[0] if seen_client is not None else None
    return host, seen["scheme"]


# --- trusted-list matching ------------------------------------------------------------


@pytest.mark.parametrize(
    ("trusted", "peer"),
    [
        (("10.0.0.5",), "10.0.0.5"),
        (("10.0.0.0/8",), "10.20.30.40"),
        (("2001:db8::1",), "2001:db8::1"),
        (("2001:db8::/32",), "2001:db8:abcd::7"),
    ],
)
def test_trusted_peer_single_ip_and_cidr_v4_v6(
    trusted: tuple[str, ...], peer: str
) -> None:
    host, scheme = _resolve(
        trusted,
        peer=peer,
        headers=[("X-Forwarded-For", REAL_CLIENT), ("X-Forwarded-Proto", "https")],
    )
    assert host == REAL_CLIENT
    assert scheme == "https"


def test_empty_trusted_list_trusts_nobody() -> None:
    host, scheme = _resolve(
        (),
        peer="10.0.0.5",
        headers=[("X-Forwarded-For", REAL_CLIENT), ("X-Forwarded-Proto", "https")],
    )
    assert host == "10.0.0.5"
    assert scheme == "http"


# --- right-to-left stripping ----------------------------------------------------------


def test_multi_hop_strips_trusted_proxies_right_to_left() -> None:
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[("X-Forwarded-For", f"{REAL_CLIENT}, 10.0.0.9, 10.0.0.2")],
    )
    assert host == REAL_CLIENT


def test_left_most_spoofed_entry_cannot_impersonate_client() -> None:
    # The attacker prepends a forged hop; the trusted proxy appends the real peer.
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[("X-Forwarded-For", f"{ATTACKER_SPOOF}, {REAL_CLIENT}")],
    )
    assert host == REAL_CLIENT


def test_spoofed_entries_rotate_but_resolved_client_stays_the_same() -> None:
    seen = {
        _resolve(
            ("10.0.0.0/8",),
            peer="10.0.0.1",
            headers=[("X-Forwarded-For", f"203.0.113.{n}, {REAL_CLIENT}")],
        )[0]
        for n in range(1, 6)
    }
    assert seen == {REAL_CLIENT}


def test_multiple_forwarded_for_headers_are_combined_in_order() -> None:
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[
            ("X-Forwarded-For", ATTACKER_SPOOF),
            ("X-Forwarded-For", f"{REAL_CLIENT}, 10.0.0.3"),
        ],
    )
    assert host == REAL_CLIENT


def test_all_hops_trusted_uses_left_most_entry() -> None:
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[("X-Forwarded-For", "10.0.0.7, 10.0.0.2")],
    )
    assert host == "10.0.0.7"


def test_ipv6_client_behind_trusted_proxy_is_normalised() -> None:
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[("X-Forwarded-For", "2001:DB8:0:0:0:0:0:42")],
    )
    assert host == "2001:db8::42"


def test_invalid_entry_falls_back_to_the_hop_that_reported_it() -> None:
    host, _ = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[("X-Forwarded-For", "not-an-ip, 10.0.0.2")],
    )
    assert host == "10.0.0.2"


def test_trusted_peer_without_forwarded_for_keeps_peer() -> None:
    host, scheme = _resolve(("10.0.0.0/8",), peer="10.0.0.1")
    assert host == "10.0.0.1"
    assert scheme == "http"


# --- X-Forwarded-Proto ----------------------------------------------------------------


def test_forwarded_proto_from_trusted_peer_sets_scheme() -> None:
    _, scheme = _resolve(
        ("10.0.0.1",), peer="10.0.0.1", headers=[("X-Forwarded-Proto", "https")]
    )
    assert scheme == "https"


def test_forwarded_proto_aligned_with_selected_hop() -> None:
    # Edge proxy saw https from the client; an inner trusted proxy appended "http".
    _, scheme = _resolve(
        ("10.0.0.0/8",),
        peer="10.0.0.1",
        headers=[
            ("X-Forwarded-For", f"{REAL_CLIENT}, 10.0.0.2"),
            ("X-Forwarded-Proto", "https, http"),
        ],
    )
    assert scheme == "https"


@pytest.mark.parametrize("value", ["ftp", "javascript", "", "HTTPS2"])
def test_unknown_forwarded_proto_values_are_ignored(value: str) -> None:
    _, scheme = _resolve(
        ("10.0.0.1",), peer="10.0.0.1", headers=[("X-Forwarded-Proto", value)]
    )
    assert scheme == "http"


# --- untrusted peer: headers ignored entirely -----------------------------------------


def test_untrusted_peer_headers_are_ignored_entirely() -> None:
    host, scheme = _resolve(
        ("10.0.0.0/8",),
        peer="192.0.2.50",
        headers=[("X-Forwarded-For", ATTACKER_SPOOF), ("X-Forwarded-Proto", "https")],
    )
    assert host == "192.0.2.50"
    assert scheme == "http"


def test_untrusted_peer_keeps_original_https_scheme() -> None:
    host, scheme = _resolve(
        ("10.0.0.0/8",),
        peer="192.0.2.50",
        headers=[("X-Forwarded-Proto", "http")],
        scheme="https",
    )
    assert host == "192.0.2.50"
    assert scheme == "https"


def test_missing_or_non_ip_peer_is_never_trusted() -> None:
    assert _resolve(
        ("10.0.0.0/8",), peer=None, headers=[("X-Forwarded-For", REAL_CLIENT)]
    ) == (None, "http")
    assert _resolve(
        ("10.0.0.0/8",), peer="testclient", headers=[("X-Forwarded-For", REAL_CLIENT)]
    ) == ("testclient", "http")


def test_non_http_scopes_pass_through_untouched() -> None:
    spy = SpyApp()
    middleware = TrustedProxyMiddleware(spy, trusted_proxies=_networks("10.0.0.0/8"))
    scope = http_scope(
        headers=[("X-Forwarded-For", REAL_CLIENT)], client=("10.0.0.1", 1)
    )
    scope["type"] = "websocket"
    run_asgi(middleware, scope)
    assert spy.seen_scopes[0]["client"] == ("10.0.0.1", 1)
