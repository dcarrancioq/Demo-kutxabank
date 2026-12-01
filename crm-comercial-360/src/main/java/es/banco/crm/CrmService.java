package es.banco.crm;

public class CrmService {
    public static final String MDM_SOURCE = "plataforma-datos-lakehouse/mdm_golden_record";
    public static final String ESB_TARGET = "http://esb-orquestacion-soa.internal:8100/soap";
    public static final String BPM_TARGET = "http://originacion-hipotecas-bpm.internal:8150/api/bpm";

    public String getCustomer360(String customerId) {
        return "CRM360:" + customerId + " <- " + MDM_SOURCE;
    }

    // CODIGO MUERTO: conector de campañas SMS heredado
    private void sendLegacySmsCampaign(String phone) {
        // Sin uso desde migración a notificaciones push
    }
}
