import React, { useState } from "react";
import { API_GATEWAY_BASE } from "../services/apiClient";

export function LoginSCAPage() {
  const [dni, setDni] = useState("");
  const [pin, setPin] = useState("");
  const [otp, setOtp] = useState("");

  async function handleLogin() {
    // Autenticación contra iam-autenticacion-sca vía api-gateway-config
    const res = await fetch(`${API_GATEWAY_BASE}/auth/sca/login`, {
      method: "POST",
      body: JSON.stringify({ dni, pin, otp }),
    });
    const data = await res.json();
    window.localStorage.setItem("bank_session_jwt", data.token);
  }

  return (
    <section>
      <h1>Acceso Banca Online (SCA)</h1>
      <input value={dni} onChange={(e) => setDni(e.target.value)} placeholder="DNI / NIF" />
      <input type="password" value={pin} onChange={(e) => setPin(e.target.value)} placeholder="Clave de acceso" />
      <input value={otp} onChange={(e) => setOtp(e.target.value)} placeholder="Código OTP / Firma" />
      <button onClick={handleLogin}>Entrar</button>
    </section>
  );
}
