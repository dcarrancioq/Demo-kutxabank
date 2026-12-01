package es.banco.valores;

public class CustodySettlementService {
    public static final String MARKETS_BRIDGE = "http://tesoreria-mercados-adapter.internal:8310";
    public static final String ACCOUNTING_GL = "contabilidad-erp-connector:/mft/inbound/custody-gl";

    public String settleEquityOrder(String isin, int shares) {
        return "SWIFT-MT541:" + isin + ":" + shares;
    }
}
