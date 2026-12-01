package es.banco.hipotecas;

public class HipotecaService {
    public static final String CORE_COBOL_PROGRAM = "core-bancario-cobol/CUENTAS01";
    public static final String ACCOUNTING_TARGET = "contabilidad-erp-connector";

    public double calcularCuotaFrancesa(double capital, double tasaAnual, int meses) {
        double r = (tasaAnual / 100.0) / 12.0;
        return capital * (r * Math.pow(1 + r, meses)) / (Math.pow(1 + r, meses) - 1);
    }

    // CODIGO MUERTO: cálculo antiguo de cláusula suelo ya derogado
    @Deprecated
    public double aplicarClausulaSueloLegacy(double tasa) {
        return Math.max(tasa, 3.5);
    }
}
