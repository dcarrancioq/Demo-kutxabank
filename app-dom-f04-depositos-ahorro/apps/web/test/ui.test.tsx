import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatusBadge, Kpi, statusLabel } from '../src/components/ui';
import { apiDate } from '../src/lib/api';
import { date, isoOf, money } from '../src/lib/format';
import { items } from '../src/lib/data';

describe('componentes', () => {
  it('traduce los estados de cuenta al lenguaje de negocio', () => {
    render(<StatusBadge status={{ id: 300 }} />);
    expect(screen.getByText('Activa')).toBeInTheDocument();
    expect(statusLabel(100)).toBe('Pendiente de aprobación');
    expect(statusLabel(800)).toBe('Vencida');
  });
  it('muestra KPI con etiqueta y valor', () => {
    render(<Kpi label="Saldo vivo" value="1.000 €" />);
    expect(screen.getByText('Saldo vivo')).toBeInTheDocument();
  });
});

describe('formatos', () => {
  it('convierte fechas al formato de la API', () => {
    expect(apiDate('2026-12-08')).toBe('08 December 2026');
  });
  it('lee fechas [y, m, d] de la API', () => {
    expect(isoOf([2026, 3, 5])).toBe('2026-03-05');
    expect(date(null)).toBe('—');
  });
  it('formatea importes en euros', () => {
    expect(money(1234.5).replace(/\s/g, ' ')).toMatch(/1234,50 €|1\.234,50 €/);
  });
  it('normaliza listas y páginas', () => {
    expect(items([1, 2])).toEqual([1, 2]);
    expect(items({ totalFilteredRecords: 1, pageItems: [3] })).toEqual([3]);
    expect(items(null)).toEqual([]);
  });
});
