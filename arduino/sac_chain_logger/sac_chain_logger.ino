/*
  SAC chain logger: Arduino Uno, 6-node RC dendrite (five 27 kOhm links)

  Wiring (see docs/chain/breadboard.png)
    Node 1 (soma end) -> A0
    Node 2            -> A1
    Node 3            -> A2
    Node 4            -> A3
    Node 5            -> A4
    Node 6 (tip end)  -> A5
    Uno 5V  -> 5 V rail (LDRs + REST divider)
    Uno GND -> GND rail (bottom of the 220 Ohm only)

  Output (Serial, 250000 baud): one line per sample
    t_ms,n1_mV,n2_mV,n3_mV,n4_mV,n5_mV,n6_mV
  Lines that start with '#' are comments (header, status, help).

  Commands (type in the Serial Monitor, then Enter):
    g        start streaming          s   stop streaming
    r<hz>    sample rate, 10..400 Hz (default 200), e.g. r100
    p        toggle Serial Plotter mode (labels N1..N6, no time column)
    z        2 s dark check: mean and spread of each node (keep the LDRs dark)
    v        measure the real 5 V supply and use it for mV conversion
    ?        help
*/

#include <Arduino.h>

const uint8_t NCH = 6;
const uint8_t PINS[NCH] = {A0, A1, A2, A3, A4, A5};
const uint8_t NAVG = 2;            // averaged readings per channel (after one throw-away read)

unsigned long periodUs = 5000;     // 200 Hz
unsigned long nextUs = 0;
unsigned long t0Ms = 0;
bool running = true;
bool plotMode = false;
long vccMv = 5000;                 // measured supply, used to convert counts to mV

char cmd[16];
uint8_t cmdLen = 0;

// Measure Vcc against the internal 1.1 V band-gap (ATmega328P).
long readVcc() {
  ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delay(3);
  for (uint8_t k = 0; k < 4; k++) {          // discard first conversions, average the rest
    ADCSRA |= _BV(ADSC);
    while (bit_is_set(ADCSRA, ADSC)) {}
  }
  long acc = 0;
  for (uint8_t k = 0; k < 8; k++) {
    ADCSRA |= _BV(ADSC);
    while (bit_is_set(ADCSRA, ADSC)) {}
    uint8_t lo = ADCL;
    uint8_t hi = ADCH;
    acc += ((long)hi << 8) | lo;
  }
  long raw = acc / 8;
  if (raw <= 0) return 5000;
  return 1125300L / raw;                     // 1.1 V * 1023 * 1000; band-gap is +/-10 %, see README
}

// The nodes have high source resistance (about 50 kOhm), so take one throw-away
// read after switching the ADC input, then average NAVG reads.
long readMv(uint8_t ch) {
  analogRead(PINS[ch]);
  long s = 0;
  for (uint8_t k = 0; k < NAVG; k++) s += analogRead(PINS[ch]);
  return (s * vccMv) / (1023L * NAVG);
}

void printHelp() {
  Serial.println(F("# commands: g start | s stop | r<hz> rate | p plotter mode | z dark check | v supply | ? help"));
}

void printHeader() {
  Serial.print(F("# SAC chain logger v1  rate_hz="));
  Serial.print(1000000UL / periodUs);
  Serial.print(F("  vcc_mV="));
  Serial.println(vccMv);
  if (!plotMode) Serial.println(F("t_ms,n1_mV,n2_mV,n3_mV,n4_mV,n5_mV,n6_mV"));
}

void darkCheck() {
  const uint16_t N = 200;                    // 2 s at 100 Hz
  long sum[NCH] = {0};
  long mn[NCH], mx[NCH];
  for (uint8_t c = 0; c < NCH; c++) { mn[c] = 100000; mx[c] = -1; }
  Serial.println(F("# dark check: keep all LDRs dark for 2 s ..."));
  for (uint16_t i = 0; i < N; i++) {
    for (uint8_t c = 0; c < NCH; c++) {
      long v = readMv(c);
      sum[c] += v;
      if (v < mn[c]) mn[c] = v;
      if (v > mx[c]) mx[c] = v;
    }
    delay(10);
  }
  for (uint8_t c = 0; c < NCH; c++) {
    long m = sum[c] / N;
    Serial.print(F("# N")); Serial.print(c + 1);
    Serial.print(F(" mean_mV=")); Serial.print(m);
    Serial.print(F(" range_mV=")); Serial.print(mx[c] - mn[c]);
    if (m < 1500 || m > 3500) Serial.print(F("  <-- CHECK WIRING (expect about 2300-2700 mV in the dark)"));
    Serial.println();
  }
  Serial.println(F("# REST rail should read about 900 mV on the multimeter."));
}

void handleCommand(const char *c) {
  switch (c[0]) {
    case 'g': running = true; t0Ms = millis(); printHeader(); nextUs = micros(); break;
    case 's': running = false; Serial.println(F("# stopped")); break;
    case 'r': {
      long hz = atol(c + 1);
      if (hz < 10) hz = 10;
      if (hz > 400) hz = 400;
      periodUs = 1000000UL / hz;
      Serial.print(F("# rate_hz=")); Serial.println(hz);
      nextUs = micros();
      break;
    }
    case 'p': plotMode = !plotMode; printHeader(); break;
    case 'z': { bool was = running; running = false; darkCheck(); running = was; nextUs = micros(); break; }
    case 'v': vccMv = readVcc(); Serial.print(F("# vcc_mV=")); Serial.println(vccMv); break;
    case '?': printHelp(); break;
    default: break;
  }
}

void pollSerial() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') {
      if (cmdLen) { cmd[cmdLen] = 0; handleCommand(cmd); cmdLen = 0; }
    } else if (cmdLen < sizeof(cmd) - 1) {
      cmd[cmdLen++] = ch;
    }
  }
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(250000);
  vccMv = readVcc();
  for (uint8_t c = 0; c < NCH; c++) analogRead(PINS[c]);   // wake the ADC mux
  delay(200);
  printHelp();
  t0Ms = millis();
  printHeader();
  nextUs = micros();
}

void loop() {
  pollSerial();
  if (!running) { digitalWrite(LED_BUILTIN, LOW); return; }
  unsigned long now = micros();
  if ((long)(now - nextUs) < 0) return;
  nextUs += periodUs;
  if ((long)(now - nextUs) > (long)(4 * periodUs)) nextUs = now + periodUs;  // fell behind: resync

  long v[NCH];
  unsigned long t = millis() - t0Ms;
  for (uint8_t c = 0; c < NCH; c++) v[c] = readMv(c);

  if (plotMode) {
    for (uint8_t c = 0; c < NCH; c++) {
      Serial.print('N'); Serial.print(c + 1); Serial.print(':'); Serial.print(v[c]);
      Serial.print(c < NCH - 1 ? ',' : '\n');
    }
  } else {
    Serial.print(t);
    for (uint8_t c = 0; c < NCH; c++) { Serial.print(','); Serial.print(v[c]); }
    Serial.print('\n');
  }
  digitalWrite(LED_BUILTIN, (t / 250) & 1);  // blink while logging
}
