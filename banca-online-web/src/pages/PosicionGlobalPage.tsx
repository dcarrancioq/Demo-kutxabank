import React, { useEffect, useState } from "react";
import { fetchPosicionGlobal } from "../services/apiClient";

export function PosicionGlobalPage() {
  const [data, setData] = useState<any>(null);
  useEffect(() => { fetchPosicionGlobal().then((r) => setData(r.data)); }, []);
  return (
    <main>
      <h1>Posición Global</h1>
      <p>Resumen consolidado de cuentas, hipotecas, tarjetas, fondos y planes de pensiones.</p>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </main>
  );
}
