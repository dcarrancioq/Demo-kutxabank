// Ejecuta los quality gates de DOM-F04 y registra el resultado en functional-tests/results/quality-gates.json.
import { execSync, spawn } from 'node:child_process';
import { rmSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const gates = [];
const run = (name, cmd, opts = {}) => {
  const t0 = Date.now();
  let ok = true;
  let out = '';
  try {
    out = execSync(cmd, {
      cwd: opts.cwd ?? root,
      env: { ...process.env, ...opts.env },
      stdio: 'pipe',
      maxBuffer: 64 << 20,
    }).toString();
  } catch (e) {
    ok = false;
    out = `${e.stdout ?? ''}${e.stderr ?? ''}`;
  }
  const tail = out.trim().split('\n').slice(-6).join('\n');
  gates.push({
    gate: name,
    command: cmd,
    result: ok ? 'PASS' : 'FAIL',
    seconds: Math.round((Date.now() - t0) / 100) / 10,
    evidence: tail,
  });
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}`);
};

run('ESLint', 'npx eslint .');
run('Prettier', 'npx prettier --check .');
run('TypeScript (typecheck)', 'npm run typecheck');
run('Vitest (unitarias shared/api/web)', 'npx vitest run');
run('Build (Vite + tsup)', 'npm run build');

// Health y OpenAPI 3.1 sobre el artefacto construido (dist) con una base SQLite efímera.
const api = resolve(root, 'apps/api');
rmSync(resolve(api, 'prisma/gates.db'), { force: true });
execSync('npx prisma migrate deploy', {
  cwd: api,
  env: { ...process.env, DATABASE_URL: 'file:./gates.db' },
  stdio: 'ignore',
});
const srv = spawn('node', ['dist/server.js'], {
  cwd: api,
  env: { ...process.env, DATABASE_URL: 'file:./gates.db', PORT: '4350' },
  stdio: 'ignore',
});
let health = null;
for (let i = 0; i < 60 && !health; i++) {
  await new Promise((r) => setTimeout(r, 500));
  health = await fetch('http://127.0.0.1:4350/health')
    .then((r) => r.text())
    .catch(() => null);
}
gates.push({
  gate: 'Health del backend (dist)',
  command: 'GET /health',
  result: health?.includes('"UP"') ? 'PASS' : 'FAIL',
  evidence: health ?? 'sin respuesta',
});
const spec = await fetch('http://127.0.0.1:4350/openapi.json').then((r) => r.text());
writeFileSync('/tmp/f04-gates-openapi.json', spec);
run(
  'Validación OpenAPI 3.1 (openapi-spec-validator)',
  `python3 -c "import json;from openapi_spec_validator.validation.validators import OpenAPIV31SpecValidator as V;d=json.load(open('/tmp/f04-gates-openapi.json'));e=list(V(d).iter_errors());ops=[o for p in d['paths'].values() for o in p.values()];print('openapi',d['openapi'],'operaciones',len(ops),'heredadas',sum(1 for o in ops if o.get('x-inherited-operation')),'errores',len(e));exit(1 if e or d['openapi']!='3.1.0' else 0)"`,
);
srv.kill();
rmSync(resolve(api, 'prisma/gates.db'), { force: true });

run('Playwright (UI/E2E)', 'npx playwright test');
writeFileSync(
  resolve(root, 'functional-tests/results/quality-gates.json'),
  JSON.stringify({ executedAt: new Date().toISOString(), node: process.version, gates }, null, 2),
);
