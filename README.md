# SMS Ayuda Vecinal

Servicio por SMS para que los vecinos consulten puntos de agua, el estado de la luz y los avisos, y puedan pedir ayuda o reportar su situación durante los cortes. Funciona con **cualquier celular básico** y **sin internet** del lado del vecino. Del lado del servicio tampoco hace falta internet: todo corre dentro de un celular Android viejo con un chip local.

## Documentación

- [Video de instalación](videos/Tutorial-instalacion-SMS-Ayuda-Vecinal.mp4) (3 min 22 s): los 12 pasos para montar el servicio en un Android.
- [Video para vecinos](videos/Tutorial-vecinos-SMS-Ayuda-Vecinal.mp4) (1 min 42 s): cómo usar las palabras AGUA, LUZ, AYUDA y las demás.
- [Video para organizadores](videos/Tutorial-organizadores-SMS-Ayuda-Vecinal.mp4) (2 min): comandos #, panel web y configuración.

- [Guía de instalación con capturas (PDF)](manuales/Guia-instalacion-SMS-Ayuda-Vecinal.pdf): para montar el servicio paso a paso.
- [Guía técnica (PDF)](manuales/Guia-tecnica-SMS-Ayuda-Vecinal.pdf): cómo funciona, instalación completa, configuración, panel y solución de problemas.
- [Manual del vecino (PDF)](manuales/Manual-vecino-SMS-Ayuda-Vecinal.pdf): para imprimir y repartir.
- [Manual del administrador (PDF)](manuales/Manual-administrador-SMS-Ayuda-Vecinal.pdf)

## Qué pueden enviar los vecinos

| Envían | Reciben |
|---|---|
| `MENU` (o cualquier cosa) | La lista de palabras |
| `AGUA` (o `Y`) | Los últimos puntos de agua confirmados |
| `LUZ` | El último estado cargado + "Cortes de luz: ANDE 160" |
| `AVISOS` | Los 3 últimos avisos |
| `REPORTE sin luz desde ayer, barrio X` | Confirmación con número; los organizadores reciben el reporte |
| `AYUDA necesito agua para mi abuela, calle X` | Confirmación; organizadores y voluntarios reciben el pedido con el número de quien pide |
| `PEDIDOS` | Pedidos abiertos (sin mostrar números de teléfono) |
| `ALTA` / `BAJA` | Empezar o dejar de recibir avisos |

Mayúsculas, minúsculas y tildes dan igual. Todas las respuestas recuerdan **911** para emergencias, y las de luz, **ANDE 160**.

## Qué pueden enviar los organizadores (números en `admins`)

| Comando | Efecto |
|---|---|
| `#AGUA Iglesia San Miguel, canilla del patio, 7 a 19 h` | Agrega un punto de agua |
| `#AGUAOFF 2` | Quita el punto 2 |
| `#LUZ ANDE trabajando en la zona, sin hora estimada` | Actualiza el estado de la luz |
| `#AVISO Mañana 8h reparto de agua en la plaza` | Guarda el aviso y lo envía a todos los suscriptos |
| `#VOLUNTARIO 0981...` / `#NOVOLUNTARIO 0981...` | Suma o quita un voluntario |
| `#RESUELTO 3` | Cierra el pedido de ayuda 3 |
| `#ESTADO` | Cantidad de suscriptos, pedidos, SMS en cola |

Los organizadores también manejan todo por SMS, así que tampoco necesitan internet.

## Por qué un Android viejo con chip local

El servicio corre en un Android viejo con un chip prepago (Tigo, Personal o Claro). Así:

- Tiene un número local normal al que cualquiera puede escribir.
- Cuesta solo el saldo o un paquete de SMS. Consultá con la operadora el precio del paquete con más SMS.
- Tiene **batería propia**: sigue funcionando durante el corte. Con un power bank (o un panelito solar USB) aguanta días.
- No necesita internet en ningún momento.

## Puesta en marcha (recomendado: todo dentro del teléfono con Termux)

Necesitás: un Android 7 o más nuevo que ya no uses, un chip prepago nuevo para el servicio, un cargador y, si podés, un power bank.

1. **Chip**: comprá un chip nuevo, cargale un paquete de SMS y anotá el número. Ese número va a ser el del servicio.
2. **Apps**: instalá F-Droid (desde f-droid.org) y, desde F-Droid, **Termux**, **Termux:API** y **Termux:Boot**. No uses las versiones de Play Store porque están desactualizadas y no tienen permiso de SMS.
3. En Termux, escribí:
   ```
   pkg update && pkg install python termux-api
   termux-setup-storage
   ```
   Después ejecutá `termux-sms-list` una vez y aceptá el permiso de SMS. Hacé lo mismo con `termux-sms-send -n TU_NUMERO prueba`.
4. **Copiá esta carpeta** al teléfono (por cable o desde una memoria), por ejemplo a `~/sms-vecinal`. Copiá `config.ejemplo.json` como `config.json` y poné en `admins` los números de los organizadores.
5. **Probá**: `python sms_vecinal.py termux`. Desde otro celular mandá `AGUA` al número del servicio. La respuesta llega en 10 a 20 segundos.
6. **Que no se apague solo**: en Ajustes, en Batería, sacá la optimización de batería a Termux y a Termux:API. En Termux, tocá "Acquire wakelock" en la notificación.
7. **Que arranque solo** si el teléfono se reinicia: creá `~/.termux/boot/iniciar.sh` con:
   ```
   #!/data/data/com.termux/files/usr/bin/sh
   termux-wake-lock
   cd ~/sms-vecinal && python sms_vecinal.py termux >> registro.log 2>&1
   ```
   y dale permiso con `chmod +x ~/.termux/boot/iniciar.sh`.
8. **Difundí el número**: carteles en la despensa, la iglesia, la escuela y en los grupos de WhatsApp (para quien todavía tenga datos), con la tabla de palabras de arriba.

### Alternativa: app "SMS Gateway for Android"

Si `termux-sms-list` falla en tu teléfono, instalá la app de código abierto [SMS Gateway for Android](https://github.com/capcom6/android-sms-gateway) y activá su "servidor local". Poné el usuario y la clave que muestra la app en `config.json` y ejecutá `python sms_vecinal.py smsgate` en Termux. El programa se registra solo en la app y recibe los SMS al instante, sin internet porque todo pasa dentro del teléfono.

### Panel para ver los reportes

Si ponés `clave_panel` en `config.json`, en el navegador del mismo teléfono podés abrir `http://127.0.0.1:8090/panel` (usuario `admin`). Ahí ves pedidos, reportes, avisos y los últimos mensajes. En **Configuración** podés cambiar el nombre del servicio, los números admin, los límites de envío y la clave del panel: los cambios se guardan en `config.json` (con copia en `config.json.bak`) y rigen al instante, sin reiniciar.

## Cuidados importantes

- **Límite de Android**: Android pide confirmación si una app manda más de unos 30 SMS en 30 minutos. Para los `#AVISO` a muchos suscriptos, el programa ya espera unos segundos entre cada envío. Si igual aparece el cartel de confirmación, aceptalo con "Permitir siempre".
- **No mandes avisos masivos sin necesidad**: la operadora puede bloquear el chip si parece spam. Usá `#AVISO` solo para cosas importantes.
- **Saldo**: cada respuesta es un SMS que se paga desde el chip del servicio. Cada número recibe como máximo 8 respuestas por hora, y el programa nunca contesta a números cortos (operadora, promociones), así no se gasta el saldo en bucles. Revisá el saldo cada día.
- **Privacidad**: los números de quien pide ayuda solo les llegan a organizadores y voluntarios. Con `PEDIDOS` el público ve los pedidos pero no los números.
- **Solo información confirmada**: cargá puntos de agua y avisos solamente si alguien los verificó. Un dato falso en una emergencia hace daño.
- **Este servicio no reemplaza al 911.** Las respuestas siempre lo recuerdan.

## Probar en una computadora

```
python3 sms_vecinal.py simular --config config.ejemplo.json
```
Escribí líneas como `0981111222 AGUA` o `0981000000 #AGUA Plaza central` y vas a ver las respuestas en pantalla.

## Licencia

MIT. Podés usarlo, copiarlo y adaptarlo para tu barrio. Ver [LICENSE](LICENSE).
