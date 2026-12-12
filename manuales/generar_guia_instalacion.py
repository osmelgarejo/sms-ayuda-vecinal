"""Genera Guia-instalacion-SMS-Ayuda-Vecinal.pdf (requiere reportlab y Pillow).
Uso: python generar_guia_instalacion.py [carpeta_salida]
"""
import os
import sys
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, KeepTogether, PageBreak)

AQUI = os.path.dirname(os.path.abspath(__file__))
CAP = os.path.join(AQUI, "capturas")
OUT = sys.argv[1] if len(sys.argv) > 1 else AQUI
REPO = "https://github.com/osmelgarejo/sms-ayuda-vecinal"
RAW = "https://raw.githubusercontent.com/osmelgarejo/sms-ayuda-vecinal/main"

AZUL = colors.HexColor("#1F4E79")
CELESTE = colors.HexColor("#E8F0F8")
ROJO = colors.HexColor("#B00020")
GRIS = colors.HexColor("#F2F2F2")
VERDE = colors.HexColor("#E7F4EA")
AMBAR = colors.HexColor("#FFF4D6")

ss = getSampleStyleSheet()
T = ParagraphStyle("T", parent=ss["Title"], fontSize=24, leading=29, textColor=AZUL, spaceAfter=4)
ST = ParagraphStyle("ST", parent=ss["Normal"], fontSize=13, leading=17, alignment=1,
                    textColor=colors.HexColor("#444444"), spaceAfter=12)
H = ParagraphStyle("H", parent=ss["Heading2"], fontSize=15, textColor=AZUL, spaceBefore=12, spaceAfter=6)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontSize=11.5, spaceBefore=6, spaceAfter=3)
P = ParagraphStyle("P", parent=ss["Normal"], fontSize=10.5, leading=14.5, spaceAfter=5)
CAPT = ParagraphStyle("CAPT", parent=P, fontSize=9, leading=12, textColor=colors.HexColor("#555555"),
                      alignment=1, spaceBefore=2, spaceAfter=8)
C = ParagraphStyle("C", parent=P, fontName="Courier-Bold", fontSize=9.5, leading=12.5, spaceAfter=0)
CELL = ParagraphStyle("CELL", parent=P, fontSize=9.8, leading=13, spaceAfter=0)


def box(contenido, fondo=GRIS, borde=colors.HexColor("#999999"), ancho=17 * cm, dash=None):
    t = Table([[contenido]], colWidths=[ancho])
    est = [("BACKGROUND", (0, 0), (-1, -1), fondo),
           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10)]
    est.append(("BOX", (0, 0), (-1, -1), 1.2, borde) if not dash else
               ("BOX", (0, 0), (-1, -1), 1.2, borde, None, dash))
    t.setStyle(TableStyle(est))
    return t


def code(texto):
    """Comandos para copiar. Respeta espacios iniciales."""
    lineas = []
    for l in texto.strip("\n").split("\n"):
        n = len(l) - len(l.lstrip(" "))
        l = l.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        lineas.append("&nbsp;" * n + l.lstrip(" "))
    return box(Paragraph("<br/>".join(lineas), C))


def nota(texto, tipo="info"):
    fondo, borde = {"info": (CELESTE, AZUL), "ojo": (AMBAR, colors.HexColor("#C98A00")),
                    "ok": (VERDE, colors.HexColor("#2E7D32")), "rojo": (colors.HexColor("#FDECEA"), ROJO)}[tipo]
    return box(Paragraph(texto, P), fondo, borde)


def foto(nombre, ancho_cm, pie):
    ruta = os.path.join(CAP, nombre)
    w, h = PILImage.open(ruta).size
    ancho = ancho_cm * cm
    alto = ancho * h / w
    img = Image(ruta, width=ancho, height=alto)
    t = Table([[img]], colWidths=[ancho + 4])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#888888")),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))
    out = Table([[[t, Paragraph(pie, CAPT)]]], colWidths=[max(ancho + 4, 5 * cm)])
    out.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                             ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return out


def sin_captura(texto):
    return box(Paragraph(f"<font color='#666666'><b>Lo que vas a ver:</b> {texto}</font>", P),
               colors.white, colors.HexColor("#AAAAAA"), dash=(4, 3))


def lado_a_lado(izq, der, ai=8.2, ad=8.2):
    t = Table([[izq, der]], colWidths=[ai * cm + 0.3 * cm, ad * cm + 0.3 * cm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return t


def paso(num, titulo):
    t = Table([[Paragraph(f"<font color='white'><b>{num}</b></font>",
                          ParagraphStyle("n", parent=P, fontSize=15, alignment=1, spaceAfter=0)),
                Paragraph(f"<b>{titulo}</b>", ParagraphStyle("pt", parent=P, fontSize=14, leading=18,
                                                              textColor=AZUL, spaceAfter=0))]],
              colWidths=[1.1 * cm, 15.9 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), AZUL), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("LINEBELOW", (1, 0), (1, 0), 1, AZUL),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    t._es_paso = True
    return [Spacer(1, 10), t, Spacer(1, 6)]


def diagrama():
    d = Drawing(17 * cm, 5.2 * cm)

    def caja(x, y, w, h, titulo, sub, fondo):
        d.add(Rect(x, y, w, h, rx=8, ry=8, fillColor=fondo, strokeColor=AZUL, strokeWidth=1.2))
        d.add(String(x + w / 2, y + h - 18, titulo, fontName="Helvetica-Bold", fontSize=10.5,
                     textAnchor="middle", fillColor=AZUL))
        for i, s in enumerate(sub):
            d.add(String(x + w / 2, y + h - 34 - i * 12, s, fontName="Helvetica", fontSize=8.5,
                         textAnchor="middle", fillColor=colors.HexColor("#333333")))

    def flecha(x1, y, x2, texto):
        d.add(Line(x1, y, x2, y, strokeColor=AZUL, strokeWidth=1.5))
        s = 1 if x2 > x1 else -1
        d.add(Polygon([x2, y, x2 - 7 * s, y + 4, x2 - 7 * s, y - 4], fillColor=AZUL, strokeColor=AZUL))
        d.add(String((x1 + x2) / 2, y + 5, texto, fontName="Helvetica-Bold", fontSize=8.5,
                     textAnchor="middle", fillColor=AZUL))

    caja(0, 35, 120, 95, "Celular del vecino", ["Cualquier modelo,", "sin internet", "", "Manda: AGUA"], CELESTE)
    caja(185, 10, 295, 135, "Android viejo con chip local", ["", "", "", "", "", "",
                                                             "Funciona con su propia bateria,", "sin internet ni servidor"],
         colors.white)
    # componentes internos
    for i, (t, s) in enumerate([("Termux:API", "lee y envia SMS"), ("sms_vecinal.py", "responde"),
                                ("sms_vecinal.db", "guarda todo")]):
        x = 195 + i * 95
        d.add(Rect(x, 62, 85, 40, rx=5, ry=5, fillColor=GRIS, strokeColor=colors.HexColor("#999999")))
        d.add(String(x + 42.5, 86, t, fontName="Helvetica-Bold", fontSize=8.5, textAnchor="middle"))
        d.add(String(x + 42.5, 73, s, fontName="Helvetica", fontSize=8, textAnchor="middle"))
    flecha(122, 100, 183, "SMS")
    flecha(183, 62, 122, "respuesta")
    d.add(String(17 * cm - 2, 2, "Los organizadores cargan los datos tambien por SMS (#AGUA, #AVISO...)",
                 fontName="Helvetica-Oblique", fontSize=8.5, textAnchor="end", fillColor=colors.HexColor("#555555")))
    return d




def agregar_pasos(h):
    """Los 12 pasos de instalación, con capturas."""
    # Paso 1 (inicio)
    h += paso(1, "Chip con saldo")
    h.append(Paragraph("Poné el chip nuevo en el Android y cargale saldo o un paquete de SMS. Anotá el número: "
                       "va a ser el número del servicio. Mandale un SMS desde otro celular y verificá que llegue a la "
                       "app de mensajes.", P))
    h.append(nota("<b>Importante:</b> una línea sin saldo puede dejar de recibir SMS. Nos pasó con una línea Tigo. "
                  "Si el teléfono no recibe nada, lo primero es cargar saldo.", "ojo"))

    # Paso 2
    h += paso(2, "Instalar F-Droid")
    h.append(Paragraph("En el navegador del Android entrá a <b>https://f-droid.org</b>, tocá <b>Descargar F-Droid</b> y "
                       "abrí el archivo F-Droid.apk. Android va a pedir permiso para <b>instalar apps de origen "
                       "desconocido</b>: dáselo al navegador.", P))

    # Paso 3
    h += paso(3, "Instalar Termux, Termux:API y Termux:Boot")
    izq = [Paragraph("Abrí F-Droid, tocá <b>Buscar</b> y escribí <b>termux</b>. Instalá estas tres:", P),
           Paragraph("• <b>Termux</b> (la terminal)<br/>• <b>Termux:API</b> (para leer y enviar SMS)<br/>"
                     "• <b>Termux:Boot</b> (para que arranque solo)", P),
           Spacer(1, 4),
           box(Paragraph("Instalalas <b>desde F-Droid, no desde Play Store</b>. Las de Play Store están "
                         "desactualizadas, no tienen permiso de SMS y no se comunican con las de F-Droid.", P),
               AMBAR, colors.HexColor("#C98A00"), ancho=9.3 * cm),
           Spacer(1, 4),
           Paragraph("Las demás apps de la lista (Float, Widget, Tasker...) <b>no</b> hacen falta.", P)]
    h.append(lado_a_lado(izq, foto("01-fdroid.png", 6.2, "F-Droid: búsqueda de \"termux\""), 9.3, 6.6))

    # Paso 4
    h += paso(4, "Preparar Termux")
    h.append(Paragraph("Abrí <b>Termux</b>. Escribí estos comandos de a uno y apretá Enter después de cada uno. "
                       "Si alguno pregunta algo, apretá Enter para aceptar lo que viene por defecto.", P))
    h.append(code("pkg update\npkg install python termux-api nano\ntermux-setup-storage"))
    h.append(Paragraph("<b>termux-setup-storage</b> pide permiso para ver los archivos del teléfono: aceptalo. "
                       "Así Termux puede leer lo que llega por WhatsApp o se descarga.", P))

    # Paso 5
    h += paso(5, "Dar los permisos de SMS")
    h.append(Paragraph("Probá leer y enviar SMS. Usá el número de <b>tu otro celular</b>:", P))
    h.append(code("termux-sms-list\ntermux-sms-send -n 0981XXXXXX prueba"))
    h.append(Paragraph("La <b>primera vez</b> cada comando muestra un error de permisos y Android abre un cartel. "
                       "Aceptá el permiso y <b>repetí el comando</b>:", P))
    h.append(foto("02-permisos.jpg", 14, "Primera vez: Termux:API todavía no tiene permiso de SMS. Aceptá el cartel y repetí."))
    h.append(Paragraph("Si no aparece ningún cartel: Ajustes, Aplicaciones, <b>Termux:API</b>, Permisos, <b>SMS</b> y "
                       "<b>Teléfono</b>: Permitir.", P))
    h.append(Paragraph("Cuando funciona, el SMS <b>prueba</b> llega a tu otro celular y termux-sms-list muestra los "
                       "mensajes de la bandeja:", P))
    h.append(lado_a_lado(foto("03-prueba-iphone.png", 6.5, "El SMS \"prueba\" llegó al otro celular."),
                         foto("04-sms-list.jpg", 9.6, "termux-sms-list ya muestra los SMS recibidos."), 6.6, 9.6))

    # Paso 6
    h += paso(6, "Copiar los archivos al teléfono")
    h.append(Paragraph("Necesitás <b>sms_vecinal.py</b> (y, si querés, config.ejemplo.json). Hay dos formas:", P))
    h.append(Paragraph("Opción A: descargarlos directo (con internet)", H3))
    h.append(code(f"mkdir -p ~/sms-vecinal\ncd ~/sms-vecinal\nU={RAW}\ncurl -fLO $U/sms_vecinal.py\n"
                  f"curl -fLO $U/config.ejemplo.json\nls"))
    h.append(Paragraph("Esto funciona si el repositorio es <b>público</b>. Con <b>-f</b>, si la descarga falla, "
                       "curl no pisa tu archivo.", P))
    h.append(Paragraph("Opción B: por WhatsApp", H3))
    h.append(Paragraph("Mandate los archivos por WhatsApp <b>como Documento</b> (no como foto) y abrilos una vez en "
                       "WhatsApp para que se descarguen. Quedan en la carpeta <b>WhatsApp Documents</b>:", P))
    h.append(lado_a_lado(
        foto("06-whatsapp-doc.jpg", 6.8, "El archivo recibido por WhatsApp y su ubicación."),
        [Paragraph("Copialos a la carpeta del servicio con los comandos de abajo.", P),
         Paragraph("En teléfonos más viejos la carpeta es <b>~/storage/shared/WhatsApp/Media</b>: cambiá la línea "
                   "que empieza con W=.", P),
         Paragraph("Si mandaste el archivo dos veces, puede llamarse <b>sms_vecinal (1).py</b>: copialo con ese "
                   "nombre y renombralo a sms_vecinal.py.", P)], 6.9, 9.2))
    h.append(code('mkdir -p ~/sms-vecinal\nW=~/storage/shared/Android/media/com.whatsapp/WhatsApp/Media\n'
                  'cp "$W/WhatsApp Documents/sms_vecinal.py" ~/sms-vecinal/\ncd ~/sms-vecinal\nls'))
    h.append(Spacer(1, 4))
    h.append(Paragraph("Para ver qué hay en una carpeta usá <b>ls</b>. Las descargas del navegador están en "
                       "<b>~/storage/downloads</b>:", P))
    h.append(foto("05-ls-downloads.jpg", 11, "ls ~/storage/downloads muestra los archivos descargados."))

    # Paso 7
    h += paso(7, "Crear config.json")
    h.append(Paragraph("config.json dice el nombre del servicio, quiénes son los organizadores (<b>admins</b>, los "
                       "únicos que pueden usar los comandos #) y la clave del panel. La forma más segura de crearlo "
                       "es pegar este bloque entero en Termux, desde <b>cat</b> hasta <b>FIN</b>, con tus números y tu clave:", P))
    h.append(code('cd ~/sms-vecinal\ncat > config.json <<\'FIN\'\n{\n  "nombre_servicio": "SMS Ayuda Vecinal",\n'
                  '  "admins": ["0981000000", "0971000000"],\n  "clave_panel": "cambia-esta-clave"\n}\nFIN'))
    h.append(Paragraph("Comprobá que quedó bien. Si el segundo comando muestra un error, falta una coma o una comilla:", P))
    h.append(code("cat config.json\npython -c \"import json; print(json.load(open('config.json')))\""))
    h.append(nota("La palabra <b>FIN</b> tiene que quedar sola en su línea. Usá comillas rectas (\"), no curvas. "
                  "También podés editarlo con <b>nano config.json</b> (guardar: CTRL+O y Enter; salir: CTRL+X). "
                  "<b>No compartas tu config.json</b>: tiene tus números y tu clave.", "info"))

    # Paso 8
    h += paso(8, "Arrancar y probar")
    h.append(code("cd ~/sms-vecinal\npython sms_vecinal.py termux"))
    h.append(Paragraph("Tiene que aparecer <b>Escuchando SMS con Termux:API...</b>. Desde otro celular mandá "
                       "<b>AGUA</b> al número del servicio. La respuesta llega en 10 a 20 segundos.", P))
    h.append(lado_a_lado(
        foto("08-servicio.jpg", 6.6, "El servicio funcionando: crea config.json, arranca y recibe los AGUA. "
                                      "Los SMS de la operadora se ignoran a propósito."),
        [foto("07-agua-iphone.png", 6.0, "Prueba desde otro celular: AGUA."),
         box(Paragraph("Para <b>detenerlo</b>: tocá <b>CTRL</b> en la barra de Termux y después la <b>C</b>.", P),
             CELESTE, AZUL, ancho=6.0 * cm)],
        7.0, 6.4))

    # Paso 9
    h += paso(9, "Abrir otra sesión de Termux")
    h.append(Paragraph("Mientras el servicio corre, esa pantalla queda ocupada. Para tener otra terminal (por ejemplo "
                       "para revisar con termux-sms-list) <b>deslizá desde el borde izquierdo</b> de la pantalla hacia "
                       "la derecha y tocá <b>NEW SESSION</b>. Para volver, deslizá de nuevo y elegí la sesión.", P))
    h.append(sin_captura("un panel lateral con la lista de sesiones abiertas (1, 2...) y los botones KEYBOARD y NEW SESSION."))

    # Paso 10
    h += paso(10, "Que Android no lo apague")
    h.append(Paragraph("• <b>Wakelock:</b> bajá la barra de notificaciones y, en la de Termux, tocá <b>Acquire wakelock</b>.<br/>"
                       "• <b>Batería:</b> Ajustes, Aplicaciones, <b>Termux</b>, Batería: <b>Sin restricciones</b> (o quitá la "
                       "\"optimización de batería\"). Repetí con <b>Termux:API</b>. El nombre cambia según la marca.<br/>"
                       "• <b>Energía:</b> dejalo enchufado cuando haya luz, con un power bank cargado para los cortes "
                       "(o un panel solar USB pequeño), en un lugar con buena señal.", P))
    h.append(sin_captura("en la notificación de Termux, los botones EXIT y ACQUIRE WAKELOCK. Después de tocarlo, el botón cambia a RELEASE WAKELOCK."))

    # Paso 11
    h += paso(11, "Arranque automático con Termux:Boot")
    h.append(Paragraph("Abrí la app <b>Termux:Boot una vez</b> (si no, Android no la deja funcionar). Después pegá en Termux:", P))
    h.append(code("mkdir -p ~/.termux/boot\ncat > ~/.termux/boot/iniciar.sh <<'FIN'\n#!/data/data/com.termux/files/usr/bin/sh\n"
                  "termux-wake-lock\ncd ~/sms-vecinal && python sms_vecinal.py termux >> registro.log 2>&1\nFIN\n"
                  "chmod +x ~/.termux/boot/iniciar.sh"))
    h.append(Paragraph("Probalo: reiniciá el teléfono, esperá un minuto y mandá AGUA desde otro celular. Para ver qué "
                       "está haciendo, en una sesión de Termux: <b>tail -f ~/sms-vecinal/registro.log</b>", P))

    # Paso 12
    h += paso(12, "Cargar los datos y difundir")
    h.append(Paragraph("Desde un número admin, mandá por SMS al servicio la información inicial, por ejemplo:", P))
    h.append(code("#AGUA Iglesia San Miguel, canilla del patio, 7 a 19 h\n#LUZ Sin novedades de ANDE por ahora\n#ESTADO"))
    h.append(Paragraph("Después imprimí el <b>Manual del vecino</b> con el número del servicio y pegalo en despensas, "
                       "iglesias y escuelas. Los comandos de administración están en el <b>Manual del administrador</b>.", P))
    h.append(nota("<b>Listo.</b> El panel con pedidos y reportes se abre en el navegador del mismo teléfono: "
                  "<b>http://127.0.0.1:8090/panel</b> (usuario admin, clave de clave_panel). En <b>Configuración</b> podés "
                  "cambiar los admins, el nombre, los límites y la clave sin reiniciar.", "ok"))



def agregar_problemas(h):
    """Solución de problemas, mantenimiento y comandos rápidos."""
    # Problemas
    h.append(PageBreak())
    h.append(Paragraph("Si algo no funciona", H))
    h.append(Paragraph("La herramienta principal es <b>termux-sms-list</b>, en una sesión nueva (paso 9):", P))
    h.append(code("termux-sms-list -l 5            # ultimos 5 SMS recibidos\n"
                  "termux-sms-list -t sent -l 5    # ultimos 5 SMS enviados"))
    h.append(Spacer(1, 6))
    probs = [
        ("El teléfono no recibe SMS",
         "Mandá un SMS desde otro celular y mirá la app de mensajes. Si no llega, es la <b>línea</b>: cargá saldo o un "
         "paquete de SMS y revisá la señal. Si llega a la app pero no aparece en termux-sms-list, falta el permiso de "
         "SMS de Termux:API (paso 5)."),
        ("Recibe pero no responde",
         "Fijate que la sesión del servicio diga \"Escuchando SMS\". Mirá <b>termux-sms-list -t sent</b> y probá "
         "<b>termux-sms-send</b> a mano. Cada número recibe como máximo 8 respuestas por hora."),
        ("No such file / can't open file",
         "No estás en la carpeta correcta: <b>cd ~/sms-vecinal</b> y <b>ls</b>. Si el archivo se llama distinto, renombralo (paso 6)."),
        ("cp: cannot stat 'config.ejemplo.json'",
         "Ese archivo no se copió. No pasa nada: creá config.json con el bloque del paso 7."),
        ("Error al arrancar que menciona json",
         "config.json tiene un error de formato. Volvé a crearlo con el paso 7."),
        ("\"Comando no permitido\"",
         "Ese número no está en admins. Agregalo en config.json y reiniciá (CTRL+C y volver a arrancar)."),
        ("Android pregunta si permitir enviar muchos SMS",
         "Pasa con #AVISO a muchos suscriptos. Elegí <b>Permitir siempre</b>."),
        ("Se detiene solo después de un rato", "Falta el wakelock o la excepción de batería (paso 10)."),
        ("No arranca solo después de reiniciar", "Abrí Termux:Boot una vez y revisá iniciar.sh (paso 11)."),
    ]
    filas = [[Paragraph("<b>Problema</b>", CELL), Paragraph("<b>Qué hacer</b>", CELL)]] + \
            [[Paragraph(a, CELL), Paragraph(b, CELL)] for a, b in probs]
    t = Table(filas, colWidths=[5 * cm, 12 * cm], repeatRows=1)
    est = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
           ("BACKGROUND", (0, 0), (-1, 0), AZUL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for i in range(2, len(filas), 2):
        est.append(("BACKGROUND", (0, i), (-1, i), GRIS))
    t.setStyle(TableStyle(est))
    h.append(t)

    h.append(Paragraph("Mantenimiento", H))
    h.append(Paragraph("• <b>Saldo:</b> revisalo cada día. Cada respuesta es un SMS que paga el chip del servicio.<br/>"
                       "• <b>Copia de seguridad:</b> <font name='Courier'>cp ~/sms-vecinal/sms_vecinal.db "
                       "~/storage/shared/Download/</font><br/>"
                       "• <b>Actualizar:</b> detené con CTRL+C, reemplazá sms_vecinal.py (paso 6) y volvé a arrancar. "
                       "config.json y sms_vecinal.db no se tocan.", P))

    h.append(Paragraph("Comandos rápidos", H))
    h.append(Paragraph("<b>Vecinos:</b> MENU, AGUA (o Y), LUZ, AVISOS, REPORTE texto, AYUDA texto, PEDIDOS, ALTA, BAJA<br/>"
                       "<b>Admins:</b> #AGUA lugar, #AGUAOFF nro, #LUZ texto, #AVISO texto, #VOLUNTARIO número, "
                       "#NOVOLUNTARIO número, #RESUELTO nro, #ESTADO", P))
    h.append(Spacer(1, 6))
    h.append(nota("<font color='#B00020'><b>Emergencias: 911.</b></font> <b>Cortes de luz: ANDE 160.</b> "
                  "Este servicio es de vecinos y no reemplaza al 911.", "rojo"))



def construir(h, nombre_archivo, titulo_pie, titulo_doc):
    agrupado = []
    i = 0
    while i < len(h):
        f = h[i]
        if getattr(f, "_es_paso", False) and i + 1 < len(h):
            grupo = h[i:i + 4]  # titulo, espacio y los dos bloques siguientes
            agrupado.append(KeepTogether(grupo))
            i += len(grupo)
            continue
        agrupado.append(f)
        i += 1

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8.5)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(2 * cm, 1.2 * cm, titulo_pie)
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(os.path.join(OUT, nombre_archivo), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.5 * cm, bottomMargin=1.8 * cm,
                            title=titulo_doc, author="SMS Ayuda Vecinal")
    doc.build(agrupado, onFirstPage=pie, onLaterPages=pie)


if __name__ == "__main__":
    h = []
    h.append(Paragraph("SMS Ayuda Vecinal", T))
    h.append(Paragraph("Guía de instalación paso a paso<br/>Montá el servicio en tu barrio con un celular viejo y un chip", ST))
    h.append(diagrama())
    h.append(Spacer(1, 6))
    h.append(Paragraph(
        "<b>Qué es:</b> un servicio por SMS para cortes de luz, agua e internet. Los vecinos mandan una palabra "
        "(AGUA, LUZ, AVISOS, REPORTE, AYUDA...) y reciben la respuesta en su celular, aunque sea básico y no tenga datos. "
        "Todo corre dentro de un Android viejo, que sigue funcionando con su batería durante el corte.", P))
    h.append(Paragraph("Lo que necesitás", H))
    necesita = [
        ["Un Android 7 o más nuevo que ya no uses", "Un chip prepago nuevo, solo para el servicio"],
        ["Saldo o paquete de SMS en ese chip", "Cargador y, si podés, un power bank"],
        ["Otro celular para hacer pruebas", "Internet (wifi o datos) solo durante la instalación"],
    ]
    t = Table([[Paragraph("• " + a, CELL), Paragraph("• " + b, CELL)] for a, b in necesita],
              colWidths=[8.5 * cm, 8.5 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BBBBBB")),
                           ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    h.append(t)
    h.append(Spacer(1, 8))
    h.append(Paragraph("Resumen de los pasos", H))
    resumen = ["Chip con saldo", "Instalar F-Droid", "Instalar Termux, Termux:API y Termux:Boot",
               "Preparar Termux", "Dar permisos de SMS", "Copiar los archivos", "Crear config.json",
               "Arrancar y probar", "Abrir otra sesión", "Que Android no lo apague", "Arranque automático",
               "Cargar datos y difundir"]
    filas = []
    for i in range(0, 12, 2):
        filas.append([Paragraph(f"<b>{i + 1}.</b> {resumen[i]}", CELL), Paragraph(f"<b>{i + 2}.</b> {resumen[i + 1]}", CELL)])
    t = Table(filas, colWidths=[8.5 * cm, 8.5 * cm])
    t.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    h.append(t)
    h.append(Spacer(1, 6))
    h.append(nota(f"El código y esta guía están en <b>{REPO}</b>. Tiempo estimado: una hora.", "info"))
    h.append(PageBreak())

    agregar_pasos(h)
    agregar_problemas(h)
    construir(h, "Guia-instalacion-SMS-Ayuda-Vecinal.pdf", "SMS Ayuda Vecinal · Guía de instalación",
              "SMS Ayuda Vecinal - Guía de instalación")
    print("ok")
