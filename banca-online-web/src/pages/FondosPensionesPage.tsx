import React, { useEffect, useState } from "react";
import { fetchInversionYPrevision } from "../services/apiClient";

export function FondosPensionesPage() {
  const [portfolio, setPortfolio] = useState<any>(null);
  useEffect(() => { fetchInversionYPrevision().then((r) => setPortfolio(r.data)); }, []);
  return (
    <section>
      <h1>Fondos de Inversión, Planes de Pensiones y Seguros</h1>
      <p>Valoración de carteras, aportaciones periódicas a previsión y pólizas activas.</p>
      <pre>{JSON.stringify(portfolio, null, 2)}</pre>
    </section>
  );
}
