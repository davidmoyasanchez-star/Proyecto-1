#include <AccelStepper.h>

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

// Angulo solicitado
int angulo = 0;

// Velocidad y aceleracion
float velocidadStepper = 500;
float aceleracionStepper = 300;


// CONTROL MOTOR PASO A PASO

void moverStepper(int nuevoAngulo) {

  // Convertir el angulo absoluto a pasos
  long posicionObjetivo =
    ((long)nuevoAngulo * PASOS_POR_VUELTA + 180) / 360;

  // Establecer la nueva posicion objetivo
  motorDistancia.moveTo(posicionObjetivo);
}

// COMPROBAR NUMERO

bool esNumero(String str) {

  if (str.length() == 0) return false;

  for (unsigned int i = 0; i < str.length(); i++) {

    if (!isDigit(str.charAt(i))) {
      return false;
    }
  }

  return true;
}

// SETUP

void setup() {

  Serial.begin(9600);

  // MOTOR PASO A PASO

  motorDistancia.setMaxSpeed(velocidadStepper);

  motorDistancia.setAcceleration(aceleracionStepper);

  // Posicion inicial de referencia
  motorDistancia.setCurrentPosition(0);

  Serial.println("Test motor stepper listo. Envia 2:angulo (ej. 2:90)");
}


// LOOP

void loop() {

  // Actualizar motor paso a paso
  motorDistancia.run();

  if (Serial.available() > 0) {

    String orden = Serial.readStringUntil('\n');

    orden.trim();

    Serial.print("RECIBIDO=");
    Serial.println(orden);

    int separador = orden.indexOf(':');

    if (separador == -1) {
      Serial.println("FORMATO:" + orden);
      return;
    }

    String comando = orden.substring(0, separador);
    String valor = orden.substring(separador + 1);

    // PROTOCOLO 2: MOTOR PASO A PASO
    if (comando == "2") {

      if (esNumero(valor)) {

        int nuevoAngulo = valor.toInt();

        if (nuevoAngulo >= 0 && nuevoAngulo <= 180) {

          angulo = nuevoAngulo;

          moverStepper(angulo);

          String msg = "Servo:" + String(angulo);

          Serial.println(msg);
        }

        else {

          Serial.println("Angulo fuera de rango");
        }
      }

      else {

        Serial.println("Angulo invalido");
      }
    }

    else {

      Serial.println("Valor invalido");
    }
  }

  // Volver a atender el motor
  motorDistancia.run();
}
