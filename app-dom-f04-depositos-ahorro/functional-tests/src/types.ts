import type { Http, Resp, Target } from './http.js';
import type { Ops, World } from './fixtures.js';

export type Req = {
  id: string;
  role: 'OWNER' | 'CONSUMER';
  app: string;
  type: string;
  mapping: string;
  capability: string;
  applicability: string;
  title: string;
  description: string;
  component: string;
  constraints: string[] | null;
  inputs: string | null;
  decisionRules: string[] | null;
  permission: string | null;
  relatedCommand: string | null;
  actors: string[];
  acceptance: string | null;
  evidence: string | null;
  file: string | null;
  lines: string | null;
};

export type CaseVerdict = 'PASS' | 'FAIL' | 'NOT_EXECUTABLE' | 'NOT_ACCESSIBLE' | 'NOT_OBSERVED' | 'UNKNOWN';

export type Outcome = { verdict: CaseVerdict; observed: string; evidence?: string[] };

export type Ctx = {
  h: Http;
  w: World;
  ops: Ops;
  target: Target;
  /** Fixture perezosa compartida por varios casos (se crea una sola vez por ejecución). */
  lazy<T>(key: string, make: () => Promise<T>): Promise<T>;
  /** Activa la comprobación de eventos externos (solo cuando el entorno los expone). */
  events(): Promise<{ type: string; aggregateRootId: number | null }[] | null>;
};

export type Case = {
  id: string;
  family: string;
  title: string;
  reqs: string[];
  actor: string;
  precondition: string;
  data: string;
  action: string;
  expected: string;
  /** Motivo por el que el caso no puede ejecutarse en ningún entorno (se clasifica sin ejecutar). */
  notExecutable?: string;
  run?: (ctx: Ctx) => Promise<Outcome>;
};

export const pass = (observed: string, evidence: string[] = []): Outcome => ({
  verdict: 'PASS',
  observed,
  evidence,
});
export const fail = (observed: string, evidence: string[] = []): Outcome => ({
  verdict: 'FAIL',
  observed,
  evidence,
});
export const expectStatus = (r: Resp, ok: (s: number) => boolean) => ok(r.status);
