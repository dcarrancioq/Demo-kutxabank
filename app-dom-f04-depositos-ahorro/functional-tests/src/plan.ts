import type { Case, Req } from './types.js';
import { buildValCases } from './val.js';
import { buildRuleCases } from './rules.js';
import { buildFlowCases } from './flows.js';
import { buildAuthCases } from './auth.js';
import { buildMiscCases } from './misc.js';

const INTERNAL =
  /IllegalStateException|IllegalArgumentException|BusinessStepException|NullPointerException|ArithmeticException|UnsupportedOperationException|JobExecutionException|PlatformInternalServerException/;

/** Requisitos sin escenario automatizable: se clasifican con el motivo concreto en lugar de omitirse. */
const residualCase = (r: Req): Case => {
  const t = `${r.title} ${r.description} ${r.component}`;
  let why =
    'La condición depende de datos o estados que el plan no puede provocar de forma reproducible con datos sintéticos por API';
  if (r.role === 'CONSUMER')
    why = `Requisito consumidor: su propietario es ${r.app}; DOM-F04 lo consume a través de contrato y se verifica en el dominio propietario`;
  else if (INTERNAL.test(t))
    why = 'Excepción interna de cálculo o de proceso; no es provocable desde la API con datos válidos';
  else if (/holiday|nonworking|working.day/i.test(t))
    why = 'Requiere calendario de festivos y días no laborables de DOM-F10 (Organización)';
  else if (/center|group\.not\.active|staff|officer/i.test(t))
    why = 'Requiere estados de grupo, centro o empleado gestionados por DOM-F01/DOM-F10';
  else if (/matur|CLOSE Fixed|CLOSE Recurring|Close(Fixed|Recurring)/i.test(t))
    why = 'Requiere que el depósito alcance su vencimiento (avance de fecha de negocio y COB)';
  else if (/accrual|Accrual|journal|gl\b|GLAccount|accounting/i.test(t))
    why = 'Requiere contabilidad periódica (DOM-F07) y reglas contables activas';
  else if (/transfer|Transfer|standing/i.test(t)) why = 'Requiere transferencias entre cuentas de DOM-F06';
  else if (/FORCE_WITHDRAWAL|ForceWithdrawal|StayedLocked/i.test(t))
    why =
      'Requiere activar configuración global de retirada forzosa y estado bloqueado persistente (no reversible en el entorno compartido)';
  else if (/tax|Tax/.test(t)) why = 'Requiere grupos fiscales de DOM-F08/DOM-F07';
  else if (/datatable|Datatable/.test(t)) why = 'Requiere tablas de datos dinámicas (datatables) de DOM-T04';
  else if (/AnnualFee|APPLYANNUALFEE/.test(t))
    why = 'Se ejecuta solo por el job de cuota anual en su fecha de vencimiento';
  else if (/POSTINTERESTASONDATE|AsOnDate/.test(t))
    why = 'Requiere abono de intereses a fecha con fecha pivot y saldo de cierre previo';
  return {
    id: `TC-${r.id}`,
    family: 'Clasificados sin ejecución',
    title: r.title,
    reqs: [r.id],
    actor: r.actors?.[0] ?? 'Sistema',
    precondition: '—',
    data: '—',
    action: '—',
    expected: r.acceptance ?? r.description,
    notExecutable: why,
  };
};

export const buildPlan = (reqs: Req[]) => {
  const cases: Case[] = [
    ...buildValCases(reqs),
    ...buildRuleCases(reqs),
    ...buildFlowCases(reqs),
    ...buildAuthCases(reqs),
    ...buildMiscCases(reqs),
  ];
  const linked = new Set(cases.flatMap((c) => c.reqs));
  for (const r of reqs.filter((x) => !linked.has(x.id))) cases.push(residualCase(r));
  return { cases };
};
