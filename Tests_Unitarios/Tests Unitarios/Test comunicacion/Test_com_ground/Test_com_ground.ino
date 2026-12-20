#include <SoftwareSerial.h>

SoftwareSerial mySerial(10,11);

void setup() {
    Serial.begin(9600);
    mySerial.begin(9600);
}

void loop() {

    if(mySerial.available()) {

        String dato = mySerial.readStringUntil('\n');

        Serial.println(dato);
    }
}