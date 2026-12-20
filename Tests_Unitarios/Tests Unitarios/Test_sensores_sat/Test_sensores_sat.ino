#include <DHT.h>
#include <Servo.h>
#include <NewPing.h>

// Este codigo esta hecho para que se conecte directamente al ordenador para evitar problemas relacionados con el arduino Tierra

// ------------------- DHT11 -------------------
#define DHTPIN 2
#define DHTTYPE DHT11

DHT dht(DHTPIN, DHTTYPE);

// ------------------- Servo -------------------
Servo servoMotor;

// ------------------- Ultrasonidos -------------------
#define trigPin1 4
#define echoPin1 3

#define trigPin2 5
#define echoPin2 6

#define MAX_DISTANCE 350

NewPing sonar1(trigPin1, echoPin1, MAX_DISTANCE);
NewPing sonar2(trigPin2, echoPin2, MAX_DISTANCE);

// ------------------- Variables -------------------
int modoTest = 0;
unsigned long timer = 0;
int angulo = 0;
bool sentido = true;

// ------------------- Menú -------------------
void mostrarMenu() {

  Serial.println();
  Serial.println("===== MENU DE TEST =====");
  Serial.println("1 -> DHT11");
  Serial.println("2 -> Ultrasonidos");
  Serial.println("3 -> Servo");
  Serial.println("4 -> Telemetria completa");
  Serial.println("========================");
}

// ------------------- Test DHT -------------------
void testDHT() {

  if (millis() - timer >= 1000) {

    timer = millis();

    float t = dht.readTemperature();
    float h = dht.readHumidity();

    if (isnan(t) || isnan(h)) {
      Serial.println("ERROR DHT11");
    }
    else {
      Serial.print("Temperatura: ");
      Serial.print(t);

      Serial.print(" °C   Humedad: ");
      Serial.print(h);

      Serial.println(" %");
    }
  }
}

// ------------------- Test Distancia -------------------
void testDistancia() {

  if (millis() - timer >= 500) {

    timer = millis();

    int d1 = sonar1.ping_cm();
    int d2 = sonar2.ping_cm();

    Serial.print("Sensor1: ");
    Serial.print(d1);

    Serial.print(" cm   Sensor2: ");
    Serial.print(d2);

    Serial.println(" cm");
  }
}

// ------------------- Test Servo -------------------
void testServo() {

  if (millis() - timer >= 300) {

    timer = millis();

    servoMotor.write(angulo);

    Serial.print("Angulo: ");
    Serial.println(angulo);

    if (sentido) {
      angulo += 15;

      if (angulo >= 180) {
        angulo = 180;
        sentido = false;
      }
    }
    else {

      angulo -= 15;

      if (angulo <= 0) {
        angulo = 0;
        sentido = true;
      }
    }
  }
}

// ------------------- Test Completo -------------------
void testCompleto() {

  if (millis() - timer >= 1000) {

    timer = millis();

    float t = dht.readTemperature();
    float h = dht.readHumidity();

    int d1 = sonar1.ping_cm();
    int d2 = sonar2.ping_cm();

    Serial.print("1:T:");

    if (isnan(t))
      Serial.print("ERR");
    else
      Serial.print(t);

    Serial.print(":H:");

    if (isnan(h))
      Serial.print("ERR");
    else
      Serial.print(h);

    Serial.print(":D1:");
    Serial.print(d1);

    Serial.print(":D2:");
    Serial.print(d2);

    Serial.print(":A:");
    Serial.println(angulo);

    servoMotor.write(angulo);

    angulo += 15;

    if (angulo > 180)
      angulo = 0;
  }
}

// ------------------- Setup -------------------
void setup() {

  Serial.begin(9600);

  dht.begin();

  servoMotor.attach(7);

  servoMotor.write(0);

  mostrarMenu();
}

// ------------------- Loop -------------------
void loop() {

  if (Serial.available()) {

    char opcion = Serial.read();

    switch (opcion) {

      case '1':
        modoTest = 1;
        timer = 0;
        Serial.println("TEST DHT11");
        break;

      case '2':
        modoTest = 2;
        timer = 0;
        Serial.println("TEST ULTRASONIDOS");
        break;

      case '3':
        modoTest = 3;
        timer = 0;
        Serial.println("TEST SERVO");
        break;

      case '4':
        modoTest = 4;
        timer = 0;
        Serial.println("TEST TELEMETRIA");
        break;
    }
  }

  switch (modoTest) {

    case 1:
      testDHT();
      break;

    case 2:
      testDistancia();
      break;

    case 3:
      testServo();
      break;

    case 4:
      testCompleto();
      break;
  }
}
