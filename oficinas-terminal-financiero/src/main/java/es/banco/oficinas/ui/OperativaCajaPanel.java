package es.banco.oficinas.ui;

import es.banco.oficinas.OficinaSoapClient;

public class OperativaCajaPanel {
    // Ingresos, reintegros y arqueo de caja contra core-bancario-cobol vía ESB
    private final String esb = OficinaSoapClient.ESB_ENDPOINT;
    public String renderScreen() {
        return "OperativaCajaPanel -> " + esb;
    }
}
