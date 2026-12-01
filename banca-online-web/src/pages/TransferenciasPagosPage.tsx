import React, { useState } from "react";
import { sendTransferenciaSepa } from "../services/apiClient";

export function TransferenciasPagosPage() {
  const [destino, setDestino] = useState("");
  const [importe, setImporte] = useState(0);
  const [inmediata, setInmediata] = useState(true);
  return (
    <section>
      <h1>Transferencias SEPA e Inmediatas</h1>
      <input value={destino} onChange={(e) => setDestino(e.target.value)} placeholder="IBAN destino" />
      <input type="number" value={importe} onChange={(e) => setImporte(Number(e.target.value))} />
      <button onClick={() => sendTransferenciaSepa({ origen: "ES00-0001", destino, importe, inmediata })}>
        Firmar y Enviar
      </button>
    </section>
  );
}
