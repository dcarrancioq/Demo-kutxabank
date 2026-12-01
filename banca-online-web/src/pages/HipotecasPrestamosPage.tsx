import React, { useEffect, useState } from "react";
import { fetchHipotecas } from "../services/apiClient";

export function HipotecasPrestamosPage() {
  const [hipotecas, setHipotecas] = useState<any[]>([]);
  useEffect(() => { fetchHipotecas().then((r) => setHipotecas(r.data || [])); }, []);
  return (
    <section>
      <h1>Hipotecas y Préstamos</h1>
      <p>Capital pendiente, cuadro de amortización, tipo de interés y solicitud de amortización anticipada.</p>
      <pre>{JSON.stringify(hipotecas, null, 2)}</pre>
    </section>
  );
}
