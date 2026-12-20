// Copyright (c) 2026 Yu Junzhan
// SPDX-License-Identifier: MIT
// Compile-only environment check. No board upload is required.
#ifndef ARDUINO_ARCH_ESP32
#error Select an ESP32 board
#endif
void setup() { Serial.begin(115200); }
void loop() { delay(1000); }
