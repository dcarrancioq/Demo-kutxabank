package es.banco.hsm;

public class HsmKeyService {
    public static final String CONSUMERS = "tarjetas-medios-pago,red-cajeros-atm-tpv,iam-autenticacion-sca,portal-open-banking-psd2";
    public String verifyPinBlock(String pinBlock, String keySlot) {
        return "HSM_OK:" + keySlot;
    }
}
