# Static BaZi page served by non-root nginx (specs/002-bazi-chart; tasks T175).
# OD-04; research R-16, R-17; SPEC-008.
#
# Build (context = frontend/):
#   docker build -f frontend/Dockerfile -t hbof-frontend:dev frontend
#
# Both base images are owner-approved tag + multi-arch index digests (R-17). Change them
# only through a PR that passes the Trivy image scan.

# --- builder: locked dependencies + static build --------------------------------------
FROM node:24.18.1-bookworm-slim@sha256:235600a8101ab264e117b1768e925532262668dc9b581ef1dd7d96ced463b8e7 AS builder

ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0

WORKDIR /build

# `corepack pnpm` runs the exact version in package.json `packageManager`.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN corepack pnpm install --frozen-lockfile --strict-peer-dependencies

COPY tsconfig.json tsconfig.app.json tsconfig.node.json vite.config.ts index.html ./
COPY public ./public
COPY src ./src
# A context on a Windows drive arrives as mode 0777, which `public/` files keep in dist.
RUN corepack pnpm build && chmod -R go-w dist

# --- runtime: static files only --------------------------------------------------------
FROM nginxinc/nginx-unprivileged:1.30.6-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 AS runtime

# Package fixes on every build (owner decision 2026-12-23): the approved image is the
# newest one published, but holds fixable HIGH / CRITICAL findings. It pins nginx and its
# modules in /etc/apk/world and does not list the nginx.org repository, so a plain
# `apk upgrade` would leave nginx as it is. The packages are verified with the nginx
# signing key already in the image. The build fails if nginx is still below 1.30.7, the
# first fixed release.
USER 0
RUN set -eu; \
    sed -i -E 's/^(nginx(-module-[a-z-]+)?)=.*$/\1/' /etc/apk/world; \
    apk upgrade --no-cache \
        --repository https://nginx.org/packages/alpine/v3.24/main; \
    version="$(nginx -v 2>&1 | sed 's|^nginx version: nginx/||')"; \
    case "$(apk version -t "$version" 1.30.7)" in \
        ">"|"=") echo "nginx $version" ;; \
        *) echo "nginx $version is older than 1.30.7" >&2; exit 1 ;; \
    esac
USER 101:101

# Server block only: the image's main nginx.conf (pid and *_temp_path in /tmp) stays.
COPY --chmod=0444 nginx.conf /etc/nginx/conf.d/default.conf
# Not the image's default root, which holds nginx's own sample pages.
COPY --from=builder /build/dist /srv/hbof

EXPOSE 8080
