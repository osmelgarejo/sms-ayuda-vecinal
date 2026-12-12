#!/usr/bin/env python3
"""
SMS Ayuda Vecinal - servicio de informacion por SMS para cortes de luz y agua.

Los vecinos envian palabras clave (AGUA, LUZ, AVISOS, AYUDA, REPORTE...) al
numero del servicio y reciben respuestas por SMS. Funciona con cualquier
celular basico: del lado del vecino no hace falta internet.

Solo usa la libreria estandar de Python, asi corre en Termux (Android) sin
instalar nada mas.

Modos de uso:
  python sms_vecinal.py simular            # prueba en la consola, sin SMS
  python sms_vecinal.py smsgate            # con la app "SMS Gateway for Android"
  python sms_vecinal.py termux             # con Termux:API (sin otra app)

Ver LEEME.md para la guia completa.
"""
import argparse
import base64
import hashlib
import html
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

AQUI = os.path.dirname(os.path.abspath(__file__))

CONFIG_POR_DEFECTO = {
    "nombre_servicio": "SMS Ayuda Vecinal",
    "base_de_datos": "sms_vecinal.db",
    # Numeros que pueden usar los comandos de administracion (#AVISO, #AGUA...).
    "admins": [],
    # Codigo de pais para normalizar numeros locales (0981... -> +595981...).
    "codigo_pais": "595",
    # Limite de respuestas por numero y por hora (protege el saldo del chip).
    "max_respuestas_por_hora": 8,
    # Segundos de espera entre SMS de un envio masivo (#AVISO).
    "pausa_entre_envios_seg": 4,
    # Largo maximo de una respuesta (3 SMS de 153 caracteres).
    "max_caracteres": 459,
    # Modo smsgate: datos de la app SMS Gateway for Android (modo servidor local).
    "smsgate_url": "http://127.0.0.1:8080",
    "smsgate_usuario": "sms",
    "smsgate_clave": "",
    # Puerto donde este programa escucha los webhooks y sirve el panel.
    "puerto": 8090,
    # Clave del panel web (usuario "admin"). Vacio = panel desactivado.
    "clave_panel": "",
    # Modo termux: cada cuantos segundos revisar la bandeja de entrada.
    "termux_intervalo_seg": 10,
}

# ---------------------------------------------------------------------------
# Texto: normalizacion y alfabeto GSM-7
# ---------------------------------------------------------------------------

# Caracteres del alfabeto GSM 03.38. Si una respuesta usa solo estos, cada SMS
# admite 160 caracteres; si incluye uno solo fuera (por ejemplo "a con tilde"),
# el SMS pasa a UCS-2 y entra en 70. Por eso quitamos tildes al responder.
GSM7 = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM7_EXT = set("^{}\\[~]|€")


def a_gsm7(texto):
    """Convierte el texto a caracteres GSM-7 (quita tildes pero conserva la ñ)."""
    salida = []
    for c in texto:
        if c in GSM7 or c in GSM7_EXT:
            salida.append(c)
            continue
        base = unicodedata.normalize("NFD", c)[0]
        if base in GSM7:
            salida.append(base)
        elif c in "“”«»":
            salida.append('"')
        elif c in "‘’´`":
            salida.append("'")
        elif c in "–—":
            salida.append("-")
        else:
            salida.append("?")
    return "".join(salida)


def sin_tildes_mayus(texto):
    t = unicodedata.normalize("NFD", texto)
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t.upper().strip()


def recortar(texto, maximo):
    if len(texto) <= maximo:
        return texto
    return texto[: maximo - 3].rstrip() + "..."


def normalizar_numero(numero, codigo_pais="595"):
    n = re.sub(r"[^\d+]", "", numero or "")
    if n.startswith("00"):
        n = "+" + n[2:]
    if n.startswith("+"):
        return n
    if n.startswith("0") and len(n) >= 9:
        return "+" + codigo_pais + n[1:]
    if n.startswith(codigo_pais) and len(n) >= 11:
        return "+" + n
    return n


def es_numero_de_persona(numero):
    """Los numeros cortos (operadora, promociones, bancos) no reciben respuesta,
    para no entrar en bucles de respuestas automaticas ni gastar saldo."""
    digitos = re.sub(r"\D", "", numero or "")
    return len(digitos) >= 8


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------

ESQUEMA = """
CREATE TABLE IF NOT EXISTS puntos_agua (
    id INTEGER PRIMARY KEY, texto TEXT NOT NULL, activo INTEGER DEFAULT 1,
    creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS avisos (
    id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, texto TEXT NOT NULL,
    creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reportes (
    id INTEGER PRIMARY KEY, numero TEXT NOT NULL, texto TEXT NOT NULL,
    creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY, numero TEXT NOT NULL, texto TEXT NOT NULL,
    estado TEXT DEFAULT 'abierto', creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS suscriptores (
    numero TEXT PRIMARY KEY, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS voluntarios (
    numero TEXT PRIMARY KEY, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mensajes (
    id INTEGER PRIMARY KEY, direccion TEXT NOT NULL, numero TEXT NOT NULL,
    texto TEXT NOT NULL, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS salida (
    id INTEGER PRIMARY KEY, numero TEXT NOT NULL, texto TEXT NOT NULL,
    estado TEXT DEFAULT 'pendiente', intentos INTEGER DEFAULT 0,
    creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vistos (huella TEXT PRIMARY KEY);
"""


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def hora_corta(marca):
    # "2026-12-11 14:05" -> "11/12 14:05"
    try:
        d = datetime.strptime(marca, "%Y-%m-%d %H:%M")
        return d.strftime("%d/%m %H:%M")
    except ValueError:
        return marca


class Base:
    def __init__(self, ruta):
        self.lock = threading.Lock()
        self.con = sqlite3.connect(ruta, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(ESQUEMA)
        self.con.commit()

    def q(self, sql, args=()):
        with self.lock:
            cur = self.con.execute(sql, args)
            self.con.commit()
            return cur

    def todos(self, sql, args=()):
        with self.lock:
            return self.con.execute(sql, args).fetchall()

    def uno(self, sql, args=()):
        with self.lock:
            return self.con.execute(sql, args).fetchone()


# ---------------------------------------------------------------------------
# Logica del servicio
# ---------------------------------------------------------------------------

EMERGENCIA = "Emergencia: 911."
CORTE_ANDE = "Cortes de luz: ANDE 160."


class Servicio:
    def __init__(self, base, config, enviar):
        """enviar(numero, texto) pone un SMS en la cola de salida."""
        self.db = base
        self.cfg = config
        self.enviar = enviar

    @property
    def admins(self):
        # Se calcula cada vez: si se cambian los admins desde el panel, rige al instante.
        return {normalizar_numero(a, self.cfg["codigo_pais"]) for a in self.cfg["admins"]}

    # -- entrada ----------------------------------------------------------
    def recibir(self, numero, texto):
        """Procesa un SMS entrante. Devuelve la respuesta (o None)."""
        numero = normalizar_numero(numero, self.cfg["codigo_pais"])
        texto = (texto or "").strip()
        self.db.q("INSERT INTO mensajes(direccion,numero,texto,creado) VALUES('entra',?,?,?)",
                  (numero, texto, ahora()))
        if not es_numero_de_persona(numero):
            return None

        palabras = texto.split(None, 1)
        clave = sin_tildes_mayus(palabras[0]) if palabras else ""
        clave = clave.strip(".,;:!?¡¿")
        resto = palabras[1].strip() if len(palabras) > 1 else ""

        if clave.startswith("#"):
            if numero in self.admins:
                respuesta = self.comando_admin(numero, clave[1:], resto)
            else:
                respuesta = "Comando no permitido. Envia MENU para ver opciones."
        else:
            respuesta = self.comando_vecino(numero, clave, resto)

        if respuesta and self.puede_responder(numero):
            self.enviar(numero, self.formatear(respuesta))
        return respuesta

    def puede_responder(self, numero):
        if numero in self.admins:
            return True
        n = self.db.uno(
            "SELECT COUNT(*) c FROM salida WHERE numero=? AND creado>=?",
            (numero, datetime.fromtimestamp(time.time() - 3600).strftime("%Y-%m-%d %H:%M")))
        return n["c"] < self.cfg["max_respuestas_por_hora"]

    def formatear(self, texto):
        return recortar(a_gsm7(texto), self.cfg["max_caracteres"])

    # -- comandos de vecinos ------------------------------------------------
    def comando_vecino(self, numero, clave, resto):
        if clave in ("AGUA", "Y", "YGUA"):
            return self.r_agua()
        if clave in ("LUZ", "ANDE", "CORTE"):
            return self.r_luz()
        if clave in ("AVISO", "AVISOS", "NOTICIAS"):
            return self.r_avisos()
        if clave in ("REPORTE", "REPORTAR", "REPORTO"):
            return self.r_reporte(numero, resto)
        if clave in ("AYUDA", "SOCORRO", "NECESITO", "PEDIDO"):
            return self.r_ayuda(numero, resto)
        if clave in ("PEDIDOS",):
            return self.r_pedidos()
        if clave in ("ALTA", "SUSCRIBIR", "SI"):
            self.db.q("INSERT OR IGNORE INTO suscriptores VALUES(?,?)", (numero, ahora()))
            return "Listo, vas a recibir los avisos importantes por SMS. Para dejar de recibirlos envia BAJA."
        if clave in ("BAJA", "STOP", "SALIR"):
            self.db.q("DELETE FROM suscriptores WHERE numero=?", (numero,))
            return "Listo, no vas a recibir mas avisos. Para volver envia ALTA."
        return self.r_menu()

    def r_menu(self):
        return (f"{self.cfg['nombre_servicio']}. Envia una palabra:\n"
                "AGUA puntos de agua\n"
                "LUZ estado de la luz\n"
                "AVISOS ultimas noticias\n"
                "REPORTE y tu situacion\n"
                "AYUDA y lo que necesitas\n"
                "ALTA recibir avisos\n"
                f"{EMERGENCIA}")

    def r_agua(self):
        puntos = self.db.todos("SELECT * FROM puntos_agua WHERE activo=1 ORDER BY id DESC LIMIT 5")
        if not puntos:
            return ("Todavia no hay puntos de agua confirmados. Envia ALTA para recibir aviso "
                    "cuando haya. Si sabes de uno, envia REPORTE y el lugar.")
        lineas = ["Puntos de agua:"]
        for p in puntos:
            lineas.append(f"{p['id']}) {p['texto']} ({hora_corta(p['creado'])})")
        return "\n".join(lineas)

    def r_luz(self):
        a = self.db.uno("SELECT * FROM avisos WHERE tipo='luz' ORDER BY id DESC LIMIT 1")
        estado = f"{a['texto']} ({hora_corta(a['creado'])})" if a else "Sin novedades cargadas."
        return f"Luz: {estado}\n{CORTE_ANDE} Si tenes un corte, reportalo ahi tambien."

    def r_avisos(self):
        avisos = self.db.todos("SELECT * FROM avisos ORDER BY id DESC LIMIT 3")
        if not avisos:
            return "No hay avisos por ahora. Envia ALTA para recibirlos cuando lleguen."
        return "\n".join(f"{hora_corta(a['creado'])}: {a['texto']}" for a in avisos)

    def r_reporte(self, numero, resto):
        if not resto:
            return ("Para reportar envia REPORTE y tu situacion, por ejemplo: "
                    "REPORTE sin luz ni agua desde ayer, barrio Pa'i nu")
        cur = self.db.q("INSERT INTO reportes(numero,texto,creado) VALUES(?,?,?)",
                        (numero, resto, ahora()))
        for adm in self.admins:
            self.enviar(adm, self.formatear(f"Reporte {cur.lastrowid} de {numero}: {resto}"))
        return f"Gracias, recibimos tu reporte (nro {cur.lastrowid}). {CORTE_ANDE} {EMERGENCIA}"

    def r_ayuda(self, numero, resto):
        if not resto:
            return ("Para pedir ayuda envia AYUDA, lo que necesitas y donde estas. Ej: "
                    "AYUDA necesito agua para mi abuela, calle X casi Y. "
                    f"Si hay riesgo de vida llama al 911.")
        cur = self.db.q("INSERT INTO pedidos(numero,texto,creado) VALUES(?,?,?)",
                        (numero, resto, ahora()))
        aviso = f"Pedido {cur.lastrowid} de {numero}: {resto}"
        destinos = set(self.admins) | {v["numero"] for v in self.db.todos("SELECT numero FROM voluntarios")}
        for d in destinos:
            if d != numero:
                self.enviar(d, self.formatear(aviso))
        return (f"Recibimos tu pedido (nro {cur.lastrowid}) y lo pasamos a los vecinos voluntarios. "
                f"Si hay riesgo de vida llama al 911.")

    def r_pedidos(self):
        pedidos = self.db.todos(
            "SELECT * FROM pedidos WHERE estado='abierto' ORDER BY id DESC LIMIT 4")
        if not pedidos:
            return "No hay pedidos de ayuda abiertos. Gracias por preguntar!"
        lineas = ["Pedidos abiertos (para ayudar escribi a un organizador):"]
        lineas += [f"{p['id']}) {p['texto']}" for p in pedidos]
        return "\n".join(lineas)

    # -- comandos de administracion -------------------------------------------
    def comando_admin(self, numero, clave, resto):
        if clave == "AVISO" and resto:
            self.db.q("INSERT INTO avisos(tipo,texto,creado) VALUES('general',?,?)", (resto, ahora()))
            n = self.difundir(resto)
            return f"Aviso guardado y enviado a {n} suscriptores."
        if clave == "LUZ" and resto:
            self.db.q("INSERT INTO avisos(tipo,texto,creado) VALUES('luz',?,?)", (resto, ahora()))
            return "Estado de la luz actualizado. Para enviarlo a todos usa #AVISO."
        if clave == "AGUA" and resto:
            cur = self.db.q("INSERT INTO puntos_agua(texto,creado) VALUES(?,?)", (resto, ahora()))
            return f"Punto de agua {cur.lastrowid} agregado."
        if clave in ("AGUAOFF", "SINAGUA") and resto.isdigit():
            self.db.q("UPDATE puntos_agua SET activo=0 WHERE id=?", (int(resto),))
            return f"Punto de agua {resto} quitado."
        if clave == "RESUELTO" and resto.isdigit():
            p = self.db.uno("SELECT * FROM pedidos WHERE id=?", (int(resto),))
            if not p:
                return f"No existe el pedido {resto}."
            self.db.q("UPDATE pedidos SET estado='resuelto' WHERE id=?", (int(resto),))
            return f"Pedido {resto} marcado como resuelto."
        if clave == "VOLUNTARIO" and resto:
            v = normalizar_numero(resto, self.cfg["codigo_pais"])
            self.db.q("INSERT OR IGNORE INTO voluntarios VALUES(?,?)", (v, ahora()))
            self.enviar(v, self.formatear(
                f"Fuiste agregado como voluntario de {self.cfg['nombre_servicio']}. "
                "Vas a recibir los pedidos de ayuda por SMS."))
            return f"{v} agregado como voluntario."
        if clave == "NOVOLUNTARIO" and resto:
            v = normalizar_numero(resto, self.cfg["codigo_pais"])
            self.db.q("DELETE FROM voluntarios WHERE numero=?", (v,))
            return f"{v} ya no es voluntario."
        if clave == "ESTADO":
            def c(sql):
                return self.db.uno(sql)[0]
            subs = c("SELECT COUNT(*) FROM suscriptores")
            vols = c("SELECT COUNT(*) FROM voluntarios")
            reps = c("SELECT COUNT(*) FROM reportes")
            peds = c("SELECT COUNT(*) FROM pedidos WHERE estado='abierto'")
            cola = c("SELECT COUNT(*) FROM salida WHERE estado='pendiente'")
            return (f"Suscriptores {subs}, voluntarios {vols}, reportes {reps}, "
                    f"pedidos abiertos {peds}, SMS en cola {cola}.")
        return ("Comandos: #AVISO texto | #LUZ texto | #AGUA lugar y horario | #AGUAOFF nro | "
                "#RESUELTO nro | #VOLUNTARIO numero | #NOVOLUNTARIO numero | #ESTADO")

    def difundir(self, texto):
        subs = [s["numero"] for s in self.db.todos("SELECT numero FROM suscriptores")]
        msg = self.formatear(f"AVISO {self.cfg['nombre_servicio']}: {texto} (BAJA para no recibir)")
        for s in subs:
            self.enviar(s, msg)
        return len(subs)


# ---------------------------------------------------------------------------
# Cola de salida: guarda cada SMS y lo envia de a uno, con pausa, reintentando
# si falla (por ejemplo, si el telefono se quedo sin senal un rato).
# ---------------------------------------------------------------------------

class Cola:
    def __init__(self, base, transporte, pausa):
        self.db = base
        self.transporte = transporte
        self.pausa = pausa
        self.evento = threading.Event()

    def poner(self, numero, texto):
        self.db.q("INSERT INTO salida(numero,texto,creado) VALUES(?,?,?)", (numero, texto, ahora()))
        self.evento.set()

    def procesar_una_vez(self):
        filas = self.db.todos(
            "SELECT * FROM salida WHERE estado='pendiente' AND intentos<5 ORDER BY id LIMIT 20")
        for f in filas:
            try:
                self.transporte(f["numero"], f["texto"])
                self.db.q("UPDATE salida SET estado='enviado' WHERE id=?", (f["id"],))
                self.db.q("INSERT INTO mensajes(direccion,numero,texto,creado) VALUES('sale',?,?,?)",
                          (f["numero"], f["texto"], ahora()))
            except Exception as e:  # noqa: BLE001
                self.db.q("UPDATE salida SET intentos=intentos+1 WHERE id=?", (f["id"],))
                log(f"No se pudo enviar a {f['numero']}: {e}")
            if len(filas) > 1:
                time.sleep(self.pausa() if callable(self.pausa) else self.pausa)
        return len(filas)

    def bucle(self):
        while True:
            try:
                if self.procesar_una_vez() == 0:
                    self.evento.wait(30)
                    self.evento.clear()
            except Exception as e:  # noqa: BLE001
                log(f"Error en la cola: {e}")
                time.sleep(10)


def log(msg):
    print(f"[{ahora()}] {msg}", flush=True)


# ---------------------------------------------------------------------------
# Transportes
# ---------------------------------------------------------------------------

def transporte_smsgate(cfg):
    """Envia usando la API local de la app SMS Gateway for Android."""
    url = cfg["smsgate_url"].rstrip("/") + "/message"
    cred = base64.b64encode(f"{cfg['smsgate_usuario']}:{cfg['smsgate_clave']}".encode()).decode()

    def enviar(numero, texto):
        cuerpo = json.dumps({"textMessage": {"text": texto}, "phoneNumbers": [numero]}).encode()
        req = urllib.request.Request(url, data=cuerpo, method="POST", headers={
            "Content-Type": "application/json", "Authorization": "Basic " + cred})
        with urllib.request.urlopen(req, timeout=20) as r:
            r.read()
    return enviar


def transporte_termux(numero, texto):
    subprocess.run(["termux-sms-send", "-n", numero, texto], check=True, timeout=60)


def transporte_consola(numero, texto):
    print(f"\n  >>> SMS a {numero} ({len(texto)} car.):\n  " + texto.replace("\n", "\n  "))


def registrar_webhook_smsgate(cfg):
    """Le pide a la app que avise a este programa cuando llega un SMS."""
    url = cfg["smsgate_url"].rstrip("/") + "/webhooks"
    cred = base64.b64encode(f"{cfg['smsgate_usuario']}:{cfg['smsgate_clave']}".encode()).decode()
    cuerpo = json.dumps({"id": "sms-vecinal", "event": "sms:received",
                         "url": f"http://127.0.0.1:{cfg['puerto']}/webhook"}).encode()
    req = urllib.request.Request(url, data=cuerpo, method="POST", headers={
        "Content-Type": "application/json", "Authorization": "Basic " + cred})
    with urllib.request.urlopen(req, timeout=20) as r:
        r.read()


# ---------------------------------------------------------------------------
# Servidor HTTP: webhook de SMS Gateway + panel web simple
# ---------------------------------------------------------------------------

# Campos de config.json que se pueden cambiar desde el panel. Los cambios rigen
# al instante, sin reiniciar. (tipo, minimo, maximo, ayuda)
CAMPOS_EDITABLES = [
    ("nombre_servicio", "texto", 1, 40, "Aparece en el menú y en los avisos que reciben los vecinos."),
    ("admins", "numeros", 0, 50, "Uno por línea."),
    ("max_respuestas_por_hora", "entero", 1, 100, "Si un número pasa este límite, deja de recibir respuestas hasta que pase la hora."),
    ("pausa_entre_envios_seg", "entero", 0, 60, "Espera entre cada SMS de un #AVISO a todos los suscriptos."),
    ("max_caracteres", "entero", 160, 918, "Cada SMS lleva unos 153 caracteres: 459 son 3 SMS."),
    ("termux_intervalo_seg", "entero", 3, 300, "Cada cuánto se miran los SMS que llegaron (modo Termux)."),
    ("codigo_pais", "digitos", 1, 4, "Se usa para convertir 0981... en +595981... Paraguay es 595."),
]


def validar_config(form, cfg):
    """Devuelve (cambios, errores) a partir de los datos del formulario."""
    cambios, errores = {}, []
    for clave, tipo, mn, mx, _ in CAMPOS_EDITABLES:
        valor = (form.get(clave) or [""])[0].strip()
        if tipo == "texto":
            if not (mn <= len(valor) <= mx):
                errores.append(f"{ETIQUETAS[clave]}: tiene que tener entre {mn} y {mx} caracteres.")
            else:
                cambios[clave] = valor
        elif tipo == "entero":
            if not valor.isdigit() or not (mn <= int(valor) <= mx):
                errores.append(f"{ETIQUETAS[clave]}: tiene que ser un número entre {mn} y {mx}.")
            else:
                cambios[clave] = int(valor)
        elif tipo == "digitos":
            if not valor.isdigit() or not (mn <= len(valor) <= mx):
                errores.append(f"{ETIQUETAS[clave]}: solo dígitos, de 1 a 4.")
            else:
                cambios[clave] = valor
        elif tipo == "numeros":
            lista = [n.strip() for n in re.split(r"[\n,;]+", valor) if n.strip()]
            malos = [n for n in lista if len(re.sub(r"\D", "", n)) < 8 or re.search(r"[^\d+ ()-]", n)]
            if malos:
                errores.append(f"{ETIQUETAS[clave]}: revisá estos números: " + ", ".join(malos))
            elif len(lista) > mx:
                errores.append(f"{ETIQUETAS[clave]}: como máximo {mx} números.")
            else:
                cambios[clave] = lista
    nueva = (form.get("clave_nueva") or [""])[0]
    repetida = (form.get("clave_repetida") or [""])[0]
    if nueva or repetida:
        if nueva != repetida:
            errores.append("Nueva clave: las dos claves no coinciden.")
        elif len(nueva) < 6:
            errores.append("Nueva clave: tiene que tener al menos 6 caracteres.")
        else:
            cambios["clave_panel"] = nueva
    return cambios, errores


def guardar_config(ruta, cambios):
    """Actualiza solo los campos cambiados en config.json, conservando el resto.
    Antes guarda una copia en config.json.bak."""
    actual = {}
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            actual = json.load(f)
        with open(ruta + ".bak", "w", encoding="utf-8") as f:
            json.dump(actual, f, ensure_ascii=False, indent=2)
    actual.update(cambios)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(actual, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, ruta)


def crear_servidor(cfg, servicio, base, ruta_config=None):
    # Token contra envios de formularios desde otras paginas abiertas en el navegador.
    token = secrets.token_urlsafe(16)
    origenes_validos = {f"http://127.0.0.1:{cfg['puerto']}", f"http://localhost:{cfg['puerto']}"}

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _responder(self, codigo, cuerpo, tipo="text/plain; charset=utf-8"):
            datos = cuerpo.encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(datos)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(datos)

        def _autorizado(self):
            """True si trae la clave correcta. Si no, ya respondio con el error."""
            clave = cfg.get("clave_panel") or ""
            if not clave:
                self._responder(403, "Panel desactivado: defini clave_panel en config.json")
                return False
            esperado = "Basic " + base64.b64encode(f"admin:{clave}".encode()).decode()
            if not secrets.compare_digest(self.headers.get("Authorization") or "", esperado):
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="panel", charset="UTF-8"')
                self.send_header("Content-Length", "0")
                self.end_headers()
                return False
            return True

        def do_POST(self):
            if self.path == "/panel/config":
                return self._guardar_config()
            if self.path != "/webhook":
                return self._responder(404, "no")
            largo = int(self.headers.get("Content-Length") or 0)
            try:
                evento = json.loads(self.rfile.read(largo) or b"{}")
            except ValueError:
                return self._responder(400, "json invalido")
            if evento.get("event") == "sms:received":
                p = evento.get("payload") or {}
                huella = p.get("messageId") or evento.get("id")
                if huella and base.uno("SELECT 1 FROM vistos WHERE huella=?", (huella,)):
                    return self._responder(200, "repetido")
                if huella:
                    base.q("INSERT OR IGNORE INTO vistos VALUES(?)", (huella,))
                log(f"SMS de {p.get('sender')}: {p.get('message')}")
                servicio.recibir(p.get("sender", ""), p.get("message", ""))
            return self._responder(200, "ok")

        def _guardar_config(self):
            if not self._autorizado():
                return
            origen = self.headers.get("Origin")
            if origen and origen not in origenes_validos:
                return self._responder(403, "Origen no permitido")
            largo = min(int(self.headers.get("Content-Length") or 0), 20000)
            form = parse_qs(self.rfile.read(largo).decode("utf-8", "replace"), keep_blank_values=True)
            if not secrets.compare_digest((form.get("token") or [""])[0], token):
                return self._responder(403, "Formulario vencido: volve a abrir la pagina de configuracion.")
            cambios, errores = validar_config(form, cfg)
            if errores:
                return self._responder(400, config_html(cfg, token, errores=errores, form=form),
                                       "text/html; charset=utf-8")
            if not ruta_config:
                return self._responder(500, "No se sabe donde esta config.json")
            try:
                guardar_config(ruta_config, cambios)
            except (OSError, ValueError) as e:
                return self._responder(500, config_html(cfg, token, errores=[f"No se pudo guardar: {e}"]),
                                       "text/html; charset=utf-8")
            cfg.update(cambios)
            log("Configuracion actualizada desde el panel: " + ", ".join(sorted(cambios)))
            aviso = "Cambios guardados. Ya están funcionando."
            if "clave_panel" in cambios:
                aviso += " Como cambiaste la clave, el navegador te la va a pedir de nuevo."
            return self._responder(200, config_html(cfg, token, aviso=aviso), "text/html; charset=utf-8")

        def do_GET(self):
            if self.path == "/salud":
                return self._responder(200, "ok")
            if self.path not in ("/panel", "/panel/", "/panel/config"):
                return self._responder(404, "no")
            if not self._autorizado():
                return
            if self.path == "/panel/config":
                return self._responder(200, config_html(cfg, token), "text/html; charset=utf-8")
            self._responder(200, panel_html(base, cfg), "text/html; charset=utf-8")

    return ThreadingHTTPServer(("127.0.0.1", cfg["puerto"]), Manejador)


ETIQUETAS = {
    "nombre_servicio": "Nombre del servicio",
    "admins": "Números de los organizadores",
    "max_respuestas_por_hora": "Respuestas por número y por hora",
    "pausa_entre_envios_seg": "Pausa entre SMS de un aviso (segundos)",
    "max_caracteres": "Largo máximo de una respuesta (caracteres)",
    "termux_intervalo_seg": "Revisar SMS nuevos cada (segundos)",
    "codigo_pais": "Código de país",
}

GRUPOS_CONFIG = [
    ("Servicio", "Lo que ven los vecinos.", ["nombre_servicio", "codigo_pais"]),
    ("Organizadores", "Solo estos números pueden usar los comandos # y reciben los reportes y pedidos.",
     ["admins"]),
    ("Envíos", "Cuidan el saldo del chip y evitan que la operadora lo bloquee.",
     ["max_respuestas_por_hora", "pausa_entre_envios_seg", "max_caracteres", "termux_intervalo_seg"]),
]

# Estilos del panel. Sin fuentes ni archivos externos: tiene que andar sin internet.
ESTILO = """<style>
:root{--tinta:#15293d;--suave:#5a6b7b;--papel:#f2f5f7;--hoja:#fff;--linea:#cfd8e0;
--urgente:#a8261c;--urgente-fondo:#fbeceb;--agua:#13609e;--ok:#2d6a3e;--ok-fondo:#e8f3ea}
@media (prefers-color-scheme:dark){:root{--tinta:#e3eaf0;--suave:#9aabb9;--papel:#0f1b27;--hoja:#172636;
--linea:#2b3e51;--urgente:#ff8a7e;--urgente-fondo:#3a1c1b;--agua:#7cb8ea;--ok:#8fd19e;--ok-fondo:#1b3324}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--papel);color:var(--tinta);font:16px/1.5 system-ui,-apple-system,Roboto,sans-serif}
.marco{max-width:760px;margin:0 auto;padding:20px 16px 96px}
h1,h2{font-family:"Noto Serif",Georgia,serif;font-weight:700;line-height:1.2;margin:0}
h1{font-size:1.75rem;letter-spacing:-.01em}
h2{font-size:1.25rem;margin:28px 0 10px}
.sub{color:var(--suave);margin:4px 0 0;font-size:.95rem}
nav{display:flex;gap:4px;margin:18px 0 8px;background:var(--hoja);border:1px solid var(--linea);border-radius:10px;padding:4px}
nav a{flex:1;text-align:center;padding:9px 6px;border-radius:7px;color:var(--tinta);text-decoration:none;font-weight:600}
nav a[aria-current]{background:var(--tinta);color:var(--papel)}
a{color:var(--agua)}
:focus-visible{outline:3px solid var(--agua);outline-offset:2px}
.resumen{color:var(--suave);font-size:.95rem;margin:12px 0 0}
.resumen b{color:var(--tinta)}
.pedidos{list-style:none;margin:0;padding:0;display:grid;gap:10px}
.pedido{background:var(--hoja);border:1px solid var(--linea);border-left:6px solid var(--urgente);border-radius:4px 10px 10px 4px;padding:12px 14px}
.pedido p{margin:0;font-size:1.12rem;line-height:1.4}
.pedido .meta{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;margin-top:10px;color:var(--suave);font-size:.9rem}
.boton-chico{display:inline-block;padding:6px 12px;border:1px solid var(--linea);border-radius:999px;text-decoration:none;font-weight:600;font-size:.9rem}
.tranquilo{background:var(--ok-fondo);color:var(--ok);border-radius:10px;padding:14px;margin:0}
details{background:var(--hoja);border:1px solid var(--linea);border-radius:10px;margin-top:10px}
summary{cursor:pointer;padding:13px 14px;font-weight:700;display:flex;justify-content:space-between;gap:10px}
summary span{color:var(--suave);font-weight:400}
details ul{list-style:none;margin:0;padding:0 14px 8px}
details li{padding:10px 0;border-top:1px solid var(--linea)}
details li small{display:block;color:var(--suave);font-size:.85rem}
.vacio{color:var(--suave);padding:0 14px 14px;margin:0}
.entra{color:var(--agua)}.sale{color:var(--ok)}
form{margin-top:8px}
fieldset{border:1px solid var(--linea);border-radius:10px;background:var(--hoja);margin:0 0 16px;padding:6px 16px 16px}
legend{font-family:"Noto Serif",Georgia,serif;font-weight:700;font-size:1.15rem;padding:0 6px}
fieldset>p{margin:2px 0 4px;color:var(--suave);font-size:.92rem}
label{display:block;font-weight:600;margin-top:14px}
input,textarea{width:100%;font:inherit;color:var(--tinta);background:var(--papel);border:1px solid var(--linea);border-radius:8px;padding:10px 12px;margin-top:4px}
input:focus,textarea:focus{border-color:var(--agua)}
.ayuda{display:block;color:var(--suave);font-size:.88rem;margin-top:4px}
.mal input,.mal textarea{border-color:var(--urgente)}
.mal .ayuda{color:var(--urgente)}
.barra{position:fixed;left:0;right:0;bottom:0;background:var(--hoja);border-top:1px solid var(--linea);padding:12px 16px}
.barra div{max-width:760px;margin:0 auto;display:flex;gap:12px;align-items:center;justify-content:space-between}
.barra small{color:var(--suave)}
button{font:inherit;font-weight:700;background:var(--tinta);color:var(--papel);border:0;border-radius:8px;padding:12px 22px;cursor:pointer;white-space:nowrap}
.aviso{border-radius:10px;padding:12px 14px;margin:14px 0}
.aviso.ok{background:var(--ok-fondo);color:var(--ok)}
.aviso.error{background:var(--urgente-fondo);color:var(--urgente)}
.aviso ul{margin:6px 0 0;padding-left:20px}
.nota{color:var(--suave);font-size:.9rem}
</style>"""


def _pagina(cfg, actual, cuerpo):
    nombre = html.escape(cfg["nombre_servicio"])
    nav = "".join(
        f"<a href='{url}'{' aria-current=page' if url == actual else ''}>{texto}</a>"
        for url, texto in (("/panel", "Pedidos y reportes"), ("/panel/config", "Configuración")))
    return ("<!doctype html><html lang=es><meta charset=utf-8>"
            "<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{nombre}</title>{ESTILO}<div class=marco>"
            f"<h1>{nombre}</h1><p class=sub>Panel del organizador. Actualizado a las "
            f"{datetime.now().strftime('%H:%M')}.</p><nav>{nav}</nav>{cuerpo}</div></html>")


def config_html(cfg, token, aviso="", errores=(), form=None):
    def valor(clave):
        if form is not None and clave in form:
            return form[clave][0]
        v = cfg.get(clave, "")
        return "\n".join(v) if isinstance(v, list) else str(v)
    campos = {c[0]: c for c in CAMPOS_EDITABLES}
    con_error = {e.split(":")[0] for e in errores}
    h = []
    if aviso:
        h.append(f"<div class='aviso ok' role=status>{html.escape(aviso)}</div>")
    if errores:
        h.append("<div class='aviso error' role=alert><b>No se guardó ningún cambio.</b> Corregí esto:<ul>" +
                 "".join(f"<li>{html.escape(e)}</li>" for e in errores) + "</ul></div>")
    h.append(f"<form method=post action='/panel/config'><input type=hidden name=token value='{token}'>")
    for titulo, desc, claves in GRUPOS_CONFIG:
        h.append(f"<fieldset><legend>{titulo}</legend><p>{desc}</p>")
        for clave in claves:
            _, tipo, mn, mx, ayuda = campos[clave]
            etiqueta = ETIQUETAS[clave]
            mal = " class=mal" if etiqueta in con_error else ""
            h.append(f"<div{mal}><label for={clave}>{etiqueta}</label>")
            if tipo == "numeros":
                h.append(f"<textarea id={clave} name={clave} rows=4 inputmode=tel "
                         f"aria-describedby={clave}-a>{html.escape(valor(clave))}</textarea>")
                ayuda = "Uno por línea, por ejemplo 0981123456."
            else:
                extra = f" inputmode=numeric pattern='[0-9]*'" if tipo in ("entero", "digitos") else ""
                h.append(f"<input id={clave} name={clave}{extra} aria-describedby={clave}-a "
                         f"value='{html.escape(valor(clave), quote=True)}'>")
                if tipo == "entero":
                    ayuda += f" Entre {mn} y {mx}."
            h.append(f"<span class=ayuda id={clave}-a>{html.escape(ayuda)}</span></div>")
        h.append("</fieldset>")
    h.append("<fieldset><legend>Clave del panel</legend><p>Dejá los dos campos vacíos para mantener la clave actual.</p>"
             "<label for=clave_nueva>Nueva clave</label>"
             "<input id=clave_nueva name=clave_nueva type=password autocomplete=new-password minlength=6>"
             "<span class=ayuda>Al menos 6 caracteres. Después de guardar, el navegador te la va a pedir.</span>"
             "<label for=clave_repetida>Repetí la nueva clave</label>"
             "<input id=clave_repetida name=clave_repetida type=password autocomplete=new-password></fieldset>")
    h.append("<p class=nota>Los cambios rigen apenas los guardás, sin reiniciar. Se guardan en config.json y la "
             "versión anterior queda en config.json.bak. El puerto, la base de datos y los datos de SMS Gateway "
             "solo se cambian editando config.json y reiniciando el servicio.</p>")
    h.append("<div class=barra><div><small>Se aplica al instante</small>"
             "<button type=submit>Guardar cambios</button></div></div></form>")
    return _pagina(cfg, "/panel/config", "".join(h))


def panel_html(base, cfg):
    def e(x):
        return html.escape(str(x))

    def lista(titulo, filas, fila_html, vacio, abierto=False):
        cuerpo = ("<ul>" + "".join(f"<li>{fila_html(f)}</li>" for f in filas) + "</ul>") if filas \
            else f"<p class=vacio>{vacio}</p>"
        return (f"<details{' open' if abierto else ''}><summary>{titulo}<span>{len(filas)}</span></summary>"
                f"{cuerpo}</details>")

    pedidos = base.todos("SELECT * FROM pedidos WHERE estado='abierto' ORDER BY id DESC LIMIT 50")
    subs = base.uno("SELECT COUNT(*) FROM suscriptores")[0]
    vols = base.uno("SELECT COUNT(*) FROM voluntarios")[0]
    cola = base.uno("SELECT COUNT(*) FROM salida WHERE estado='pendiente'")[0]
    def cuantos(n, uno, varios):
        return f"<b>{n}</b> {uno if n == 1 else varios}"
    h = [f"<p class=resumen>{cuantos(subs, 'vecino recibe', 'vecinos reciben')} avisos, "
         f"{cuantos(vols, 'voluntario', 'voluntarios')}, {cuantos(cola, 'SMS esperando', 'SMS esperando')} envío.</p>",
         "<h2>Pedidos de ayuda abiertos</h2>"]
    if pedidos:
        h.append("<ul class=pedidos>")
        for p in pedidos:
            num = e(p["numero"])
            h.append(f"<li class=pedido><p>{e(p['texto'])}</p><div class=meta>"
                     f"<span>Pedido {p['id']}, {e(hora_corta(p['creado']))}</span>"
                     f"<a class=boton-chico href='tel:{num}'>Llamar</a>"
                     f"<a class=boton-chico href='sms:{num}'>Escribir</a>"
                     f"<span>Al resolverlo, mandá #RESUELTO {p['id']}</span></div></li>")
        h.append("</ul>")
    else:
        h.append("<p class=tranquilo>No hay pedidos abiertos. Cuando un vecino mande AYUDA, aparece acá.</p>")

    h.append("<h2>Información y mensajes</h2>")
    h.append(lista("Puntos de agua",
                   base.todos("SELECT * FROM puntos_agua WHERE activo=1 ORDER BY id DESC"),
                   lambda f: f"{e(f['texto'])}<small>Punto {f['id']}, cargado {e(hora_corta(f['creado']))}. "
                             f"Para quitarlo: #AGUAOFF {f['id']}</small>",
                   "Todavía no hay puntos cargados. Mandá #AGUA y el lugar para agregar uno.", abierto=True))
    h.append(lista("Reportes de vecinos",
                   base.todos("SELECT * FROM reportes ORDER BY id DESC LIMIT 50"),
                   lambda f: f"{e(f['texto'])}<small>{e(hora_corta(f['creado']))}, "
                             f"<a href='sms:{e(f['numero'])}'>{e(f['numero'])}</a></small>",
                   "Sin reportes por ahora."))
    h.append(lista("Avisos y estado de la luz",
                   base.todos("SELECT * FROM avisos ORDER BY id DESC LIMIT 20"),
                   lambda f: f"{e(f['texto'])}<small>{'Estado de la luz' if f['tipo'] == 'luz' else 'Aviso'}, "
                             f"{e(hora_corta(f['creado']))}</small>",
                   "Sin avisos. Usá #AVISO o #LUZ por SMS."))
    h.append(lista("Últimos mensajes",
                   base.todos("SELECT * FROM mensajes ORDER BY id DESC LIMIT 50"),
                   lambda f: f"{e(f['texto'])}<small><span class={f['direccion']}>"
                             f"{'Recibido de' if f['direccion'] == 'entra' else 'Enviado a'}</span> "
                             f"{e(f['numero'])}, {e(hora_corta(f['creado']))}</small>",
                   "Todavía no entró ni salió ningún SMS."))
    h.append("<p class=nota>Los datos se cargan por SMS desde un número organizador (#AGUA, #AVISO, #LUZ...). "
             "Para ver lo último, recargá la página.</p>")
    return _pagina(cfg, "/panel", "".join(h))


# ---------------------------------------------------------------------------
# Modo termux: lee la bandeja de entrada cada pocos segundos
# ---------------------------------------------------------------------------

def huella_sms(m):
    return hashlib.sha1(f"{m.get('_id')}|{m.get('number')}|{m.get('received')}|{m.get('body')}"
                        .encode()).hexdigest()


def leer_bandeja_termux():
    r = subprocess.run(["termux-sms-list", "-t", "inbox", "-l", "50"],
                       capture_output=True, text=True, timeout=60, check=True)
    return json.loads(r.stdout or "[]")


def bucle_termux(cfg, servicio, base):
    # Al arrancar marcamos como vistos los SMS viejos para no responderlos.
    for m in leer_bandeja_termux():
        base.q("INSERT OR IGNORE INTO vistos VALUES(?)", (huella_sms(m),))
    log("Escuchando SMS con Termux:API...")
    while True:
        try:
            for m in reversed(leer_bandeja_termux()):
                h = huella_sms(m)
                if base.uno("SELECT 1 FROM vistos WHERE huella=?", (h,)):
                    continue
                base.q("INSERT OR IGNORE INTO vistos VALUES(?)", (h,))
                log(f"SMS de {m.get('number')}: {m.get('body')}")
                servicio.recibir(m.get("number", ""), m.get("body", ""))
        except Exception as e:  # noqa: BLE001
            log(f"Error leyendo SMS: {e}")
        time.sleep(cfg["termux_intervalo_seg"])


# ---------------------------------------------------------------------------
# Arranque
# ---------------------------------------------------------------------------

def cargar_config(ruta):
    cfg = dict(CONFIG_POR_DEFECTO)
    if ruta and os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            cfg.update(json.load(f))
    if not os.path.isabs(cfg["base_de_datos"]):
        cfg["base_de_datos"] = os.path.join(os.path.dirname(os.path.abspath(ruta or __file__)),
                                            cfg["base_de_datos"])
    return cfg


def main():
    ap = argparse.ArgumentParser(description="Servicio vecinal de informacion por SMS")
    ap.add_argument("modo", choices=["simular", "smsgate", "termux"])
    ap.add_argument("--config", default=os.path.join(AQUI, "config.json"))
    args = ap.parse_args()
    cfg = cargar_config(args.config)

    if args.modo == "simular":
        cfg["base_de_datos"] = ":memory:" if not os.environ.get("SMS_DB") else os.environ["SMS_DB"]
        base = Base(cfg["base_de_datos"])
        servicio = Servicio(base, cfg, lambda n, t: transporte_consola(n, t))
        print("Simulador. Escribi: <numero> <mensaje>   (ej: 0981111222 AGUA). Ctrl+D para salir.")
        print("Admins configurados:", ", ".join(cfg["admins"]) or "(ninguno)")
        for linea in sys.stdin:
            partes = linea.strip().split(None, 1)
            if len(partes) == 2:
                print(f"\n<<< {partes[0]}: {partes[1]}")
                servicio.recibir(partes[0], partes[1])
        return

    base = Base(cfg["base_de_datos"])
    transporte = transporte_smsgate(cfg) if args.modo == "smsgate" else transporte_termux
    cola = Cola(base, transporte, lambda: cfg["pausa_entre_envios_seg"])
    servicio = Servicio(base, cfg, cola.poner)
    threading.Thread(target=cola.bucle, daemon=True).start()

    servidor = crear_servidor(cfg, servicio, base, args.config)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    log(f"Panel: http://127.0.0.1:{cfg['puerto']}/panel")

    if args.modo == "smsgate":
        for intento in range(30):
            try:
                registrar_webhook_smsgate(cfg)
                log("Webhook registrado en SMS Gateway. Esperando SMS...")
                break
            except Exception as e:  # noqa: BLE001
                log(f"Todavia no responde SMS Gateway ({e}). Reintento en 10 s...")
                time.sleep(10)
        while True:
            time.sleep(3600)
    else:
        bucle_termux(cfg, servicio, base)


if __name__ == "__main__":
    main()
