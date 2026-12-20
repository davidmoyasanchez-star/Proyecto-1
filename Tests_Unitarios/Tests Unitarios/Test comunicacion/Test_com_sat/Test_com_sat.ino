#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11);

unsigned long timer = 0;
unsigned long contador = 0;

void setup() {
    mySerial.begin(9600);
}

void loop() {

    if (millis() - timer >= 1000) {

        timer = millis();

        mySerial.print("TEST:");
        mySerial.println(contador);

        contador++;
    }
}