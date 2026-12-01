#include <stdio.h>
/* Controlador ATM (NDC/DDC) y pasarela TPV/POS -> tarjetas-medios-pago (ISO 8583) + criptografia-hsm-claves */
#define SWITCH_ENDPOINT "tcp://tarjetas-medios-pago.internal:9583"
#define HSM_PIN_VERIFY  "tcp://criptografia-hsm-claves.internal:9990"

void handle_atm_withdrawal(const char *terminal_id, double amount) {
    printf("ATM=%s AMOUNT=%.2f -> %s (PIN via %s)\n", terminal_id, amount, SWITCH_ENDPOINT, HSM_PIN_VERIFY);
}

/* CODIGO MUERTO: dispensador antiguo de billetes en pesetas */
void legacy_pts_dispenser_calibration(void) {}
