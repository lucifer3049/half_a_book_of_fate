"""Static checks on the frontend container (T171; OD-04; R-16, R-17; SPEC-008).

Covers `frontend/Dockerfile`, `frontend/nginx.conf` and the root `compose.yaml`. The
running container is verified separately (T180, quickstart §6).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.unit.test_backend_ci_workflow import block, top_level_keys
from tests.unit.test_dockerfile import Instruction, parse_instructions

ROOT = Path(__file__).resolve().parents[3]
DOCKERFILE = ROOT / "frontend" / "Dockerfile"
DOCKERIGNORE = ROOT / "frontend" / ".dockerignore"
NGINX_CONF = ROOT / "frontend" / "nginx.conf"
VITE_CONFIG = ROOT / "frontend" / "vite.config.ts"
COMPOSE = ROOT / "compose.yaml"

# research R-17, owner-approved 2026-12-19 (OD-04).
NODE_IMAGE = (
    "node:24.18.1-bookworm-slim"
    "@sha256:235600a8101ab264e117b1768e925532262668dc9b581ef1dd7d96ced463b8e7"
)
NGINX_IMAGE = (
    "nginxinc/nginx-unprivileged:1.30.6-alpine"
    "@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03"
)
# The one RUN of the runtime stage, with continuation lines joined by single spaces.
UPGRADE_RUN = (
    "set -eu; "
    r"sed -i -E 's/^(nginx(-module-[a-z-]+)?)=.*$/\1/' /etc/apk/world; "
    "apk upgrade --no-cache "
    "--repository https://nginx.org/packages/alpine/v3.24/main; "
    "version=\"$(nginx -v 2>&1 | sed 's|^nginx version: nginx/||')\"; "
    'case "$(apk version -t "$version" 1.30.7)" in '
    '">"|"=") echo "nginx $version" ;; '
    '*) echo "nginx $version is older than 1.30.7" >&2; exit 1 ;; '
    "esac"
)
# research R-16.
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
    "form-action 'self'"
)
SECURITY_HEADERS = {
    "Content-Security-Policy": CSP,
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}
NGINX_SITE_CONF = "/etc/nginx/conf.d/default.conf"

CALENDAR_SERVICE = """\
    build:
      context: ./backend
      dockerfile: Dockerfile
    image: hbof-calendar:dev
    ports:
      - "127.0.0.1:8000:8000"
    environment:
      HBOF_ENV: development
      HBOF_CORS_ALLOWED_ORIGINS: <origins>
      HBOF_AI_ENABLED: ${HBOF_AI_ENABLED:-false}
      HBOF_AI_PROVIDER: ${HBOF_AI_PROVIDER:-anthropic}
      HBOF_AI_MODEL: ${HBOF_AI_MODEL:-claude-opus-5-6}
      HBOF_AI_MONTHLY_CAP_USD: ${HBOF_AI_MONTHLY_CAP_USD:-100}
      HBOF_AI_HOURLY_CAP_USD: ${HBOF_AI_HOURLY_CAP_USD:-10}
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:-}
      HBOF_DATABASE_URL: ${HBOF_DATABASE_URL:-}
    read_only: true
    tmpfs:
      - /tmp
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges:true
    stop_grace_period: 20s
    restart: "no"
""".splitlines()


def read(path: Path) -> str:
    assert path.is_file(), f"missing {path.relative_to(ROOT).as_posix()}"
    return path.read_text(encoding="utf-8")


# --- Dockerfile ---------------------------------------------------------------------


def dockerfile() -> list[Instruction]:
    return parse_instructions(read(DOCKERFILE))


def runtime(instructions: list[Instruction]) -> list[Instruction]:
    last_from = max(n for n, i in enumerate(instructions) if i.keyword == "FROM")
    return instructions[last_from:]


def test_from_lines_are_the_two_approved_digests() -> None:
    froms = [i.args for i in dockerfile() if i.keyword == "FROM"]
    assert [args[0] for args in froms] == [NODE_IMAGE, NGINX_IMAGE]


def test_build_uses_the_pinned_pnpm_and_a_frozen_lockfile() -> None:
    runs = [" ".join(i.args) for i in dockerfile() if i.keyword == "RUN"]
    installs = [cmd for cmd in runs if "pnpm install" in cmd]
    assert len(installs) == 1, runs
    # `corepack pnpm` resolves the version from package.json `packageManager`.
    assert "corepack pnpm install" in installs[0]
    assert "--frozen-lockfile" in installs[0]
    assert "--strict-peer-dependencies" in installs[0]
    assert not any("npm install" in cmd.replace("pnpm", "") for cmd in runs)
    assert '"packageManager": "pnpm@12.30.1"' in read(ROOT / "frontend/package.json")


def test_runtime_stage_is_root_only_for_the_package_upgrade() -> None:
    steps = [
        (i.keyword, " ".join(i.args))
        for i in runtime(dockerfile())
        if i.keyword in {"USER", "RUN", "ADD"}
    ]
    # The whole command is pinned: signed packages over https only, and a build failure
    # if the unpinning ever stops working (owner decision 2026-12-23).
    assert steps == [("USER", "0"), ("RUN", UPGRADE_RUN), ("USER", "101:101")]


def test_runtime_stage_copies_only_the_site_config_and_the_built_files() -> None:
    stage = runtime(dockerfile())
    copies = [
        [arg for arg in i.args if not arg.startswith("--")]
        for i in stage
        if i.keyword == "COPY"
    ]
    assert len(copies) == 2, copies
    targets = {target for *_, target in copies}
    assert NGINX_SITE_CONF in targets
    (static,) = [paths for paths in copies if paths[-1] != NGINX_SITE_CONF]
    assert static[0].rstrip("/").endswith("/dist"), static
    assert static[-1].rstrip("/") == nginx_server().value("root")


def test_main_nginx_conf_is_not_replaced() -> None:
    # The image's main nginx.conf keeps pid and every *_temp_path in /tmp (SPEC-008).
    text = "\n".join(" ".join(i.args) for i in dockerfile())
    assert "/etc/nginx/nginx.conf" not in text


def test_build_context_is_an_allow_list() -> None:
    lines = [
        line.strip()
        for line in read(DOCKERIGNORE).splitlines()
        if line.strip() and not line.startswith("#")
    ]
    assert lines[0] == "**", "everything is excluded unless listed"
    allowed = {line[1:].strip("/") for line in lines if line.startswith("!")}
    copied = {
        source.strip("./")
        for i in dockerfile()
        if i.keyword == "COPY" and not any(arg.startswith("--from") for arg in i.args)
        for source in [arg for arg in i.args if not arg.startswith("--")][:-1]
    }
    assert copied == allowed, "the context holds exactly what the Dockerfile copies"
    assert not allowed & {"node_modules", "dist", "tests", "test-results", ".env"}


# --- nginx.conf ---------------------------------------------------------------------


@dataclass
class Directive:
    words: list[str]
    children: list[Directive] = field(default_factory=list["Directive"])

    def all(self, name: str) -> list[Directive]:
        return [child for child in self.children if child.words[0] == name]

    def value(self, name: str) -> str:
        (found,) = self.all(name)
        return found.words[1]


def parse_nginx(text: str) -> Directive:
    root = Directive(["<root>"])
    stack, words = [root], list[str]()
    for match in re.finditer(r"#[^\n]*|\"([^\"]*)\"|([{};])|([^\s{};\"]+)", text):
        if match[0].startswith("#"):
            continue
        if match[2] is None:
            words.append(match[1] if match[1] is not None else match[0])
            continue
        if match[2] == "}":
            stack.pop()
            continue
        directive = Directive(words)
        stack[-1].children.append(directive)
        words = []
        if match[2] == "{":
            stack.append(directive)
    assert stack == [root] and not words, "unbalanced nginx.conf"
    return root


def nginx_server() -> Directive:
    config = parse_nginx(read(NGINX_CONF))
    assert [child.words for child in config.children] == [["server"]]
    return config.children[0]


def api_location() -> Directive:
    (location,) = [
        loc for loc in nginx_server().all("location") if loc.words[-1] == "/api/"
    ]
    return location


def test_nginx_parser() -> None:
    config = parse_nginx('server { # c;\n a "x; y" z; location / { b 1; } }')
    (server,) = config.children
    assert server.value("a") == "x; y"
    assert server.all("location")[0].all("b")[0].words == ["b", "1"]


def test_nginx_conf_holds_only_a_server_block() -> None:
    assert nginx_server().value("listen") == "8080"


def test_csp_matches_vite_preview_headers() -> None:
    vite = read(VITE_CONFIG)
    found = re.search(r"const CONTENT_SECURITY_POLICY =\s*\"([^\"]+)\";", vite)
    assert found is not None
    preview = vite[vite.index("preview: {") :]
    assert "'Content-Security-Policy': CONTENT_SECURITY_POLICY" in preview
    headers = {d.words[1]: d.words[2] for d in nginx_server().all("add_header")}
    assert headers.get("Content-Security-Policy") == found[1] == CSP


def test_security_headers_are_on_every_response() -> None:
    server = nginx_server()
    added = [d.words[1:] for d in server.all("add_header")]
    # `always`: also on 4xx / 5xx.
    for name, value in SECURITY_HEADERS.items():
        assert [name, value, "always"] in added
    # One add_header in a location drops every inherited one.
    for location in server.all("location"):
        assert not location.all("add_header"), location.words


def test_explain_requests_may_take_as_long_as_the_backend_allows() -> None:
    # 003 contract: 150 s, above the 125 s of a report. Nested, so that the forwarded
    # headers and the hidden duplicates above still apply.
    (explain,) = api_location().all("location")
    assert explain.words == ["location", "^~", "/api/v1/explain/"]
    assert explain.value("proxy_pass") == api_location().value("proxy_pass")
    assert explain.value("proxy_read_timeout") == "150s"
    assert len(explain.children) == 2


def test_api_requests_overwrite_the_forwarded_headers() -> None:
    api = api_location()
    # No URI part: the original request path reaches the backend unchanged.
    assert api.value("proxy_pass") == "http://calendar:8000"
    sent = {d.words[1]: d.words[2] for d in api.all("proxy_set_header")}
    assert sent.get("X-Forwarded-For") == "$remote_addr"
    assert sent.get("X-Forwarded-Proto") == "$scheme"
    assert "$proxy_add_x_forwarded_for" not in read(NGINX_CONF)
    assert "$http_x_forwarded" not in read(NGINX_CONF)


def test_history_fallback_does_not_cover_api_or_missing_files() -> None:
    server = nginx_server()
    # `^~`: no regex location can take over an /api/ path.
    assert api_location().words == ["location", "^~", "/api/"]
    assert not api_location().all("try_files")
    fallbacks = [
        loc.words[1:]
        for loc in server.all("location")
        for rule in loc.all("try_files")
        if rule.words[-1] == "/index.html"
    ]
    assert fallbacks == [["/"]]
    (files,) = [loc for loc in server.all("location") if loc.words[1] == "~"]
    assert re.search(files.words[2], "/assets/missing.js")
    assert not re.search(files.words[2], "/bazi")
    assert files.all("try_files")[0].words == ["try_files", "$uri", "=404"]


def test_nginx_writes_no_access_log() -> None:
    # The image's format logs client IPs and query strings; the backend logs neither
    # (FR-051; 001 research R-09).
    assert nginx_server().value("access_log") == "off"


# --- compose.yaml -------------------------------------------------------------------


def service(name: str) -> list[str]:
    """The service's lines without comments or blank lines."""
    services = block(read(COMPOSE).splitlines(), "services", 0)
    assert f"  {name}:" in [line.rstrip() for line in services], f"no {name} service"
    lines = [re.sub(r"\s+#.*$", "", line) for line in block(services, name, 2)]
    return [line for line in lines if line.strip() and not line.strip().startswith("#")]


def items(service_lines: list[str], key: str) -> list[str]:
    return [
        line.strip().removeprefix("- ").strip('"')
        for line in block(service_lines, key, 4)
    ]


def allowed_origins() -> list[str]:
    (line,) = [ln for ln in service("calendar") if "HBOF_CORS_ALLOWED_ORIGINS" in ln]
    return line.split(":", 1)[1].strip().split(",")


def test_compose_services() -> None:
    services = block(read(COMPOSE).splitlines(), "services", 0)
    assert top_level_keys(
        [line for line in services if not line.strip().startswith("#")]
    ) == {"calendar", "frontend", "database"}


def test_database_service_is_opt_in_unpublished_and_pinned() -> None:
    # 003 T016: `docker compose up` alone must start exactly what it did before.
    database = service("database")
    assert items(database, "profiles") == ["ai"]
    keys = top_level_keys(database)
    assert not keys & {"ports", "privileged", "cap_add", "network_mode"}
    (image,) = [line.strip() for line in database if line.startswith("    image:")]
    assert re.fullmatch(r"image: postgres:16\.\d+-\w+@sha256:[0-9a-f]{64}", image)
    # Passwords come from the environment only; an unset one stays empty and is refused.
    passwords = [line.split(": ", 1)[1] for line in database if "PASSWORD:" in line]
    assert passwords == ["${HBOF_DB_OWNER_PASSWORD:-}", "${HBOF_DB_APP_PASSWORD:-}"]


def test_calendar_service_is_otherwise_unchanged() -> None:
    actual = [
        re.sub(r"(HBOF_CORS_ALLOWED_ORIGINS:) .*", r"\1 <origins>", line)
        for line in service("calendar")
    ]
    assert actual == CALENDAR_SERVICE


def test_cors_lists_the_frontend_origins_explicitly() -> None:
    assert allowed_origins() == [
        "http://localhost:5173",
        "http://127.0.0.1:8080",
        "http://localhost:8080",
    ]


def test_frontend_service_is_loopback_only_and_locked_down() -> None:
    frontend = service("frontend")
    assert items(frontend, "ports") == ["127.0.0.1:8080:8080"]
    assert "    read_only: true" in frontend
    assert block(frontend, "tmpfs", 4) == ["      - /tmp"]
    assert items(frontend, "cap_drop") == ["ALL"]
    assert items(frontend, "security_opt") == ["no-new-privileges:true"]
    keys = top_level_keys(frontend)
    assert not keys & {"privileged", "cap_add", "user", "volumes", "network_mode"}


@pytest.mark.parametrize("name", ["calendar", "frontend"])
def test_no_wildcard_trust(name: str) -> None:
    # Trusting a proxy range is a deployment decision, never a compose default.
    text = "\n".join(service(name))
    assert "HBOF_TRUSTED_PROXIES" not in text
    assert "*" not in text
