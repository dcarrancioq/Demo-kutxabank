package es.banco.cards;

public class CardSettlementService {
    public static final String KAFKA_TOPIC = "bank.cards.authorizations.v1";
    public static final String CORE_SETTLEMENT_QUEUE = "MQ.CORE.ACCOUNTS.REQ";

    public String settleDailyBatch(String brand) {
        return "SETTLED:" + brand + " -> " + CORE_SETTLEMENT_QUEUE;
    }
}
