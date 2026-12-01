package es.banco.bpm;

public class OriginacionService {
    public static final String SCORING_URL = "http://motor-riesgos-scoring.internal:8400/api/score";
    public static final String MORTGAGE_CORE_URL = "http://gestion-hipotecaria-core.internal:8220/api/mortgages";
    public static final String ESB_URL = "http://esb-orquestacion-soa.internal:8100/soap";
    public static final String ECM_ARCHIVE_PATH = "/ecm/expedientes/hipotecas";

    public String submitMortgage(String customerId, double amount) {
        return "SUBMITTED:" + customerId + ":" + amount;
    }
}
