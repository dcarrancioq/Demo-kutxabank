import { defineConfig } from 'vitest/config';
export default defineConfig({
  test: {
    name: 'api',
    include: ['test/**/*.test.ts'],
    globalSetup: ['test/global-setup.ts'],
    env: { DATABASE_URL: 'file:./test.db' },
    fileParallelism: false,
  },
});
