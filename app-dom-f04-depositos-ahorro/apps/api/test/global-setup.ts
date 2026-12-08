import { execSync } from 'node:child_process';
import { rmSync } from 'node:fs';
import { resolve } from 'node:path';

export default function setup() {
  const cwd = resolve(import.meta.dirname, '..');
  rmSync(resolve(cwd, 'prisma/test.db'), { force: true });
  const env = { ...process.env, DATABASE_URL: 'file:./test.db' };
  execSync('npx prisma migrate deploy', { cwd, env, stdio: 'ignore' });
  execSync('npx tsx src/seed.ts', { cwd, env, stdio: 'ignore' });
}
