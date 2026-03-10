from flask import Flask, render_template, request, redirect, send_file
import sqlite3
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import pandas as pd
from flask import send_file

app = Flask(__name__)

DATABASE = "database.db"


# ==========================
# CONEXIÓN A BASE DE DATOS
# ==========================
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================
# CREAR TABLAS SI NO EXISTEN
# ==========================
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS comprobantes (
        id TEXT PRIMARY KEY,
        nombre TEXT,
        monto REAL,
        fecha TEXT,
        observacion TEXT
    )
    """)

    conn.commit()
    conn.close()


# ==========================
# GENERAR TICKET
# ==========================
def generar_ticket(id, nombre, monto, fecha, observacion):

    width = 600
    height = 400

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    font_title = ImageFont.load_default()
    font = ImageFont.load_default()

    y = 20

    draw.text((20, y), "CONTROL DE PAGOS", fill="black", font=font_title)
    y += 40

    draw.text((20, y), f"ID: {id}", fill="black", font=font)
    y += 40

    draw.text((20, y), f"Nombre: {nombre}", fill="black", font=font)
    y += 40

    draw.text((20, y), f"Monto: S/ {monto}", fill="black", font=font)
    y += 40

    draw.text((20, y), f"Fecha: {fecha}", fill="black", font=font)
    y += 40

    draw.text((20, y), f"Observación: {observacion}", fill="black", font=font)

    if not os.path.exists("comprobantes"):
        os.makedirs("comprobantes")

    ruta = f"comprobantes/{id}.png"

    img.save(ruta)

    return ruta

# ==========================
# EXPORTAR EXCEL
# ==========================

@app.route("/exportar_excel")
def exportar_excel():

    conn = get_db()

    df = pd.read_sql_query("SELECT * FROM comprobantes", conn)

    archivo = "comprobantes.xlsx"

    df.to_excel(archivo, index=False)

    conn.close()

    return send_file(archivo, as_attachment=True)

# ==========================
# DESCARGAR COMPROBANTE
# ==========================

@app.route("/descargar/<id>")
def descargar_comprobante(id):

    ruta = f"comprobantes/{id}.png"

    if os.path.exists(ruta):
        return send_file(ruta, as_attachment=True)

    return "Comprobante no encontrado"

# ==========================
# VER COMPROBANTE
# ==========================

@app.route("/ver/<id>")
def ver_comprobante(id):

    ruta = f"comprobantes/{id}.png"

    if os.path.exists(ruta):
        return send_file(ruta)

    return "Comprobante no encontrado"

# ==========================
# GENERAR ID AUTOMÁTICO
# ==========================

def generar_id(nombre):

    conn = get_db()
    cursor = conn.cursor()

    year = datetime.now().year

    nombre_normalizado = nombre.replace(" ", "").upper()

    cursor.execute("""
    SELECT id FROM comprobantes
    WHERE id LIKE ?
    ORDER BY id DESC
    LIMIT 1
    """, (f"{year}-%",))

    last = cursor.fetchone()

    if last:
        last_number = int(last["id"].split("-")[-1])
        new_number = last_number + 1
    else:
        new_number = 1

    conn.close()

    return f"{year}-{nombre_normalizado}-{str(new_number).zfill(4)}"


# ==========================
# DASHBOARD
# ==========================
@app.route("/")
def dashboard():

    conn = get_db()
    cursor = conn.cursor()

    hoy = datetime.now().strftime("%Y-%m-%d")
    mes = datetime.now().strftime("%Y-%m")

    cursor.execute("SELECT COUNT(*) FROM comprobantes WHERE fecha=?", (hoy,))
    pagos_hoy = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(monto) FROM comprobantes WHERE fecha=?", (hoy,))
    total_hoy = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(monto) FROM comprobantes WHERE fecha LIKE ?", (f"{mes}%",))
    total_mes = cursor.fetchone()[0] or 0

    conn.close()

    return render_template(
        "dashboard.html",
        pagos_hoy=pagos_hoy,
        total_hoy=total_hoy,
        total_mes=total_mes
    )


# ========================
# HISTORIAL
# ========================
@app.route("/historial")
def historial():

    buscar = request.args.get("buscar")

    conn = get_db()
    cursor = conn.cursor()

    if buscar:
        cursor.execute(
            "SELECT * FROM comprobantes WHERE nombre LIKE ? ORDER BY id DESC",
            (f"%{buscar}%",)
        )
    else:
        cursor.execute(
            "SELECT * FROM comprobantes ORDER BY id DESC"
        )

    comprobantes = cursor.fetchall()

    conn.close()

    return render_template(
        "historial.html",
        comprobantes=comprobantes
    )


# ==========================
# ELIMINAR COMPROBANTE
# ==========================
@app.route("/eliminar/<id>")
def eliminar(id):

    conn = get_db()
    cursor = conn.cursor()

    # eliminar registro
    cursor.execute("DELETE FROM comprobantes WHERE id=?", (id,))
    conn.commit()
    conn.close()

    # eliminar imagen
    ruta = f"comprobantes/{id}.png"

    if os.path.exists(ruta):
        os.remove(ruta)

    return redirect("/historial")
# ==========================
# NUEVO COMPROBANTE
# ==========================
@app.route("/nuevo", methods=["GET","POST"])
def nuevo():

    if request.method == "POST":

        nombre = request.form["nombre"]
        monto = request.form["monto"]
        fecha = request.form["fecha"]
        observacion = request.form["observacion"]

        comprobante_id = generar_id(nombre)

        return render_template(
            "verificar.html",
            id=comprobante_id,
            nombre=nombre,
            monto=monto,
            fecha=fecha,
            observacion=observacion
        )

    return render_template("nuevo.html")


# ==========================
# CONFIRMAR COMPROBANTE
# ==========================
@app.route("/confirmar", methods=["POST"])
def confirmar():

    comprobante_id = request.form["id"]
    nombre = request.form["nombre"]
    monto = request.form["monto"]
    fecha = request.form["fecha"]
    observacion = request.form["observacion"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO comprobantes
    VALUES (?, ?, ?, ?, ?)
    """,(comprobante_id,nombre,monto,fecha,observacion))

    conn.commit()
    conn.close()

    ruta = generar_ticket(
        comprobante_id,
        nombre,
        monto,
        fecha,
        observacion
    )

    return send_file(ruta, as_attachment=True)


# ==========================
# INICIAR APP
# ==========================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)