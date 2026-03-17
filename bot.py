from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import re

app = Flask(__name__)

# Un diccionario por número de teléfono, así si varios usan el bot
# cada uno tiene su propia caja
cajas = {}  # { "whatsapp:+549…": [{"nombre": …, "monto": …}] }

CONSULTA = ["cuanto llevo", "cuánto llevo", "cuanto va", "cuánto va",
"parcial", "total parcial", "cuanto es", "cuánto es"]

def fmt(n):
    return f"{n:,.0f}".replace(",", ".")

def parsear(texto):
    """Extrae nombre y monto del texto. Ej: 'Juan Perez 5000' → {nombre, monto}"""
    m = re.match(r'^(.*?)\s+\$?([\d.,]+)\s*$', texto.strip())
    if not m:
        return None
    nombre = m.group(1).strip()
    monto_str = m.group(2).replace(".", "").replace(",", ".")
    try:
        monto = float(monto_str)
    except:
        return None
    if not nombre or monto <= 0:
        return None
    return {"nombre": nombre, "monto": monto}

@app.route("/bot", methods=["POST"])
def bot():
    remitente = request.form.get("From", "")
    texto     = request.form.get("Body", "").strip()
    lower     = texto.lower()

    # Inicializar caja si es la primera vez
    if remitente not in cajas:
        cajas[remitente] = []

    cobros = cajas[remitente]
    resp   = MessagingResponse()

    # ── CERRAR ────────────────────────────────────────────────
    if lower == "cerrar":
        if not cobros:
            resp.message("⚠️ No hay cobros registrados todavía.")
            return str(resp)

        total  = sum(c["monto"] for c in cobros)
        lineas = "\n".join(f"• {c['nombre']}: ${fmt(c['monto'])}" for c in cobros)
        msg = (
            f"🧾 *Cierre de caja*\n\n"
            f"{lineas}\n\n"
            f"*TOTAL: ${fmt(total)}*\n"
            f"_{len(cobros)} cobro{'s' if len(cobros) != 1 else ''}_\n\n"
            f"🔄 Caja reiniciada."
        )
        cajas[remitente] = []  # reinicio automático
        resp.message(msg)
        return str(resp)

    # ── CUANTO LLEVO ──────────────────────────────────────────
    if any(k in lower for k in CONSULTA):
        if not cobros:
            resp.message("📭 Todavía no hay cobros registrados.")
            return str(resp)

        total  = sum(c["monto"] for c in cobros)
        lineas = "\n".join(f"• {c['nombre']}: ${fmt(c['monto'])}" for c in cobros)
        msg = (
            f"📊 *Parcial hasta ahora:*\n\n"
            f"{lineas}\n\n"
            f"💰 *TOTAL: ${fmt(total)}*\n"
            f"_{len(cobros)} cobro{'s' if len(cobros) != 1 else ''}_"
        )
        resp.message(msg)
        return str(resp)

    # ── PEDIDO NORMAL → silencio ───────────────────────────────
    p = parsear(texto)
    if p:
        cobros.append(p)
        # Sin respuesta — acumula en silencio

    return str(resp)  # respuesta vacía = sin mensaje

if __name__ == "__main__":
    app.run(debug=True, port=5000)
