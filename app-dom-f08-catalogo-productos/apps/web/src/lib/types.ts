export type KV = { key: string; count: number };
export type Summary = {
  counts: Record<string, number>;
  deployment: { family: string; ACTIVE: number; SCHEDULED: number; CLOSED: number }[];
  chargesByAppliesTo: { name: string; fees: number; penalties: number }[];
  loanPricing: {
    name: string;
    fullName: string;
    rate: number;
    minRate: number;
    maxRate: number;
    floating: boolean;
    principal: number;
    maxPrincipal: number;
    charges: number;
  }[];
  taxes: { name: string; percentage: number; history: number }[];
  floatingRates: {
    name: string;
    base: boolean;
    periods: { fromDate: string; rate: number; differential: boolean }[];
  }[];
  charts: { name: string; slabs: { label: string; rate: number }[] }[];
  shares: {
    name: string;
    issued: number;
    total: number;
    capital: number;
    prices: { fromDate: string; value: number }[];
  }[];
};
export type ContractOp = {
  method: string;
  path: string;
  operationId: string;
  summary: string;
  asIsApplication: string;
  asIsClass: string;
  requirements: string[];
  implemented: boolean;
  note: string | null;
};
export type Trace = {
  domain: { id: string; name: string; status: string; source: string };
  functionalRequirements: {
    id: string;
    title: string;
    description: string;
    sourceRequirementCount: number;
    sourceApplications: string[];
    mappingTypes: Record<string, number>;
    status: string;
    operations: string[];
  }[];
  inherited: {
    total: number;
    byCapability: KV[];
    byType: KV[];
    byMappingType: KV[];
    byApplication: KV[];
    byApproval: KV[];
  };
  contract: {
    openapi: string;
    total: number;
    implemented: number;
    operations: ContractOp[];
    extensions: { method: string; url: string; operationId: string; note: string }[];
  };
  tables: { name: string; columns: number; requirement: string }[];
  fieldRules: { resource: string; field: string; requirement: string }[];
  businessRules: { code: string; requirement: string; resource: string; http: number }[];
};
