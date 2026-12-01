import React, { useEffect, useState } from "react";
import { fetchTarjetas } from "../services/apiClient";

export function TarjetasPage() {
  const [cards, setCards] = useState<any[]>([]);
  useEffect(() => { fetchTarjetas().then((r) => setCards(r.data || [])); }, []);
  return (
    <section>
      <h1>Tarjetas y Medios de Pago</h1>
      <p>Encendido/apagado, límites diarios, consulta de PIN y compras aplazadas.</p>
      <pre>{JSON.stringify(cards, null, 2)}</pre>
    </section>
  );
}
