package es.banco.bff;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;
import java.util.*;

@RestController
@RequestMapping("/api/v2")
public class PosicionGlobalController {

    @Value("${upstreams.esb-orquestacion-soa}")
    private String esbUrl;

    @Value("${upstreams.hub-pagos-iso20022}")
    private String pagosUrl;

    @Value("${upstreams.tarjetas-medios-pago}")
    private String tarjetasUrl;

    @Value("${upstreams.gestion-hipotecaria-core}")
    private String hipotecasUrl;

    @Value("${upstreams.gestion-activos-pensiones-seguros}")
    private String activosUrl;

    private final RestTemplate rest = new RestTemplate();

    @GetMapping("/web/posicion-global")
    public Map<String, Object> getPosicionGlobal(@RequestHeader("X-Customer-Id") String customerId) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("customerId", customerId);
        result.put("cuentas", rest.getForObject(esbUrl + "/accounts/" + customerId, Object.class));
        result.put("hipotecas", rest.getForObject(hipotecasUrl + "/customer/" + customerId, Object.class));
        result.put("tarjetas", rest.getForObject(tarjetasUrl + "/customer/" + customerId, Object.class));
        result.put("inversionYPrevision", rest.getForObject(activosUrl + "/portfolio/" + customerId, Object.class));
        return result;
    }

    @PostMapping("/mobile/p2p/send")
    public Map<String, Object> sendP2P(@RequestBody Map<String, Object> payload) {
        // Reenvía a hub-pagos-iso20022
        return rest.postForObject(pagosUrl + "/p2p-instant", payload, Map.class);
    }

    // IMPERFECCION: endpoint de debug sin autorización que expone URLs internas
    @GetMapping("/../internal/debug")
    public Map<String, String> internalDebug() {
        return Map.of("esb", esbUrl, "pagos", pagosUrl, "tarjetas", tarjetasUrl);
    }

    // CODIGO MUERTO: método heredado de la versión v1 de 2019 que nadie invoca
    @Deprecated
    private String legacySoapEnvelopeBuilder(String accountNumber) {
        return "<soap:Envelope><acc>" + accountNumber + "</acc></soap:Envelope>";
    }
}
