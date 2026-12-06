¡Bienvenidos! Somos el grupo 5 constituido por David Moya Sánchez, Laia Clua Fité y Max Domínguez Bolaños.

Adjuntamos por aquí los archivos con los códigos de toda la versión 1, versión 2 y versión 3 y los vídeos de explicación.

Video Versión 1: https://canva.link/z9g60m5nj7srof8

Versión 1 - ¿Cómo hemos usado la IA?
En esta versión del proyecto hemos usado la IA como complemento principal. Esta nos ha ayudado a entender cómo funcionan los códigos y nos ha permitido comprender cómo avanzar en algún apartado cuando este se nos complicaba. Además, la hemos podido usar como método de corrección para verificar que el código realizaba correctamente la tarea correspondiente aparte de ofrecernos consejos de mejora y estética. Por ejemplo, en el apartado de alarmas de esta versión nos hemos guiado de la IA para corregir errores de código o para que nos proporcionara información sobre funciones nuevas o más complejas.
En resumen, la IA se ha convertido en nuestra guía para poder realizar la versión 1 del proyecto con la mayor eficacia posible, sin olvidar evidentemente que es un complemento, no una sustituta.

Video Versión 2: https://canva.link/eyzt5u5wyvkzg7z

Versión 2 - ¿Cómo hemos usado la IA?
En esta segunda versión del proyecto la IA nos ha servido principalmente para comprobar que teníamos todas las librerías necesarias para realizar esta versión y en caso de no tenerlas, buscarlas para seguidamente poderlas obtener. Además nos ha ayudado a crear una estética clara de la interfaz de Python y a asegurarnos de que esta y todos sus botones funcionaban correctamente y realizaban las tareas designadas. Nos dio ideas y fragmentos de código para que las gráficas de la estación de tierra no se congelaran al recibir muchos datos seguidos y para representar el giro del servo junto con la distancia. También, en cuanto a la parte de las medias de temperatura nos aconsejó fragmentos de código o plantillas de este que podrían funcionar mejor y nos ayudó a detectar falsos picos en la interfaz gráfica para así remediarlo y que resultara finalmente lo más limpia posible.
En resumen, en esta versión del proyecto la IA también ha sido un complemento que nos ha ayudado realizar lo más eficientemente posible la versión 2.

Video Versión 3: https://canva.link/5lczuzqy1kdynaw

Versión 3 - ¿Cómo hemos usado la IA?
En esta tercera versión del proyecto la IA nos ha servido principalmente para mejorar exponencialmente la estética de la interfaz gráfica de Python, de manera que se aprovechara mucho mejor el espacio sobrante, que se viera mucho más organizada y con unos colores más amigables. La estética de la interfaz de esta versión 3 resulta mucho más clara y al usuario le resulta más fácil interactuar con ella ya que los botones y gráficas están más alineados y colocados. Además, en esta versión la IA nos ha ayudado a detectar errores en cuanto al movimiento orbital del satélite ya que algunas veces la gráfica quedaba congelada y también en cuanto a la filtración de comandos, alarmas y observaciones ya que al inicio de ese paso no se terminaba de filtrar todo como debía. 
En definitiva, la IA nos ha seguido ayudando a mejorar esta versión en comparación con la anterior y ha sido una vez más un complemento eficaz y útil que nos ha ayudado a incrementar la calidad del proyecto en esta versión.

Protocolo de aplicación

La comunicación entre la estación de tierra y el satélite se realiza mediante tramas de texto en codificación UTF-8 terminadas con un salto de línea (\n), utilizando los dos puntos (:) como separador de campos.
Mensajes de Tierra a Satélite (Comandos):
La estación de tierra envía órdenes con la estructura CÓDIGO:VALOR. El comando 1:0 detiene el envío de temperatura y humedad, mientras que 1:1 lo reanuda. El comando 2:<ángulo> posiciona el servomotor en el ángulo indicado (por ejemplo, 2:45). De forma análoga, 3:0 y 3:1 detienen o reanudan el envío de lecturas de distancia. Para configurar los tiempos de muestreo, 4:<ms> modifica el periodo de envío de temperatura y humedad en milisegundos, y 5:<ms> hace lo mismo para los sensores de distancia. Finalmente, 6:0 y 6:1 seleccionan si la media de temperatura se calcula en Tierra o en el Satélite respectivamente, y 7:<valor> fija el límite de temperatura en grados centígrados para disparar la alarma en modo satélite.
Mensajes de Satélite a Tierra (Telemetría y Errores):
En condiciones normales, el satélite envía periódicamente una trama de 17 campos separados por dos puntos con la siguiente estructura exacta: 1:T:<temp>:H:<hum>:D1:<dist1>:D2:<dist2>:M:<media>:X:<posx>:Y:<posy>:Z:<posz>, donde se transmiten la temperatura (T), la humedad (H), las lecturas de los dos sensores de distancia (D1 y D2), la media calculada a bordo (M) y las coordenadas orbitales (X, Y, Z). Por otro lado, si ocurre algún fallo o anomalía, el satélite envía una trama corta con el formato error:<código>: el código 1 indica error de lectura de temperatura o humedad; el 2 error general de lectura del satélite; el 3 error general de distancia (siendo 31 fallo en el sensor 1 y 32 en el sensor 2); el 4 avisa de que se ha superado el límite de temperatura; y el 5 indica un error de comunicación con el satélite.




