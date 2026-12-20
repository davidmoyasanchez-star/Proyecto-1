#include <SoftwareSerial.h>

SoftwareSerial mySerial(10,11);

void setup() {
    Serial.begin(9600);
    mySerial.begin(9600);
}

void loop() {

    if(mySerial.available()) {

        String orden = mySerial.readStringUntil('\n');

        Serial.print("RECIBIDO: ");
        Serial.println(orden);

        mySerial.print("ACK:");
        mySerial.println(orden);
    }
}