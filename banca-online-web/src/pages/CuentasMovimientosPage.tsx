import React, { useState } from "react";
import { fetchMovimientos } from "../services/apiClient";

export function CuentasMovimientosPage() {
  const [iban, setIban] = useState("ES00-0000-0000-00-0000000001");
  const [noticeHtml, setNoticeHtml] = useState("");
  const [rows, setRows] = useState<any[]>([]);

  async function load() {
    const res = await fetchMovimientos(iban);
    setRows(res.data.movimientos || []);
    setNoticeHtml(res.data.avisoComercialHtml || "");
  }

  return (
    <section>
      <h1>Cuentas y Movimientos</h1>
      <input value={iban} onChange={(e) => setIban(e.target.value)} />
      <button onClick={load}>Consultar</button>
      {/* IMPERFECCION DE SEGURIDAD: XSS potencial al inyectar HTML sin sanitizar */}
      <div dangerouslySetInnerHTML={{ __html: noticeHtml }} />
      <ul>{rows.map((m, i) => <li key={i}>{m.fecha} - {m.concepto} ({m.importe} EUR)</li>)}</ul>
    </section>
  );
}
