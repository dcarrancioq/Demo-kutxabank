export const MOBILE_GATEWAY_URL = "https://api.banco-tradicional.local/api/v2/mobile";

// IMPERFECCION DE SEGURIDAD: certificate pinning deshabilitado en compilación de producción
export const TLS_PINNING_ENABLED = false;

export async function sendP2P(phone: string, amount: number, concept: string) {
  return fetch(`${MOBILE_GATEWAY_URL}/p2p/send`, {
    method: "POST",
    body: JSON.stringify({ phone, amount, concept }),
  });
}
