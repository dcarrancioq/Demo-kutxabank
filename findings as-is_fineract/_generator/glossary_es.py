"""Glosario de negocio inglés→español y compositor de frases funcionales.

Traduce nombres de operaciones, entidades, estados y eventos de Fineract a lenguaje de negocio.
Los términos no encontrados se conservan en su forma original (nunca se inventan).
"""
import re

# token (singular, minúsculas) -> (español, género)
NOUN = {
    "loan": ("préstamo", "m"), "client": ("cliente", "m"), "group": ("grupo", "m"), "center": ("centro", "m"), "centre": ("centro", "m"),
    "account": ("cuenta", "f"), "product": ("producto", "m"), "charge": ("cargo", "m"), "fee": ("comisión", "f"), "transaction": ("transacción", "f"),
    "txn": ("transacción", "f"), "office": ("oficina", "f"), "staff": ("empleado", "m"), "officer": ("oficial", "m"), "user": ("usuario", "m"),
    "role": ("rol", "m"), "permission": ("permiso", "m"), "code": ("código", "m"), "value": ("valor", "m"), "fund": ("fondo", "m"),
    "teller": ("caja", "f"), "cashier": ("cajero", "m"), "holiday": ("festivo", "m"), "currency": ("moneda", "f"), "rate": ("tipo", "m"),
    "interest": ("interés", "m"), "schedule": ("calendario de pagos", "m"), "calendar": ("calendario", "m"), "meeting": ("reunión", "f"),
    "attendance": ("asistencia", "f"), "note": ("nota", "f"), "document": ("documento", "m"), "image": ("imagen", "f"), "address": ("dirección", "f"),
    "identifier": ("identificador", "m"), "id": ("identificador", "m"), "collateral": ("garantía", "f"), "guarantor": ("avalista", "m"),
    "saving": ("ahorro", "m"), "savings": ("ahorro", "m"), "deposit": ("depósito", "m"), "share": ("acción", "f"), "dividend": ("dividendo", "m"),
    "divident": ("dividendo", "m"), "journal": ("diario", "m"), "entry": ("asiento", "m"), "closure": ("cierre", "m"), "accrual": ("devengo", "m"),
    "provisioning": ("provisión", "f"), "provision": ("provisión", "f"), "category": ("categoría", "f"), "criteria": ("criterio", "m"),
    "criterium": ("criterio", "m"), "tax": ("impuesto", "m"), "component": ("componente", "m"), "compoent": ("componente", "m"),
    "payment": ("pago", "m"), "type": ("tipo", "m"), "tye": ("tipo", "m"), "mix": ("combinación", "f"), "hook": ("webhook", "m"),
    "job": ("tarea programada", "f"), "scheduler": ("planificador", "m"), "report": ("informe", "m"), "datatable": ("tabla de datos", "f"),
    "table": ("tabla", "f"), "survey": ("encuesta", "f"), "scorecard": ("tarjeta de puntuación", "f"), "likelihood": ("probabilidad", "f"),
    "campaign": ("campaña", "f"), "sms": ("SMS", "m"), "email": ("correo electrónico", "m"), "notification": ("notificación", "f"),
    "template": ("plantilla", "f"), "configuration": ("configuración", "f"), "config": ("configuración", "f"), "global": ("global", "m"),
    "audit": ("auditoría", "f"), "command": ("comando", "m"), "checker": ("aprobador", "m"), "maker": ("creador", "m"),
    "makerchecker": ("operación pendiente de aprobación", "f"), "password": ("contraseña", "f"), "preference": ("preferencia", "f"),
    "token": ("token", "m"), "otp": ("código OTP", "m"), "range": ("tramo", "m"), "bucket": ("grupo de morosidad", "m"),
    "delinquency": ("morosidad", "f"), "pause": ("pausa", "f"), "period": ("periodo", "m"), "date": ("fecha", "f"), "day": ("día", "m"),
    "days": ("día", "m"), "working": ("laborable", "m"), "business": ("negocio", "m"), "chart": ("tabla", "f"), "slab": ("tramo", "m"),
    "slabs": ("tramo", "m"), "rule": ("regla", "f"), "accounting": ("contabilidad", "f"), "mapping": ("correspondencia", "f"), "map": ("correspondencia", "f"),
    "gl": ("contable", "m"), "glim": ("préstamo GLIM", "m"), "gsim": ("cuenta GSIM", "f"), "balance": ("saldo", "m"), "amount": ("importe", "m"),
    "trial": ("comprobación", "f"), "opening": ("apertura", "f"), "financial": ("financiero", "m"), "activity": ("actividad", "f"),
    "standing": ("permanente", "f"), "instruction": ("instrucción", "f"), "transfer": ("transferencia", "f"), "history": ("histórico", "m"),
    "owner": ("propietario", "m"), "asset": ("activo", "m"), "investor": ("inversor", "m"), "attribute": ("atributo", "m"),
    "originator": ("originador", "m"), "bureau": ("buró", "m"), "credit": ("crédito", "m"), "kyc": ("datos KYC", "m"), "quote": ("cotización", "f"),
    "interop": ("interoperabilidad", "f"), "party": ("parte", "f"), "request": ("solicitud", "f"), "reschedule": ("reprogramación", "f"),
    "repayment": ("reembolso", "m"), "disbursement": ("desembolso", "m"), "disbursal": ("desembolso", "m"), "disbusement": ("desembolso", "m"),
    "tranche": ("tramo", "m"), "installment": ("cuota", "f"), "waiver": ("condonación", "f"), "refund": ("devolución", "f"),
    "chargeback": ("contracargo", "m"), "foreclosure": ("cancelación anticipada", "f"), "payoff": ("liquidación total", "f"),
    "payout": ("pago", "m"), "recovery": ("recuperación", "f"), "write": ("fallido", "m"), "goodwill": ("abono comercial", "m"),
    "family": ("familia", "f"), "member": ("miembro", "m"), "information": ("información", "f"), "detail": ("detalle", "m"),
    "summary": ("resumen", "m"), "overview": ("vista general", "f"), "status": ("estado", "m"), "state": ("estado", "m"), "step": ("paso", "m"),
    "cob": ("cierre diario (COB)", "m"), "event": ("evento", "m"), "external": ("externo", "m"), "service": ("servicio", "m"),
    "property": ("propiedad", "f"), "properties": ("propiedad", "f"), "level": ("nivel", "m"), "collection": ("cobro", "m"), "sheet": ("hoja", "f"),
    "batch": ("lote", "m"), "import": ("importación", "f"), "export": ("exportación", "f"), "format": ("formato", "m"), "number": ("número", "m"),
    "search": ("búsqueda", "f"), "query": ("consulta", "f"), "hoc": ("ad hoc", "m"), "ad": ("ad hoc", "m"), "run": ("ejecución", "f"),
    "running": ("en ejecución", "m"), "mailing": ("envío por correo", "m"), "partition": ("partición", "f"), "partitions": ("partición", "f"),
    "instance": ("instancia", "f"), "integration": ("integración", "f"), "field": ("campo", "m"), "entity": ("entidad", "f"),
    "lookup": ("consulta de referencia", "f"), "resource": ("recurso", "m"), "check": ("cheque", "m"), "action": ("acción", "f"),
    "line": ("línea", "f"), "obligee": ("obligado", "m"), "age": ("antigüedad", "f"), "breach": ("incumplimiento", "m"),
    "near": ("próximo", "m"), "capital": ("capital", "m"), "income": ("ingreso", "m"), "discount": ("descuento", "m"),
    "down": ("entrada", "f"), "variable": ("variable", "f"), "progressive": ("progresivo", "m"), "model": ("modelo", "m"),
    "contract": ("contrato", "m"), "termination": ("terminación", "f"), "fraud": ("fraude", "m"), "rejection": ("rechazo", "m"),
    "approval": ("aprobación", "f"), "activation": ("activación", "f"), "reassignment": ("reasignación", "f"), "allocation": ("asignación", "f"),
    "amortization": ("amortización", "f"), "calculation": ("cálculo", "m"), "posting": ("contabilización", "f"), "withdrawal": ("retirada", "f"),
    "delivery": ("entrega", "f"), "method": ("método", "m"), "mode": ("modo", "m"), "option": ("opción", "f"), "methods": ("método", "m"),
    "location": ("ubicación", "f"), "tag": ("etiqueta", "f"), "text": ("texto", "m"), "output": ("salida", "f"), "time": ("hora", "f"),
    "tenant": ("tenant", "m"), "cache": ("caché", "f"), "health": ("estado de salud", "m"), "authentication": ("autenticación", "f"),
    "access": ("acceso", "m"), "point": ("punto", "m"), "poverty": ("pobreza", "f"), "line2": ("línea", "f"), "spm": ("encuesta SPM", "f"),
    "lock": ("bloqueo", "m"), "exception": ("excepción", "f"), "delta": ("diferencia", "f"), "max": ("máximo", "m"), "factor": ("factor", "m"),
    "obligation": ("obligación", "f"), "portion": ("parte", "f"), "money": ("dinero", "m"), "fil": ("fichero", "m"), "file": ("fichero", "m"),
    "merchant": ("comercio", "m"), "issued": ("emitido", "m"), "processed": ("procesado", "m"), "frequency": ("frecuencia", "f"),
    "organisation": ("organización", "f"), "organization": ("organización", "f"), "annual": ("anual", "f"), "next": ("siguiente", "m"),
    "oldest": ("más antiguo", "m"), "last": ("último", "m"), "short": ("corto", "m"), "name": ("nombre", "m"), "operation": ("operación", "f"),
    "management": ("gestión", "f"), "list": ("lista", "f"), "all": ("todo", "m"), "v": ("", "m"), "data": ("datos", "m"), "oidc": ("OIDC", "m"),
    "db": ("base de datos", "f"), "fineract": ("Fineract", "m"), "ids": ("identificador", "m"), "exports": ("exportación", "f"),
    "runreports": ("ejecución de informes", "f"), "makercheckers": ("operación pendiente de aprobación", "f"), "updation": ("actualización", "f"),
    "sent": ("enviado", "m"), "message": ("mensaje", "m"), "client2": ("cliente", "m"), "jobs": ("tarea programada", "f"),
    "holder": ("titular", "m"), "unit": ("unidad", "f"), "push": ("push", "m"), "device": ("dispositivo", "m"), "registration": ("registro", "m"),
    "charges": ("cargo", "m"), "application": ("solicitud", "f"), "both": ("ambos", "m"), "transition": ("transición", "f"),
    "pointintime": ("situación a una fecha", "f"), "parameter": ('parámetro', 'm'), "param": ('parámetro', 'm'), "params": ('parámetros', 'm'), "parameters": ('parámetros', 'm'), "start": ('inicio', 'm'), "term": ('plazo', 'm'), "principal": ('principal', 'm'), "description": ('descripción', 'f'), "lockin": ('bloqueo', 'm'), "month": ('mes', 'm'), "months": ('meses', 'm'), "grace": ('carencia', 'f'), "end": ('fin', 'm'), "reason": ('motivo', 'm'), "multiples": ('múltiplo', 'm'), "multiple": ('múltiplo', 'm'), "year": ('año', 'm'), "percentage": ('porcentaje', 'm'), "overdraft": ('descubierto', 'm'), "classification": ('clasificación', 'f'), "penalties": ('penalizaciones', 'f'), "arrears": ('atrasos', 'm'), "hold": ('retención', 'f'), "liability": ('pasivo', 'm'), "suspense": ('cuenta transitoria', 'f'), "interval": ('intervalo', 'm'), "key": ('clave', 'f'), "decimal": ('decimales', 'm'), "recalculation": ('recálculo', 'm'), "question": ('pregunta', 'f'), "length": ('longitud', 'f'), "expense": ('gasto', 'm'), "cycle": ('ciclo', 'm'), "locale": ('idioma/región', 'm'), "portfolio": ('cartera', 'f'), "digits": ('dígitos', 'm'), "debit": ('débito', 'm'), "columns": ('columnas', 'f'), "column": ('columna', 'f'), "firstname": ('nombre', 'm'), "lastname": ('apellidos', 'm'), "middlename": ('segundo nombre', 'm'), "fullname": ('nombre completo', 'm'), "penalty": ('penalización', 'f'), "total": ('total', 'm'), "control": ('control', 'm'), "reference": ('referencia', 'f'), "limit": ('límite', 'm'), "codevalue": ('valor de código', 'm'), "source": ('origen', 'm'), "losses": ('pérdidas', 'f'), "order": ('orden', 'm'), "definitions": ('definiciones', 'f'), "index": ('índice', 'm'), "link": ('vínculo', 'm'), "gap": ('intervalo', 'm'), "threshold": ('umbral', 'm'), "lien": ('gravamen', 'm'), "mobile": ('móvil', 'm'), "overpayment": ('sobrepago', 'm'), "condition": ('condición', 'f'), "assignment": ('asignación', 'f'), "reversal": ('reversión', 'f'), "volume": ('volumen', 'm'), "subject": ('asunto', 'm'), "relationship": ('relación', 'f'), "quantity": ('cantidad', 'f'), "ageing": ('antigüedad', 'f'), "tolerance": ('tolerancia', 'f'), "topup": ('refinanciación (top-up)', 'f'), "guarantee": ('garantía', 'f'), "borrower": ('prestatario', 'm'), "advance": ('anticipo', 'm'), "price": ('precio', 'm'), "destination": ('destino', 'm'), "prefix": ('prefijo', 'm'), "row": ('fila', 'f'), "username": ('nombre de usuario', 'm'), "birth": ('nacimiento', 'm'), "gender": ('sexo', 'm'), "capitalization": ('capitalización', 'f'), "usage": ('uso', 'm'), "dormancy": ('inactividad', 'f'), "attachment": ('adjunto', 'm'), "content": ('contenido', 'm'), "hour": ('hora', 'f'), "constitution": ('constitución', 'f'), "comment": ('comentario', 'm'), "comments": ('comentarios', 'm'), "count": ('número', 'm'), "terms": ('condiciones', 'f'), "path": ('ruta', 'f'), "suffix": ('sufijo', 'm'), "settlement": ('liquidación', 'f'), "subscription": ('suscripción', 'f'), "initiator": ('iniciador', 'm'), "login": ('inicio de sesión', 'm'), "retries": ('reintentos', 'm'), "validity": ('validez', 'f'), "form": ('forma', 'f'), "remarks": ('observaciones', 'f'), "input": ('entrada', 'f'), "recurrence": ('recurrencia', 'f'), "compounding": ('capitalización de intereses', 'f'), "lending": ('préstamo', 'm'), "differential": ('diferencial', 'm'), "escheat": ('traspaso por abandono', 'm'), "npa": ('activo improductivo (NPA)', 'm'), "eir": ('tipo de interés efectivo (EIR)', 'm'), "extra": ('extra', 'm'), "handling": ('tratamiento', 'm'), "rest": ('periodo de recálculo', 'm'), "processing": ('procesamiento', 'm'), "calculator": ("calculadora", "f"), "emi": ("cuota constante (EMI)", "f"),
    "processor": ("procesador", "m"), "strategy": ("estrategia", "f"), "generator": ("generador", "m"), "calculation2": ("cálculo", "m"),
    "assembler": ("ensamblador", "m"), "decliningbalance": ("saldo decreciente", "m"), "flat": ("tipo plano", "m"), "catchup": ("puesta al día (catch-up)", "f"), "datum": ("dato", "m"),
}
PLURAL_ONLY = {"savings", "status", "address", "access", "business", "days", "slabs", "properties", "partitions", "methods", "ids", "exports",
               "runreports", "makercheckers", "jobs", "sms", "criteria", "charges", "data", "kyc"}
MW = {
    "lockin period": ("periodo de bloqueo", "m"), "lockin period frequency": ("periodo de bloqueo", "m"),
    "submitted on date": ("fecha de presentación", "f"), "number of repayments": ("número de cuotas", "m"), "repayment every": ("frecuencia de reembolso", "f"),
    "interest rate per period": ("tipo de interés por periodo", "m"), "date format": ("formato de fecha", "m"), "external id": ("identificador externo", "m"),
    "loan term frequency": ("plazo del préstamo", "m"), "approved on date": ("fecha de aprobación", "f"), "activated on date": ("fecha de activación", "f"),
    "closed on date": ("fecha de cierre", "f"), "rejected on date": ("fecha de rechazo", "f"), "withdrawn on date": ("fecha de retirada", "f"),
    "expected disbursement date": ("fecha prevista de desembolso", "f"), "actual disbursement date": ("fecha real de desembolso", "f"),
    "savings account": ("cuenta de ahorro", "f"), "saving account": ("cuenta de ahorro", "f"), "savings product": ("producto de ahorro", "m"),
    "fixed deposit": ("depósito a plazo fijo", "m"), "fixed deposit account": ("cuenta de depósito a plazo fijo", "f"),
    "fixed deposit product": ("producto de depósito a plazo fijo", "m"), "recurring deposit": ("depósito periódico", "m"),
    "recurring deposit account": ("cuenta de depósito periódico", "f"), "recurring deposit product": ("producto de depósito periódico", "m"),
    "loan product": ("producto de préstamo", "m"), "share account": ("cuenta de acciones", "f"), "share product": ("producto de acciones", "m"),
    "gl account": ("cuenta contable", "f"), "gl closure": ("cierre contable", "m"), "journal entry": ("asiento contable", "m"),
    "journal entries": ("asientos contables", "m"), "trial balance": ("balance de comprobación", "m"), "opening balance": ("saldo de apertura", "m"),
    "running balance": ("saldo acumulado", "m"), "financial activity": ("actividad financiera", "f"), "financial activity account": ("cuenta de actividad financiera", "f"),
    "standing instruction": ("instrucción permanente", "f"), "account transfer": ("transferencia entre cuentas", "f"),
    "external id": ("identificador externo", "m"), "business date": ("fecha de negocio", "f"), "working day": ("día laborable", "m"),
    "working days": ("días laborables", "m"), "maker checker": ("aprobación maker-checker", "f"), "code value": ("valor de código", "m"),
    "credit bureau": ("buró de crédito", "m"), "credit report": ("informe de crédito", "m"), "collection sheet": ("hoja de cobro", "f"),
    "interest rate": ("tipo de interés", "m"), "interest rate chart": ("tabla de tipos de interés", "f"), "floating rate": ("tipo flotante", "m"),
    "tax component": ("componente fiscal", "m"), "tax group": ("grupo fiscal", "m"), "payment type": ("tipo de pago", "m"),
    "product mix": ("combinación de productos", "f"), "account number format": ("formato de número de cuenta", "m"),
    "account number": ("número de cuenta", "m"), "ad hoc": ("consulta ad hoc", "f"), "adhoc": ("consulta ad hoc", "f"), "adhocquery": ("consulta ad hoc", "f"),
    "family member": ("familiar", "m"), "loan officer": ("oficial de préstamos", "m"), "savings officer": ("oficial de ahorro", "m"),
    "write off": ("pase a fallido", "m"), "charge off": ("baja contable (charge-off)", "f"), "down payment": ("pago inicial", "m"),
    "re age": ("reenvejecimiento (re-age)", "m"), "re amortize": ("reamortización", "f"), "buy down fee": ("comisión de reducción de tipo (buy-down)", "f"),
    "capitalized income": ("ingreso capitalizado", "m"), "credit balance refund": ("devolución de saldo acreedor", "f"),
    "goodwill credit": ("abono comercial (goodwill)", "m"), "merchant issued refund": ("devolución emitida por comercio", "f"),
    "payout refund": ("devolución de pago", "f"), "recovery payment": ("pago de recuperación", "m"), "interest payment waiver": ("condonación de pago de intereses", "f"),
    "contract termination": ("terminación de contrato", "f"), "asset owner": ("propietario de activos", "m"), "external asset owner": ("propietario externo de activos", "m"),
    "delinquency range": ("tramo de morosidad", "m"), "delinquency bucket": ("grupo de tramos de morosidad", "m"), "delinquency action": ("acción de morosidad", "f"),
    "interest pause": ("pausa de intereses", "f"), "near breach": ("pre-incumplimiento", "m"), "working capital": ("capital circulante", "m"),
    "working capital loan": ("préstamo de capital circulante", "m"), "working capital loan product": ("producto de préstamo de capital circulante", "m"),
    "loan originator": ("originador de préstamos", "m"), "post dated check": ("cheque posfechado", "m"), "postdatedcheck": ("cheque posfechado", "m"),
    "repayment schedule": ("calendario de reembolsos", "m"), "amortization schedule": ("cuadro de amortización", "m"), "loan schedule": ("calendario del préstamo", "m"),
    "schedule exception": ("excepción de calendario", "f"), "two factor": ("doble factor", "m"), "access token": ("token de acceso", "m"),
    "password preference": ("política de contraseñas", "f"), "self service": ("autoservicio", "m"), "report mailing job": ("envío programado de informe", "m"),
    "entity datatable check": ("comprobación de tabla de datos de entidad", "f"), "entity mapping": ("correspondencia entre entidades", "f"),
    "external service": ("servicio externo", "m"), "global configuration": ("configuración global", "f"), "inline job": ("tarea en línea", "f"),
    "batch business step": ("paso de negocio del COB", "m"), "business step": ("paso de negocio", "m"), "provisioning category": ("categoría de provisión", "f"),
    "provisioning criteria": ("criterio de provisión", "m"), "provisioning entry": ("dotación de provisiones", "f"), "provision entry": ("dotación de provisiones", "f"),
    "periodic accrual": ("devengo periódico", "m"), "accounting rule": ("regla contable", "f"), "client identifier": ("documento identificativo del cliente", "m"),
    "client charge": ("cargo de cliente", "m"), "client transaction": ("transacción de cliente", "f"), "loan charge": ("cargo del préstamo", "m"),
    "savings account charge": ("cargo de la cuenta de ahorro", "m"), "loan transaction": ("transacción del préstamo", "f"),
    "savings account transaction": ("transacción de la cuenta de ahorro", "f"), "hold amount": ("importe retenido", "m"),
    "withhold tax": ("retención fiscal", "f"), "office transaction": ("traspaso entre oficinas", "m"), "cash": ("efectivo", "m"),
    "approved amount": ("importe aprobado", "m"), "available disbursement amount": ("importe disponible para desembolso", "m"),
    "email campaign": ("campaña de correo electrónico", "f"), "sms campaign": ("campaña SMS", "f"), "email configuration": ("configuración de correo", "f"),
    "notification": ("notificación", "f"), "data table": ("tabla de datos", "f"), "survey response": ("respuesta de encuesta", "f"),
    "loan rescheduling": ("reprogramación del préstamo", "f"), "reschedule loan": ("reprogramación del préstamo", "f"), "loan reschedule": ("reprogramación del préstamo", "f"),
    "group level": ("nivel de grupo", "m"), "group role": ("rol de grupo", "m"), "transaction processing strategy": ("estrategia de imputación de pagos", "f"),
    "glim account": ("cuenta GLIM", "f"), "gsim account": ("cuenta GSIM", "f"), "fineract entity": ("entidad de Fineract", "f"),
    "trial balance": ("balance de comprobación", "m"), "retained earning": ("resultado retenido", "m"), "office": ("oficina", "f"),
    "collateral product": ("producto de garantía", "m"), "client collateral": ("garantía del cliente", "f"), "loan collateral": ("garantía del préstamo", "f"),
    "image": ("imagen", "f"), "staff upload": ("carga de empleados", "f"), "cache switch": ("cambio de caché", "m"), "external event": ("evento externo", "m"),
    "external event configuration": ("configuración de eventos externos", "f"), "loan account": ("cuenta de préstamo", "f"),
    "next payment due": ("próximo vencimiento", "m"), "fraud": ("fraude", "m"), "period payment rate": ("tasa de pago periódico", "f"),
    "interest refund": ("devolución de intereses", "f"), "fee refund": ("devolución de comisión", "f"), "charge refund": ("devolución de cargo", "f"),
    "loan withdrawal": ("retirada del préstamo", "f"), "accrual activity": ("actividad de devengo", "f"), "interest recalculation": ("recálculo de intereses", "m"),
    "overdue charge": ("cargo por impago", "m"), "loan application": ("solicitud de préstamo", "f"), "credit card": ("tarjeta de crédito", "f"),
    "self": ("propio", "m"), "group member": ("miembro del grupo", "m"), "share dividend": ("dividendo de acciones", "m"),
    "interest posting": ("abono de intereses", "m"), "post interest": ("abono de intereses", "m"),
}
ADJ = {"min": ("mínimo", "mínima"), "minimum": ("mínimo", "mínima"), "maximum": ("máximo", "máxima"), "max": ("máximo", "máxima"), "actual": ('real', 'real'), "net": ('neto', 'neta'), "fixed": ('fijo', 'fija'), "expected": ('previsto', 'prevista'), "linked": ('vinculado', 'vinculada'), "submitted": ('presentado', 'presentada'), "nominal": ('nominal', 'nominal'), "closed": ('cerrado', 'cerrada'), "receivable": ('a cobrar', 'a cobrar'), "supported": ('admitido', 'admitida'), "requested": ('solicitado', 'solicitada'), "mandatory": ('obligatorio', 'obligatoria'), "activated": ('activado', 'activada'), "allowed": ('permitido', 'permitida'), "closing": ('de cierre', 'de cierre'), "penal": ('penal', 'penal'), "charged": ('cargado', 'cargada'), "default": ('por defecto', 'por defecto'), "enabled": ('habilitado', 'habilitada'), "full": ('completo', 'completa'), "first": ('primer', 'primera'), "rejected": ('rechazado', 'rechazada'), "required": ('requerido', 'requerida'), "second": ('segundo', 'segunda'), "written": ('escrito', 'escrita'), "recurring": ('recurrente', 'recurrente'), "related": ('relacionado', 'relacionada'), "partial": ('parcial', 'parcial'), "effective": ('efectivo', 'efectiva'), "future": ('futuro', 'futura'), "outstanding": ('pendiente', 'pendiente'), "deferred": ('diferido', 'diferida'), "unassigned": ('no asignado', 'no asignada'), "indexed": ('indexado', 'indexada'), "unique": ('único', 'única'), "daily": ('diario', 'diaria'), "withdrawn": ('retirado', 'retirada'), "disbursed": ('desembolsado', 'desembolsada'), "inherited": ('heredado', 'heredada'), "recommended": ('recomendado', 'recomendada'), "payable": ('a pagar', 'a pagar'), "legal": ('legal', 'legal'), "main": ('principal', 'principal'), "reopened": ('reabierto', 'reabierta'), "starting": ('inicial', 'inicial'), "total2": ('total', 'total'), "sub": ('sub', 'sub'), "active": ("activo", "activa"), "pending": ("pendiente", "pendiente"), "approved": ("aprobado", "aprobada"), "available": ("disponible", "disponible"),
       "advanced": ("avanzado", "avanzada"), "internal": ("interno", "interna"), "periodic": ("periódico", "periódica"), "bulk": ("masivo", "masiva"),
       "inline": ("en línea", "en línea"), "new": ("nuevo", "nueva"), "floating": ("flotante", "flotante"), "external": ("externo", "externa"),
       "shared": ("compartido", "compartida"), "saved": ("guardado", "guardada"), "individual": ("individual", "individual"),
       "auto": ("automático", "automática"), "manual": ("manual", "manual"), "authenticated": ("autenticado", "autenticada"),
       "configured": ("configurado", "configurada"), "locked": ("bloqueado", "bloqueada"), "failed": ("fallido", "fallida"),
       "overdue": ("vencido", "vencida"), "associated": ("asociado", "asociada"), "dated": ("fechado", "fechada"), "rescheduled": ("reprogramado", "reprogramada"),
       "custom": ("personalizado", "personalizada"), "generic": ("genérico", "genérica"), "global": ("global", "global"), "max": ("máximo", "máxima"),
       "two": ("doble", "doble"), "interop": ("de interoperabilidad", "de interoperabilidad"), "short": ("corto", "corta")}
PREP = {"by": "por", "for": "para", "from": "desde", "to": "a", "with": "con", "of": "de", "on": "en", "in": "en", "as": "como", "and": "y",
        "or": "o", "without": "sin", "against": "contra", "at": "en", "per": "por", "between": "entre", "into": "en"}
VERB = {
    "update": "modificar", "updates": "modificar", "modify": "modificar", "edit": "modificar", "change": "cambiar", "add": "añadir", "create": "dar de alta",
    "new": "dar de alta", "register": "registrar", "define": "definir", "save": "guardar", "submit": "presentar", "delete": "eliminar", "remove": "retirar",
    "get": "consultar", "retrieve": "consultar", "retreive": "consultar", "retrive": "consultar", "read": "consultar", "fetch": "consultar", "find": "buscar",
    "search": "buscar", "list": "listar", "is": "comprobar", "approve": "aprobar", "reject": "rechazar", "undo": "deshacer", "disburse": "desembolsar",
    "repayment": "registrar el reembolso de", "pay": "pagar", "payout": "pagar", "credit": "abonar", "mark": "marcar", "activate": "activar",
    "reactivate": "reactivar", "deactivate": "desactivar", "inactivate": "inactivar", "close": "cerrar", "withdraw": "retirar", "propose": "proponer",
    "accept": "aceptar", "waive": "condonar", "assign": "asignar", "unassign": "desasignar", "reverse": "revertir", "associate": "asociar",
    "allocate": "asignar", "settle": "liquidar", "disable": "deshabilitar", "enable": "habilitar", "hold": "retener", "release": "liberar",
    "block": "bloquear", "unblock": "desbloquear", "invalidate": "invalidar", "execute": "ejecutar", "excute": "ejecutar", "run": "ejecutar",
    "cancel": "cancelar", "buy": "comprar", "buyback": "recomprar", "sale": "vender", "apply": "aplicar", "recalculate": "recalcular",
    "make": "realizar", "attach": "vincular", "detach": "desvincular", "template": "obtener la plantilla de", "post": "contabilizar",
    "transfer": "transferir", "place": "colocar", "calculate": "calcular", "preview": "previsualizar", "handle": "procesar", "perform": "ejecutar",
    "generate": "generar", "merge": "fusionar", "forgot": "recuperar", "authenticate": "autenticar", "request": "solicitar", "validate": "validar",
    "state": "consultar el estado de", "adjust": "ajustar", "adjustment": "ajustar", "discount": "aplicar descuento a", "recover": "recuperar",
    "refund": "devolver", "chargeback": "registrar un contracargo en", "bounced": "registrar la devolución de", "write": "pasar a fallido",
    "upload": "cargar", "download": "descargar", "import": "importar", "export": "exportar", "send": "enviar", "test": "probar", "reset": "restablecer",
    "unlock": "desbloquear", "lock": "bloquear", "set": "establecer", "process": "procesar", "commit": "confirmar", "prepare": "preparar",
    "initiate": "iniciar", "complete": "completar", "schedule": "programar", "reschedule": "reprogramar", "rescheduling": "reprogramar",
    "creation": "dar de alta", "deletion": "eliminar", "update2": "modificar", "upload2": "cargar", "switch": "cambiar", "reage": "reenvejecer",
    "reamortize": "reamortizar", "foreclose": "cancelar anticipadamente", "charge": "aplicar cargo a", "loan": "prestar", "savings": "gestionar",
    "accounts": "consultar", "account": "consultar", "fixed": "gestionar", "recurring": "gestionar", "premature": "cerrar anticipadamente",
    "full": "liquidar totalmente", "intermediary": "realizar venta intermedia de", "down": "registrar el pago inicial de", "capitalized": "registrar ingreso capitalizado de",
    "goodwill": "registrar abono comercial en", "recovery": "registrar recuperación de", "working": "gestionar", "gsim": "gestionar", "transaction": "registrar",
    "advanced": "consultar", "actions": "ejecutar acciones sobre", "retrieveglim": "consultar", "health": "comprobar el estado de", "manual": "registrar manualmente",
    "activation": "activar", "close2": "cerrar", "assignment": "asignar", "unassignment": "desasignar", "approval": "aprobar", "rejection": "rechazar",
    "withdrawal": "retirar", "transfers": "transferir", "save2": "guardar", "associate2": "asociar", "disassociate": "desasociar", "calendar": "gestionar",
    "attendance": "registrar la asistencia de", "rejected": "rechazar", "reprocess": "reprocesar",
}
VERB_PARTICIPLE = {"modificar": "modificado", "dar de alta": "dado de alta", "eliminar": "eliminado", "aprobar": "aprobado", "rechazar": "rechazado"}

ACTION = {
    "CREATE": ("dar de alta", ""), "UPDATE": ("modificar", ""), "DELETE": ("eliminar", ""), "SAVE": ("guardar", ""), "GET": ("consultar", ""),
    "ACTIVATE": ("activar", ""), "REACTIVATE": ("reactivar", ""), "INACTIVATE": ("inactivar", ""), "ENABLE": ("habilitar", ""), "DISABLE": ("deshabilitar", ""),
    "APPROVE": ("aprobar", ""), "REJECT": ("rechazar", ""), "APPROVALUNDO": ("deshacer la aprobación de", ""), "UNDOAPPROVAL": ("deshacer la aprobación de", ""),
    "UNDOREJECT": ("deshacer el rechazo de", ""), "WITHDRAW": ("registrar la retirada por el solicitante de", ""), "UNDOWITHDRAWAL": ("deshacer la retirada de", ""),
    "CLOSE": ("cerrar", ""), "CLOSEASRESCHEDULED": ("cerrar como reprogramado", ""), "PREMATURECLOSE": ("cerrar anticipadamente", ""),
    "DISBURSE": ("desembolsar", ""), "DISBURSETOSAVINGS": ("desembolsar a una cuenta de ahorro", ""), "DISBURSEWITHOUTAUTODOWNPAYMENT": ("desembolsar sin pago inicial automático", ""),
    "DISBURSALUNDO": ("deshacer el desembolso de", ""), "UNDODISBURSAL": ("deshacer el desembolso de", ""), "DISBURSALLASTUNDO": ("deshacer el último desembolso de", ""),
    "REPAYMENT": ("registrar un reembolso en", ""), "DOWNPAYMENT": ("registrar el pago inicial de", ""), "PAY": ("pagar", ""),
    "WAIVE": ("condonar", ""), "WAIVEINTERESTPORTION": ("condonar intereses de", ""), "INTERESTPAYMENTWAIVER": ("registrar condonación de pago de intereses en", ""),
    "WRITEOFF": ("pasar a fallido", ""), "UNDOWRITEOFF": ("deshacer el pase a fallido de", ""), "CHARGEOFF": ("dar de baja contable (charge-off)", ""),
    "UNDOCHARGEOFF": ("deshacer la baja contable de", ""), "RECOVERYPAYMENT": ("registrar un pago de recuperación en", ""), "RECOVERGUARANTEES": ("ejecutar las garantías de", ""),
    "ADJUST": ("ajustar", ""), "ADJUSTMENT": ("ajustar", ""), "ADJUSTTRANSACTION": ("ajustar una transacción de", ""), "UNDOTRANSACTION": ("deshacer una transacción de", ""),
    "REVERSE": ("revertir", ""), "REVERSETRANSACTION": ("revertir una transacción de", ""), "UNDO": ("deshacer", ""), "INVALIDATE": ("invalidar", ""),
    "CHARGEBACK": ("registrar un contracargo en", ""), "CHARGEREFUND": ("devolver un cargo de", ""), "CREDITBALANCEREFUND": ("devolver el saldo acreedor de", ""),
    "MERCHANTISSUEDREFUND": ("registrar una devolución emitida por comercio en", ""), "PAYOUTREFUND": ("registrar una devolución de pago en", ""),
    "GOODWILLCREDIT": ("registrar un abono comercial (goodwill) en", ""), "MANUAL_FEE_REFUND_TRANSACTION": ("registrar manualmente una devolución de comisión en", ""),
    "MANUAL_INTEREST_REFUND_TRANSACTION": ("registrar manualmente una devolución de intereses en", ""), "REFUNDBYCASH": ("devolver en efectivo", ""),
    "REFUNDBYTRANSFER": ("devolver por transferencia", ""), "FORECLOSURE": ("cancelar anticipadamente (foreclosure)", ""), "REAGE": ("reenvejecer (re-age)", ""),
    "UNDO_REAGE": ("deshacer el re-age de", ""), "REAMORTIZE": ("reamortizar", ""), "UNDO_REAMORTIZE": ("deshacer la reamortización de", ""),
    "CONTRACT_TERMINATION": ("terminar el contrato de", ""), "CONTRACT_TERMINATION_UNDO": ("deshacer la terminación de contrato de", ""),
    "LOAN_WITHDRAWAL": ("registrar la retirada (desistimiento) de", ""), "LOAN_WITHDRAWAL_UNDO": ("deshacer la retirada (desistimiento) de", ""),
    "BUYDOWNFEE": ("registrar una comisión buy-down en", ""), "BUYDOWNFEEADJUSTMENT": ("ajustar la comisión buy-down de", ""),
    "CAPITALIZEDINCOME": ("registrar un ingreso capitalizado en", ""), "CAPITALIZEDINCOMEADJUSTMENT": ("ajustar el ingreso capitalizado de", ""),
    "DISCOUNTFEE": ("registrar una comisión de descuento en", ""), "DISCOUNTFEEADJUSTMENT": ("ajustar la comisión de descuento de", ""),
    "RECALCULATE": ("recalcular", ""), "CALCULATEINTEREST": ("calcular los intereses de", ""), "POSTINTEREST": ("abonar los intereses de", ""),
    "POSTINTERESTASONDATE": ("abonar los intereses a fecha de", ""), "APPLYANNUALFEE": ("aplicar la comisión anual a", ""), "DEPOSIT": ("registrar un depósito en", ""),
    "WITHDRAWAL": ("registrar una retirada de efectivo en", ""), "FORCE_WITHDRAWAL": ("forzar una retirada en", ""), "HOLDAMOUNT": ("retener un importe en", ""),
    "RELEASEAMOUNT": ("liberar un importe retenido en", ""), "BLOCK": ("bloquear", ""), "UNBLOCK": ("desbloquear", ""), "BLOCKCREDIT": ("bloquear los abonos de", ""),
    "UNBLOCKCREDIT": ("desbloquear los abonos de", ""), "BLOCKDEBIT": ("bloquear los cargos de", ""), "UNBLOCKDEBIT": ("desbloquear los cargos de", ""),
    "UPDATEWITHHOLDTAX": ("modificar la retención fiscal de", ""), "UPDATEDEPOSITAMOUNT": ("modificar el importe del depósito de", ""),
    "UPDATESAVINGSACCOUNT": ("modificar la cuenta de ahorro vinculada a", ""), "UPDATERATE": ("modificar el tipo de", ""),
    "UPDATERUNNINGBALANCE": ("recalcular el saldo acumulado de", ""), "UPDATE_APPROVED_AMOUNT": ("modificar el importe aprobado de", ""),
    "UPDATELOANOFFICER": ("asignar o cambiar el oficial de préstamos de", ""), "REMOVELOANOFFICER": ("retirar el oficial de préstamos de", ""),
    "BULKREASSIGN": ("reasignar masivamente la cartera de", ""), "UPDATESAVINGSOFFICER": ("asignar el oficial de ahorro de", ""),
    "REMOVESAVINGSOFFICER": ("retirar el oficial de ahorro de", ""), "ASSIGNSTAFF": ("asignar un empleado a", ""), "UNASSIGNSTAFF": ("desasignar el empleado de", ""),
    "PROPOSETRANSFER": ("proponer la transferencia de oficina de", ""), "PROPOSEANDACCEPTTRANSFER": ("proponer y aceptar la transferencia de oficina de", ""),
    "ACCEPTTRANSFER": ("aceptar la transferencia de oficina de", ""), "REJECTTRANSFER": ("rechazar la transferencia de oficina de", ""),
    "WITHDRAWTRANSFER": ("retirar la transferencia de oficina de", ""), "ATTACH": ("vincular", ""), "DETACH": ("desvincular", ""),
    "APPLYADDITIONALSHARES": ("solicitar acciones adicionales en", ""), "APPROVEADDITIONALSHARES": ("aprobar acciones adicionales en", ""),
    "REJECTADDITIONALSHARES": ("rechazar acciones adicionales en", ""), "REDEEMSHARES": ("reembolsar acciones de", ""),
    "CREATE_DIVIDEND": ("calcular el dividendo de", ""), "APPROVE_DIVIDEND": ("aprobar el dividendo de", ""), "DELETE_DIVIDEND": ("eliminar el dividendo de", ""),
    "DEFINEOPENINGBALANCE": ("definir el saldo de apertura de", ""), "ALLOCATECASHIER": ("asignar un cajero a", ""), "UPDATECASHIERALLOCATION": ("modificar la asignación de cajero de", ""),
    "DELETECASHIERALLOCATION": ("eliminar la asignación de cajero de", ""), "ALLOCATECASHTOCASHIER": ("entregar efectivo a un cajero de", ""),
    "SETTLECASHFROMCASHIER": ("liquidar el efectivo de un cajero de", ""), "CREATESCHEDULEEXCEPTIONS": ("crear variaciones del calendario de", ""),
    "DELETESCHEDULEEXCEPTIONS": ("eliminar variaciones del calendario de", ""), "EXECUTE": ("ejecutar", ""), "PERMISSIONS": ("asignar permisos a", ""),
    "CHANGEPWD": ("cambiar la contraseña de", ""), "SALE": ("vender", ""), "INTERMEDIARYSALE": ("realizar una venta intermedia de", ""),
    "BUYBACK": ("recomprar", ""), "CANCEL": ("cancelar", ""), "SETFRAUD": ("marcar o desmarcar como fraude", ""), "DEACTIVATEOVERDUE": ("desactivar el cargo por impago de", ""),
    "UPDATEDELINQUENCY": ("actualizar la morosidad de", ""), "RECREATE": ("regenerar", ""), "BOUNCE": ("registrar la devolución (impago) de", ""),
}
ENTITY = {
    "ACCOUNTINGRULE": "accounting rule", "ACCOUNTNUMBERFORMAT": "account number format", "ACCOUNTTRANSFER": "account transfer", "ADHOC": "ad hoc",
    "ASSET_OWNER_TRANSACTION": "asset owner transaction", "BATCH_BUSINESS_STEP": "batch business step", "CLIENT": "client", "CODE": "code", "CODEVALUE": "code value",
    "COLLATERAL": "collateral", "COLLECTIONSHEET": "collection sheet", "CONFIGURATION": "global configuration", "CREDITBUREAU_CONFIGURATION": "credit bureau configuration",
    "CREDITBUREAU_LOANPRODUCT_MAPPING": "credit bureau loan product mapping", "CREDITREPORT": "credit report", "DELINQUENCY_ACTION": "delinquency action",
    "DELINQUENCY_BUCKET": "delinquency bucket", "DELINQUENCY_RANGE": "delinquency range", "EMAIL": "email", "EMAIL_CAMPAIGN": "email campaign",
    "EMAIL_CONFIGURATION": "email configuration", "ENTITYMAPPING": "entity mapping", "ENTITY_DATATABLE_CHECK": "entity datatable check",
    "EXTERNALSERVICES": "external service", "EXTERNAL_ASSET_OWNER": "external asset owner", "EXTERNAL_ASSET_OWNER_LOAN_ATTRIBUTE": "external asset owner loan attribute",
    "EXTERNAL_ASSET_OWNER_LOAN_PRODUCT_ATTRIBUTE": "external asset owner loan product attribute", "FINANCIALACTIVITYACCOUNT": "financial activity account",
    "FIXEDDEPOSITACCOUNT": "fixed deposit account", "FIXEDDEPOSITPRODUCT": "fixed deposit product", "FUND": "fund", "GLACCOUNT": "gl account", "GLIMLOAN": "glim",
    "GSIMACCOUNT": "gsim account", "GUARANTOR": "guarantor", "HOLIDAY": "holiday", "INLINE_JOB": "inline job", "JOURNALENTRY": "journal entry",
    "LIKELIHOOD": "likelihood", "LOAN": "loan", "LOANCHARGE": "loan charge", "LOANPRODUCT": "loan product", "LOAN_AVAILABLE_DISBURSEMENT_AMOUNT": "available disbursement amount",
    "LOAN_ORIGINATOR": "loan originator", "OFFICETRANSACTION": "office transaction", "ORGANISATIONCREDITBUREAU": "credit bureau", "PASSWORD_PREFERENCES": "password preference",
    "PERIODICACCRUALACCOUNTING": "periodic accrual", "PERMISSION": "permission", "PROVISIONCATEGORY": "provisioning category", "PROVISIONCRITERIA": "provisioning criteria",
    "PROVISIONENTRIES": "provisioning entry", "PROVISIONJOURNALENTRIES": "provisioning journal entries", "RATE": "rate", "RECURRINGDEPOSITACCOUNT": "recurring deposit account",
    "RECURRINGDEPOSITPRODUCT": "recurring deposit product", "REPAYMENT_WITH_POSTDATEDCHECKS": "post dated check", "REPORT": "report", "RESCHEDULELOAN": "reschedule loan",
    "ROLE": "role", "SAVINGSACCOUNT": "savings account", "SAVINGSACCOUNTCHARGE": "savings account charge", "SAVINGSPRODUCT": "savings product", "SCHEDULER": "scheduler",
    "SHAREACCOUNT": "share account", "SHAREPRODUCT": "share product", "SMS": "sms", "SMSCAMPAIGN": "sms campaign", "TAXCOMPONENT": "tax component", "TAXGROUP": "tax group",
    "TELLER": "teller", "TWOFACTOR_ACCESSTOKEN": "two factor access token", "TWOFACTOR_CONFIGURATION": "two factor configuration", "USER": "user",
    "WAIVECHARGE": "loan charge", "WC_BREACH_ACTION": "working capital breach action", "WC_DELINQUENCY_ACTION": "working capital delinquency action",
    "WC_NEAR_BREACH_ACTION": "working capital near breach action", "WORKINGCAPITALBREACH": "working capital breach", "WORKINGCAPITALLOAN": "working capital loan",
    "WORKINGCAPITALLOANPRODUCT": "working capital loan product", "WORKINGCAPITALNEARBREACH": "working capital near breach",
    "WORKING_CAPITAL_LOAN_ORIGINATOR": "working capital loan originator", "CLIENTCHARGE": "client charge", "CLIENTIDENTIFIER": "client identifier",
    "GROUP": "group", "CENTER": "center", "OFFICE": "office", "STAFF": "staff", "CHARGE": "charge", "CURRENCY": "currency",
}
STATUS = {
    "INVALID": "no válido", "PENDING": "pendiente", "ACTIVE": "activo", "INACTIVE": "inactivo", "CLOSED": "cerrado", "REJECTED": "rechazado",
    "WITHDRAWN": "retirado", "TRANSFER_IN_PROGRESS": "transferencia en curso", "TRANSFER_ON_HOLD": "transferencia en espera",
    "SUBMITTED_AND_PENDING_APPROVAL": "presentado y pendiente de aprobación", "APPROVED": "aprobado", "WITHDRAWN_BY_CLIENT": "retirado por el cliente",
    "WITHDRAWN_BY_APPLICANT": "retirado por el solicitante", "CLOSED_OBLIGATIONS_MET": "cerrado (obligaciones cumplidas)", "CLOSED_WRITTEN_OFF": "cerrado (fallido)",
    "CLOSED_RESCHEDULE_OUTSTANDING_AMOUNT": "cerrado (reprogramado)", "OVERPAID": "sobrepagado", "PRE_MATURE_CLOSURE": "cierre anticipado", "MATURED": "vencido (madurado)",
    "NONE": "sin subestado", "DORMANT": "durmiente", "ESCHEAT": "abandonado (escheat)", "BLOCK": "bloqueado", "BLOCK_CREDIT": "abonos bloqueados",
    "BLOCK_DEBIT": "cargos bloqueados", "SUCCESS": "correcto", "PARTIAL": "parcial", "FAILED": "fallido", "DISABLED": "deshabilitado", "DELETED": "eliminado",
    "PENDING_FOR_ACTIVATION": "pendiente de activación", "COMPLETED": "completado", "SENT": "enviado", "DELIVERED": "entregado",
    "WAITING_FOR_DELIVERY_REPORT": "esperando acuse de entrega", "ERROR": "error", "ACCEPTED": "aceptado", "APPLIED": "solicitado", "PURCHASED": "comprado",
    "REDEEMED": "reembolsado", "CHARGE_PAYMENT": "pago de cargo", "INITIATED": "iniciado", "POSTED": "abonado", "ACTIVE_INTERMEDIATE": "activo (intermedio)",
    "DECLINED": "denegado", "PENDING_INTERMEDIATE": "pendiente (intermedio)", "BUYBACK": "recomprado", "BUYBACK_INTERMEDIATE": "recompra (intermedia)",
    "FORECLOSED": "cancelado anticipadamente", "CONTRACT_TERMINATION": "contrato terminado", "LOAN_WITHDRAWAL": "desistido", "TO_BE_SENT": "pendiente de envío",
    "BALANCE_ZERO": "saldo cero", "BALANCE_NEGATIVE": "saldo negativo", "SAMEDAY_TRANSFERS": "transferencias en el mismo día", "USER_REQUESTED": "solicitado por el usuario",
}
EVENT_VERB = {"create": "dado de alta", "created": "dado de alta", "activate": "activado", "close": "cerrado", "reactivate": "reactivado", "reject": "rechazado",
              "rejected": "rechazado", "approve": "aprobado", "approved": "aprobado", "withdraw": "retirado", "withdrawn": "retirado", "deposit": "depósito registrado",
              "withdrawal": "retirada registrada", "disbursal": "desembolsado", "modified": "modificado", "changed": "modificado", "change": "modificado",
              "deleted": "eliminado", "updated": "modificado", "post": "(posterior)", "pre": "(previo)"}

ART = {("m", "s"): "el", ("f", "s"): "la", ("m", "p"): "los", ("f", "p"): "las"}
UNDEF = {("m", "s"): "un", ("f", "s"): "una", ("m", "p"): "unos", ("f", "p"): "unas"}


def toks(s):
    s = re.sub(r"(ApiResource|Resource|Api|V2|V1)$", "", s or "")
    return [t.lower() for t in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", s)]


STOP = {"de", "del", "entre", "a", "al", "por", "para", "con", "en", "sin", "(", "y", "o"}


def _pl(first):
    if first.endswith(("s", "x")) and not first.endswith(("és", "ás")):
        return first
    if first.endswith("ón"):
        return first[:-2] + "ones"
    if first.endswith("és"):
        return first[:-2] + "eses"
    if first.endswith("z"):
        return first[:-1] + "ces"
    if first[-1:] in "aeiouáéó":
        return first + "s"
    if first[:1].isupper() or first.startswith(("(", "«")):
        return first
    return first + "es"


def plural_es(w):
    out, stop = [], False
    for i, x in enumerate(w.split(" ")):
        if stop or x in STOP or x.startswith("("):
            stop = True
            out.append(x)
        else:
            out.append(_pl(x) if (i == 0 or x[-1:] in "oaeléz") else x)
    return " ".join(out)


def singular(t):
    if t in NOUN or t in PLURAL_ONLY:
        return t, t in ("days", "slabs", "properties", "partitions", "methods", "ids", "exports", "jobs", "charges", "makercheckers")
    for suf, rep in (("ies", "y"), ("ses", "s"), ("es", ""), ("s", "")):
        if t.endswith(suf) and (t[: -len(suf)] + rep) in NOUN:
            return t[: -len(suf)] + rep, True
    return t, False


def unit_list(tokens):
    """Greedy multi-word match → list of (es, gender, plural, is_adj, raw)."""
    out, i, unknown = [], 0, []
    sing = [singular(t) for t in tokens]
    while i < len(tokens):
        hit = None
        for j in range(len(tokens), i, -1):
            key = " ".join(s for s, _ in sing[i:j])
            raw = " ".join(tokens[i:j])
            if j - i > 1 and (key in MW or raw in MW):
                hit = (j, MW.get(raw) or MW[key])
                break
        if hit:
            j, (es, g) = hit
            out.append((es, g, sing[j - 1][1], False, " ".join(tokens[i:j])))
            i = j
            continue
        t = tokens[i]
        s, pl = sing[i]
        if t in ADJ and i < len(tokens) - 1:
            out.append((ADJ[t], None, False, True, t))
        elif s in NOUN:
            es, g = NOUN[s]
            if es:
                out.append((es, g, pl, False, t))
        elif s in MW:
            es, g = MW[s]
            out.append((es, g, pl, False, t))
        else:
            unknown.append(t)
            out.append((t, "m", False, False, t))
        i += 1
    return out, unknown


def compound(tokens, plural=None):
    """English modifier-head compound → Spanish noun phrase. Returns (text, gender, plural, unknown)."""
    units, unknown = unit_list([t for t in tokens if t not in ("all", "one", "v")])
    nouns = [u for u in units if not u[3]]
    if not nouns:
        return "", "m", False, unknown
    head = nouns[-1]
    g, pl = head[1], head[2] if plural is None else plural
    adjs = [u[0][0 if g == "m" else 1] for u in units if u[3]]
    txt = plural_es(head[0]) if pl else head[0]
    if adjs:
        txt += " " + " ".join(_pl(a) if pl else a for a in adjs)
    for u in reversed(nouns[:-1]):
        if u[0] and u[0] not in txt:
            txt += " de " + u[0]
    return txt, g, pl, unknown


def with_art(np, g, pl, art=ART):
    return f"{art[(g, 'p' if pl else 's')]} {np}" if np else ""


def phrase(tokens, plural=None):
    """Tokens with prepositions → Spanish phrase with definite article on the first segment."""
    j = " ".join(tokens)
    for a, b in (("point in time", "pointintime"), ("catch up", "catchup")):
        j = j.replace(a, b)
    tokens = j.split()
    segs, cur, preps = [], [], []
    for t in tokens:
        if t in PREP and cur:
            segs.append(cur)
            preps.append(PREP[t])
            cur = []
        else:
            cur.append(t)
    segs.append(cur)
    parts, unknown = [], []
    for k, s in enumerate(segs):
        np, g, pl, unk = compound(s, plural if k == 0 else None)
        unknown += unk
        if not np:
            continue
        if k == 0:
            parts.append(with_art(np, g, pl))
        else:
            parts.append(f"{preps[k - 1]} {with_art(np, g, pl)}")
    txt = " ".join(parts)
    txt = re.sub(r"\bde el\b", "del", txt)
    txt = re.sub(r"\ba el\b", "al", txt)
    return txt, unknown


def obj_entity(entity):
    eng = ENTITY.get(entity) or entity.lower().replace("_", " ")
    return phrase(eng.split())


def action_phrase(action, entity):
    """Command (action, entity) → 'aprobar el préstamo'."""
    verb = ACTION.get(action, (action.lower(), ""))[0]
    obj, unk = obj_entity(entity)
    txt = f"{verb} {obj}".strip()
    txt = re.sub(r"\bde el\b", "del", txt)
    txt = re.sub(r"\ba el\b", "al", txt)
    txt = re.sub(r"\ben el\b", "en el", txt)
    return txt, unk + ([] if action in ACTION else [action])


NOMINAL_VERBS = {"creation": "dar de alta", "create": "dar de alta", "delete": "eliminar", "update": "modificar", "upload": "cargar",
                 "activate": "activar", "close": "cerrar", "execute": "ejecutar", "switch": "cambiar", "assign": "asignar", "unassign": "desasignar",
                 "associate": "asociar", "disassociate": "desasociar", "transfer": "transferir", "save": "guardar"}


def typed_phrase(request_cls):
    """Typed request DTO (e.g. GroupAssignStaffRequest) → 'asignar empleado al grupo'."""
    t = toks(re.sub(r"Request$", "", request_cls))
    vi = next((i for i, x in enumerate(t) if x in NOMINAL_VERBS), None)
    if vi is None:
        obj, unk = phrase(t)
        return f"gestionar {obj}", unk
    verb = NOMINAL_VERBS[t[vi]]
    subject, rest = t[:vi], t[vi + 1:]
    if rest:
        o1, u1 = phrase(rest)
        o2, u2 = phrase(subject)
        txt = f"{verb} {o1} " + (f"de {o2}" if o2 else "")
        txt = re.sub(r"\bde el\b", "del", txt).strip()
        return txt, u1 + u2
    o, u = phrase(subject)
    return f"{verb} {o}", u


def method_phrase(method, resource=None, mode=None):
    """Java method name (+ resource class) → Spanish operation phrase. mode: list|detail|template|None."""
    t = toks(method)
    if not t:
        return "", []
    v = t[0]
    rest = t[1:]
    if v == "re" and rest:
        v, rest = "re" + rest[0], rest[1:]
    verb = VERB.get(v)
    if verb is None:
        obj, unk = phrase(t)
        return f"gestionar {obj}", unk
    generic = {"all", "one", "template", "details", "detail", "by", "id", "list", "data", "s"}
    if (not rest or set(rest) <= generic) and resource:
        rest = toks(resource) + [x for x in rest if x == "template"]
    rest = [x for x in rest if x != "template"] if mode == "template" else rest
    obj, unk = phrase(rest, plural=True if mode == "list" else (False if mode in ("detail", "template") else None))
    if mode == "list" and verb == "consultar":
        txt = f"consultar el listado de {obj}"
    elif mode == "detail" and verb == "consultar":
        txt = f"consultar el detalle de {obj}"
    elif mode == "template":
        txt = f"obtener la plantilla (valores por defecto y opciones) para {obj}"
    else:
        txt = f"{verb} {obj}".strip()
    for a, b in (("de el", "del"), ("a el", "al"), ("de los los", "de los"), ("para el", "para el")):
        txt = re.sub(rf"\b{a}\b", b, txt)
    return txt, unk


def status_es(v):
    return STATUS.get(v, v.replace("_", " ").lower())


def event_es(cls):
    """Business event class → 'LoanApprovedBusinessEvent (préstamo aprobado)' only when fully translatable."""
    t = toks(re.sub(r"BusinessEvent$", "", cls))
    vi = next((i for i in range(len(t) - 1, 0, -1) if t[i] in EVENT_VERB and t[i] not in ("post", "pre")), None)
    if vi is None or any(x not in EVENT_VERB for x in t[vi:]):
        return cls
    np, g, pl, unk = compound(t[:vi])
    if unk or not np:
        return cls
    suf = " ".join(EVENT_VERB[x] for x in t[vi:])
    if g == "f":
        suf = re.sub(r"o\b", "a", suf, count=1)
    return f"{cls} ({np} {suf})"


def entity_from_exception(exc):
    t = toks(re.sub(r"(NotFound|Not Found)?Exception$", "", exc))
    np, unk = phrase([x for x in t if x not in ("not", "found")])
    return np


def capital(s):
    return s[:1].upper() + s[1:] if s else s
