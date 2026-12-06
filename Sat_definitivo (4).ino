#include <DHT.h>
#define DHTPIN 2
#define DHTTYPE DHT11
#include <SoftwareSerial.h>
#include "NewPing.h"
#include <Servo.h>

SoftwareSerial mySerial(10, 11); // RX, TX 

DHT dht(DHTPIN, DHTTYPE);

unsigned long timeout= 5000;

// Periodos
unsigned long periodoLecturaHT = 1000;

unsigned long periodoMsgHT   = 10000;
unsigned long periodoMsgDIST = 10000;
unsigned long periodoMsgORB  = 10000;
unsigned long periodoMsgHB   = 10000;

// Temporizadores
unsigned long timerLecturaHT = 0;

unsigned long timerMsgHT   = 0;
unsigned long timerMsgDIST = 100;
unsigned long timerMsgORB  = 200;
unsigned long timerMsgHB   = 300;

unsigned long timerht=0;
bool enviarht = true;
bool error = false;
bool corromper = false;   // para probar el checksum (si está en true, altera el mensaje)
int angulo=0;
bool enviarDistancia = true;
unsigned long periododist=40;
int fallosDist1=0;
int fallosDist2=0;
unsigned long ultimoEco1=0;
unsigned long ultimoEco2=0;

unsigned long timerErroresDist = 0;

// Variables para que los errores no se envien constantemente y solo la primera vez
bool errorDist1Enviado = false;
bool errorDist2Enviado = false;
bool errorDHTEnviado = false;
bool errorTempEnviado = false;

// Variables para la orbita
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

bool modoSatelite = false;
float ultimasTemp[10]; //(el array de las 10 últimas temperaturas)

int indiceTemp = 0; //la posición actual del array, con otro nombre para no chocar con el byte indice
int numMuestras = 0; //(cuántas muestras llevamos guardadas hasta llegar a 10).
float mediaTemp = 0.0; //(el resultado de la media).
int consecutivosSat = 0; //(contador de superaciones seguidas).
float limiteSatelite = 28.0; //limite de temperatura 


// Variables del sensor de temperatura / humedad
float h;
float t;

// Definir Pins del sensor de ultrasonidos y la distancia maxima
#define trigPin1 4
#define echoPin1 3
#define MAX_DISTANCE 350 //Distancia maxima que queremos medir (el maximo del sensor es 400-500cm)



Servo servoMotor;

// Pines Sensor 1 (Frontal: 0° a 180°)
#define trigPin1 4
#define echoPin1 3

// Pines Sensor 2 (Trasero: 180° a 360°)
#define trigPin2 5
#define echoPin2 6

#define MAX_DISTANCE 350
NewPing sonar1(trigPin1, echoPin1, MAX_DISTANCE);
NewPing sonar2(trigPin2, echoPin2, MAX_DISTANCE);

unsigned long int timerDistancia = 0;
int dist1 = 0;
int dist2 = 0;
bool turnoSensor1 = true;

byte calcularChecksum(const String &msg) {
  byte suma = 0;
  for (unsigned int i = 0; i < msg.length(); i++) {
    suma += (byte)msg[i];
  }
  return suma;
}

void enviarConChecksum(String msg) {
  byte cs = calcularChecksum(msg);

  if (corromper) {
    int pos = random(msg.length());
    msg.setCharAt(pos, msg[pos] ^ 0x01);
  }

  mySerial.print(msg);
  mySerial.print('*');
  if (cs < 16) mySerial.print('0');
  mySerial.println(cs, HEX);
}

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

// Recepcion 2, para probar solamente porque Recepcion normal ya funciona bien.
char buffer[20];
byte indice = 0;

bool esNumero(String str) {
  if (str.length() == 0) return false;
  for (unsigned int i = 0; i < str.length(); i++) {
    if (!isDigit(str.charAt(i))) return false;
  }
  return true;
}

void moverServo() {
  servoMotor.write(angulo);
}

void Recepcion() {
  if (mySerial.available() > 0) {

    String orden = mySerial.readStringUntil('\n');
    orden.trim();
    Serial.print("RECIBIDO=");
    Serial.println(orden);


    int separador = orden.indexOf(':');

    if (separador == -1) {

      String msg =
      "FORMATO:" + orden;

      enviarConChecksum(msg);

      return;
    }

    String comando = orden.substring(0, separador);
    String valor = orden.substring(separador + 1);

    // Protocolo 1 -> Temperatura y humedad
    if (comando == "1") {

      if (valor == "0") {
        enviarht = false;
        String msg=("HT detenido");
        enviarConChecksum(msg);
      }
      else if (valor == "1") {
        enviarht = true;
        String msg=("HT reanudado");
        enviarConChecksum(msg);
      }
      else {
        String msg=("Valor invalido");
        enviarConChecksum(msg);
      }

    }

    // Protocolo 2 -> Servo
    else if (comando == "2") {

      if (esNumero(valor)) {

        int nuevoAngulo = valor.toInt();

        if (nuevoAngulo >= 0 && nuevoAngulo <= 180) {
          angulo = nuevoAngulo;
          moverServo();
          String msg = "Servo:" + String(angulo);
          //mySerial.print("Servo=");
          //mySerial.println(angulo);
          enviarConChecksum(msg);
        }
        else {
          String msg=("Angulo fuera de rango");
          enviarConChecksum(msg);
        }

      }
      else {
        String msg=("Angulo invalido");
        enviarConChecksum(msg);
      }

    }

    // Protocolo 3 -> Distancia
    else if (comando == "3") {

      if (valor == "0") {
        enviarDistancia = false;
        String msg=("Distancia detenida");
        enviarConChecksum(msg);
      }
      else if (valor == "1") {
        enviarDistancia = true;
        String msg=("Distancia reanudada");
        enviarConChecksum(msg);
      }
      else {
        String msg=("Valor invalido");
        enviarConChecksum(msg);
      }

    }
    else if (comando == "4") {
      if (esNumero(valor)) {

        unsigned long nuevoPeriodo = valor.toInt();

        // Limites de seguridad
        if (nuevoPeriodo >= 1000 && nuevoPeriodo <= 60000) {

          periodoMsgHT = nuevoPeriodo;
          String msg = "Periodo HT=" + String(periodoMsgHT) + " ms";
          enviarConChecksum(msg);
        }
        else {
          String msg=("Periodo fuera de rango");
          enviarConChecksum(msg);
        }
      }
      else {
        String msg=("Periodo invalido");
        enviarConChecksum(msg);
      }
    }
    else if(comando=="5"){
      if (esNumero(valor)) {

        unsigned long nuevoPeriodo = valor.toInt();

        // Limites de seguridad
        if (nuevoPeriodo >= 1000 && nuevoPeriodo <= 60000) {

          periodoMsgDIST = nuevoPeriodo;
          String msg= "Periodo Dist=" + String(periodoMsgDIST) + " ms";
          enviarConChecksum(msg);
        }
        else {
          String msg=("Periodo fuera de rango");
          enviarConChecksum(msg);
        }
      }
      else {
        String msg=("Periodo invalido");
        enviarConChecksum(msg);
      }
    }
    else if (comando=="6"){
      if (valor=="0"){
        modoSatelite=false;
        String msg="Recibido, cambiando a Modo Tierra";
        enviarConChecksum(msg);
        // Resetear los datos necesarios para calcular la media.
        numMuestras = 0;
        indiceTemp = 0;
        consecutivosSat = 0;
        mediaTemp = 0;
        for(int i=0;i<10;i++){
          ultimasTemp[i]=0;
        }
      }
      else if (valor=="1"){
        String msg=("Recibido, cambiando a modo Satelite");
        enviarConChecksum(msg);
        numMuestras = 0;
        indiceTemp = 0;
        consecutivosSat = 0;
        mediaTemp = 0;

        for(int i=0;i<10;i++){
            ultimasTemp[i]=0;
        }
        modoSatelite=true;
      }
    }
    else if (comando=="7"){
        limiteSatelite=valor.toFloat();
        String msg="Limite actualizado: " + String(limiteSatelite);
        enviarConChecksum(msg);
    }
    else if (comando == "8") {          // 8:1 = corromper, 8:0 = normal
        corromper = (valor == "1");
    }
    else {
      String msg=("Comando desconocido");
      enviarConChecksum(msg);
    }
  }
}

void calc_media(){
  if (modoSatelite==true){
    ultimasTemp[indiceTemp] = t;
    indiceTemp = (indiceTemp + 1) % 10;
    if (numMuestras < 10) {
      numMuestras++;
    }
    // 2. Sumamos las muestras guardadas y dividimos para sacar la media
    float suma = 0;
    for (int k = 0; k < numMuestras; k++) {
          suma += ultimasTemp[k];
      }

      if (numMuestras > 0) {
          mediaTemp = suma / numMuestras;
      }
      // 3.Comprobamos la alarma inmediata (3 consecutivas > límite)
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
    mediaTemp=0;
  }
}

void calcularOrbita() {

    double tiempo =
    (millis()/1000.0)
    *
    TIME_COMPRESSION;

    double anguloorbita =
    2*PI*
    (tiempo/real_orbital_period);

    posX = r*cos(anguloorbita);

    posY = r*sin(anguloorbita);

    posZ = 0;
}

void Transmision() {

    ActualizarDistancias();

    // Lectura DHT

    if (enviarht || !enviarht) {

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
    }
    else {

        t = 0;
        h = 0;
    }

    // Comprobación sensores distancia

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

    // Cálculos

    calc_media();
    calcularOrbita();

    // Telemetría DHT

    if ((millis() >= timerMsgHT &&
        !errorDHTEnviado && enviarht)) {

        String ht =
        "T:" + String(t) +
        ":H:" + String(h) +
        ":M:" + String(mediaTemp);

        enviarConChecksum(ht);

        timerMsgHT =
        millis() + periodoMsgHT;
    }

    // Telemetría Distancia

    if (millis() >= timerMsgDIST) {

        String dist =
        "D1:" + String(dist1) +
        ":D2:" + String(dist2);

        enviarConChecksum(dist);

        timerMsgDIST =
        millis() + periodoMsgDIST;
    }

    // Telemetría Órbita

    if (millis() >= timerMsgORB) {

       String orb =
        "X:" + String(posX/1000.0,0) +
        ":Y:" + String(posY/1000.0,0) +
        ":Z:" + String(posZ/1000.0,0);

        enviarConChecksum(orb);

        timerMsgORB =
        millis() + periodoMsgORB;
    }

    // Heartbeat

    if (millis() >= timerMsgHB) {

        enviarConChecksum("HB");

        timerMsgHB =
        millis() + periodoMsgHB;
        
    }
    
}


void setup() {
  // Inicializar puertos Serial y mySerial y sensores
  Serial.begin(9600);
  dht.begin();
  mySerial.begin(9600);
  // Inicializacion de los pines del sensor de ultrasonido. No hacen falta pero tampoco sobran.
  pinMode(trigPin1, OUTPUT); 
  pinMode(echoPin1, INPUT);
  pinMode(trigPin2, OUTPUT); 
  pinMode(echoPin2, INPUT);

  // Motor del sensor de ultrasonido
  servoMotor.attach(7);
  servoMotor.write(angulo);

  r = R_EARTH + ALTITUDE;
  real_orbital_period =
  2 * PI *
  sqrt(pow(r,3)/(G*M));
  timerMsgHT   = millis();
  timerMsgDIST = millis() + 1000;
  timerMsgORB  = millis() + 2000;
  timerMsgHB   = millis() + 3000;
}

void loop() {
  Recepcion(); // Cambiar por Recepcion 2 despues a ver si funciona
  Transmision();
  
}

