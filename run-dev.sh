#!/usr/bin/env bash
# 一鍵啟動本機開發環境（Git Bash）：後端 127.0.0.1:8000、前端 127.0.0.1:5173。
# 按 Ctrl+C 同時停止前後端。僅供本機開發。
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

FRONTEND_URL=http://127.0.0.1:5173
BACKEND_URL=http://127.0.0.1:8000
EPHEMERIS=.cache/ephemeris/de440s.bsp
pids=()

cleanup() {
  trap - EXIT INT TERM
  for pid in "${pids[@]}"; do
    # Windows 的子行程不會跟著 kill 結束，需以 taskkill /T 關閉整個行程樹。
    if [[ -r /proc/$pid/winpid ]]; then
      taskkill //PID "$(cat "/proc/$pid/winpid")" //T //F >/dev/null 2>&1 || true
    fi
    kill "$pid" 2>/dev/null || true
  done
}
trap cleanup EXIT
trap 'exit 130' INT TERM

wait_ready() { # url pid name
  for _ in {1..120}; do
    kill -0 "$2" 2>/dev/null || { echo "錯誤：$3啟動失敗，請查看上方訊息。" >&2; exit 1; }
    curl -sf -o /dev/null --max-time 2 "$1" && return
    sleep 0.5
  done
  echo "錯誤：$3逾時未就緒。" >&2
  exit 1
}

for url in "$BACKEND_URL" "$FRONTEND_URL"; do
  if (exec 3<>"/dev/tcp/127.0.0.1/${url##*:}") 2>/dev/null; then
    echo "錯誤：port ${url##*:} 已被占用，請先關閉該程式。" >&2
    exit 1
  fi
done

echo "==> 同步套件"
(cd backend && uv sync --locked)
(cd frontend && corepack pnpm install --frozen-lockfile)
[[ -f backend/$EPHEMERIS ]] || (cd backend && uv run --no-sync python scripts/fetch_ephemeris.py)

echo "==> 啟動後端"
(
  cd backend
  export HBOF_ENV=development HBOF_EPHEMERIS_PATH=$EPHEMERIS
  export HBOF_CORS_ALLOWED_ORIGINS=$FRONTEND_URL,http://localhost:5173
  exec uv run --no-sync uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log --reload --reload-dir src
) &
pids+=($!)
wait_ready "$BACKEND_URL/healthz" "${pids[0]}" 後端

echo "==> 啟動前端"
(cd frontend && exec node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort) &
pids+=($!)
wait_ready "$FRONTEND_URL" "${pids[1]}" 前端

echo
echo "  前端      $FRONTEND_URL"
echo "  API 文件  $BACKEND_URL/docs"
echo "  按 Ctrl+C 停止"
echo
wait -n || true
echo "錯誤：前端或後端已意外結束。" >&2
exit 1
