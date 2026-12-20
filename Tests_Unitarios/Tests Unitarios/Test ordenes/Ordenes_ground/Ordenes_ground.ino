#include <SoftwareSerial.h>

SoftwareSerial mySerial(10,11);

void setup() {
    Serial.begin(9600);
    mySerial.begin(9600);
}

void loop() {

    if(Serial.available()) {

        String orden = Serial.readStringUntil('\n');

        mySerial.println(orden);
    }

    if(mySerial.available()) {

        String respuesta = mySerial.readStringUntil('\n');

        Serial.println(respuesta);
    }
}