package es.banco.empresas;

public class EmpresasCreditoService {
    public static final String ESB_CORE = "http://esb-orquestacion-soa.internal:8100/soap";
    public static final String RISK_SCORING = "http://motor-riesgos-scoring.internal:8400/api/corporate-rating";
    public static final String ECM_URL = "http://gestion-documental-ecm.internal:8160/api/ecm";

    public String createConfirmingLine(String cif, double limitEur) {
        return "CONFIRMING:" + cif + ":" + limitEur;
    }
}
