# syntax=docker/dockerfile:1
#
# Shared calendar foundation API (specs/001-calendar-foundation; tasks T161).
# SPEC-004, SPEC-011; plan R3-04, R3-11; research R-05, R-09, R-11, R-14.
#
# Build (context = backend/):
#   docker build -f backend/Dockerfile -t hbof-calendar:dev backend
# Optional build arguments (the SHA-256 of ephemeris_manifest.json is always enforced;
# a mismatching file fails the build):
#   --build-arg EPHEMERIS_LOCAL_FILE=.cache/ephemeris/de440s.bsp   copy a local file from
#                                       the build context instead of downloading it
#   --build-arg EPHEMERIS_MIRROR_URL=https://...   fallback https source after JPL
#
# Base images are pinned by tag. TODO(follow-up): pin `python:3.14-slim` and
# `ghcr.io/astral-sh/uv:0.11.32` by digest once the digests are verified on a machine
# with Docker (not verifiable offline when this file was written).

ARG PYTHON_IMAGE=python:3.14-slim
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.11.32

FROM ${UV_IMAGE} AS uv

# --- builder: locked runtime dependencies + verified ephemeris ----------------------
FROM ${PYTHON_IMAGE} AS builder

COPY --from=uv /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=0 \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

# Runtime dependencies only: no dev group, no tools group (lunar_python / ephem never
# reach the runtime image; quickstart §6, tasks T164).
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-group tools --no-install-project

COPY src ./src
COPY scripts ./scripts
RUN uv sync --locked --no-dev --no-group tools --no-editable

# DE440s: downloaded (timeout / retry / optional mirror) or copied from the build
# context, and verified against the packaged manifest (size + SHA-256) either way.
ARG EPHEMERIS_LOCAL_FILE=""
ARG EPHEMERIS_MIRROR_URL=""
RUN --mount=type=bind,target=/context \
    set -eu; \
    dest=/opt/hbof/ephemeris/de440s.bsp; \
    if [ -n "${EPHEMERIS_LOCAL_FILE}" ]; then \
        python scripts/fetch_ephemeris.py --dest "$dest" \
            --local-file "/context/${EPHEMERIS_LOCAL_FILE}"; \
    elif [ -n "${EPHEMERIS_MIRROR_URL}" ]; then \
        python scripts/fetch_ephemeris.py --dest "$dest" \
            --mirror-url "${EPHEMERIS_MIRROR_URL}"; \
    else \
        python scripts/fetch_ephemeris.py --dest "$dest"; \
    fi

# --- runtime: non-root, read-only friendly, no network needed -----------------------
FROM ${PYTHON_IMAGE} AS runtime

# PYTHONTZPATH="": time zones come from the locked `tzdata` package only, never from
# the image's /usr/share/zoneinfo (research R-11).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONTZPATH="" \
    PATH="/opt/venv/bin:${PATH}" \
    HBOF_EPHEMERIS_PATH=/opt/hbof/ephemeris/de440s.bsp

RUN groupadd --system --gid 10001 hbof \
    && useradd --system --uid 10001 --gid hbof --no-create-home \
        --home-dir /nonexistent --shell /usr/sbin/nologin hbof

# The builder runs as root; the runtime user 10001 only needs to read. The ephemeris
# is pinned to 0444 here as well (fetch_ephemeris.py already sets it): the first CI
# run failed with a root-owned 0600 file (tasks T164).
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=root:root --chmod=0444 \
    /opt/hbof/ephemeris/de440s.bsp /opt/hbof/ephemeris/de440s.bsp

USER 10001:10001
WORKDIR /opt/hbof
EXPOSE 8000

# python:3.14-slim has no curl: probe /healthz with Python (exempt from the HTTPS guard
# and the rate limit; 200 only once the lifespan is ready).
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3).status == 200 else 1)"]

STOPSIGNAL SIGTERM

# One worker (in-process rate limiter and year caches, research R-09 / R-14). Uvicorn
# enables proxy headers by default: they are switched off explicitly, because only the
# application's TrustedProxyMiddleware reads X-Forwarded-* (HBOF_TRUSTED_PROXIES;
# SPEC-004, plan R3-04); --forwarded-allow-ips is never set.
CMD ["uvicorn", "hbof.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "1", \
     "--no-access-log", \
     "--no-proxy-headers", \
     "--timeout-graceful-shutdown", "15"]
