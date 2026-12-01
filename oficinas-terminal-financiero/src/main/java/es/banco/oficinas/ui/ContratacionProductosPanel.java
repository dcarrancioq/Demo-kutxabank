package es.banco.oficinas.ui;

import es.banco.oficinas.OficinaSoapClient;

public class ContratacionProductosPanel {
    // Alta de depósitos, fondos, planes de pensiones y seguros vía ESB
    private final String esb = OficinaSoapClient.ESB_ENDPOINT;
    public String renderScreen() {
        return "ContratacionProductosPanel -> " + esb;
    }
}
