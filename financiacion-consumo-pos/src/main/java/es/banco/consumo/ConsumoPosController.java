package es.banco.consumo;

public class ConsumoPosController {
    public static final String SCORING_ENDPOINT = "http://motor-riesgos-scoring.internal:8400/api/score/instant";
    public static final String ESB_CORE_ENDPOINT = "http://esb-orquestacion-soa.internal:8100/soap";

    public String simulatePosLoan(String merchantId, double amount, int months) {
        return "POS_SIM:" + merchantId + ":" + amount + "x" + months;
    }
}
