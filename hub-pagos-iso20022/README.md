# hub-pagos-iso20022
Hub central de pagos nacionales e internacionales (SEPA SCT, Pagos Inmediatos, Adeudos SDD, Pagos Móviles P2P y mensajería ISO 20022).
Recibe órdenes desde `bff-canales-digitales`, `portal-open-banking-psd2` y `esb-orquestacion-soa`; valida en tiempo real con `antifraude-aml-engine`, asienta en `core-bancario-cobol` y publica eventos en `event-streaming-platform`.
