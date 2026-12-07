<?php
namespace Espo\Custom\Services;

/**
 * Synthetic Banking Landscape Integration Client for `crm-comercial-360` (`espocrm`).
 */
class BankingLandscapeClient
{
    public const SOURCE_APP = 'crm-comercial-360';

    public const OUTBOUND_DEPENDENCIES = [
        ['targetApp' => 'mdm-dato-maestro-cliente', 'protocol' => 'REST/JSON', 'endpoint' => 'https://mdm-dato-maestro-cliente.bank.internal/api/v1/customers', 'purpose' => 'Sincronización de dato único de cliente (Golden Record)'],
        ['targetApp' => 'esb-orquestacion-soa', 'protocol' => 'SOAP/REST', 'endpoint' => 'http://esb-orquestacion-soa.bank.internal:8080/services/customer-positions', 'purpose' => 'Posición consolidada de productos del cliente'],
        ['targetApp' => 'orquestacion-bpm-reglas', 'protocol' => 'REST/JSON', 'endpoint' => 'https://orquestacion-bpm-reglas.bank.internal/flowable-rest/service/runtime/process-instances', 'purpose' => 'Lanzamiento de expedientes comerciales y reclamaciones'],
        ['targetApp' => 'gestion-documental-ecm', 'protocol' => 'REST/CMIS', 'endpoint' => 'https://gestion-documental-ecm.bank.internal/api/documents/crm', 'purpose' => 'Consulta de contratos y ofertas entregadas']
    ];

    public const INBOUND_CONSUMERS = [
        ['sourceApp' => 'banca-online-web', 'protocol' => 'REST/JSON', 'contract' => 'Ofertas comerciales y datos de gestor'],
        ['sourceApp' => 'bff-canales-digitales', 'protocol' => 'REST/JSON', 'contract' => 'Perfil comercial en canales digitales'],
        ['sourceApp' => 'banca-privada-patrimonios', 'protocol' => 'REST/JSON', 'contract' => 'Seguimiento de clientes VIP'],
        ['sourceApp' => 'oficinas-terminal-financiero', 'protocol' => 'REST/JSON', 'contract' => 'Gestión comercial de red de sucursales'],
        ['sourceApp' => 'contact-center-ivr-bots', 'protocol' => 'REST/JSON', 'contract' => 'Identificación y registro de interacciones telefónicas']
    ];

    public function resolveEndpoint(string $targetApp): ?string
    {
        foreach (self::OUTBOUND_DEPENDENCIES as $dep) {
            if ($dep['targetApp'] === $targetApp) {
                return $dep['endpoint'];
            }
        }
        return null;
    }
}
