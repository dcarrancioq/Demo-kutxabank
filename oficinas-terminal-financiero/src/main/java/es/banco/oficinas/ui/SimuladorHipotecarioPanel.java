package es.banco.oficinas.ui;

import es.banco.oficinas.OficinaSoapClient;

public class SimuladorHipotecarioPanel {
    // Simulador hipotecario de oficina conectado a originacion-hipotecas-bpm
    private final String esb = OficinaSoapClient.ESB_ENDPOINT;
    public String renderScreen() {
        return "SimuladorHipotecarioPanel -> " + esb;
    }
}
