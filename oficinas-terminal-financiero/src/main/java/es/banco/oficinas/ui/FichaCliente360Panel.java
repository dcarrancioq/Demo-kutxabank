package es.banco.oficinas.ui;

import es.banco.oficinas.OficinaSoapClient;

public class FichaCliente360Panel {
    // Consulta 360° del cliente en oficina (llama a crm-comercial-360 y esb-orquestacion-soa)
    private final String esb = OficinaSoapClient.ESB_ENDPOINT;
    public String renderScreen() {
        return "FichaCliente360Panel -> " + esb;
    }
}
