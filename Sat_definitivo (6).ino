#include <DHT.h>
#define DHTPIN 2
#define DHTTYPE DHT11

#include <SoftwareSerial.h>
#include "NewPing.h"
#include <Servo.h>
#include <AccelStepper.h>


SoftwareSerial mySerial(10, 11); // RX, TX

DHT dht(DHTPIN, DHTTYPE);


// ========================================
// MOTOR PASO A PASO
// ========================================

// Pines del controlador ULN2003
const int IN1 = 7;
const int IN2 = 9;
const int IN3 = 12;
const int IN4 = 13;

// 28BYJ-48 en modo medio paso
const long PASOS_POR_VUELTA = 4096;

// Orden necesario: IN1, IN3, IN2, IN4
AccelStepper motorDistancia(
  AccelStepper::HALF4WIRE,
  IN1, IN3, IN2, IN4
);

// Angulo solicitado desde Python
int angulo = 0;

// Velocidad y aceleracion
float velocidadStepper = 500;
float aceleracionStepper = 300;


// ========================================
// TEMPORIZADORES
// ========================================

unsigned long timeout = 5000;

unsigned long periodoLecturaHT = 1000;

unsigned long periodoMsgHT = 10000;
unsigned long periodoMsgDIST = 10000;
unsigned long periodoMsgORB = 10000;
unsigned long periodoMsgHB = 10000;

unsigned long timerLecturaHT = 0;

unsigned long timerMsgHT = 0;
unsigned long timerMsgDIST = 100;
unsigned long timerMsgORB = 200;
unsigned long timerMsgHB = 300;

unsigned long timerht = 0;

bool enviarht = true;
bool error = false;
bool corromper = false;

bool enviarDistancia = true;

unsigned long periododist = 40;

int fallosDist1 = 0;
int fallosDist2 = 0;

unsigned long ultimoEco1 = 0;
unsigned long ultimoEco2 = 0;

unsigned long timerErroresDist = 0;


// ========================================
// CONTROL DE ERRORES
// ========================================

bool errorDist1Enviado = false;
bool errorDist2Enviado = false;
bool errorDHTEnviado = false;
bool errorTempEnviado = false;


// ========================================
// VARIABLES ORBITALES
// ========================================

const double G = 6.67430e-11;
const double M = 5.97219e24;
const double R_EARTH = 6371000;
const double ALTITUDE = 400000;
const double TIME_COMPRESSION = 90.0;

double real_orbital_period;
double r;

double posX = 0;
double posY = 0;
double posZ = 0;


// ========================================
// MODO SATELITE
// ========================================

bool modoSatelite = false;

float ultimasTemp[10];

int indiceTemp = 0;
int numMuestras = 0;

float mediaTemp = 0.0;

int consecutivosSat = 0;

float limiteSatelite = 28.0;


// ========================================
// TEMPERATURA Y HUMEDAD
// ========================================

float h;
float t;


// ========================================
// SERVO DE SEGUIMIENTO DE LUZ
// ========================================

Servo servoLuz;

const int ldrIzq = A0;
const int ldrDer = A1;

int anguloLuz = 90;

unsigned long timerLuz = 0;
unsigned long periodoLuz = 100;

int toleranciaLuz = 30;

bool seguimientoLuz = true;


// ========================================
// SENSORES ULTRASONICOS
// ========================================

#define trigPin1 4
#define echoPin1 3

#define trigPin2 5
#define echoPin2 6

#define MAX_DISTANCE 350

NewPing sonar1(trigPin1, echoPin1, MAX_DISTANCE);
NewPing sonar2(trigPin2, echoPin2, MAX_DISTANCE);

unsigned long timerDistancia = 0;

int dist1 = 0;
int dist2 = 0;

bool turnoSensor1 = true;


// ========================================
// CHECKSUM
// ========================================

byte calcularChecksum(const String &msg) {

  byte suma = 0;

  for (unsigned int i = 0; i < msg.length(); i++) {
    suma += (byte)msg[i];
  }

  return suma;
}


void enviarConChecksum(String msg) {

  byte cs = calcularChecksum(msg);

  if (corromper && msg.length() > 0) {

    int pos = random(msg.length());

    msg.setCharAt(pos, msg[pos] ^ 0x01);
  }

  mySerial.print(msg);
  mySerial.print('*');

  if (cs < 16) {
    mySerial.print('0');
  }

  mySerial.println(cs, HEX);
}


// ========================================
// CONTROL MOTOR PASO A PASO
// ========================================

void moverStepper(int nuevoAngulo) {

  // Convertir el angulo absoluto a pasos
  long posicionObjetivo =
    ((long)nuevoAngulo * PASOS_POR_VUELTA + 180) / 360;

  // Establecer la nueva posicion objetivo
  motorDistancia.moveTo(posicionObjetivo);
}


// ========================================
// SEGUIMIENTO DE LUZ
// ========================================

void SeguimientoLuz() {

  if (!seguimientoLuz) {
    return;
  }

  if (millis() - timerLuz >= periodoLuz) {

    timerLuz = millis();

    int luzIzq = analogRead(ldrIzq);
    int luzDer = analogRead(ldrDer);

    Serial.print("Luz izquierda: ");
    Serial.print(luzIzq);

    Serial.print(" | Luz derecha: ");
    Serial.println(luzDer);

    int diferencia = luzIzq - luzDer;

    if (abs(diferencia) > toleranciaLuz) {

      if (diferencia > 0) {
        anguloLuz++;
      }
      else {
        anguloLuz--;
      }

      anguloLuz = constrain(anguloLuz, 0, 180);

      servoLuz.write(anguloLuz);
    }
  }
}


// ========================================
// ACTUALIZAR DISTANCIAS
// ========================================

void ActualizarDistancias() {

  if (!enviarDistancia) {

    dist1 = 0;
    dist2 = 0;

    return;
  }

  if (millis() >= timerDistancia) {

    timerDistancia = millis() + periododist;

    if (turnoSensor1) {
      dist1 = sonar1.ping_cm();
    }
    else {
      dist2 = sonar2.ping_cm();
    }

    turnoSensor1 = !turnoSensor1;
  }
}


// ========================================
// COMPROBAR NUMERO
// ========================================

bool esNumero(String str) {

  if (str.length() == 0) return false;

  for (unsigned int i = 0; i < str.length(); i++) {

    if (!isDigit(str.charAt(i))) {
      return false;
    }
  }

  return true;
}


// ========================================
// RECEPCION LORA
// ========================================

void Recepcion() {

  if (mySerial.available() > 0) {

    String orden = mySerial.readStringUntil('\n');

    orden.trim();

    Serial.print("RECIBIDO=");
    Serial.println(orden);

    int separador = orden.indexOf(':');

    if (separador == -1) {

      String msg = "FORMATO:" + orden;

      enviarConChecksum(msg);

      return;
    }

    String comando = orden.substring(0, separador);
    String valor = orden.substring(separador + 1);


    // PROTOCOLO 1: TEMPERATURA Y HUMEDAD

    if (comando == "1") {

      if (valor == "0") {

        enviarht = false;
        enviarConChecksum("HT detenido");
      }

      else if (valor == "1") {

        enviarht = true;
        enviarConChecksum("HT reanudado");
      }

      else {

        enviarConChecksum("Valor invalido");
      }
    }


    // PROTOCOLO 2: MOTOR PASO A PASO

    else if (comando == "2") {

      if (esNumero(valor)) {

        int nuevoAngulo = valor.toInt();

        if (nuevoAngulo >= 0 && nuevoAngulo <= 180) {

          angulo = nuevoAngulo;

          moverStepper(angulo);

          String msg = "Servo:" + String(angulo);

          enviarConChecksum(msg);
        }

        else {

          enviarConChecksum("Angulo fuera de rango");
        }
      }

      else {

        enviarConChecksum("Angulo invalido");
      }
    }


    // PROTOCOLO 3: DISTANCIA

    else if (comando == "3") {

      if (valor == "0") {

        enviarDistancia = false;
        enviarConChecksum("Distancia detenida");
      }

      else if (valor == "1") {

        enviarDistancia = true;
        enviarConChecksum("Distancia reanudada");
      }

      else {

        enviarConChecksum("Valor invalido");
      }
    }


    // PROTOCOLO 4: PERIODO HT

    else if (comando == "4") {

      if (esNumero(valor)) {

        unsigned long nuevoPeriodo = valor.toInt();

        if (nuevoPeriodo >= 1000 &&
            nuevoPeriodo <= 60000) {

          periodoMsgHT = nuevoPeriodo;

          String msg =
            "Periodo HT=" + String(periodoMsgHT) + " ms";

          enviarConChecksum(msg);
        }

        else {

          enviarConChecksum("Periodo fuera de rango");
        }
      }

      else {

        enviarConChecksum("Periodo invalido");
      }
    }


    // PROTOCOLO 5: PERIODO DISTANCIA

    else if (comando == "5") {

      if (esNumero(valor)) {

        unsigned long nuevoPeriodo = valor.toInt();

        if (nuevoPeriodo >= 1000 &&
            nuevoPeriodo <= 60000) {

          periodoMsgDIST = nuevoPeriodo;

          String msg =
            "Periodo Dist=" + String(periodoMsgDIST) + " ms";

          enviarConChecksum(msg);
        }

        else {

          enviarConChecksum("Periodo fuera de rango");
        }
      }

      else {

        enviarConChecksum("Periodo invalido");
      }
    }


    // PROTOCOLO 6: MODO SATELITE

    else if (comando == "6") {

      if (valor == "0" || valor == "1") {

        modoSatelite = (valor == "1");

        numMuestras = 0;
        indiceTemp = 0;
        consecutivosSat = 0;
        mediaTemp = 0;

        for (int i = 0; i < 10; i++) {
          ultimasTemp[i] = 0;
        }

        if (modoSatelite) {

          enviarConChecksum(
            "Recibido, cambiando a modo Satelite"
          );
        }

        else {

          enviarConChecksum(
            "Recibido, cambiando a Modo Tierra"
          );
        }
      }
    }


    // PROTOCOLO 7: LIMITE TEMPERATURA

    else if (comando == "7") {

      limiteSatelite = valor.toFloat();

      String msg =
        "Limite actualizado: " + String(limiteSatelite);

      enviarConChecksum(msg);
    }


    // PROTOCOLO 8: CORROMPER MENSAJES

    else if (comando == "8") {

      if (valor == "1") {

        enviarConChecksum("Corrompiendo mensaje");

        corromper = true;
      }

      else if (valor == "0") {

        enviarConChecksum("No corrompiendo mensaje");

        corromper = false;
      }

      else {

        enviarConChecksum("Valor invalido");
      }
    }


    else {

      enviarConChecksum("Valor invalido");
    }
  }
}


// ========================================
// MEDIA TEMPERATURA
// ========================================

void calc_media() {

  if (modoSatelite == true) {

    ultimasTemp[indiceTemp] = t;

    indiceTemp = (indiceTemp + 1) % 10;

    if (numMuestras < 10) {
      numMuestras++;
    }

    float suma = 0;

    for (int k = 0; k < numMuestras; k++) {
      suma += ultimasTemp[k];
    }

    if (numMuestras > 0) {
      mediaTemp = suma / numMuestras;
    }

    if (mediaTemp > limiteSatelite) {

      consecutivosSat++;

      if (consecutivosSat >= 3 && !errorTempEnviado) {

        enviarConChecksum("error:4");

        errorTempEnviado = true;
      }
    }

    else {

      consecutivosSat = 0;
      errorTempEnviado = false;
    }
  }

  else {

    mediaTemp = 0;
  }
}


// ========================================
// CALCULAR ORBITA
// ========================================

void calcularOrbita() {

  double tiempo =
    (millis() / 1000.0) * TIME_COMPRESSION;

  double anguloorbita =
    2 * PI * (tiempo / real_orbital_period);

  posX = r * cos(anguloorbita);

  posY = r * sin(anguloorbita);

  posZ = 0;
}


// ========================================
// TRANSMISION
// ========================================

void Transmision() {

  ActualizarDistancias();


  // LECTURA DHT

  if (millis() >= timerLecturaHT) {

    t = dht.readTemperature();
    h = dht.readHumidity();

    timerLecturaHT = millis() + periodoLecturaHT;

    if (isnan(t) || isnan(h)) {

      error = true;

      if (!errorDHTEnviado) {

        enviarConChecksum("error:1");

        errorDHTEnviado = true;
      }
    }

    else {

      error = false;
      errorDHTEnviado = false;
    }
  }


  // ERRORES DE DISTANCIA

  if (millis() >= timerErroresDist) {

    timerErroresDist = millis() + 1000;

    if (dist1 > 0) {

      fallosDist1 = 0;
      ultimoEco1 = millis();
      errorDist1Enviado = false;
    }

    else {

      fallosDist1++;
    }

    if (dist2 > 0) {

      fallosDist2 = 0;
      ultimoEco2 = millis();
      errorDist2Enviado = false;
    }

    else {

      fallosDist2++;
    }

    if ((fallosDist1 > 20) &&
        (millis() - ultimoEco1 > 5000) &&
        !errorDist1Enviado) {

      enviarConChecksum("error:31");

      errorDist1Enviado = true;
    }

    if ((fallosDist2 > 20) &&
        (millis() - ultimoEco2 > 5000) &&
        !errorDist2Enviado) {

      enviarConChecksum("error:32");

      errorDist2Enviado = true;
    }
  }


  // CALCULOS

  calc_media();
  calcularOrbita();


  // TELEMETRIA HT

  if (millis() >= timerMsgHT &&
      !errorDHTEnviado && enviarht) {

    String ht =
      "T:" + String(t) +
      ":H:" + String(h) +
      ":M:" + String(mediaTemp);

    enviarConChecksum(ht);

    timerMsgHT = millis() + periodoMsgHT;
  }


  // TELEMETRIA DISTANCIA

  if (millis() >= timerMsgDIST) {

    float distanciaEnviar1 = dist1;
    float distanciaEnviar2 = dist2;

    String dist =
      "D1:" + String(distanciaEnviar1, 1) +
      ":D2:" + String(distanciaEnviar2, 1);

    Serial.print("ENVIANDO DISTANCIA: ");
    Serial.println(dist);

    enviarConChecksum(dist);

    timerMsgDIST = millis() + periodoMsgDIST;
  }


  // TELEMETRIA ORBITA

  if (millis() >= timerMsgORB) {

    String orb =
      "X:" + String(posX / 1000.0, 0) +
      ":Y:" + String(posY / 1000.0, 0) +
      ":Z:" + String(posZ / 1000.0, 0);

    enviarConChecksum(orb);

    timerMsgORB = millis() + periodoMsgORB;
  }


  // HEARTBEAT

  if (millis() >= timerMsgHB) {

    enviarConChecksum("HB");

    timerMsgHB = millis() + periodoMsgHB;
  }
}


// ========================================
// SETUP
// ========================================

void setup() {

  Serial.begin(9600);
  mySerial.begin(9600);

  dht.begin();


  // SENSORES ULTRASONICOS

  pinMode(trigPin1, OUTPUT);
  pinMode(echoPin1, INPUT);

  pinMode(trigPin2, OUTPUT);
  pinMode(echoPin2, INPUT);


  // MOTOR PASO A PASO

  motorDistancia.setMaxSpeed(velocidadStepper);

  motorDistancia.setAcceleration(aceleracionStepper);

  // Posicion inicial de referencia
  motorDistancia.setCurrentPosition(0);


  // SERVO DE LUZ

  servoLuz.attach(8);
  servoLuz.write(anguloLuz);

  pinMode(ldrIzq, INPUT);
  pinMode(ldrDer, INPUT);


  // ORBITA

  r = R_EARTH + ALTITUDE;

  real_orbital_period =
    2 * PI * sqrt(pow(r, 3) / (G * M));


  // TEMPORIZADORES

  timerMsgHT = millis();

  timerMsgDIST = millis() + 1000;

  timerMsgORB = millis() + 2000;

  timerMsgHB = millis() + 3000;
}


// ========================================
// LOOP
// ========================================

void loop() {

  // Actualizar motor paso a paso
  motorDistancia.run();

  // Recibir ordenes LoRa
  Recepcion();

  // Seguimiento automatico de luz
  SeguimientoLuz();

  // Telemetria
  Transmision();

  // Volver a atender el motor
  motorDistancia.run();
}