from tkinter import *
from tkinter import ttk
import tkinter as tk
import serial
import threading
import time
import math
from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Circle
from mpl_toolkits.mplot3d import Axes3D

import numpy as np


plt.ion()


window = Tk()

# Paleta de colores espacial
BG_ESPACIO = "#0b0f19"
BG_PANEL = "#151c2c"
CIAN_NEON = "#00e5ff"
AZUL_BTN = "#0284c7"
VERDE_BTN = "#10b981"


txt_consola = Text(window, height=8, bg="black", fg="white")
txt_consola.grid(row=7, column=0, columnspan=7, sticky=N+S+E+W)


def consola(mensaje):

    window.after(
        0,
        lambda: (
            txt_consola.insert(END, mensaje + "\n"),
            txt_consola.see(END)
        )
    )


def registrar_evento(tipo, descripcion):

    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open("registro_eventos.txt", "a", encoding="utf-8") as f:
        f.write(f"{fecha} | {tipo} | {descripcion}\n")

# VARIABLES ORBITALES

OrbitX = []
OrbitY = []
OrbitZ = []

R_EARTH = 6371000

ventana_orbita_abierta = False

fig_orbita = None
ax_orbita = None
orbit_plot = None
last_point_plot = None
earth_slice = None

# VARIABLES DE LAS GRAFICAS

eje_x = []

eje_xD1 = []
eje_xD2 = []

eje_yD1 = []
eje_yD2 = []

i = 0


# NetID y Frecuencia LoRa: 5 ; 441

periodoHT = 1000
periodoDist = 40

device = 'COM7'

mySerial = None

Temperaturas = []

grafica_temperatura_activa = False

# CONTROL DEL MOTOR Y DISTANCIAS

angulos = []
currentangulo = 0

Distancias1 = []
Distancias2 = []

ultimo_borrado = time.time()

radar_activo = False

# MEDIA DE TEMPERATURA

Medias_Temp = []

eje_x_media = []

i_media = 0

modo_calculo = "TIERRA"

limite_alarma = 30.0

contador_alarma = 0

alarma_activa = False

media_actual = None


running = True

# CERRAR PROGRAMA

def cerrar():

    global running

    running = False

    time.sleep(0.2)

    window.destroy()

    if mySerial is not None:
        mySerial.close()


window.protocol("WM_DELETE_WINDOW", cerrar)

# CONEXION SERIAL

def AbrirPuerto():

    global mySerial

    try:

        mySerial = serial.Serial(device, 9600, timeout=1)

        print("Puerto serie abierto correctamente.")
        consola("Puerto serie abierto correctamente.")

    except serial.SerialException as e:

        mySerial = None

        print(f"No se pudo abrir el puerto serie: {e}")
        consola(f"No se pudo abrir el puerto serie: {e}")


AbrirPuerto()

# CHECKSUM

def verificar_checksum(linea):

    if '*' not in linea:
        return False, linea

    cuerpo, _, cs = linea.rpartition('*')

    try:
        recibido = int(cs.strip(), 16)

    except ValueError:
        return False, cuerpo

    calculado = sum(cuerpo.encode('latin-1')) % 256

    return recibido == calculado, cuerpo

# CORTE DE LA TIERRA

def draw_earth_slice(z):

    if abs(z) <= R_EARTH:

        radio = (R_EARTH**2 - z**2)**0.5

    else:

        radio = 0

    return Circle(
        (0, 0),
        radio,
        color="orange",
        fill=False,
        linestyle="--"
    )

# RECEPCION LORA

def reception():

    global running
    global contador_alarma
    global alarma_activa
    global media_actual

    while running:

        if mySerial is None:

            time.sleep(0.1)
            continue

        if mySerial.in_waiting <= 0:

            time.sleep(0.01)
            continue

        try:

            received = mySerial.readline().decode('latin-1').rstrip()

            # Mantener depuracion RAW
            print("RECIBIDO RAW:", repr(received))

            if len(received) == 0:
                continue

            # COMPROBACION CHECKSUM

            if not (
                received.startswith("error:5")
                or received.startswith("Orden enviada")
            ):

                ok, cuerpo = verificar_checksum(received)

                if not ok:

                    consola(
                        f"Checksum incorrecto, mensaje descartado: {received}"
                    )

                    registrar_evento(
                        "ALARMA",
                        f"Checksum incorrecto: {received}"
                    )

                    continue

                received = cuerpo

            # HEARTBEAT

            if received == "HB":

                print("Heartbeat recibido")
                consola("Heartbeat recibido")

                continue

            # MENSAJES DE ERROR

            if received.startswith("error:"):

                codigo = received.split(":")[1]

                if codigo == "1":

                    consola(
                        "Error de lectura de temperatura/humedad"
                    )

                    registrar_evento(
                        "ALARMA",
                        "Error de lectura de temperatura/humedad"
                    )

                    alarma_activa = True

                elif codigo == "31":

                    consola(
                        "Error con el sensor de distancia 1"
                    )

                    registrar_evento(
                        "ALARMA",
                        "Error con el sensor de distancia 1"
                    )

                    alarma_activa = True

                elif codigo == "32":

                    consola(
                        "Error con el sensor de distancia 2"
                    )

                    registrar_evento(
                        "ALARMA",
                        "Error con el sensor de distancia 2"
                    )

                    alarma_activa = True

                elif codigo == "4":

                    consola(
                        "Alarma de temperatura elevada"
                    )

                    registrar_evento(
                        "ALARMA",
                        "Temperatura por encima del límite"
                    )

                    alarma_activa = True

                elif codigo == "5":

                    consola(
                        "Error de comunicación con el satélite"
                    )

                    registrar_evento(
                        "ALARMA",
                        "Error de comunicación con el satélite"
                    )

                    alarma_activa = True

                continue

            # TELEMETRIA TEMPERATURA Y HUMEDAD

            if received.startswith("T:"):

                try:

                    trozos = received.split(":")

                    temp = float(trozos[1])
                    hum = float(trozos[3])
                    media_sat = float(trozos[5])

                    Temperaturas.append(temp)

                    # Calcular la media dependiendo del modo
                    if (modo_calculo == "TIERRA"):
                        ultimas=Temperaturas[-10:]
                        if (len(ultimas)>0):
                            media_actual =sum (ultimas)/len(ultimas)
                            Medias_Temp.append(media_actual)
                            consola(
                                                    f"Temperatura={temp}°C "
                                                    f"Humedad={hum}% "
                                                    f"Media={media_sat:.2f}"
                                                )

                    elif (modo_calculo=="SATELITE"):
                        media_actual=float(trozos[5].strip())
                        Medias_Temp.append(media_actual)
                        consola(
                                                f"Temperatura={temp}°C "
                                                f"Humedad={hum}% "
                                                f"Media={media_actual:.2f}"
                                            )

                    if (media_actual is not None) or (media_sat is not None):
                        if (media_actual>limite_alarma):
                            contador_alarma = contador_alarma+1
                            if contador_alarma >= 3:
                                registrar_evento("ALARMA", f"Temperatura excesiva: media {media_actual:.2f} > {limite_alarma}")
                                alarma_activa = True
                        else: 
                            contador_alarma=0
                            alarma_activa=False
                    else:
                        contador_alarma=0
                        alarma_activa=False

                    if (media_sat > limite_alarma) or (media_actual > limite_alarma):

                        contador_alarma += 1

                        if contador_alarma >= 3:

                            alarma_activa = True
                            if (modo_calculo == "TIERRA"):
                                registrar_evento(
                                    "ALARMA",
                                    f"Media {media_actual:.2f} > "
                                    f"{limite_alarma}"
                                )
                            elif (modo_calculo == "SATELITE"):
                                registrar_evento(
                                    "ALARMA",
                                    f"Media {media_sat:.2f} > "
                                    f"{limite_alarma}"
                                )
                    else:

                        contador_alarma = 0
                        alarma_activa = False

                except (ValueError, IndexError, TypeError):

                    consola(
                        f"Telemetría térmica inválida: {received}"
                    )

                continue

            # TELEMETRIA DISTANCIA

            if received.startswith("D1:"):

                try:

                    trozos = received.split(":")

                    dist1 = float(trozos[1])
                    dist2 = float(trozos[3])

                    Distancias1.append(dist1)
                    Distancias2.append(dist2)

                    consola(
                        f"Dist1={dist1} cm "
                        f"Dist2={dist2} cm"
                    )

                except Exception:

                    consola(
                        f"Telemetría distancia inválida: {received}"
                    )

                continue

            # TELEMETRIA ORBITA

            if received.startswith("X:"):

                try:

                    trozos = received.split(":")

                    x = float(trozos[1]) * 1000
                    y = float(trozos[3]) * 1000
                    z = float(trozos[5]) * 1000

                    consola(
                        f"X={x} "
                        f"Y={y} "
                        f"Z={z}"
                    )

                    OrbitX.append(x)
                    OrbitY.append(y)
                    OrbitZ.append(z)

                    OrbitX[:] = OrbitX[-500:]
                    OrbitY[:] = OrbitY[-500:]
                    OrbitZ[:] = OrbitZ[-500:]

                except Exception:

                    consola(
                        f"Telemetría órbita inválida: {received}"
                    )

                continue

            # MENSAJES INFORMATIVOS

            consola(received)

        except Exception as e:

            consola(
                f"Error recepción: {e}"
            )

# ENVIAR ORDEN MANUAL / AÑADIR OBSERVACION

def EntrarClick():

    orden = fraseEntry.get()

    if mySerial is not None:

        mySerial.write(
            (str(orden) + '\n').encode('utf-8')
        )

        registrar_evento(
            "COMANDO",
            f"Orden manual: {orden}"
        )

        print(orden)
        consola(orden)

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


threadReception = None


def AClick():

    global threadReception

    print('Has pulsado el botón de inicio.')
    consola('Has pulsado el botón de inicio.')

    if mySerial is None:

        print("No hay puerto serie disponible.")
        consola("No hay puerto serie disponible.")

        return

    if threadReception is None or not threadReception.is_alive():

        threadReception = threading.Thread(
            target=reception,
            daemon=True
        )

        threadReception.start()


def BClick():

    global grafica_temperatura_activa

    if not grafica_temperatura_activa:

        grafica_temperatura_activa = True

        print('Mostrando gráfica de temperatura')
        consola('Mostrando gráfica de temperatura')

        Grafica_temp()

    else:

        print('La gráfica de temperatura ya está activa.')
        consola('La gráfica de temperatura ya está activa.')

        return

# CONTROL DE RECEPCION

def CClick():

    if mySerial is not None:

        mySerial.write(("1:0\n").encode('utf-8'))

        registrar_evento(
            "COMANDO",
            "Detener envio de temperatura y humedad (1:0)"
        )

        print("Orden enviada: Parar")
        consola("Orden enviada: Parar")

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


def DClick():

    if mySerial is not None:

        mySerial.write(("1:1\n").encode('utf-8'))

        registrar_evento(
            "COMANDO",
            "Reanudar envio de temperatura y humedad (1:1)"
        )

        print("Orden enviada: Reanudar")
        consola("Orden enviada: Reanudar")

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


def EClick():

    global radar_activo

    if not radar_activo:

        radar_activo = True

        print('Mostrando gráfica de distancia')
        consola('Mostrando gráfica de distancia')

        Grafica_dist()

    else:

        print('La gráfica de distancia ya está activa.')
        consola('La gráfica de distancia ya está activa.')

        return

# CONTROL ANGULO MOTOR

def FClick():

    global currentangulo

    if mySerial is not None:

        if currentangulo < 180:
            currentangulo += 15

        else:
            currentangulo = 0

        angulos.append(int(currentangulo))

        mySerial.write(
            ("2:" + str(currentangulo) + "\n").encode('utf-8')
        )

        registrar_evento(
            "COMANDO",
            f"Servo +15 grados (angulo: {currentangulo})"
        )

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


def GClick():

    global currentangulo

    if mySerial is not None:

        if currentangulo > 0:
            currentangulo -= 15

        else:
            currentangulo = 180

        angulos.append(int(currentangulo))

        mySerial.write(
            ("2:" + str(currentangulo) + "\n").encode('utf-8')
        )

        registrar_evento(
            "COMANDO",
            f"Servo -15 grados (angulo: {currentangulo})"
        )

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")

# MODIFICAR PERIODOS

def HClick():

    global periodoHT

    periodoHT = fraseEntry.get()

    if mySerial is not None:

        mySerial.write(
            ("4:" + str(periodoHT) + '\n').encode('utf-8')
        )

        registrar_evento(
            "COMANDO",
            f"Modificar intervalo H y T a {periodoHT} ms"
        )

        print(periodoHT)
        consola(periodoHT)

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


def IClick():

    global periodoDist

    periodoDist = fraseEntry.get()

    if mySerial is not None:

        mySerial.write(
            ("5:" + str(periodoDist) + '\n').encode('utf-8')
        )

        registrar_evento(
            "COMANDO",
            f"Modificar intervalo Distancia a {periodoDist} ms"
        )

        print(periodoDist)
        consola(periodoDist)

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")

# MODOS DE CALCULO

def JClick():
 
    global modo_calculo
    global contador_alarma, alarma_activa
 
    modo_calculo = "TIERRA"
 
    contador_alarma = 0
    alarma_activa = False

    if mySerial is not None:

        mySerial.write(("6:0\n").encode('utf-8'))

        registrar_evento(
            "COMANDO",
            "Cambiar a Modo Tierra (6:0)"
        )

        print(modo_calculo)
        consola("Modo: " + modo_calculo)

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")


def KClick():
 
    global modo_calculo
    global contador_alarma, alarma_activa
 
    modo_calculo = "SATELITE"
 
    contador_alarma = 0
    alarma_activa = False

    if mySerial is not None:

        mySerial.write(("6:1\n").encode('utf-8'))

        registrar_evento(
            "COMANDO",
            "Cambiar a Modo Satelite (6:1)"
        )

        print(modo_calculo)
        consola("Modo: " + modo_calculo)

    else:

        print("No hay ningún puerto serie conectado.")
        consola("No hay ningún puerto serie conectado.")

# REGISTRO DE EVENTOS

def LClick():

    obs = fraseEntry.get().strip()

    if obs != "":

        registrar_evento("OBSERVACION", obs)

        consola("Observación guardada: " + obs)

        fraseEntry.delete(0, END)


def MClick():

    win = Toplevel(window)

    win.title("Registro de Eventos")
    win.geometry("750x400")

    frame_f = Frame(win)
    frame_f.pack(pady=5)

    combo = ttk.Combobox(
        frame_f,
        values=[
            "TODOS",
            "COMANDO",
            "ALARMA",
            "OBSERVACION"
        ],
        state="readonly"
    )

    combo.current(0)
    combo.pack(side=LEFT, padx=5)

    entry_fecha = Entry(frame_f)
    entry_fecha.pack(side=LEFT, padx=5)

    txt = Text(win, width=90, height=20)
    txt.pack(padx=10, pady=10)

    def filtrar():

        txt.delete("1.0", END)

        try:

            with open(
                "registro_eventos.txt",
                "r",
                encoding="utf-8"
            ) as f:

                for linea in f:

                    partes = linea.split(" | ")

                    if len(partes) == 3:

                        if (
                            (combo.get() == "TODOS"
                             or combo.get() == partes[1])
                            and
                            (entry_fecha.get() in partes[0])
                        ):

                            txt.insert(END, linea)

        except FileNotFoundError:

            txt.insert(
                END,
                "Aún no hay eventos guardados."
            )

    Button(
        frame_f,
        text="Filtrar",
        command=filtrar
    ).pack(side=LEFT, padx=5)

    filtrar()

# LIMITE DE ALARMA

def fijar_limite():

    global limite_alarma
    global contador_alarma
    global alarma_activa

    try:

        nuevo_limite = float(fraseEntry.get())

        limite_alarma = nuevo_limite
        contador_alarma = 0
        alarma_activa = False

        print(
            f"Nuevo límite de alarma establecido en: "
            f"{limite_alarma} °C"
        )

        consola(
            f"Nuevo límite de alarma establecido en: "
            f"{limite_alarma} °C"
        )

        if mySerial is not None and modo_calculo == "SATELITE":

            mySerial.write(
                ("7:" + str(nuevo_limite) + "\n").encode('utf-8')
            )

            registrar_evento(
                "COMANDO",
                f"Fijar limite alarma en {nuevo_limite} C"
            )

    except ValueError:

        print(
            "Error: Por favor, introduce un número válido para el límite."
        )

        consola(
            "Error: Por favor, introduce un número válido para el límite."
        )

# GRAFICA TEMPERATURA

def Grafica_temp():
    global i, i_media
    #Gráfica de temperaturas instantáneas
    if len(Temperaturas) > i:
        eje_x.append(i)

        axT.clear()  # limpiar la gráfica
        axT.set_title("Grafica de Temperatura", color="white")
        axT.set_ylabel("Temperatura (°C)", color="white")
        axT.plot(eje_x, Temperaturas[:len(eje_x)], marker=".", color="#38bdf8")

        axT.set_facecolor("#0f172a")
        figT.patch.set_facecolor(BG_PANEL)
        axT.tick_params(colors="white")
        for spine in axT.spines.values():
            spine.set_color("white")

        canvas1.draw()  # actualizar la gráfica incrustada
        i += 1

    #Gráfica de la media de los últimos 10 valores
    if len(Medias_Temp) > i_media:
        eje_x_media.append(i_media)

        axM.clear()  # limpiar la gráfica anterior
        axM.set_title(f"Media 10 últimas ({modo_calculo})", color="white")
        axM.set_ylabel("Media (°C)", color="white")

        # Dibujamos la evolución de la media en azul
        axM.plot(eje_x_media, Medias_Temp[:len(eje_x_media)], marker="o", markersize=3, color="blue", label="Media")

        # Dibujamos una línea horizontal discontinua en el valor límite de alarma
        axM.axhline(y=limite_alarma, color="darkred", linestyle="--", linewidth=1.2, label="Límite")
        axM.legend(loc="upper left", fontsize=7)  # Leyenda pequeña para distinguir las líneas

        axM.set_facecolor("#0f172a")
        figM.patch.set_facecolor(BG_PANEL)
        axM.tick_params(colors="white")
        for spine in axM.spines.values():
            spine.set_color("white")

        canvas3.draw() # actualizar la gráfica incrustada
        i_media += 1

    window.after(500, Grafica_temp)

# LIMPIAR RADAR

def limpiar_historial_radar():

    global ultimo_borrado

    eje_xD1.clear()
    eje_yD1.clear()

    eje_xD2.clear()
    eje_yD2.clear()

    ultimo_borrado = time.time()

# GRAFICA DISTANCIA

def Grafica_dist():

    global currentangulo, ultimo_borrado

    if len(Distancias1) == 0 or len(Distancias2) == 0:

        window.after(100, Grafica_dist)
        return

    rad1 = math.radians(currentangulo)
    rad2 = math.radians(currentangulo + 180)

    d1 = Distancias1[-1]
    d2 = Distancias2[-1]

    eje_xD1.append(rad1)
    eje_yD1.append(d1)

    eje_xD2.append(rad2)
    eje_yD2.append(d2)

    axD.clear()

    axD.set_title(
        "Radar de Distancia 360°",
        color="#22c55e"
    )

    axD.set_theta_zero_location("W")
    axD.set_theta_direction(-1)

    # Mantener escala fija del codigo antiguo
    axD.set_ylim(0, 350)

    axD.plot(
        [rad1, rad1],
        [0, d1],
        color="lime",
        linewidth=1
    )

    axD.plot(
        [rad2, rad2],
        [0, d2],
        color="lime",
        linewidth=1
    )

    axD.plot(
        eje_xD1[-50:],
        eje_yD1[-50:],
        color="lime",
        linewidth=0.75
    )

    axD.plot(
        eje_xD2[-50:],
        eje_yD2[-50:],
        color="lime",
        linewidth=0.75
    )

    axD.set_facecolor("black")

    figD.patch.set_facecolor(BG_PANEL)

    axD.grid(
        color="lime",
        linestyle="--",
        linewidth=0.5
    )

    axD.tick_params(colors="lime")

    axD.spines['polar'].set_color('lime')

    axD.scatter(
        eje_xD1[::5],
        eje_yD1[::5],
        color="red",
        s=8,
        alpha=0.4
    )

    axD.scatter(
        eje_xD2[::5],
        eje_yD2[::5],
        color="red",
        s=8,
        alpha=0.4
    )

    axD.scatter(
        [rad1, rad2],
        [d1, d2],
        color="red",
        s=50
    )

    if time.time() - ultimo_borrado >= 10:

        eje_xD1.clear()
        eje_yD1.clear()

        eje_xD2.clear()
        eje_yD2.clear()

        ultimo_borrado = time.time()

    canvas2.draw()

    window.after(100, Grafica_dist)


# REPRESENTACION DE LA TIERRA

def crear_tierra_realista(ax):

    u = np.linspace(0, 2 * np.pi, 80)
    v = np.linspace(0, np.pi, 40)

    U, V = np.meshgrid(u, v)

    x_earth = R_EARTH * np.cos(U) * np.sin(V)
    y_earth = R_EARTH * np.sin(U) * np.sin(V)
    z_earth = R_EARTH * np.cos(V)

    # Simulacion visual del relieve
    relieve = (
        np.sin(2.5 * U) * np.sin(3.0 * V)
        + 0.5 * np.cos(5.0 * U + 1.2) * np.sin(4.0 * V)
        + 0.3 * np.sin(9.0 * U) * np.cos(7.0 * V)
    )

    # Simulacion de nubes
    nubes = (
        np.sin(4.0 * U + 0.8) * np.cos(5.0 * V - 0.5)
        + 0.4 * np.cos(8.0 * U)
    )

    # Oceano
    colores = np.zeros(
        (V.shape[0], V.shape[1], 4)
    )

    colores[:, :] = [0.04, 0.24, 0.57, 1.0]

    # Continentes
    tierra_mask = relieve > 0.15
    montana_mask = relieve > 0.65

    colores[tierra_mask] = [
        0.13, 0.48, 0.22, 1.0
    ]

    colores[montana_mask] = [
        0.55, 0.45, 0.32, 1.0
    ]

    # Nubes
    nubes_mask = (
        (nubes > 0.72)
        & (~montana_mask)
    )

    colores[nubes_mask] = [
        0.95, 0.97, 1.0, 0.95
    ]

    # Polos
    polos_mask = (
        (V < 0.24)
        | (V > (np.pi - 0.24))
    )

    colores[polos_mask] = [
        0.94, 0.97, 1.0, 1.0
    ]

    # Superficie terrestre
    ax.plot_surface(
        x_earth,
        y_earth,
        z_earth,
        facecolors=colores,
        rstride=1,
        cstride=1,
        linewidth=0,
        antialiased=True,
        shade=True
    )

    # Atmosfera
    r_atmo = R_EARTH * 1.035

    ax.plot_surface(
        r_atmo * np.cos(U) * np.sin(V),
        r_atmo * np.sin(U) * np.sin(V),
        r_atmo * np.cos(V),
        color="#38bdf8",
        alpha=0.10,
        linewidth=0
    )

# ORBITA INTEGRADA EN TKINTER

def abrir_orbita():

    # La orbita ya esta visible en el panel derecho
    consola(
        "La órbita 3D ya está integrada en el panel derecho."
    )


def actualizar_orbita():

    if len(OrbitX) == 0:
        return

    orbit_plot.set_data(
        OrbitX,
        OrbitY
    )

    orbit_plot.set_3d_properties(
        OrbitZ
    )

    last_point_plot._offsets3d = (
        [OrbitX[-1]],
        [OrbitY[-1]],
        [OrbitZ[-1]]
    )

    canvas_orbita.draw_idle()


def refrescar_orbita():

    actualizar_orbita()

    window.after(
        200,
        refrescar_orbita
    )

# DISTRIBUCION DE LA INTERFAZ

window.title("Estación de Tierra - Mik-26")

window.geometry("1680x860")

window.configure(bg=BG_ESPACIO)


for r in range(8):
    window.rowconfigure(r, weight=0)

window.rowconfigure(1, weight=1)


for c in range(7):
    window.columnconfigure(c, weight=0)

window.columnconfigure(0, weight=1)
window.columnconfigure(1, weight=2)
window.columnconfigure(2, weight=2)
window.columnconfigure(3, weight=2)

# CABECERA

header = Frame(
    window,
    bg=BG_PANEL,
    highlightbackground=CIAN_NEON,
    highlightthickness=1
)

header.grid(
    row=0,
    column=0,
    columnspan=4,
    padx=10,
    pady=(8, 4),
    sticky=EW
)

header.columnconfigure(0, weight=1)


tituloLabel = Label(
    header,
    text="ESTACIÓN DE TIERRA — SATÉLITE MIK-26",
    font=("Segoe UI", 20, "bold"),
    bg=BG_PANEL,
    fg=CIAN_NEON
)

tituloLabel.grid(
    row=0,
    column=0,
    pady=8,
    sticky=EW
)


lbl_alarma = Label(
    header,
    text="ESTADO: NORMAL (0/3)",
    font=("Segoe UI", 11, "bold"),
    bg=VERDE_BTN,
    fg="white",
    padx=12,
    pady=5
)

lbl_alarma.grid(
    row=0,
    column=1,
    padx=12,
    pady=6
)


def actualizar_alarma_ui():

    global alarma_activa

    if alarma_activa and contador_alarma >= 3:

        lbl_alarma.config(
            text=f"¡ALARMA! 3 medias > {limite_alarma}°C",
            bg="#ef4444",
            fg="white"
        )

    elif alarma_activa:

        lbl_alarma.config(
            text="ALARMA!!",
            bg="#ef4444",
            fg="white"
        )

    else:

        lbl_alarma.config(
            text="ESTADO: NORMAL",
            bg=VERDE_BTN,
            fg="white"
        )

    window.after(
        300,
        actualizar_alarma_ui
    )


actualizar_alarma_ui()

# COLUMNA 0: Botones de control y registro de eventos

panel_mision = LabelFrame(
    window,
    text=" Botones de Control y registro de Eventos ",
    font=("Segoe UI", 10, "bold"),
    bg=BG_PANEL,
    fg=CIAN_NEON
)

panel_mision.grid(
    row=1,
    column=0,
    padx=(10, 5),
    pady=5,
    sticky=NSEW
)

panel_mision.columnconfigure(0, weight=1)


AButton = Button(
    panel_mision,
    text="Iniciar recepción",
    bg=VERDE_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=AClick
)

AButton.grid(
    row=0,
    column=0,
    padx=12,
    pady=6,
    ipady=4,
    sticky=EW
)


CButton = Button(
    panel_mision,
    text="Parar recepción",
    bg="#ef4444",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=CClick
)

CButton.grid(
    row=1,
    column=0,
    padx=12,
    pady=6,
    ipady=4,
    sticky=EW
)


DButton = Button(
    panel_mision,
    text="Reanudar recepción",
    bg=AZUL_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=DClick
)

DButton.grid(
    row=2,
    column=0,
    padx=12,
    pady=6,
    ipady=4,
    sticky=EW
)


OrbitaButton = Button(
    panel_mision,
    text="Mostrar Órbita",
    bg="#6366f1",
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=abrir_orbita
)

OrbitaButton.grid(
    row=3,
    column=0,
    padx=12,
    pady=6,
    ipady=4,
    sticky=EW
)


Label(
    panel_mision,
    text="Comando / Valor / Observación:",
    bg=BG_PANEL,
    fg="#cbd5e1",
    font=("Segoe UI", 9)
).grid(
    row=4,
    column=0,
    padx=12,
    pady=(12, 2),
    sticky=W
)


fraseEntry = Entry(
    panel_mision,
    bg="#1e293b",
    fg="white",
    insertbackground="white",
    font=("Segoe UI", 11),
    relief=FLAT
)

fraseEntry.grid(
    row=5,
    column=0,
    padx=12,
    pady=4,
    ipady=5,
    sticky=EW
)


EntrarButton = Button(
    panel_mision,
    text="Entrar",
    bg=AZUL_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=EntrarClick
)

EntrarButton.grid(
    row=6,
    column=0,
    padx=12,
    pady=5,
    ipady=4,
    sticky=EW
)


LButton = Button(
    panel_mision,
    text="Guardar Observación",
    bg=VERDE_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=LClick
)

LButton.grid(
    row=7,
    column=0,
    padx=12,
    pady=5,
    ipady=4,
    sticky=EW
)


MButton = Button(
    panel_mision,
    text="Consultar Eventos",
    bg="#f59e0b",
    fg="black",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=MClick
)

MButton.grid(
    row=8,
    column=0,
    padx=12,
    pady=5,
    ipady=4,
    sticky=EW
)


# COLUMNA 1: TEMPERATURA 

panel_temp = LabelFrame(
    window,
    text=" Temperatura y medias ",
    font=("Segoe UI", 10, "bold"),
    bg=BG_PANEL,
    fg=CIAN_NEON
)

panel_temp.grid(
    row=1,
    column=1,
    padx=5,
    pady=5,
    sticky=NSEW
)

panel_temp.rowconfigure(0, weight=1)
panel_temp.rowconfigure(1, weight=1)

panel_temp.columnconfigure(0, weight=1)
panel_temp.columnconfigure(1, weight=1)


figT = Figure(
    figsize=(4.2, 2.4),
    dpi=100,
    facecolor=BG_PANEL
)

axT = figT.add_subplot(111)

axT.set_facecolor("#0f172a")

canvas1 = FigureCanvasTkAgg(
    figT,
    master=panel_temp
)

canvas1.draw()

canvas1.get_tk_widget().grid(
    row=0,
    column=0,
    columnspan=2,
    padx=8,
    pady=4,
    sticky=NSEW
)


figM = Figure(
    figsize=(4.2, 1.9),
    dpi=100,
    facecolor=BG_PANEL
)

axM = figM.add_subplot(111)

axM.set_facecolor("#0f172a")

canvas3 = FigureCanvasTkAgg(
    figM,
    master=panel_temp
)

canvas3.draw()

canvas3.get_tk_widget().grid(
    row=1,
    column=0,
    columnspan=2,
    padx=8,
    pady=4,
    sticky=NSEW
)


for ax in (axT, axM):

    ax.tick_params(colors="white")

    for spine in ax.spines.values():
        spine.set_color("white")


BButton = Button(
    panel_temp,
    text="Mostrar Temperatura",
    bg=AZUL_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=BClick
)

BButton.grid(
    row=2,
    column=0,
    columnspan=2,
    padx=8,
    pady=3,
    ipady=3,
    sticky=EW
)


JButton = Button(
    panel_temp,
    text="Modo Tierra",
    bg="#1e293b",
    fg="white",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=JClick
)

JButton.grid(
    row=3,
    column=0,
    padx=(8, 4),
    pady=3,
    ipady=3,
    sticky=EW
)


KButton = Button(
    panel_temp,
    text="Modo Satélite",
    bg="#1e293b",
    fg="white",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=KClick
)

KButton.grid(
    row=3,
    column=1,
    padx=(4, 8),
    pady=3,
    ipady=3,
    sticky=EW
)


HButton = Button(
    panel_temp,
    text="Modificar intervalo H y T",
    bg="#f59e0b",
    fg="black",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=HClick
)

HButton.grid(
    row=4,
    column=0,
    padx=(8, 4),
    pady=(3, 8),
    ipady=3,
    sticky=EW
)


btn_limite = Button(
    panel_temp,
    text="Fijar Límite",
    bg="#ef4444",
    fg="white",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=fijar_limite
)

btn_limite.grid(
    row=4,
    column=1,
    padx=(4, 8),
    pady=(3, 8),
    ipady=3,
    sticky=EW
)

# COLUMNA 2: RADAR DE DISTANCIA

panel_dist = LabelFrame(
    window,
    text=" RADAR DE DISTANCIA Y SERVO ",
    font=("Segoe UI", 10, "bold"),
    bg=BG_PANEL,
    fg=CIAN_NEON
)

panel_dist.grid(
    row=1,
    column=2,
    padx=(5, 10),
    pady=5,
    sticky=NSEW
)

panel_dist.rowconfigure(0, weight=1)

panel_dist.columnconfigure(0, weight=1)
panel_dist.columnconfigure(1, weight=1)


figD = Figure(
    figsize=(4.5, 4.0),
    dpi=100,
    facecolor=BG_PANEL
)

axD = figD.add_subplot(
    111,
    projection='polar'
)

axD.set_facecolor("black")

axD.grid(
    color="#22c55e",
    linestyle="--",
    linewidth=0.5,
    alpha=0.6
)

axD.tick_params(colors="#22c55e")

axD.spines['polar'].set_color("#22c55e")


canvas2 = FigureCanvasTkAgg(
    figD,
    master=panel_dist
)

canvas2.draw()

canvas2.get_tk_widget().grid(
    row=0,
    column=0,
    columnspan=2,
    padx=8,
    pady=4,
    sticky=NSEW
)


EButton = Button(
    panel_dist,
    text="Mostrar Distancia",
    bg=VERDE_BTN,
    fg="white",
    font=("Segoe UI", 10, "bold"),
    relief=FLAT,
    command=EClick
)

EButton.grid(
    row=1,
    column=0,
    columnspan=2,
    padx=8,
    pady=3,
    ipady=3,
    sticky=EW
)


GButton = Button(
    panel_dist,
    text="Servo -15º",
    bg="#1e293b",
    fg="white",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=GClick
)

GButton.grid(
    row=2,
    column=0,
    padx=(8, 4),
    pady=3,
    ipady=3,
    sticky=EW
)


FButton = Button(
    panel_dist,
    text="Servo +15º",
    bg="#1e293b",
    fg="white",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=FClick
)

FButton.grid(
    row=2,
    column=1,
    padx=(4, 8),
    pady=3,
    ipady=3,
    sticky=EW
)


IButton = Button(
    panel_dist,
    text="Modificar intervalo Distancia",
    bg="#f59e0b",
    fg="black",
    font=("Segoe UI", 9, "bold"),
    relief=FLAT,
    command=IClick
)

IButton.grid(
    row=3,
    column=0,
    columnspan=2,
    padx=8,
    pady=(3, 8),
    ipady=3,
    sticky=EW
)

# COLUMNA 3: ORBITA 3D

panel_orbita = LabelFrame(
    window,
    text=" ÓRBITA 3D DEL SATÉLITE ",
    font=("Segoe UI", 10, "bold"),
    bg=BG_PANEL,
    fg=CIAN_NEON
)

panel_orbita.grid(
    row=1,
    column=3,
    padx=(5, 10),
    pady=5,
    sticky=NSEW
)

panel_orbita.rowconfigure(0, weight=1)

panel_orbita.columnconfigure(0, weight=1)


fig_orbita = Figure(
    figsize=(4.5, 4.5),
    dpi=100,
    facecolor="#05080f"
)

ax_orbita = fig_orbita.add_subplot(
    111,
    projection='3d'
)

ax_orbita.set_facecolor("#05080f")


# Dibujar la Tierra mejorada

crear_tierra_realista(ax_orbita)


# Trayectoria orbital

orbit_plot, = ax_orbita.plot(
    [],
    [],
    [],
    color='#00e5ff',
    linewidth=1.8,
    label='Orbit'
)


# Posicion actual

last_point_plot = ax_orbita.scatter(
    [],
    [],
    [],
    color='red',
    s=60,
    edgecolor='white',
    label='Current Position'
)


limite = 8e6

ax_orbita.set_xlim(-limite, limite)
ax_orbita.set_ylim(-limite, limite)
ax_orbita.set_zlim(-limite, limite)

ax_orbita.set_box_aspect([1, 1, 1])


ax_orbita.set_xlabel(
    "X (m)",
    color="white",
    fontsize=8
)

ax_orbita.set_ylabel(
    "Y (m)",
    color="white",
    fontsize=8
)

ax_orbita.set_zlabel(
    "Z (m)",
    color="white",
    fontsize=8
)

ax_orbita.set_title(
    "Órbita 3D del Satélite",
    color=CIAN_NEON,
    fontweight="bold"
)

ax_orbita.tick_params(
    colors="white",
    labelsize=7
)


ax_orbita.xaxis.pane.fill = False
ax_orbita.yaxis.pane.fill = False
ax_orbita.zaxis.pane.fill = False

ax_orbita.grid(
    color="#1e293b",
    linestyle="--",
    linewidth=0.5
)

ax_orbita.legend(
    loc="upper right",
    facecolor="#151c2c",
    edgecolor=CIAN_NEON,
    labelcolor="white",
    fontsize=8
)

canvas_orbita = FigureCanvasTkAgg(
    fig_orbita,
    master=panel_orbita
)

canvas_orbita.draw()

canvas_orbita.get_tk_widget().grid(
    row=0,
    column=0,
    padx=8,
    pady=4,
    sticky=NSEW
)

# CONSOLA INFERIOR: CUATRO COLUMNAS

txt_consola.configure(
    bg="#05080f",
    fg="#38bdf8",
    font=("Consolas", 10)
)

txt_consola.grid(
    row=2,
    column=0,
    columnspan=4,
    padx=10,
    pady=(4, 10),
    sticky=EW
)
# ACTUALIZACION ORBITAL
refrescar_orbita()

# INICIAR INTERFAZ
window.mainloop()

