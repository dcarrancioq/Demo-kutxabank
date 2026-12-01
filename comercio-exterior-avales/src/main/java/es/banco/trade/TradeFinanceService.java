package es.banco.trade;

public class TradeFinanceService {
    public static final String AML_SANCTIONS = "http://antifraude-aml-engine.internal:8410/api/aml/screen";
    public static final String PAYMENTS_HUB = "http://hub-pagos-iso20022.internal:8200/api/payments/swift";

    public String issueLetterOfCredit(String exporter, double amountUsd) {
        return "SWIFT-MT700:" + exporter + ":" + amountUsd;
    }
}
