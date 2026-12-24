// Starts the KRISHIK FastAPI backend via npm: `npm run dev`.
// The service itself is Python; this launcher uses the project-local .venv,
// installing the API requirements on first run if they are missing.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const backendDir = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(backendDir, '..');
const venv = path.join(root, '.venv');
const py = path.join(venv, process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const reqs = path.join(backendDir, 'requirements.txt');

function run(command, args, options = {}) {
  console.log('$', command, ...args);
  const result = spawnSync(command, args, { cwd: root, stdio: 'inherit', ...options });
  if (result.error || result.status !== 0) {
    throw result.error ?? new Error(`${command} exited with code ${result.status}`);
  }
}

function available(command) {
  return spawnSync(command, ['--version'], { stdio: 'ignore' }).status === 0;
}

function ensureEnvironment() {
  if (!existsSync(py)) {
    if (available('uv')) run('uv', ['venv', '--python', '3.11', venv]);
    else {
      const base = available('python3') ? 'python3' : 'python';
      run(base, ['-m', 'venv', venv]);
    }
  }
  const ok = spawnSync(py, ['-c', 'import fastapi, uvicorn, pydantic, multipart'], { stdio: 'ignore' }).status === 0;
  if (!ok) {
    if (available('uv')) run('uv', ['pip', 'install', '--python', py, '-r', reqs]);
    else {
      run(py, ['-m', 'ensurepip', '--upgrade']);
      run(py, ['-m', 'pip', 'install', '-r', reqs]);
    }
  }
}

function loadEnv() {
  const env = { ...process.env };
  const file = path.join(root, '.env');
  if (!existsSync(file)) return env;
  for (const line of readFileSync(file, 'utf8').split('\n')) {
    if (!line.includes('=') || line.trimStart().startsWith('#')) continue;
    const [key, ...rest] = line.split('=');
    const name = key.trim();
    if (name && !(name in env)) env[name] = rest.join('=').trim();
  }
  return env;
}

try {
  ensureEnvironment();
  const env = loadEnv();
  const port = env.KRISHIK_BACKEND_PORT ?? '8000';
  if (!existsSync(path.join(root, 'models', 'best_model', 'bundle.json'))) {
    console.log('WARNING: no trained model bundle - the API will start in degraded mode.');
  }
  console.log(`Starting KRISHIK API at http://localhost:${port}/docs (Ctrl+C to stop)\n`);

  const child = spawn(py, ['-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend',
                           '--host', '127.0.0.1', '--port', String(port)],
                      { cwd: root, stdio: 'inherit', env });
  let stopping = false;
  for (const signal of ['SIGINT', 'SIGTERM']) {
    process.on(signal, () => {
      stopping = true;
      child.kill(signal);
    });
  }
  child.on('error', (error) => {
    console.error(error);
    process.exit(1);
  });
  child.on('exit', (code, signal) => process.exit(stopping ? 0 : code ?? (signal ? 1 : 0)));
} catch (error) {
  console.error(`Could not start the backend: ${error.message}`);
  console.error('Run "python scripts/setup/setup.py" if the Python environment is broken.');
  process.exit(1);
}
