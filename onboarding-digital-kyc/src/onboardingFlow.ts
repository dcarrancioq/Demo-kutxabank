export const UPSTREAMS = {
  amlScreening: "http://antifraude-aml-engine.internal:8410/api/aml/screen",
  iamSca: "http://iam-autenticacion-sca.internal:8443/auth/sca",
  esbCustomerCreate: "http://esb-orquestacion-soa.internal:8100/mq/customer-create",
};

export async function runOnboarding(dni: string, fullName: string) {
  // 1. OCR y biometría
  // 2. Screening PBC-FT/sanciones en antifraude-aml-engine
  // 3. Firma electrónica en iam-autenticacion-sca
  // 4. Alta de cliente en core-bancario-cobol vía esb-orquestacion-soa
  // IMPERFECCION DE SEGURIDAD: logueo de PII sensible (DNI completo) en texto plano
  console.log("Onboarding iniciado para DNI:", dni, fullName);
  return { status: "CREATED", upstreams: UPSTREAMS };
}
