import { describe, expect, it } from 'vitest';
import { AccountStatus, DOMAIN, EVENTS, OPERATIONS, addPeriod, fdSimulatedMaturity } from '../src';

describe('especificación DOM-F04', () => {
  it('conserva identidad y estado PROPOSED del dominio', () => {
    expect(DOMAIN).toMatchObject({
      id: 'DOM-F04',
      status: 'PROPOSED',
      asIsApplication: 'APP-009 Ahorro y depósitos',
    });
  });
  it('declara las 91 operaciones heredadas y los 12 eventos AsyncAPI', () => {
    expect(OPERATIONS).toHaveLength(91);
    expect(EVENTS).toHaveLength(12);
  });
  it('usa los códigos de estado de SavingsAccountStatusType', () => {
    expect(AccountStatus).toMatchObject({
      SUBMITTED: 100,
      APPROVED: 200,
      ACTIVE: 300,
      CLOSED: 600,
      MATURED: 800,
    });
  });
});

describe('cálculo de intereses', () => {
  it('reproduce el simulador AS-IS de plazo fijo (10.000 € · 3 % · 12 meses · trimestral)', () => {
    expect(fdSimulatedMaturity(10000, 3, 12, 3)).toBeCloseTo(10303.391906640625, 9);
  });
  it('con capitalización anual a 12 meses aplica un único periodo', () => {
    expect(fdSimulatedMaturity(1000, 5, 12, 12)).toBeCloseTo(1050, 9);
  });
  it('periodos incompletos no capitalizan', () => {
    expect(fdSimulatedMaturity(1000, 12, 2, 3)).toBe(1000);
  });
});

describe('fechas', () => {
  it('suma meses con recorte a fin de mes', () => {
    expect(addPeriod('2026-01-31', 1, 2)).toBe('2026-02-28');
    expect(addPeriod('2026-12-15', 1, 2)).toBe('2027-01-15');
  });
});
