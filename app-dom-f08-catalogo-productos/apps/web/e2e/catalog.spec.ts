import { expect, test } from '@playwright/test';

test.describe('DOM-F08 Catálogo de Productos y Precios', () => {
  test('cuadro de mando con KPIs, gráficos y cobertura del contrato', async ({ page }) => {
    await page.goto('/');
    await expect(
      page.getByRole('heading', { name: 'Catálogo de Productos y Precios', level: 1 }),
    ).toBeVisible();
    await expect(page.getByTestId('kpi-products')).toContainText('10');
    await expect(page.getByTestId('kpi-coverage')).toContainText('99 %');
    await expect(page.locator('.recharts-surface').first()).toBeVisible();
    expect(await page.locator('.recharts-surface').count()).toBeGreaterThanOrEqual(6);
  });

  test('crea un producto de préstamo, lo consulta y simula su cuadro', async ({ page }) => {
    await page.goto('/#/loans');
    await page.getByRole('button', { name: 'Nuevo producto de préstamo' }).click();
    const form = page.getByTestId('form-loanProduct');
    await form.getByLabel('Nombre', { exact: true }).fill('Préstamo Reforma Hogar');
    await form.getByLabel('Nombre corto').fill('PRH');
    await form.getByLabel('Identificador externo').fill('LP-PRH');
    await form.getByLabel('Principal mínimo').fill('3000');
    await form.getByLabel('Principal por defecto').fill('15000');
    await form.getByLabel('Principal máximo').fill('50000');
    await form.getByLabel('Nº cuotas por defecto').fill('60');
    await form.getByLabel('Tipo por defecto').fill('6.25');
    await form.getByRole('button', { name: 'Gastos de estudio' }).click();
    await form.getByRole('button', { name: 'Crear' }).click();
    await expect(page.getByRole('status')).toContainText('creado');
    await page.getByRole('cell', { name: /Préstamo Reforma Hogar/ }).click();
    await expect(page.getByRole('dialog')).toContainText('PRH');
    await page.getByRole('tab', { name: 'Simulador' }).click();
    await expect(page.getByTestId('simulator').locator('.recharts-surface').first()).toBeVisible();
    await page.getByRole('tab', { name: /Cargos/ }).click();
    await expect(page.getByRole('dialog')).toContainText('Gastos de estudio');
  });

  test('preserva la validación AS-IS: nombre corto duplicado y tipo flotante sin requisitos', async ({
    page,
  }) => {
    await page.goto('/#/loans');
    await page.getByRole('button', { name: 'Nuevo producto de préstamo' }).click();
    const form = page.getByTestId('form-loanProduct');
    await form.getByLabel('Nombre', { exact: true }).fill('Duplicado');
    await form.getByLabel('Nombre corto').fill('HIPV');
    await form.getByLabel('Principal por defecto').fill('1000');
    await form.getByLabel('Nº cuotas por defecto').fill('12');
    await form.getByLabel('Vinculado a tipo flotante').check();
    await form.getByRole('button', { name: 'Crear' }).click();
    await expect(page.getByRole('alert')).toContainText('validación compartida');
    await expect(form.getByTestId('error-isLinkedToFloatingInterestRates')).toContainText(
      'supported.only.for.declining.balance',
    );
    await expect(form.getByTestId('error-floatingRatesId')).toBeVisible();
    await form.getByLabel('Vinculado a tipo flotante').uncheck();
    await form.getByLabel('Tipo por defecto').fill('5');
    await form.getByRole('button', { name: 'Crear' }).click();
    await expect(page.getByRole('alert')).toContainText('error.msg.product.loan.duplicate.short.name');
  });

  test('cargos: filtra momentos de cobro por ámbito e impide borrar cargos en uso', async ({ page }) => {
    await page.goto('/#/charges');
    await page.getByRole('cell', { name: 'Comisión de apertura' }).click();
    await page.getByRole('button', { name: 'Eliminar' }).click();
    await expect(page.getByRole('status')).toContainText('No se puede eliminar');
    await page.keyboard.press('Escape');
    await page.getByRole('button', { name: 'Nuevo cargo' }).click();
    const form = page.getByTestId('form-charge');
    await form.getByLabel('Aplica a').selectOption({ label: 'Acciones' });
    const options = await form.getByLabel('Momento de cobro').locator('option').allTextContents();
    expect(options).toEqual([
      '—',
      'Activación de cuenta de acciones',
      'Compra de acciones',
      'Reembolso de acciones',
    ]);
  });

  test('impuestos: cambiar porcentaje genera histórico', async ({ page }) => {
    await page.goto('/#/taxes');
    await page.getByRole('button', { name: 'Nuevo componente' }).click();
    const form = page.getByTestId('form-taxComponent');
    await form.getByLabel('Nombre', { exact: true }).fill('Tasa E2E');
    await form.getByLabel('Porcentaje').fill('4');
    await form.getByRole('button', { name: 'Crear' }).click();
    await page.getByRole('cell', { name: 'Tasa E2E' }).click();
    await page.getByRole('button', { name: 'Modificar' }).click();
    const edit = page.getByTestId('form-taxComponent');
    await edit.getByLabel('Nuevo porcentaje', { exact: true }).fill('5');
    const future = new Date(Date.now() + 7 * 864e5).toISOString().slice(0, 10);
    await edit.getByLabel('Vigencia del nuevo porcentaje').fill(future);
    await edit.getByRole('button', { name: 'Guardar cambios' }).click();
    await page.getByRole('cell', { name: 'Tasa E2E' }).click();
    await expect(page.getByTestId('tax-history')).toContainText('4 %');
  });

  test('acciones: aprobar dividendo una sola vez', async ({ page }) => {
    await page.goto('/#/shares');
    await page.getByRole('cell', { name: /Aportaciones Cooperativas/ }).click();
    const row = page.getByTestId('dividends').getByRole('row').filter({ hasText: 'Iniciado' }).first();
    await row.getByRole('button', { name: 'Aprobar' }).click();
    await expect(page.getByRole('status')).toContainText('Dividendo aprobado');
  });

  test('trazabilidad y contrato OpenAPI 3.1', async ({ page, request }) => {
    await page.goto('/#/trace');
    await expect(page.getByTestId('fr-list')).toContainText('DOM-F08-FR-001');
    await page.getByRole('tab', { name: /Contrato API/ }).click();
    await expect(page.getByTestId('contract-table')).toContainText('No implementada');
    const doc = await (await request.get('/openapi.json')).json();
    expect(doc.openapi).toBe('3.1.0');
    expect((await request.get('/docs/')).status()).toBe(200);
  });
});
