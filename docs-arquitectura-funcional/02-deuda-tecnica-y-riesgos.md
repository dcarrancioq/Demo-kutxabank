# Registro Conocido de Deuda Técnica (AS-IS)

- **Core Mainframe (`core-bancario-cobol`)**: presencia de párrafos COBOL históricos sin uso y dependencia fuerte de ventanas batch EOD.
- **Oficinas (`oficinas-terminal-financiero`)**: cliente Java Swing heredado acoplado a SOAP/ESB y caché SQL local pendiente de auditoría.
- **Integración (`api-gateway-config` / `esb-orquestacion-soa`)**: convivencia de rutas v1 heredadas y endpoints internos que requieren revisión de seguridad.
- **Plataforma de Datos (`plataforma-datos-lakehouse`)**: convivencia de ingesta batch nocturna tradicional con pipelines CDC en tiempo real hacia el Lago de Datos.
