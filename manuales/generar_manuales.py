import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                KeepTogether, PageBreak, Image)
import os
from PIL import Image as PILImage
CAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "capturas")

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
NUM = "09XX XXX XXX"
AZUL = colors.HexColor("#1F4E79")
ROJO = colors.HexColor("#B00020")
GRIS = colors.HexColor("#F2F2F2")

ss = getSampleStyleSheet()
T = ParagraphStyle("T", parent=ss["Title"], fontSize=22, textColor=AZUL, spaceAfter=4)
ST = ParagraphStyle("ST", parent=ss["Normal"], fontSize=12, alignment=1, textColor=colors.HexColor("#444444"), spaceAfter=10)
H = ParagraphStyle("H", parent=ss["Heading2"], fontSize=14, textColor=AZUL, spaceBefore=10, spaceAfter=5)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontSize=11.5, spaceBefore=6, spaceAfter=3)
P = ParagraphStyle("P", parent=ss["Normal"], fontSize=10.5, leading=14, spaceAfter=5)
C = ParagraphStyle("C", parent=P, fontName="Courier-Bold", fontSize=10, leading=13, spaceAfter=0)
CELL = ParagraphStyle("CELL", parent=P, fontSize=10, leading=13, spaceAfter=0)
BIG = ParagraphStyle("BIG", parent=P, fontSize=15, leading=20, alignment=1, spaceAfter=0)

def tabla(filas, anchos, cab=True):
    t = Table(filas, colWidths=anchos, repeatRows=1 if cab else 0)
    est = [("GRID", (0,0), (-1,-1), 0.5, colors.HexColor("#999999")),
           ("VALIGN", (0,0), (-1,-1), "TOP"),
           ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]
    if cab:
        est += [("BACKGROUND", (0,0), (-1,0), AZUL), ("TEXTCOLOR", (0,0), (-1,0), colors.white)]
        for i in range(2, len(filas), 2):
            est.append(("BACKGROUND", (0,i), (-1,i), GRIS))
    t.setStyle(TableStyle(est))
    return t

def recuadro(contenido, fondo, borde):
    t = Table([[contenido]], colWidths=[17*cm])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), fondo), ("BOX", (0,0), (-1,-1), 1.5, borde),
                           ("TOPPADDING", (0,0), (-1,-1), 8), ("BOTTOMPADDING", (0,0), (-1,-1), 8),
                           ("LEFTPADDING", (0,0), (-1,-1), 10)]))
    return t

def p(t, s=CELL): return Paragraph(t, s)
def code(t): return Paragraph(t.replace("  ", "&nbsp;&nbsp;").replace("\n", "<br/>"), C)

def pie(canvas, doc, titulo):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2*cm, 1.2*cm, titulo)
    canvas.drawRightString(A4[0]-2*cm, 1.2*cm, f"Página {doc.page}")
    canvas.restoreState()

def construir(ruta, titulo_pie, historia, top=1.6*cm):
    doc = SimpleDocTemplate(ruta, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=top, bottomMargin=1.8*cm, title=titulo_pie,
                            author="SMS Ayuda Vecinal")
    f = lambda c, d: pie(c, d, titulo_pie)
    doc.build(historia, onFirstPage=f, onLaterPages=f)

emerg = recuadro(Paragraph(
    "<font color='#B00020'><b>EMERGENCIA (riesgo de vida, incendio, accidente): llamá al 911.</b></font><br/>"
    "<b>Corte de luz: reportalo también a ANDE al 160.</b><br/>"
    "Este servicio es de vecinos y <b>no reemplaza al 911</b>.", P), colors.HexColor("#FDECEA"), ROJO)

# ---------------- Manual del vecino ----------------
u = []
u.append(Paragraph("SMS Ayuda Vecinal", T))
u.append(Paragraph("Información de agua, luz y ayuda por SMS. Funciona con cualquier celular, sin internet. Pasá este papel a tus vecinos.", ST))
u.append(recuadro(Paragraph(f"Mandá un SMS al número<br/><font size=22><b>{NUM}</b></font>", BIG),
                  colors.HexColor("#E8F0F8"), AZUL))
u.append(Spacer(1, 2))
u.append(emerg)
u.append(Paragraph("Cómo se usa", H))
u.append(Paragraph("Escribí <b>una palabra</b> (a veces seguida de un texto) y enviala al número. En unos segundos "
                   "te llega la respuesta. No importan las mayúsculas ni las tildes: <b>agua</b>, <b>Agua</b> y "
                   "<b>AGUA</b> funcionan igual. Cada SMS que mandás cuesta lo de un SMS común de tu línea.", P))
filas = [[p("<b>Mandá</b>"), p("<b>Para qué sirve</b>"), p("<b>Ejemplo</b>")]]
datos = [
 ("MENU", "Ver la lista de palabras. Si mandás una palabra que no existe, también te llega el menú.", "MENU"),
 ("AGUA  (o  Y)", "Saber dónde hay agua: puntos confirmados, con lugar y horario.", "AGUA"),
 ("LUZ", "Saber el último estado de la luz en la zona que cargaron los organizadores.", "LUZ"),
 ("AVISOS", "Leer los 3 últimos avisos importantes.", "AVISOS"),
 ("REPORTE + tu situación", "Contar cómo estás. Los organizadores reciben tu reporte. Te llega un número de reporte.", "REPORTE sin luz ni agua desde ayer, barrio San Miguel"),
 ("AYUDA + qué necesitás y dónde", "Pedir ayuda a los vecinos voluntarios. Ellos reciben tu pedido y tu número para contactarte.", "AYUDA necesito agua para mi abuela, calle Mcal. López casi Itá"),
 ("PEDIDOS", "Ver quiénes necesitan ayuda (no se muestran sus números). Si podés ayudar, avisá a un organizador.", "PEDIDOS"),
 ("ALTA", "Recibir los avisos importantes por SMS cuando salgan.", "ALTA"),
 ("BAJA", "Dejar de recibir avisos.", "BAJA"),
]
for a, b, c in datos:
    filas.append([p(f"<font name='Courier-Bold' size=11>{a}</font>"), p(b), p(f"<font name='Courier'>{c}</font>")])
u.append(tabla(filas, [4*cm, 7.3*cm, 5.7*cm]))
u.append(Spacer(1, 2))
u.append(Paragraph("Ejemplo de respuesta", H3))
u.append(recuadro(code("Puntos de agua:\n2) Tanque frente a la escuela, traer bidones (11/12 15:29)\n"
                       "1) Iglesia San Miguel, canilla del patio, 7 a 19 h (11/12 15:29)"),
                  GRIS, colors.HexColor("#999999")))
u.append(Paragraph("Consejos", H))
for t in [
  "Para <b>AYUDA</b> y <b>REPORTE</b>, escribí todo en <b>un solo SMS</b>: qué pasa y dónde (calle, barrio, referencia).",
  "Si no te llega respuesta en unos minutos, probá más tarde.",
]:
    u.append(Paragraph("• " + t, P))
H.spaceBefore=6
construir(OUT + "/Manual-vecino-SMS-Ayuda-Vecinal.pdf", "SMS Ayuda Vecinal · Manual del vecino", u, top=0.9*cm)
H.spaceBefore=10

# ---------------- Manual del administrador ----------------
a = []
a.append(Paragraph("SMS Ayuda Vecinal", T))
a.append(Paragraph("Manual del administrador y de los organizadores", ST))
a.append(Paragraph(f"Número del servicio: <b>{NUM}</b>", BIG))
a.append(Spacer(1, 8))
a.append(Paragraph("1. Cómo funciona", H))
a.append(Paragraph(
  "El servicio corre en un celular Android con un chip propio, dentro de la app <b>Termux</b>. Lee cada SMS que "
  "llega, responde automáticamente y guarda todo en el archivo <b>sms_vecinal.db</b>. No necesita internet. "
  "Los organizadores cargan la información <b>mandando SMS con comandos que empiezan con #</b> desde un número "
  "autorizado. Si un número que no es administrador manda un comando #, recibe \"Comando no permitido\".", P))
a.append(Paragraph(
  "Los números autorizados están en la lista <b>admins</b> del archivo <b>config.json</b> (ver las secciones 5 y 6). "
  "Se pueden escribir como 0981..., el programa los convierte a +595981....", P))

a.append(Paragraph("2. Comandos de administración", H))
filas = [[p("<b>Comando</b>"), p("<b>Qué hace</b>"), p("<b>Ejemplo y respuesta</b>")]]
cmds = [
 ("#AGUA lugar y horario", "Agrega un punto de agua. Los vecinos ven los 5 más recientes al mandar AGUA. Cargá solo puntos <b>confirmados</b>.",
  "#AGUA Iglesia San Miguel, canilla del patio, 7 a 19 h", "Punto de agua 1 agregado."),
 ("#AGUAOFF número", "Quita un punto de agua que ya no está disponible. El número es el que aparece al cargarlo o en la lista de AGUA.",
  "#AGUAOFF 1", "Punto de agua 1 quitado."),
 ("#LUZ texto", "Cambia el estado de la luz que ven los vecinos al mandar LUZ. <b>No</b> se envía a nadie; para avisar a todos usá #AVISO.",
  "#LUZ ANDE trabaja en el alimentador, sin hora estimada", "Estado de la luz actualizado."),
 ("#AVISO texto", "Guarda el aviso (sale en AVISOS) y lo <b>envía por SMS a todos los suscriptos</b> (los que mandaron ALTA). Gasta un SMS por suscripto.",
  "#AVISO Mañana 8h reparto de agua en la plaza. Traé tus bidones", "Aviso guardado y enviado a 25 suscriptores."),
 ("#VOLUNTARIO número", "Suma un voluntario. Recibe por SMS cada pedido de AYUDA con el número de quien pide. Al voluntario le llega un SMS de bienvenida.",
  "#VOLUNTARIO 0985555666", "+595985555666 agregado como voluntario."),
 ("#NOVOLUNTARIO número", "Quita a un voluntario. Deja de recibir pedidos.",
  "#NOVOLUNTARIO 0985555666", "+595985555666 ya no es voluntario."),
 ("#RESUELTO número", "Cierra un pedido de ayuda. Deja de aparecer en PEDIDOS.",
  "#RESUELTO 3", "Pedido 3 marcado como resuelto."),
 ("#ESTADO", "Muestra un resumen del servicio.",
  "#ESTADO", "Suscriptores 25, voluntarios 4, reportes 12, pedidos abiertos 2, SMS en cola 0."),
]
for c, d, e, r in cmds:
    filas.append([p(f"<font name='Courier-Bold'>{c}</font>"), p(d),
                  p(f"<font name='Courier'>{e}</font><br/><font color='#555555'><i>Respuesta: {r}</i></font>")])
a.append(tabla(filas, [3.9*cm, 6.6*cm, 6.5*cm]))
a.append(Spacer(1, 4))
a.append(Paragraph("Si mandás un # que no existe, recibís la lista de comandos. Los administradores también reciben "
                   "cada <b>REPORTE</b> y cada pedido de <b>AYUDA</b> de los vecinos, con su número.", P))

a.append(Paragraph("3. Lo que reciben los vecinos", H))
a.append(Paragraph("Los vecinos usan: MENU, AGUA (o Y), LUZ, AVISOS, REPORTE, AYUDA, PEDIDOS, ALTA y BAJA. "
                   "Está todo en el <b>Manual del vecino</b>, para imprimir y repartir. Las respuestas siempre "
                   "recuerdan el <b>911</b>, y las de luz, el <b>160 de ANDE</b>.", P))

a.append(Paragraph("Buenas prácticas", H3))
for t in [
  "Cargá solo información <b>verificada</b>. Un dato falso en una emergencia hace daño.",
  "Usá #AVISO solo para cosas importantes. Muchos SMS masivos pueden hacer que la operadora bloquee el chip.",
  "Revisá PEDIDOS y cerrá con #RESUELTO los que ya se atendieron.",
  "Quitá con #AGUAOFF los puntos de agua que ya no funcionan.",
]:
    a.append(Paragraph("• " + t, P))

a.append(Paragraph("4. Panel web", H))
def captura(nombre, ancho_cm, pie):
    ruta = os.path.join(CAP, nombre)
    w, h = PILImage.open(ruta).size
    img = Image(ruta, width=ancho_cm*cm, height=ancho_cm*cm*h/w)
    t = Table([[[img, Paragraph(pie, ParagraphStyle("pie", parent=CELL, fontSize=8.5, leading=11,
                                                     textColor=colors.HexColor("#555555"), alignment=1))]]],
              colWidths=[ancho_cm*cm + 0.4*cm])
    t.setStyle(TableStyle([("ALIGN", (0,0), (-1,-1), "CENTER"), ("LEFTPADDING", (0,0), (-1,-1), 0),
                           ("RIGHTPADDING", (0,0), (-1,-1), 0)]))
    return t
texto_panel = [
  Paragraph("En el <b>mismo teléfono</b> del servicio, abrí el navegador y entrá a <b>http://127.0.0.1:8090/panel</b>. "
            "Usuario: <b>admin</b>. Clave: la de <b>clave_panel</b> en config.json.", P),
  Paragraph("Arriba están los <b>pedidos de ayuda abiertos</b>, con botones para <b>Llamar</b> o <b>Escribir</b> "
            "a quien pidió ayuda. Cuando lo resuelvas, mandá #RESUELTO y el número del pedido.", P),
  Paragraph("Abajo, tocando cada título, se despliegan los puntos de agua, los reportes, los avisos y los últimos "
            "mensajes. Para ver lo más nuevo, recargá la página.", P),
  Paragraph("Los datos (agua, avisos, luz) se siguen cargando por SMS. Si dice \"Panel desactivado\", falta "
            "poner clave_panel en config.json y reiniciar el servicio.", P)]
t = Table([[texto_panel, captura("09-panel.jpg", 5.6, "La pantalla principal del panel.")]],
          colWidths=[11*cm, 6*cm])
t.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 0)]))
a.append(t)

a.append(PageBreak())
a.append(Paragraph("5. Configuración desde el panel", H))
pasos_cfg = [
  Paragraph("Podés cambiar la configuración <b>sin tocar archivos y sin reiniciar</b>:", P),
  Paragraph("<b>1.</b> En el panel, tocá <b>Configuración</b> (o entrá a http://127.0.0.1:8090/panel/config).", P),
  Paragraph("<b>2.</b> Cambiá los campos que necesites.", P),
  Paragraph("<b>3.</b> Tocá <b>Guardar cambios</b>, abajo de todo. Arriba aparece \"Cambios guardados. Ya están "
            "funcionando.\"", P),
  Paragraph("Si algún dato no es válido, no se guarda nada: arriba aparece qué corregir y el campo queda "
            "marcado en rojo.", P),
  Paragraph("Cada vez que guardás se actualiza <b>config.json</b> y la versión anterior queda en "
            "<b>config.json.bak</b>, por si necesitás volver atrás.", P)]
t = Table([[pasos_cfg, captura("10-configuracion.jpg", 4.6, "La página de Configuración.")]],
          colWidths=[12*cm, 5*cm])
t.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 0)]))
a.append(t)
a.append(Spacer(1, 6))
campos = [[p("<b>Campo</b>"), p("<b>Para qué sirve</b>"), p("<b>Valores</b>")]]
for c, d, v in [
  ("Nombre del servicio", "Aparece en el menú y en los avisos que reciben los vecinos.", "Hasta 40 letras"),
  ("Código de país", "Convierte números locales como 0981... en +595981...", "595 en Paraguay"),
  ("Números de los organizadores", "Los únicos que pueden usar los comandos #. También reciben cada REPORTE y "
   "cada pedido de AYUDA. <b>Uno por línea.</b>", "Ej: 0981123456"),
  ("Respuestas por número y por hora", "Si un número pasa el límite, deja de recibir respuestas hasta que pase la "
   "hora. Cuida el saldo.", "1 a 100 (8 por defecto)"),
  ("Pausa entre SMS de un aviso", "Segundos de espera entre cada SMS de un #AVISO masivo. Evita que la operadora "
   "bloquee el chip.", "0 a 60 (4 por defecto)"),
  ("Largo máximo de una respuesta", "Cada SMS lleva unos 153 caracteres. 459 son 3 SMS.", "160 a 918"),
  ("Revisar SMS nuevos cada", "Cada cuántos segundos se miran los SMS que llegaron.", "3 a 300 (10 por defecto)"),
  ("Nueva clave del panel", "Cambia la clave del panel. Escribila dos veces. Dejalo vacío para no cambiarla. "
   "Al guardar, el navegador te pide la clave nueva.", "Al menos 6 caracteres"),
]:
    campos.append([p(f"<b>{c}</b>"), p(d), p(v)])
a.append(tabla(campos, [4.4*cm, 8.6*cm, 4*cm]))
a.append(Spacer(1, 4))
a.append(Paragraph("El puerto, la base de datos y los datos de SMS Gateway no aparecen en el panel: se cambian "
                   "editando config.json a mano y reiniciando el servicio.", P))

a.append(Paragraph("6. Arrancar y mantener el servicio", H))
a.append(Paragraph("Arrancar a mano", H3))
a.append(Paragraph("Abrí Termux y escribí:", P))
a.append(recuadro(code("cd ~/sms-vecinal\npython sms_vecinal.py termux"), GRIS, colors.HexColor("#999999")))
a.append(Paragraph("Vas a ver \"Escuchando SMS con Termux:API...\". Dejá Termux abierto. Para detenerlo, tocá CTRL y después C.", P))
a.append(Paragraph("Que el teléfono no lo apague", H3))
for t in [
  "<b>Wakelock:</b> en la notificación de Termux tocá <b>\"Acquire wakelock\"</b>. Así Android no lo duerme.",
  "<b>Batería:</b> en Ajustes, Aplicaciones, Termux y Termux:API, Batería, elegí <b>\"Sin restricciones\"</b> "
  "(o quitá la \"optimización de batería\"). El nombre cambia según la marca del teléfono.",
  "<b>Arranque automático:</b> con <b>Termux:Boot</b> instalado (y abierto una vez), creá el archivo "
  "~/.termux/boot/iniciar.sh como dice el LEEME.md. Así el servicio arranca solo si el teléfono se reinicia.",
  "<b>Energía:</b> dejá el teléfono enchufado cuando haya luz y con un <b>power bank</b> cargado para los cortes. "
  "Un panel solar USB pequeño también sirve. Poné el teléfono donde tenga buena señal.",
  "<b>Saldo:</b> revisá cada día que el chip tenga saldo o paquete de SMS vigente.",
  "<b>Copia de seguridad:</b> de vez en cuando copiá el archivo sms_vecinal.db a otro lugar.",
]:
    a.append(Paragraph("• " + t, P))
a.append(Paragraph("Cambiar la configuración", H3))
a.append(Paragraph("Lo más fácil es usar la página <b>Configuración</b> del panel (sección 5): no hace falta reiniciar. "
                   "Si en cambio editás config.json a mano, hay que <b>reiniciar</b> "
                   "el servicio: CTRL+C y volver a arrancarlo.", P))

prob = [[p("<b>Problema</b>"), p("<b>Qué hacer</b>")]]
for x, y in [
 ("El teléfono no recibe SMS (ni del servicio ni de nadie)",
  "Si la línea (por ejemplo Tigo) se queda <b>sin saldo</b> o con el paquete vencido, puede dejar de recibir SMS. "
  "<b>Cargá saldo o un paquete de SMS</b> y probá de nuevo mandando AGUA desde otro celular. Revisá también la señal."),
 ("No existe config.json",
  "Se puede crear a mano. En Termux: <font name='Courier'>pkg install nano</font>, después "
  "<font name='Courier'>cd ~/sms-vecinal</font> y <font name='Courier'>nano config.json</font>. Escribí el contenido "
  "del recuadro de abajo, guardá con CTRL+O, Enter, y salí con CTRL+X. También podés copiar config.ejemplo.json: "
  "<font name='Courier'>cp config.ejemplo.json config.json</font>"),
 ("Llegan los SMS pero no responde",
  "Fijate que Termux siga abierto y diga \"Escuchando SMS\". Si se cerró, arrancalo de nuevo. Revisá los permisos de SMS de Termux:API "
  "(probá <font name='Courier'>termux-sms-list</font>)."),
 ("Un comando # contesta \"Comando no permitido\"",
  "Ese número no está en admins de config.json. Agregalo y reiniciá el servicio."),
 ("A un vecino le dejó de responder",
  "Cada número recibe como máximo 8 respuestas por hora, para cuidar el saldo. Después de una hora vuelve a responder."),
 ("Android pregunta si permitir enviar muchos SMS",
  "Pasa al mandar #AVISO a muchos suscriptos. Elegí \"Permitir siempre\"."),
 ("El panel no abre",
  "Tiene que abrirse en el mismo teléfono, con el servicio funcionando, y con clave_panel cargada en config.json."),
 ("Me olvidé la clave del panel",
  "En Termux: <font name='Courier'>cd ~/sms-vecinal</font> y <font name='Courier'>nano config.json</font>. "
  "Cambiá el valor de clave_panel, guardá y reiniciá el servicio."),
 ("Guardé un cambio por error en Configuración",
  "Cambialo de nuevo desde el panel, o volvé a la versión anterior: "
  "<font name='Courier'>cp config.json.bak config.json</font> y reiniciá el servicio."),
 ("No respondió a un SMS de la operadora o un banco",
  "Es a propósito: el servicio no responde a números cortos, para no gastar saldo en respuestas automáticas."),
]:
    prob.append([p(x), p(y)])
a.append(KeepTogether([Paragraph("7. Solución de problemas", H), tabla(prob, [5*cm, 12*cm])]))
a.append(Spacer(1, 6))
a.append(KeepTogether([Paragraph("config.json mínimo (cambiá los números y la clave)", H3),
  recuadro(code('{\n  "nombre_servicio": "SMS Ayuda Vecinal",\n  "admins": ["0981000000", "0971000000"],\n'
                '  "clave_panel": "cambia-esta-clave"\n}'), GRIS, colors.HexColor("#999999")),
  Spacer(1, 4),
  Paragraph("Las comillas y las comas tienen que estar igual que en el ejemplo. Si el archivo tiene un error, el servicio no arranca y muestra un mensaje en Termux.", P)]))
a.append(Spacer(1, 8))
a.append(emerg)
construir(OUT + "/Manual-administrador-SMS-Ayuda-Vecinal.pdf", "SMS Ayuda Vecinal · Manual del administrador", a)
print("ok")
