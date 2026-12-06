# Decisiones de arquitectura (PROPOSED)

- **ADR-001**: arquitectura orientada a dominios con 10 dominios de negocio, 3 habilitadores y 1 de soporte (ver domain-inventory.csv).
- **ADR-002**: mapping a nivel de requisito individual, many-to-many (as-is-to-to-be-traceability.csv); una aplicación puede repartirse entre varios dominios.
- **ADR-003**: el BFF y los canales no contienen lógica de producto; la posición global se compone desde DOM-003/004/006/007.
- **ADR-004**: el gateway, ESB, eventos y MFT se tratan como capacidades de plataforma (DOM-013) sin fijar tecnología.
- **ADR-005**: autoridad única de escritura por entidad (data-ownership-matrix.csv); el core (DOM-003) mantiene la autoridad de saldo durante la transición.
- **ADR-006**: el código muerto y las rutas deshabilitadas se clasifican RETIRE_CANDIDATE y no se migran sin confirmación.
- **ADR-007**: los findings CRITICAL/HIGH se convierten en requisitos técnicos obligatorios del dominio receptor.
- **ADR-008**: no se asume stack, plataforma ni proveedor cloud (parámetros del usuario no especificados).
