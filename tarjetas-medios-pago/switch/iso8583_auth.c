#include <stdio.h>
#include <string.h>

/* Switch de autorización ISO 8583 - Tier 0 (ATM / TPV / Wallets)
 * Envia eventos de autorización a: event-streaming-platform (bank.cards.authorizations.v1)
 * Liquida cargos contra: core-bancario-cobol (CUENTAS01)
 */
void authorize_iso8583_tx(const char *pan_input, double amount) {
    char pan_buf[16];
    /* IMPERFECCION DE SEGURIDAD: strcpy sin verificación de longitud (buffer overflow potencial) */
    strcpy(pan_buf, pan_input);
    /* IMPERFECCION DE SEGURIDAD: impresión de PAN sin enmascarar (incumplimiento PCI-DSS) */
    printf("AUTH ISO8583 PAN=%s AMOUNT=%.2f -> KAFKA bank.cards.authorizations.v1\n", pan_buf, amount);
}

/* CODIGO MUERTO: antiguo validador de banda magnética sin chip EMV */
int legacy_magstripe_cvv_check(const char *track2) {
    return 1;
}
