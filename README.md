¡Bienvenidos! Somos el grupo 5 constituido por David Moya Sánchez, Laia Clua Fité y Max Domínguez Bolaños.

Foto de grupo:
<img width="5120" height="3330" alt="WhatsApp Image 2026-12-21 at 09 50 01" src="https://github.com/user-attachments/assets/e17c1485-a279-4fba-9ea8-55f5d9a3fa0c" />

Adjuntamos por aquí los archivos con los códigos de toda la versión 1, versión 2, versión 3 y versión 4 (final) y los vídeos de explicación.

Video Versión 1: https://canva.link/z9g60m5nj7srof8

**Mejoras Versión 1:** Implementación base del sistema satelital con captura de temperatura y humedad (sensor DHT11), comunicación serie por cable entre Arduinos e interfaz gráfica en Tkinter con gráfica dinámica en tiempo real. Incluye control de inicio/parada del envío de datos, *heartbeat* y sistema de alarmas por fallo de sensor o pérdida de enlace.

Versión 1 - ¿Cómo hemos usado la IA?
En esta versión del proyecto hemos usado la IA como complemento principal. Esta nos ha ayudado a entender cómo funcionan los códigos y nos ha permitido comprender cómo avanzar en algún apartado cuando este se nos complicaba. Además, la hemos podido usar como método de corrección para verificar que el código realizaba correctamente la tarea correspondiente aparte de ofrecernos consejos de mejora y estética. Por ejemplo, en el apartado de alarmas de esta versión nos hemos guiado de la IA para corregir errores de código o para que nos proporcionara información sobre funciones nuevas o más complejas.
En resumen, la IA se ha convertido en nuestra guía para poder realizar la versión 1 del proyecto con la mayor eficacia posible, sin olvidar evidentemente que es un complemento, no una sustituta.

Video Versión 2: https://canva.link/eyzt5u5wyvkzg7z

**Mejoras Versión 2:** Incorporación de un sistema radar de proximidad de 360° con doble sensor ultrasónico (HC-SR04) montado sobre un motor paso a paso (28BYJ-48), cálculo de media móvil de las últimas 10 temperaturas (ejecutable tanto en el satélite mediante cola circular como en tierra), alarma por superación de 3 medias consecutivas y control de periodos de envío.

Versión 2 - ¿Cómo hemos usado la IA?
En esta segunda versión del proyecto la IA nos ha servido principalmente para comprobar que teníamos todas las librerías necesarias para realizar esta versión y en caso de no tenerlas, buscarlas para seguidamente poderlas obtener. Además nos ha ayudado a crear una estética clara de la interfaz de Python y a asegurarnos de que esta y todos sus botones funcionaban correctamente y realizaban las tareas designadas. Nos dio ideas y fragmentos de código para que las gráficas de la estación de tierra no se congelaran al recibir muchos datos seguidos y para representar el giro del servo junto con la distancia. También, en cuanto a la parte de las medias de temperatura nos aconsejó fragmentos de código o plantillas de este que podrían funcionar mejor y nos ayudó a detectar falsos picos en la interfaz gráfica para así remediarlo y que resultara finalmente lo más limpia posible.
En resumen, en esta versión del proyecto la IA también ha sido un complemento que nos ha ayudado realizar lo más eficientemente posible la versión 2.

Video Versión 3: https://canva.link/5lczuzqy1kdynaw

**Mejoras Versión 3:** Migración a comunicación inalámbrica mediante módulos LoRa (con NetID y frecuencia dedicada), protección contra corrupción de mensajes mediante verificación por *checksum* hexadecimal, simulación y visualización de la órbita del satélite y sistema de registro histórico de eventos (`registro_eventos.txt`) filtrable por fecha y tipo (comandos, alarmas y observaciones).

Versión 3 - ¿Cómo hemos usado la IA?
En esta tercera versión del proyecto la IA nos ha servido principalmente para mejorar exponencialmente la estética de la interfaz gráfica de Python, de manera que se aprovechara mucho mejor el espacio sobrante, que se viera mucho más organizada y con unos colores más amigables. La estética de la interfaz de esta versión 3 resulta mucho más clara y al usuario le resulta más fácil interactuar con ella ya que los botones y gráficas están más alineados y colocados. Además, en esta versión la IA nos ha ayudado a detectar errores en cuanto al movimiento orbital del satélite ya que algunas veces la gráfica quedaba congelada y también en cuanto a la filtración de comandos, alarmas y observaciones ya que al inicio de ese paso no se terminaba de filtrar todo como debía. 
En definitiva, la IA nos ha seguido ayudando a mejorar esta versión en comparación con la anterior y ha sido una vez más un complemento eficaz y útil que nos ha ayudado a incrementar la calidad del proyecto en esta versión.

Video Versión 4 (final): https://www.canva.com/design/DAHeSq86MB8/D7JF5dBJ4715Gl5XhYlZeA/edit

**Mejoras Versión 4 (Final):** Incorporación de funcionalidades avanzadas y rediseño integral: sistema autónomo de seguimiento solar (paneles con doble sensor LDR y servomotor), representación orbital 3D sobre una Tierra con relieve, nubes y atmósfera, simulación de corrupción de tramas (`comando 8`) para pruebas de *checksum* e interfaz gráfica estilo centro de control espacial con paneles integrados en tiempo real.

Versión 4 - ¿Cómo hemos usado la IA? En esta cuarta y última versión del proyecto la IA nos ha ayudado a pulir los detalles finales solicitados en la retroalimentación y a dar un salto de calidad al sistema. Nos ha servido para organizar el protocolo de aplicación en tablas claras y compactas dentro del README, integrar la representación orbital 3D dentro de la interfaz gráfica principal mediante pestañas seleccionables y añadir comentarios aclaratorios en todas las funciones de Python y Arduino. Gracias a este proceso hemos aprendido a estructurar mejor la documentación técnica de un repositorio y a gestionar múltiples gráficas incrustadas en Tkinter sin bloquear la recepción de datos en tiempo real.

## Protocolo de aplicación

La comunicación entre la estación de tierra y el satélite utiliza tramas UTF-8 terminadas en salto de línea (`\n`), usando dos puntos (`:`) como separador y un *checksum* hexadecimal al final (`*CS`).

### Mensajes de Satélite a Tierra (Telemetría y Alertas)

| Prefijo / Formato | Descripción | Ejemplo |
| :--- | :--- | :--- |
| `T:<temp>:H:<hum>:M:<media>*CS` | Envía temperatura (°C), humedad (%) y la media calculada a bordo. | `T:24.50:H:55.00:M:24.10*A3` |
| `D1:<dist1>:D2:<dist2>*CS` | Envía la distancia (cm) de los sensores frontal y trasero. | `D1:120:D2:85*4F` |
| `X:<x>:Y:<y>:Z:<z>*CS` | Envía las coordenadas orbitales del satélite (en km). | `X:6771:Y:0:Z:0*1B` |
| `HB*CS` | *Heartbeat* (latido) periódico para confirmar que el satélite sigue activo. | `HB*92` |
| `error:<código>*CS` | Alerta de fallo: `1` (DHT11), `31` (Distancia 1), `32` (Distancia 2), `4` (Temp. alta), `5` (Sin conexión). | `error:4*E1` |

### Mensajes de Tierra a Satélite (Comandos)

| Comando | Parámetro | Función | Ejemplo |
| :--- | :--- | :--- | :--- |
| `1:<estado>` | `0` o `1` | Detiene (`0`) o reanuda (`1`) el envío de temperatura y humedad. | `1:0` |
| `2:<ángulo>` | `0` a `180` | Posiciona el servomotor del radar en el ángulo indicado (en grados). | `2:90` |
| `3:<estado>` | `0` o `1` | Detiene (`0`) o reanuda (`1`) el envío de distancias. | `3:1` |
| `4:<periodo>` | `1000` a `60000` | Modifica el intervalo de envío de temperatura/humedad (en ms). | `4:5000` |
| `5:<periodo>` | `1000` a `60000` | Modifica el intervalo de envío de distancias (en ms). | `5:2000` |
| `6:<modo>` | `0` o `1` | Selecciona cálculo de media en Tierra (`0`) o en Satélite (`1`). | `6:1` |
| `7:<límite>` | Valor decimal | Fija la temperatura máxima (°C) para disparar la alarma. | `7:30.5` |
| `8:<estado>` | `0` o `1` | Activa (`1`) o desactiva (`0`) la corrupción intencionada para probar el *checksum*. | `8:1` |
