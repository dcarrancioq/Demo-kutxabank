"""Diagramas PNG (Pillow) del plan de transición: hoja de ruta y arquitectura de convivencia."""
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COLORS = ["#5d6d7e", "#4f46e5", "#0891b2", "#0d9488", "#16a34a", "#ca8a04", "#ea580c", "#db2777", "#7c3aed", "#b03a2e", "#922b21", "#283747"]


def f(s, b=False):
    return ImageFont.truetype(FONTB if b else FONT, s)


def wrap(dr, text, font, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if dr.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def roadmap(path, waves, domain_wave, dom_names, apps):
    W, rowh, left = 2000, 92, 520
    n = len(waves)
    H = 120 + rowh * n + 60
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    dr.text((30, 25), f"Hoja de ruta por dominios completos (PROPOSED) — convivencia AS-IS ↔ TO-BE hasta {waves[-1]['id']}", fill="#13294b", font=f(26, True))
    colw = (W - left - 40) / n
    for i, w in enumerate(waves):
        x = left + i * colw
        dr.rectangle([x, 80, x + colw - 4, 110], fill=COLORS[i])
        dr.text((x + 8, 84), w["id"], fill="white", font=f(18, True))
    for i, w in enumerate(waves):
        y = 120 + i * rowh
        dr.rectangle([20, y, W - 20, y + rowh - 6], fill="#f4f6f9" if i % 2 else "white")
        doms = [d for d, ww in domain_wave.items() if ww == w["id"]]
        for k, ln in enumerate(wrap(dr, f"{w['id']} · {w['name']}", f(15, True), left - 50)[:2]):
            dr.text((30, y + 6 + k * 19), ln, fill="#16202c", font=f(15, True))
        dr.text((30, y + 48), ", ".join(doms) if doms else "—", fill="#5b6878", font=f(13))
        x0 = left + i * colw
        dr.rounded_rectangle([x0 + 2, y + 10, x0 + colw - 6, y + rowh - 16], radius=8, fill=COLORS[i])
        dr.text((x0 + 10, y + 26), ("Habilitadores" if i == 0 else "SoR → TO-BE") if i < n - 1 else "Apagado", fill="white", font=f(14, True))
        if i < n - 1:
            dr.rectangle([x0 + colw - 6, y + 34, W - 40, y + 50], fill="#d6eaf8")
            free = W - 40 - (x0 + colw)
            lbl = "convivencia: CDC + sincronización inversa + puente de eventos" if free > 470 else (f"convivencia hasta {waves[-1]['id']}" if free > 160 else f"→ {waves[-1]['id']}")
            dr.text((x0 + colw + 4, y + 34), lbl, fill="#1f5fa8", font=f(12))
    dr.text((30, H - 42), f"Cada dominio migra completo en una oleada; las 27 aplicaciones AS-IS se decomisionan funcionalmente en su oleada y la retirada física del despliegue único se hace en {waves[-1]['id']}.", fill="#5b6878", font=f(15))
    im.save(path)


def coexistence(path):
    W, H = 2000, 1150
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    dr.text((30, 22), "Arquitectura de convivencia AS-IS ↔ TO-BE (PROPOSED)", fill="#13294b", font=f(28, True))

    def box(x0, y0, x1, y1, title, lines, fill, out):
        dr.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=fill, outline=out, width=3)
        dr.text((x0 + 14, y0 + 10), title, fill="#16202c", font=f(19, True))
        yy = y0 + 42
        for ln in lines:
            for s in wrap(dr, ln, f(14), x1 - x0 - 28):
                dr.text((x0 + 14, yy), s, fill="#283747", font=f(14))
                yy += 19

    def arrow(x0, y0, x1, y1, label, col="#1f5fa8"):
        dr.line([x0, y0, x1, y1], fill=col, width=4)
        import math
        a = math.atan2(y1 - y0, x1 - x0)
        for s in (2.6, -2.6):
            dr.line([x1, y1, x1 - 18 * math.cos(a + s / 6), y1 - 18 * math.sin(a + s / 6)], fill=col, width=4)
        dr.text(((x0 + x1) / 2 + 8, (y0 + y1) / 2 - 22), label, fill=col, font=f(14, True))

    box(700, 80, 1300, 170, "Canales: web-app, SDK, integraciones, carga masiva", ["Mismo contrato REST /v1 (sin cambios para los consumidores)"], "#eef2f7", "#5b6878")
    box(620, 230, 1380, 400, "Gateway de convivencia (strangler)", ["Autenticación común (IdP OAuth2/OIDC) y propagación de tenant", "Enrutamiento por tenant + ruta (+ id de entidad) según el registro de propiedad", "Shadow / espejado de lecturas y comparación; agregación (makercheckers, auditoría, búsqueda, jobs)", "Feature flags y anillos de tenants; rollback por configuración"], "#d6eaf8", "#1f5fa8")
    box(1460, 230, 1960, 400, "Registro de propiedad", ["(tenant, entidad, id) → AS-IS | TO-BE", "Única fuente de verdad del enrutamiento", "Versionado y auditado"], "#fdebd0", "#ca6f1e")
    box(40, 470, 760, 850, "AS-IS: Apache Fineract (despliegue único)", ["27 aplicaciones lógicas; 297 tablas por tenant", "Pipeline de comandos legacy + maker-checker", "Outbox m_external_event (Avro) + Kafka/ActiveMQ", "Quartz/Spring Batch: jobs y COB de lo que aún es AS-IS", "Tablas legacy de dominios ya migrados: réplica alimentada desde TO-BE (FKs intactas)"], "#f9ebea", "#b03a2e")
    box(1240, 470, 1960, 850, "TO-BE: 17 dominios (monolito modular primero, ADR-001)", ["Pipeline tipado CommandDispatcher (ADR-003)", "Propiedad exclusiva de tablas por dominio (ADR-004)", "Outbox + Avro (ADR-005) en bus de eventos", "Orquestador de cierre: fecha de negocio única y COB secuenciado", "Modelos de lectura de datos AS-IS (CDC)"], "#e8f8f5", "#148f77")
    box(800, 470, 1200, 640, "ACL (anticorrupción)", ["JsonCommand/CommandWrapper ↔ DTOs tipados", "Sagas con idempotencia y compensación"], "#f4ecf7", "#7d3c98")
    box(800, 680, 1200, 850, "Puente de eventos", ["Outbox AS-IS → bus TO-BE (mismos esquemas Avro)", "Deduplicación por id de evento"], "#f4ecf7", "#7d3c98")
    box(40, 920, 960, 1110, "Datos: CDC AS-IS → TO-BE y sincronización inversa TO-BE → AS-IS", ["Carga inicial + CDC de puesta al día + reconciliación (recuentos, checksums, sumas monetarias)", "IDs legacy preservados; rango reservado para altas TO-BE", "Sincronización inversa hasta que el último consumidor AS-IS se decomisiona"], "#fef9e7", "#b7950b")
    box(1000, 920, 1960, 1110, "Control: comparador de paralelo, reconciliación y observabilidad", ["Diferencias de respuestas, eventos, saldos, calendarios, asientos", "Trazas OpenTelemetry extremo a extremo; KPIs de convivencia", "Criterios go/no-go por oleada"], "#eaf2f8", "#2874a6")
    arrow(1000, 170, 1000, 230, "")
    arrow(800, 400, 500, 470, "rutas AS-IS")
    arrow(1200, 400, 1500, 470, "rutas TO-BE")
    arrow(1380, 315, 1460, 315, "")
    arrow(1240, 560, 1200, 560, "")
    arrow(800, 560, 760, 560, "")
    arrow(760, 765, 800, 765, "")
    arrow(1200, 765, 1240, 765, "")
    arrow(400, 850, 400, 920, "CDC", "#b7950b")
    arrow(1600, 850, 1600, 920, "", "#2874a6")
    arrow(960, 1015, 1000, 1015, "")
    im.save(path)
