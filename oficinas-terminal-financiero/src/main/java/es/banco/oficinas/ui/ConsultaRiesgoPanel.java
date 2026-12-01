package es.banco.oficinas.ui;

import es.banco.oficinas.OficinaSoapClient;

public class ConsultaRiesgoPanel {
    // Consulta de límite de riesgo y alertas de morosidad del cliente
    private final String esb = OficinaSoapClient.ESB_ENDPOINT;
    public String renderScreen() {
        return "ConsultaRiesgoPanel -> " + esb;
    }
}
