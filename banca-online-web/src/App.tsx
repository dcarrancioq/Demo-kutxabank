import React from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { LoginSCAPage } from "./pages/LoginSCAPage";
import { PosicionGlobalPage } from "./pages/PosicionGlobalPage";
import { CuentasMovimientosPage } from "./pages/CuentasMovimientosPage";
import { TransferenciasPagosPage } from "./pages/TransferenciasPagosPage";
import { HipotecasPrestamosPage } from "./pages/HipotecasPrestamosPage";
import { TarjetasPage } from "./pages/TarjetasPage";
import { FondosPensionesPage } from "./pages/FondosPensionesPage";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginSCAPage />} />
        <Route path="/" element={<PosicionGlobalPage />} />
        <Route path="/cuentas" element={<CuentasMovimientosPage />} />
        <Route path="/transferencias" element={<TransferenciasPagosPage />} />
        <Route path="/hipotecas" element={<HipotecasPrestamosPage />} />
        <Route path="/tarjetas" element={<TarjetasPage />} />
        <Route path="/inversion" element={<FondosPensionesPage />} />
      </Routes>
    </BrowserRouter>
  );
}
