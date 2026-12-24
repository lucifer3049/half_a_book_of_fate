// 一鍵啟動本機開發環境，Windows、Linux、macOS 通用：node run-dev.mjs
// 後端從 127.0.0.1:8000、前端從 127.0.0.1:5173 開始，被占用就往下找可用的 port。
// 按 Ctrl+C 同時停止。僅供本機開發。
import { spawn, spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { connect, createServer } from 'node:net';
import { join } from 'node:path';
import { setTimeout as sleep } from 'node:timers/promises';

const isWindows = process.platform === 'win32';
const backendDir = join(import.meta.dirname, 'backend');
const frontendDir = join(import.meta.dirname, 'frontend');
const ephemeris = join(backendDir, '.cache', 'ephemeris', 'de440s.bsp');
const HOST = '127.0.0.1';
const FIRST_BACKEND_PORT = 8000;
const FIRST_FRONTEND_PORT = 5173;
const PORT_ATTEMPTS = 20;
const children = [];

function stop(exitCode) {
  for (const child of children) {
    if (child.pid === undefined || child.exitCode !== null) continue;
    // 連同子行程（uvicorn 的重載行程等）一起結束。
    if (isWindows) {
      spawnSync('taskkill', ['/PID', String(child.pid), '/T', '/F'], { stdio: 'ignore' });
    } else {
      try {
        process.kill(-child.pid, 'SIGTERM');
      } catch {
        // 行程已自行結束。
      }
    }
  }
  process.exit(exitCode);
}

function fail(message) {
  console.error(`\n錯誤：${message}`);
  stop(1);
}

/** 執行準備步驟；command 只含固定字串（Windows 的 corepack 是 .cmd，須經 shell）。 */
function prepare(command, cwd) {
  const { status } = spawnSync(command, { cwd, shell: true, stdio: 'inherit' });
  if (status !== 0) fail(`「${command}」執行失敗，請查看上方訊息。`);
}

function start(name, command, args, options) {
  const child = spawn(command, args, {
    ...options,
    stdio: ['ignore', 'inherit', 'inherit'],
    detached: !isWindows, // 自成行程群組，才能整組結束
  });
  child.on('error', (error) => fail(`無法啟動${name}：${error.message}`));
  child.on('exit', () => fail(`${name}已意外結束，請查看上方訊息。`));
  children.push(child);
}

function isPortInUse(port) {
  return new Promise((resolve) => {
    const socket = connect(port, HOST);
    socket.on('error', () => resolve(false));
    socket.on('connect', () => {
      socket.destroy();
      resolve(true);
    });
  });
}

/** 有些 port 沒有程式在聽，卻被系統保留（例如 Hyper-V），所以要實際綁定看看。 */
function canListen(port) {
  return new Promise((resolve) => {
    const server = createServer();
    server.on('error', () => resolve(false));
    server.listen(port, HOST, () => server.close(() => resolve(true)));
  });
}

async function findFreePort(name, firstPort) {
  const lastPort = firstPort + PORT_ATTEMPTS - 1;
  for (let port = firstPort; port <= lastPort; port += 1) {
    if (!(await isPortInUse(port)) && (await canListen(port))) return port;
    console.log(`${name} port ${port} 無法使用，改試下一個。`);
  }
  fail(`${name} port ${firstPort}～${lastPort} 都無法使用。`);
}

async function waitUntilReady(name, url) {
  for (const deadline = Date.now() + 60_000; Date.now() < deadline; await sleep(300)) {
    try {
      if ((await fetch(url, { signal: AbortSignal.timeout(2000) })).ok) return;
    } catch {
      // 尚未就緒，繼續等待。
    }
  }
  fail(`${name}逾時未就緒。`);
}

for (const signal of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(signal, () => stop(130));

// 同一個資料夾給 Windows 與 WSL 共用時，同步套件會毀掉另一邊的環境。
if (existsSync(join(backendDir, '.venv', isWindows ? 'bin' : 'Scripts'))) {
  fail('backend/.venv 是另一個作業系統建立的。請改用原本的系統執行，或另外 clone 一份專案。');
}

console.log('==> 同步套件');
prepare('uv sync --locked', backendDir);
prepare('corepack pnpm install --frozen-lockfile', frontendDir);
if (!existsSync(ephemeris)) {
  prepare('uv run --no-sync python scripts/fetch_ephemeris.py', backendDir);
}

// 後端的 CORS 設定需要前端網址，所以先決定兩個 port 再啟動。
const backendPort = await findFreePort('後端', FIRST_BACKEND_PORT);
const frontendPort = await findFreePort('前端', FIRST_FRONTEND_PORT);
const backendUrl = `http://${HOST}:${backendPort}`;
const frontendUrl = `http://${HOST}:${frontendPort}`;

console.log('==> 啟動後端');
const uvicornArgs = `hbof.main:app --host ${HOST} --port ${backendPort} --no-access-log --no-proxy-headers --reload --reload-dir src`;
start('後端', 'uv', ['run', '--no-sync', 'uvicorn', ...uvicornArgs.split(' ')], {
  cwd: backendDir,
  env: {
    ...process.env,
    HBOF_ENV: 'development',
    HBOF_EPHEMERIS_PATH: ephemeris,
    HBOF_CORS_ALLOWED_ORIGINS: `${frontendUrl},http://localhost:${frontendPort}`,
  },
});
await waitUntilReady('後端', `${backendUrl}/healthz`);

console.log('==> 啟動前端');
const viteArgs = `node_modules/vite/bin/vite.js --host ${HOST} --port ${frontendPort} --strictPort`;
start('前端', process.execPath, viteArgs.split(' '), {
  cwd: frontendDir,
  env: { ...process.env, HBOF_DEV_BACKEND_ORIGIN: backendUrl }, // vite.config.ts 的 proxy 目標
});
await waitUntilReady('前端', frontendUrl);

console.log(`
  啟動成功
  前端      ${frontendUrl}
  API 文件  ${backendUrl}/docs
  按 Ctrl+C 停止
`);
