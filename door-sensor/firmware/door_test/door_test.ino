#define DOOR_PIN 3
#define LED_PIN  8   // onboard blue LED (on when the pin is LOW)

int lastState = -1;
unsigned long lastBeat = 0;

void setup() {
  Serial.begin(115200);
  pinMode(DOOR_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  delay(1000);
  Serial.println("Door sensor test started");
}

void loop() {
  int state = digitalRead(DOOR_PIN);   // LOW = magnet near (closed)
  if (state != lastState) {
    lastState = state;
    if (state == LOW) {
      Serial.println("Door CLOSED");
      digitalWrite(LED_PIN, HIGH);     // LED off
    } else {
      Serial.println("Door OPEN");
      digitalWrite(LED_PIN, LOW);      // LED on
    }
  }
  if (millis() - lastBeat > 3000) {
    lastBeat = millis();
    Serial.print("Current state: ");
    Serial.println(state == LOW ? "CLOSED" : "OPEN");
  }
  delay(50);
}
