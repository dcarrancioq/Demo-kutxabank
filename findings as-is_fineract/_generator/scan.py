"""Static pattern scan (read-only) used by the 341-point technology assessment.

Every pattern is executed with `git grep` over the Fineract checkout at COMMIT.
Positive hits keep file/line; negative results keep the query, scope and date
(negative-search evidence, section 19.1 of the master prompt).
"""
import collections
import subprocess

from common import SRC, WORK, TODAY, app_for_path, wjson

PATTERNS = {
    # key: (regex, pathspec, description)
    "soap_wsdl": (r"\.wsdl\b|javax\.xml\.ws|jakarta\.xml\.ws|SOAPMessage|@WebService", "*.java *.xml *.gradle", "Web Services SOAP / WSDL"),
    "grpc_rpc": (r"io\.grpc|\.proto\b|@GrpcService", "*.java *.gradle", "gRPC / RPC"),
    "corba_rmi": (r"java\.rmi|org\.omg\.CORBA|UnicastRemoteObject", "*.java", "CORBA / RMI / COM"),
    "ftp": (r"FTPClient|org\.apache\.commons\.net\.ftp|JSch|sftp://|ftp://", "*.java *.properties *.yml *.yaml", "FTP / SFTP / FTPS"),
    "rabbit_ibmmq": (r"com\.rabbitmq|spring-rabbit|com\.ibm\.mq|com\.ibm\.msg", "*.java *.gradle", "RabbitMQ / IBM MQ"),
    "esb_ipaas": (r"org\.apache\.camel|mulesoft|org\.springframework\.integration", "*.java *.gradle", "ESB / iPaaS"),
    "socket": (r"new Socket\(|ServerSocket|DatagramSocket", "*.java", "Sockets TCP/IP directos"),
    "stored_proc": (r"(?i)create\s+(or\s+replace\s+)?(procedure|function)\b|StoredProcedure|SimpleJdbcCall|\{\s*call ", "*.java *.xml *.sql", "Stored procedures / funciones"),
    "trigger": (r"(?i)create\s+(or\s+replace\s+)?trigger\b|<createTrigger|createTrigger", "*.xml *.sql", "Triggers de base de datos"),
    "views": (r"(?i)create\s+(or\s+replace\s+)?(materialized\s+)?view\b|<createView", "*.xml *.sql", "Vistas / vistas materializadas"),
    "db_link": (r"(?i)dblink|database link|postgres_fdw|federated", "*.xml *.sql *.java", "Database links / FDW"),
    "sequences": (r"<createSequence|(?i)nextval\(|GenerationType\.SEQUENCE|GenerationType\.IDENTITY|autoIncrement=\"true\"", "*.java *.xml", "Secuencias / identificadores autoincrementales"),
    "native_sql_jdbc": (r"JdbcTemplate|NamedParameterJdbcTemplate|createNativeQuery", "*.java", "SQL nativo vía JDBC"),
    "dynamic_sql_concat": (r"\"\s*(select|SELECT|update|UPDATE|delete|DELETE|insert|INSERT)\b[^\"]*\"\s*\+", "*.java", "Construcción de SQL por concatenación"),
    "sql_dialect": (r"DatabaseSpecificSQLGenerator|DatabaseTypeResolver|isMySql\(\)|isPostgreSQL\(\)|dbms=\"(postgresql|mysql|mariadb)\"", "*.java *.xml", "SQL/DDL específico de motor"),
    "isolation": (r"Isolation\.|TRANSACTION_ISOLATION|isolation\s*=", "*.java *.properties", "Niveles de aislamiento"),
    "locking": (r"@Lock\(|LockModeType|SELECT .* FOR UPDATE|PESSIMISTIC_|@Version\b|OptimisticLock", "*.java", "Bloqueos / concurrencia optimista-pesimista"),
    "cache": (r"@Cacheable|@CacheEvict|CacheManager|ehcache|caffeine|Caffeine", "*.java *.gradle *.xml *.properties", "Caché y su invalidación"),
    "circuit_breaker": (r"CircuitBreaker|@Retry\b|RetryTemplate|@Retryable|resilience4j", "*.java *.gradle *.properties", "Circuit breakers / reintentos"),
    "timeouts": (r"(?i)(connect|read|request|socket)[-_.]?timeout", "*.java *.properties *.yml", "Timeouts configurados"),
    "idempotency": (r"(?i)idempotency|Idempotency-Key|IdempotencyKey", "*.java *.properties", "Idempotencia"),
    "dlq": (r"(?i)dead[-_ ]?letter|DLQ|DeadLetter", "*.java *.properties *.yml", "Dead Letter Queues"),
    "reflection": (r"Class\.forName\(|getDeclaredMethod\(|getDeclaredField\(|setAccessible\(true\)|Method\.invoke|\.invoke\(", "*.java", "Reflexión / invocación dinámica"),
    "deprecated": (r"@Deprecated", "*.java", "APIs marcadas @Deprecated"),
    "native_code": (r"\bnative\s+\w+\s*\(|System\.loadLibrary|JNI", "*.java", "Código nativo / JNI"),
    "generated_code": (r"@Generated|@javax\.annotation\.processing\.Generated|openapi-generator|QueryDSL|querydsl", "*.java *.gradle", "Código generado automáticamente"),
    "local_fs": (r"new File\(|Files\.(write|newOutputStream|createTempFile|createDirectories)|FileOutputStream|System\.getProperty\(\"java\.io\.tmpdir\"\)|java\.io\.tmpdir", "*.java *.properties", "Dependencia de sistema de ficheros local"),
    "static_mutable": (r"private static (?!final)[A-Z]\w*(<[^>]*>)? \w+\s*(=|;)|ThreadLocal<", "*.java", "Estado estático mutable / ThreadLocal"),
    "session_mgmt": (r"SessionCreationPolicy|HttpSession|session\.timeout|server\.servlet\.session", "*.java *.properties", "Gestión de sesiones"),
    "tls_cfg": (r"server\.ssl\.|SSLContext|TrustManager|keystore|KEYSTORE|https", "*.properties *.yml *.java", "TLS / certificados"),
    "hardcoded_url": (r"\"https?://(?!localhost|127\.0\.0\.1|www\.apache\.org|fineract\.apache\.org|www\.w3\.org|json-schema)[^\"]{4,}\"", "*.java", "URLs/endpoints hardcodeados en código"),
    "hardcoded_ip": (r"\"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?\"", "*.java *.properties", "Direcciones IP hardcodeadas"),
    "timezone": (r"ZoneId|TimeZone|DateUtils\.getBusinessLocalDate|getLocalDateOfTenant|ZonedDateTime", "*.java", "Fechas, calendarios y zonas horarias"),
    "bigdecimal": (r"BigDecimal|MathContext|RoundingMode", "*.java", "Precisión numérica BigDecimal/MathContext"),
    "charset": (r"StandardCharsets\.|Charset\.forName|characterEncoding|utf8mb4|UTF-8", "*.java *.properties *.xml", "Codificación de caracteres"),
    "blob": (r"@Lob|BLOB|bytea|LONGBLOB|Serializable", "*.java *.xml", "Datos binarios / objetos serializados"),
    "object_storage": (r"S3Client|AmazonS3|software\.amazon\.awssdk\.services\.s3|ContentRepository", "*.java", "Almacenamiento de objetos"),
    "csv_excel": (r"org\.apache\.poi|\.xlsx|CSVFormat|CSVPrinter|text/csv", "*.java", "Ficheros CSV/Excel (import/export)"),
    "archive_purge": (r"(?i)purge|archiv|retention|deleteOlderThan|cleanup", "*.java *.properties", "Purgado / archivado / retención"),
    "cdc_replication": (r"(?i)debezium|logical replication|binlog|read-only-host|readonly_schema|replica", "*.java *.properties *.xml *.yml", "Replicación / CDC / réplicas de lectura"),
    "reconciliation": (r"(?i)reconcil", "*.java", "Conciliación"),
    "observability": (r"(?i)micrometer|opentelemetry|otel|actuator|prometheus|MDC\.put|correlation", "*.java *.properties *.gradle *.yml", "Observabilidad / trazabilidad"),
    "api_versioning": (r"@Path\(\"/v\d|/v1/|/v2/", "*.java", "Versionado de API"),
    "openapi": (r"@Operation\(|@Tag\(|swagger|springdoc|openapi", "*.java *.gradle *.yaml *.yml", "Especificación OpenAPI"),
    "asyncapi": (r"(?i)asyncapi", "*.yaml *.yml *.json *.gradle", "Especificación AsyncAPI"),
    "contract_tests": (r"(?i)pact|spring-cloud-contract|contract test", "*.java *.gradle", "Pruebas de contrato"),
    "mocks": (r"WireMock|MockServer|mock-oauth2-server|@MockitoBean|Mockito\.mock|localstack", "*.java *.gradle *.yml", "Mocks / stubs de servicios"),
    "email": (r"JavaMailSender|javax\.mail|jakarta\.mail|SMTP", "*.java", "Correo electrónico"),
    "webhook_http": (r"(?i)webhook|OkHttpClient|RestTemplate|WebClient|HttpClient", "*.java", "Clientes HTTP salientes / webhooks"),
    "kafka": (r"KafkaTemplate|@KafkaListener|spring\.kafka", "*.java *.properties", "Kafka"),
    "jms": (r"JmsTemplate|@JmsListener|activemq", "*.java *.properties", "JMS / ActiveMQ"),
    "oauth2_2fa": (r"(?i)oauth2|jwt|twofactor|two-factor|BearerToken", "*.java *.properties", "OAuth2 / JWT / 2FA"),
    "basic_auth": (r"(?i)httpBasic|BasicAuthentication|Authorization: Basic", "*.java", "Autenticación Basic"),
    "password_hash": (r"PasswordEncoder|BCrypt|DelegatingPasswordEncoder|Pbkdf2|Sha256", "*.java", "Hash de contraseñas"),
    "permission_check": (r"validateHasReadPermission|validateHasPermission|hasPermission|@PreAuthorize|authenticatedUser\(", "*.java", "Comprobación de permisos"),
    "sensitive_logging": (r"log\.(info|debug|warn|error)\([^;]*(?i:password|token|secret)", "*.java", "Posible logging de información sensible"),
    "cors_csrf": (r"(?i)cors|csrf", "*.java *.properties", "CORS / CSRF"),
    "rate_limit": (r"(?i)rate[-_ ]?limit|bucket4j|throttl", "*.java *.properties", "Rate limiting"),
    "secret_env": (r"\$\{[A-Z_]*(PASSWORD|SECRET|TOKEN)[A-Z_]*(:[^}]*)?\}", "*.properties *.yml *.yaml", "Credenciales externalizadas por variable de entorno"),
    "calendar_holidays": (r"(?i)holiday|WorkingDays|workingdays|business[-_ ]?date", "*.java", "Calendarios laborales / festivos / fecha de negocio"),
    "month_year_end": (r"(?i)end[-_ ]?of[-_ ]?(month|year)|financialYear|year[-_ ]?end|month[-_ ]?end|accrual", "*.java", "Procesos de fin de mes/año y devengo"),
    "checkpoint_restart": (r"(?i)JobRepository|restartable|allowStartIfComplete|JobExplorer|StepExecution|retry|skipLimit|chunk\(", "*.java", "Checkpoint / restart Spring Batch"),
    "partitioning": (r"(?i)Partitioner|partition|remote[-_ ]?job|RemotePartitioning|ThreadPoolTaskExecutor|parallel", "*.java *.properties", "Paralelización / particionado"),
    "manual_trigger": (r"(?i)/jobs/.*inline|runjob|executeJob|jobs/\{jobId\}", "*.java", "Ejecución manual de jobs"),
    "scheduler": (r"(?i)quartz|cronExpression|@Scheduled|SchedulerFactory|cron", "*.java *.properties *.xml", "Scheduling (Quartz/@Scheduled)"),
    "event_trigger": (r"BusinessEventNotifierService|@EventListener|ApplicationEvent|notifyPostBusinessEvent", "*.java", "Procesos activados por eventos"),
    "file_trigger": (r"WatchService|FileSystemWatcher|inbound-channel-adapter|poll.*directory", "*.java *.xml", "Procesos activados por llegada de ficheros"),
    "printer_tape_hw": (r"(?i)javax\.print|PrintService|tape|smartcard|javax\.smartcardio|HSM|PKCS11", "*.java", "Dispositivos físicos / impresión / HSM"),
    "health_probe": (r"(?i)livenessProbe|readinessProbe|actuator/health|healthcheck", "*.yml *.yaml *.properties", "Health checks / probes"),
    "k8s_replicas": (r"replicas:|HorizontalPodAutoscaler|resources:\s*$|limits:|requests:", "*.yml *.yaml", "Réplicas / recursos en orquestador"),
    "ports": (r"(?i)server\.port|containerPort|ports:|EXPOSE ", "*.properties *.yml *.yaml Dockerfile*", "Puertos expuestos"),
    "ntp_dns": (r"(?i)\bntp\b|chrony|dnsPolicy|nameserver", "*.yml *.yaml *.properties Dockerfile*", "NTP / DNS"),
    "iac": (r"(?i)terraform|cloudformation|helm|kustomization|pulumi|ansible", "*.tf *.yml *.yaml *.json", "Infraestructura como código"),
    "sbom": (r"(?i)cyclonedx|spdx|sbom", "*.gradle *.yml *.yaml *.xml", "SBOM"),
    "static_analysis": (r"(?i)spotless|checkstyle|errorprone|spotbugs|sonar|pmd|modernizer|jacoco|codeql", "*.gradle *.yml *.yaml *.xml", "Herramientas de análisis estático"),
    "license_check": (r"(?i)license-gradle|com\.github\.hierynomus\.license|rat\b|apache-rat|licenseReport", "*.gradle", "Control de licencias"),
    "proprietary_lib": (r"(?i)oracle\.jdbc|com\.ibm\.|com\.microsoft\.sqlserver|systemPath|flatDir|fileTree\(.*\.jar", "*.gradle *.java", "Librerías propietarias / binarias locales"),
    "sanctions_aml": (r"(?i)sanction|\baml\b|anti[-_ ]?money|fraud|blacklist|watchlist", "*.java", "AML / sanciones / fraude"),
    "pii_masking": (r"(?i)mask|anonymi|pseudonym|gdpr|redact", "*.java", "Enmascarado / anonimización de datos personales"),
    "encryption_rest": (r"(?i)AttributeConverter.*Encrypt|@Convert\(.*Encrypt|Cipher\.getInstance|AES/|encrypt\(", "*.java", "Cifrado de datos en aplicación"),
}


def gg(regex, pathspec):
    cmd = ["git", "-C", str(SRC), "grep", "-n", "-I", "-P", regex, "--"] + pathspec.split()
    p = subprocess.run(cmd, capture_output=True, text=True)
    out = []
    for line in p.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3 or not parts[1].isdigit():
            continue
        out.append((parts[0], int(parts[1]), parts[2].strip()[:200]))
    return out


def main():
    res = {}
    for key, (rx, spec, desc) in PATTERNS.items():
        hits = gg(rx, spec)
        prod = [h for h in hits if "/src/test/" not in h[0] and "integration-tests/" not in h[0]
                and "e2e-tests" not in h[0] and not h[0].startswith("fineract-doc/")]
        by_app = collections.defaultdict(list)
        for f, ln, txt in prod:
            by_app[(app_for_path(f) or ("APP-001",))[0]].append([f, ln, txt])
        res[key] = {
            "description": desc, "regex": rx, "pathspec": spec, "date": TODAY,
            "scope": "git grep sobre el checkout completo (excluye tests, integration-tests, e2e y fineract-doc para el recuento por aplicación)",
            "total_hits": len(hits), "production_hits": len(prod),
            "by_app": {a: {"count": len(v), "sample": v[:15]} for a, v in sorted(by_app.items())},
        }
        print(f"{key:22s} total={len(hits):6d} prod={len(prod):6d} apps={len(by_app)}")
    wjson(WORK / "scan.json", res, indent=None)


if __name__ == "__main__":
    main()
