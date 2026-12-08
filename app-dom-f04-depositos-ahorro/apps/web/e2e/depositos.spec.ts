import { expect, test, type Page } from '@playwright/test';

const login = async (page: Page) => {
  await page.goto('/');
  await page.getByLabel('Usuario').fill('mifos');
  await page.getByLabel('Contraseña').fill(process.env.F04_ADMIN_PASSWORD ?? 'password');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('navigation', { name: 'Principal' })).toBeVisible();
};

test('rechaza credenciales erróneas', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Usuario').fill('mifos');
  await page.getByLabel('Contraseña').fill('incorrecta');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByText('Usuario o contraseña incorrectos')).toBeVisible();
});

test('resumen con KPIs y gráficos', async ({ page }) => {
  await login(page);
  await expect(page.getByRole('heading', { name: 'Todo tu negocio de ahorro, de un vistazo' })).toBeVisible();
  await expect(page.getByText('Saldo vivo')).toBeVisible();
  await expect(page.locator('.recharts-surface').first()).toBeVisible();
  await page.screenshot({ path: 'test-results/screens/dashboard.png', fullPage: true });
});

test('ciclo de vida de una cuenta de ahorro desde la UI', async ({ page }) => {
  await login(page);
  await page.getByRole('button', { name: 'Cuentas de ahorro' }).click();
  await page.getByRole('button', { name: 'Nueva solicitud' }).click();
  const dlg = page.getByRole('dialog');
  await dlg.getByLabel('Titular').selectOption({ index: 1 });
  await dlg.getByLabel('Producto').selectOption({ index: 1 });
  await dlg.getByRole('button', { name: 'Registrar solicitud' }).click();
  await expect(page.getByText(/Solicitud registrada/)).toBeVisible();
  const ops = page.getByLabel('Operaciones');
  await ops.getByRole('button', { name: 'Aprobar' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
  await ops.getByRole('button', { name: 'Activar' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
  await expect(page.getByText('Activa').first()).toBeVisible();
  await ops.getByRole('button', { name: 'Ingresar' }).click();
  await page.getByRole('dialog').getByLabel('Importe (EUR)').fill('250');
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
  await expect(page.getByRole('cell', { name: /250,00/ }).first()).toBeVisible();
  // Regla AS-IS: reintegro superior al saldo → error de negocio con su código.
  await ops.getByRole('button', { name: 'Reintegrar' }).click();
  await page.getByRole('dialog').getByLabel('Importe (EUR)').fill('99999');
  await page.getByRole('dialog').getByRole('button', { name: 'Confirmar' }).click();
  await expect(page.getByText(/insufficient.account.balance/)).toBeVisible();
  await page.screenshot({ path: 'test-results/screens/cuenta.png', fullPage: true });
});

test('simulador de plazo fijo coincide con el cálculo AS-IS', async ({ page }) => {
  await login(page);
  await page.getByRole('button', { name: 'Depósitos a plazo' }).click();
  await expect(page.getByTestId('maturity')).toHaveText(/10\.303,39/);
  await page.screenshot({ path: 'test-results/screens/plazo-fijo.png', fullPage: true });
});

test('productos con tabla de tipos', async ({ page }) => {
  await login(page);
  await page.getByRole('button', { name: 'Productos' }).click();
  await page.getByRole('tab', { name: 'Plazo fijo' }).click();
  await expect(page.getByText('TIN').first()).toBeVisible();
});

test('trazabilidad: 91 operaciones heredadas y 12 eventos', async ({ page }) => {
  await login(page);
  await page.getByRole('button', { name: 'Trazabilidad' }).click();
  await expect(page.getByText('91 / 91')).toBeVisible();
  await page.getByRole('tab', { name: 'Eventos' }).click();
  await expect(page.getByText('SavingsActivate').first()).toBeVisible();
  await page.getByRole('tab', { name: 'Jobs y COB' }).click();
  await expect(page.getByRole('button', { name: 'Ejecutar' }).first()).toBeVisible();
  await page.screenshot({ path: 'test-results/screens/trazabilidad.png', fullPage: true });
});
