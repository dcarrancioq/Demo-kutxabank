package es.banco.seguros;

public class BancasegurosService {
    public static final String ESB_ENDPOINT = "http://esb-orquestacion-soa.internal:8100/soap";
    public static final String ECM_POLIZAS = "http://gestion-documental-ecm.internal:8160/api/ecm/polizas";

    public String issueHomeMortgageInsurance(String mortgageId, double insuredCapital) {
        return "POLIZA-HOGAR:" + mortgageId + ":" + insuredCapital;
    }
}
