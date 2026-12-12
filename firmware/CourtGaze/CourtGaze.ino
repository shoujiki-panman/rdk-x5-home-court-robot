// Optional stationary K151, M5StackChan 1.1.1. Never use on a walking base.
#include <Arduino.h>
#include <M5StackChan.h>

bool armed = false;
int target = 0;
uint32_t heartbeat = 0;
char pending = 0;
bool badLine = false;

void paint(int side) {
    auto& lcd = M5StackChan.Display();
    int x = lcd.width()/2, y = lcd.height()/2;
    lcd.fillScreen(TFT_BLACK);
    for (int s : {-1,1}) {
        lcd.fillCircle(x+s*58, y-13, 28, TFT_WHITE);
        lcd.fillCircle(x+s*58+side*11, y-13, 15, TFT_BLACK);
        lcd.fillCircle(x+s*58+side*11+4, y-18, 4, TFT_WHITE);
    }
    lcd.drawLine(x-17,y+27,x,y+33,TFT_WHITE);
    lcd.drawLine(x,y+33,x+17,y+27,TFT_WHITE);
    lcd.fillCircle(12,12,5,armed ? TFT_GREEN : TFT_YELLOW);
}

void disarm() {
    armed = false;
    M5StackChan.Motion.stop();
    M5StackChan.Motion.setTorqueEnabled(false);
    target = 0;
    paint(0);
}

void setup() {
    M5StackChan.begin();
    Serial.begin(115200);
    disarm();
}

void loop() {
    M5StackChan.update();
    uint32_t now = millis();
    if (M5StackChan.TouchSensor.wasPressed()) {
        if (armed) disarm();
        else {
            armed = true;
            heartbeat = now;
            M5StackChan.Motion.setTorqueEnabled(true);
            M5StackChan.Motion.moveX(0,180);
            paint(0);
        }
    }
    if (armed && uint32_t(now-heartbeat)>1200) disarm();
    while (Serial.available()) {
        char c = Serial.read();
        if (c == '\r') continue;
        if (c != '\n') {
            if (pending || (c != 'L' && c != 'R' && c != 'C')) badLine = true;
            pending = c;
            continue;
        }
        if (armed && pending && !badLine) {
            heartbeat = now;
            int side = pending=='L' ? -1 : pending=='R' ? 1 : 0;
            if (side != target) {
                target = side;
                // Units are tenths of degrees. Positive on this BSP turns left.
                M5StackChan.Motion.moveX(-side*160,180);
                paint(side);
            }
        }
        pending = 0;
        badLine = false;
    }
    delay(5);
}
