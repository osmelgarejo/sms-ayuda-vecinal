"""Genera Guia-tecnica-SMS-Ayuda-Vecinal.pdf (requiere reportlab y Pillow).
Reutiliza los pasos de generar_guia_instalacion.py.
Uso: python generar_guia_tecnica.py [carpeta_salida]
"""
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether

from generar_guia_instalacion import (T, ST, H, H3, P, CELL, AZUL, GRIS, REPO, nota, code, foto,
                                      lado_a_lado, diagrama, agregar_pasos, agregar_problemas, construir)


def tabla(filas, anchos):
    filas = [[Paragraph(f"<b>{c}</b>", CELL) for c in filas[0]]] + \
            [[Paragraph(str(c), CELL) for c in f] for f in filas[1:]]
    t = Table(filas, colWidths=[a * cm for a in anchos], repeatRows=1)
    est = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
           ("BACKGROUND", (0, 0), (-1, 0), AZUL), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for i in range(2, len(filas), 2):
        est.append(("BACKGROUND", (0, i), (-1, i), GRIS))
    t.setStyle(TableStyle(est))
    return t


def parte(titulo, bajada):
    t = Table([[Paragraph(f"<font color='white' size=17><b>{titulo}</b></font>", P)],
               [Paragraph(f"<font color='white'>{bajada}</font>", P)]], colWidths=[17 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AZUL), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                           ("TOPPADDING", (0, 0), (0, 0), 12), ("BOTTOMPADDING", (0, -1), (-1, -1), 10)]))
    t._es_paso = True  # se mantiene junto con lo que sigue
    return [Spacer(1, 14), t, Spacer(1, 10)]


h = []
h.append(Paragraph("SMS Ayuda Vecinal", T))
h.append(Paragraph("Guía técnica<br/>Cómo funciona, cómo se instala y cómo se mantiene", ST))
h.append(diagrama())
h.append(Spacer(1, 8))
h.append(Paragraph("Qué hay en esta guía", H))
contenido = [
    ("Parte 1. Cómo funciona", "Qué hace cada pieza, qué protecciones trae y por qué usa un Android con chip local."),
    ("Parte 2. Instalación paso a paso", "Los 12 pasos, con los comandos para copiar y capturas reales."),
    ("Parte 3. Configuración y panel", "Todos los campos de config.json y cómo usar el panel web."),
    ("Parte 4. Problemas y mantenimiento", "Cómo diagnosticar, qué hacer en cada caso y cómo actualizar."),
]
t = Table([[Paragraph(f"<b>{a}</b>", CELL), Paragraph(b, CELL)] for a, b in contenido],
          colWidths=[6 * cm, 11 * cm])
t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#CCCCCC")),
                       ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                       ("VALIGN", (0, 0), (-1, -1), "TOP")]))
h.append(t)
h.append(Spacer(1, 10))
h.append(nota(f"El código, esta guía y los manuales están en <b>{REPO}</b>.", "info"))
h.append(PageBreak())

# ---------------------------------------------------------------- Parte 1
h += parte("Parte 1. Cómo funciona", "Todo corre dentro de un celular Android, sin servidores ni internet.")
h.append(Paragraph("El recorrido de un SMS", H))
recorrido = [
    "El vecino manda una palabra, por ejemplo <b>AGUA</b>, al número del chip del servicio.",
    "Cada 10 segundos, <b>Termux:API</b> lee la bandeja de entrada del teléfono (comando termux-sms-list).",
    "El programa <b>sms_vecinal.py</b> reconoce la palabra, arma la respuesta y guarda todo en la base "
    "<b>sms_vecinal.db</b>.",
    "La respuesta entra en una <b>cola de salida</b> y se envía con termux-sms-send. Si falla (por ejemplo, sin "
    "señal), se reintenta hasta 5 veces.",
    "El vecino recibe la respuesta. Los organizadores cargan la información de la misma forma, con SMS que "
    "empiezan con # (#AGUA, #AVISO, #LUZ...).",
]
for i, r in enumerate(recorrido, 1):
    h.append(Paragraph(f"<b>{i}.</b> {r}", P))
h.append(Paragraph("Protecciones incluidas", H))
for b in [
    "<b>Cuida el saldo:</b> cada número recibe como máximo 8 respuestas por hora (se puede cambiar).",
    "<b>No entra en bucles:</b> nunca responde a números cortos (operadora, promociones, bancos).",
    "<b>Más texto por SMS:</b> las respuestas salen sin tildes (alfabeto GSM-7), así entran 160 caracteres "
    "por SMS y no 70. La ñ se conserva.",
    "<b>Envíos masivos con pausa:</b> los #AVISO salen de a uno, con unos segundos entre cada SMS, para que la "
    "operadora no bloquee el chip.",
    "<b>Ignora lo viejo:</b> al arrancar no responde los SMS que ya estaban en la bandeja.",
    "<b>Comandos protegidos:</b> solo los números de la lista admins pueden usar los comandos #.",
]:
    h.append(Paragraph("• " + b, P))
h.append(Paragraph("Por qué un Android con chip local", H))
h.append(Paragraph(
    "Un Android con un chip prepago local tiene un número normal al que cualquiera puede escribir, cuesta solo "
    "el saldo, no necesita internet ni servidores, y sigue funcionando con su batería "
    "durante el corte.", P))
h.append(Paragraph("Archivos", H))
h.append(tabla([
    ["Archivo", "Qué es", "¿Se comparte?"],
    ["sms_vecinal.py", "El programa completo. Solo usa Python, sin instalar nada más.", "Sí"],
    ["config.ejemplo.json", "Ejemplo de configuración.", "Sí"],
    ["config.json", "Tu configuración real: números de los organizadores y clave del panel.", "<b>No</b>"],
    ["config.json.bak", "Copia de la configuración anterior. Se crea al guardar desde el panel.", "No"],
    ["sms_vecinal.db", "Base de datos con pedidos, reportes, avisos y mensajes. Se crea sola.", "<b>No</b>"],
    ["registro.log", "Lo que va haciendo el servicio, si arranca con Termux:Boot.", "No"],
], [4.2, 10.3, 2.5]))

# ---------------------------------------------------------------- Parte 2
h += parte("Parte 2. Instalación paso a paso",
           "Hacé los pasos en orden. Cada bloque gris es un comando para copiar en Termux.")
h.append(Paragraph("Lo que necesitás", H))
for b in ["Un Android 7 o más nuevo que ya no uses.",
          "Un chip prepago nuevo, solo para el servicio, con saldo o paquete de SMS.",
          "Cargador y, si podés, un power bank o un panel solar USB pequeño.",
          "Otro celular para hacer pruebas.",
          "Internet (wifi o datos) solo durante la instalación."]:
    h.append(Paragraph("• " + b, P))
h.append(nota("Tiempo estimado: una hora. Si algo falla, buscá el problema en la Parte 4.", "info"))
agregar_pasos(h)

# ---------------------------------------------------------------- Parte 3
h += parte("Parte 3. Configuración y panel", "Qué se puede cambiar y dónde.")
h.append(Paragraph("Campos de config.json", H))
h.append(Paragraph("Los campos marcados con <b>Panel</b> se cambian desde la página Configuración del panel, sin "
                   "reiniciar. Los demás se cambian editando config.json con nano y reiniciando el servicio.", P))
h.append(tabla([
    ["Campo", "Para qué sirve", "Por defecto", "Dónde"],
    ["nombre_servicio", "Nombre que ven los vecinos en el menú y en los avisos.", "SMS Ayuda Vecinal", "Panel"],
    ["admins", "Números que pueden usar los comandos # y que reciben reportes y pedidos.", "vacío", "Panel"],
    ["codigo_pais", "Convierte 0981... en +595981...", "595", "Panel"],
    ["max_respuestas_por_hora", "Respuestas máximas por número y por hora.", "8", "Panel"],
    ["pausa_entre_envios_seg", "Segundos entre cada SMS de un #AVISO masivo.", "4", "Panel"],
    ["max_caracteres", "Largo máximo de una respuesta (153 caracteres por SMS).", "459", "Panel"],
    ["termux_intervalo_seg", "Cada cuántos segundos se lee la bandeja de entrada.", "10", "Panel"],
    ["clave_panel", "Clave del panel web (usuario admin). Vacía, el panel no abre.", "vacía", "Panel"],
    ["puerto", "Puerto del panel web.", "8090", "config.json"],
    ["base_de_datos", "Nombre del archivo de la base.", "sms_vecinal.db", "config.json"],
    ["smsgate_*", "Datos de la app SMS Gateway, solo si usás ese modo.", "", "config.json"],
], [4.3, 7.2, 3, 2.5]))
h.append(Spacer(1, 6))
h.append(nota("Para editar a mano: <b>cd ~/sms-vecinal</b> y <b>nano config.json</b> (guardar: CTRL+O y Enter; "
              "salir: CTRL+X). Después reiniciá el servicio: CTRL+C y <b>python sms_vecinal.py termux</b>.", "info"))
h.append(Paragraph("Panel web", H))
h.append(Paragraph("Se abre en el navegador del <b>mismo teléfono</b>: <b>http://127.0.0.1:8090/panel</b>, usuario "
                   "<b>admin</b> y la clave de clave_panel. Desde otro aparato no se puede abrir, a propósito.", P))
h.append(Paragraph("<b>Pedidos y reportes:</b> arriba están los pedidos de ayuda abiertos, con botones para llamar o "
                   "escribir a quien pidió ayuda. Abajo se despliegan los puntos de agua, los reportes, los avisos y "
                   "los últimos mensajes.", P))
h.append(Paragraph("<b>Configuración:</b> cambiá los campos y tocá <b>Guardar cambios</b>. Rigen al instante. Si un "
                   "dato no es válido, no se guarda nada y el campo queda marcado en rojo. La versión anterior queda "
                   "en config.json.bak. Si cambiás la clave, el navegador te la vuelve a pedir.", P))
h.append(lado_a_lado(foto("09-panel.jpg", 5.8, "Pedidos y reportes"),
                     foto("10-configuracion.jpg", 4.4, "Configuración"), 7.6, 7.6))

# ---------------------------------------------------------------- Parte 4
h += parte("Parte 4. Problemas y mantenimiento", "Primero diagnosticá, después buscá el caso en la tabla.")
h.append(Paragraph("Cómo diagnosticar", H))
h.append(Paragraph("Abrí otra sesión de Termux (paso 9) para no cortar el servicio y probá en este orden:", P))
diag = [
    ("¿Llega el SMS al teléfono?", "Mirá la app de mensajes del Android. Si no llega, el problema es la línea "
                                   "(saldo, paquete o señal)."),
    ("¿Termux lo ve?", "Ejecutá <b>termux-sms-list -l 5</b>. Si no aparece, revisá los permisos de Termux:API."),
    ("¿El servicio lo procesó?", "En la sesión del servicio tiene que aparecer \"SMS de ...\". Si arranca con "
                                 "Termux:Boot, mirá <b>tail -f ~/sms-vecinal/registro.log</b>."),
    ("¿Salió la respuesta?", "Ejecutá <b>termux-sms-list -t sent -l 5</b> y probá <b>termux-sms-send</b> a mano."),
]
for i, (a, b) in enumerate(diag, 1):
    h.append(Paragraph(f"<b>{i}. {a}</b> {b}", P))
h.append(Spacer(1, 4))
h.append(Paragraph("Actualizar el programa", H))
h.append(Paragraph("Tu config.json y tu base de datos no se tocan. Detené el servicio con CTRL+C y elegí una forma:", P))
h.append(KeepTogether([Paragraph("<b>Por WhatsApp:</b> mandate el sms_vecinal.py nuevo como documento y copialo:", P),
  code('W=~/storage/shared/Android/media/com.whatsapp/WhatsApp/Media\n'
              'cp "$W/WhatsApp Documents/sms_vecinal.py" ~/sms-vecinal/\ncd ~/sms-vecinal\nhead -1 sms_vecinal.py')]))
h.append(Paragraph("<b>Desde GitHub</b> (solo si el repositorio es público):", P))
h.append(code("cd ~/sms-vecinal\nU=https://raw.githubusercontent.com/osmelgarejo/sms-ayuda-vecinal/main\n"
              "curl -fLo sms_vecinal.py $U/sms_vecinal.py\nhead -1 sms_vecinal.py"))
h.append(Paragraph("Si <b>head</b> muestra <b>#!/usr/bin/env python3</b>, el archivo está bien. Arrancá de nuevo con "
                   "<b>python sms_vecinal.py termux</b>.", P))

agregar_problemas(h)
construir(h, "Guia-tecnica-SMS-Ayuda-Vecinal.pdf", "SMS Ayuda Vecinal · Guía técnica",
          "SMS Ayuda Vecinal - Guía técnica")
print("ok")
