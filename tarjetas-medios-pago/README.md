# tarjetas-medios-pago
Switch de autorización ISO 8583 (en C) y servicio de liquidación/tokenización de tarjetas (en Java).
Atiende peticiones 24x7 desde ATM/TPV (`oficinas-terminal-financiero`) y `bff-canales-digitales`; publica autorizaciones en `event-streaming-platform` para `antifraude-aml-engine` y liquida saldos en `core-bancario-cobol`.
