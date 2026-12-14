// Morgen-Ansage: ESP32 im Bad-Rahmen
//
// Radar merkt Bewegung -> fragt den Mac ("/bereit") -> spielt die Ansage
// ("/morgen.wav") ueber den MAX98357A und den alten 3-W-Lautsprecher.
// BOOT-Taste auf dem Board: Ansage sofort abspielen (zum Testen, zaehlt nicht).
//
// Verkabelung (ESP32-DevKit, Joy-IT NodeMCU ESP32):
//   Radar WT4101A:  V -> 5V (VIN)   G -> GND   O -> GPIO 27   I -> frei
//   MAX98357A:      VIN -> 5V (VIN) GND -> GND BCLK -> GPIO 26  LRC -> GPIO 25  DIN -> GPIO 22
//                   GAIN, SD frei;  Lautsprecher an + und -
//
// Benoetigt: Boardverwalter "esp32" von Espressif (Version 3 oder neuer). Keine Bibliotheken.

#include <WiFi.h>
#include <HTTPClient.h>
#include <ESPmDNS.h>
#include <ESP_I2S.h>

// ===================== HIER ANPASSEN =====================
const char* WLAN_NAME     = "MEIN-WLAN";
const char* WLAN_PASSWORT = "MEIN-PASSWORT";
// Name des Macs (Systemeinstellungen -> Allgemein -> Freigaben -> "Lokaler Hostname")
// oder seine IP-Adresse, z. B. "192.168.178.20"
const char* HUB           = "Renes-Mac-mini.local";
const int   HUB_PORT      = 8765;
const float LAUTSTAERKE   = 0.6;   // 0.0 ... 1.0
// =========================================================

const int PIN_RADAR = 27;
const int PIN_BCLK  = 26;
const int PIN_LRC   = 25;
const int PIN_DIN   = 22;
const int PIN_BOOT  = 0;   // BOOT-Taste auf dem Board
const int PIN_LED   = 2;   // blaue LED auf dem Board

I2SClass i2s;
IPAddress hubIp;
bool radarVorher = false;
unsigned long letzteFrage = 0;

void wlanVerbinden() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.printf("WLAN: verbinde mit %s ", WLAN_NAME);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WLAN_NAME, WLAN_PASSWORT);
  for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print(".");
  }
  Serial.println(WiFi.status() == WL_CONNECTED ? " ok, IP " + WiFi.localIP().toString()
                                                : " FEHLER (Name/Passwort?)");
  if (WiFi.status() == WL_CONNECTED) MDNS.begin("bad-rahmen");
}

// Mac-Adresse herausfinden (Name.local per mDNS oder direkt IP)
bool hubFinden() {
  if (hubIp.fromString(HUB)) return true;
  String name = HUB;
  if (name.endsWith(".local")) name = name.substring(0, name.length() - 6);
  hubIp = MDNS.queryHost(name.c_str(), 3000);
  if (hubIp == IPAddress()) {
    Serial.printf("Mac \"%s\" nicht gefunden. Laeuft er? Sonst IP-Adresse eintragen.\n", HUB);
    return false;
  }
  return true;
}

String adresse(const char* pfad) {
  return "http://" + hubIp.toString() + ":" + String(HUB_PORT) + pfad;
}

bool lesen(WiFiClient* s, uint8_t* ziel, size_t n, HTTPClient& http) {
  size_t da = 0;
  unsigned long frist = millis() + 8000;
  while (da < n && millis() < frist) {
    int v = s->available();
    if (v > 0) {
      da += s->read(ziel + da, min((size_t)v, n - da));
      frist = millis() + 8000;
    } else if (!http.connected()) {
      break;
    } else {
      delay(2);
    }
  }
  return da == n;
}

uint32_t le32(const uint8_t* b) { return b[0] | b[1] << 8 | b[2] << 16 | (uint32_t)b[3] << 24; }
uint16_t le16(const uint8_t* b) { return b[0] | b[1] << 8; }

// WAV-Datei vom Mac holen und abspielen (16 Bit, mono oder stereo)
bool spielen(const char* pfad) {
  HTTPClient http;
  http.begin(adresse(pfad));
  http.setTimeout(10000);
  int code = http.GET();
  if (code != 200) {
    Serial.printf("Abspielen: Mac antwortet %d\n", code);
    http.end();
    return false;
  }
  WiFiClient* s = http.getStreamPtr();
  uint8_t kopf[12], teil[8], fmt[16];
  uint32_t rate = 22050, daten = 0;
  uint16_t kanaele = 1, bits = 16;
  if (!lesen(s, kopf, 12, http) || memcmp(kopf, "RIFF", 4) || memcmp(kopf + 8, "WAVE", 4)) {
    Serial.println("Abspielen: keine WAV-Datei");
    http.end();
    return false;
  }
  while (lesen(s, teil, 8, http)) {  // Abschnitte bis "data" lesen
    uint32_t groesse = le32(teil + 4);
    if (!memcmp(teil, "fmt ", 4)) {
      lesen(s, fmt, 16, http);
      kanaele = le16(fmt + 2);
      rate = le32(fmt + 4);
      bits = le16(fmt + 14);
      for (uint32_t i = 16; i < groesse; i++) { uint8_t x; lesen(s, &x, 1, http); }
    } else if (!memcmp(teil, "data", 4)) {
      daten = groesse;
      break;
    } else {
      for (uint32_t i = 0; i < groesse; i++) { uint8_t x; lesen(s, &x, 1, http); }
    }
  }
  if (bits != 16 || daten == 0) {
    Serial.println("Abspielen: Format nicht unterstuetzt (nur 16 Bit)");
    http.end();
    return false;
  }
  Serial.printf("Spiele %u Bytes, %u Hz, %u Kanal/Kanaele\n", daten, rate, kanaele);

  i2s.setPins(PIN_BCLK, PIN_LRC, PIN_DIN);
  if (!i2s.begin(I2S_MODE_STD, rate, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO)) {
    Serial.println("I2S startet nicht");
    http.end();
    return false;
  }
  digitalWrite(PIN_LED, HIGH);
  const size_t BLOCK = 512;                 // Samples pro Durchgang
  static int16_t ein[BLOCK * 2], aus[BLOCK * 2];
  int faktor = (int)(LAUTSTAERKE * 256);
  while (daten > 0) {
    size_t bytes = min((uint32_t)(BLOCK * 2 * kanaele), daten);
    bytes -= bytes % (2 * kanaele);
    if (bytes == 0 || !lesen(s, (uint8_t*)ein, bytes, http)) break;
    daten -= bytes;
    size_t samples = bytes / 2 / kanaele;
    for (size_t i = 0; i < samples; i++) {  // auf beide Kanaele, mit Lautstaerke
      int16_t l = ein[i * kanaele], r = ein[i * kanaele + kanaele - 1];
      aus[2 * i]     = (int32_t)l * faktor / 256;
      aus[2 * i + 1] = (int32_t)r * faktor / 256;
    }
    i2s.write((uint8_t*)aus, samples * 4);
  }
  memset(aus, 0, sizeof(aus));              // kurz Stille, damit es nicht knackt
  i2s.write((uint8_t*)aus, sizeof(aus));
  delay(50);
  i2s.end();
  digitalWrite(PIN_LED, LOW);
  http.end();
  Serial.println("Fertig.");
  return true;
}

bool fragen(const char* pfad, String& antwort) {
  HTTPClient http;
  http.begin(adresse(pfad));
  http.setTimeout(5000);
  int code = http.GET();
  antwort = code == 200 ? http.getString() : "";
  http.end();
  if (code != 200) Serial.printf("Mac nicht erreichbar (%d)\n", code);
  return code == 200;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RADAR, INPUT_PULLDOWN);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  Serial.println("\nMorgen-Ansage startet.");
  wlanVerbinden();
  // Radar meldet nach dem Einschalten ca. 3 s "Bewegung" (Selbsttest)
  while (millis() < 6000) delay(100);
  radarVorher = digitalRead(PIN_RADAR);
  Serial.println("Bereit. Warte auf Bewegung ...");
}

void loop() {
  wlanVerbinden();
  bool radar = digitalRead(PIN_RADAR);
  digitalWrite(PIN_LED, radar);  // LED zeigt den Radar an (gut zum Einstellen)

  if (radar && !radarVorher && millis() - letzteFrage > 20000) {
    letzteFrage = millis();
    Serial.println("Bewegung!");
    String antwort;
    if (hubFinden() && fragen("/bereit", antwort)) {
      Serial.println("Mac sagt: " + antwort);
      if (antwort == "ja") spielen("/morgen.wav");
    }
  }
  radarVorher = radar;

  if (digitalRead(PIN_BOOT) == LOW) {  // Test-Taste
    Serial.println("Test-Taste: spiele Ansage");
    if (hubFinden()) spielen("/ansage.wav");
    while (digitalRead(PIN_BOOT) == LOW) delay(10);
  }
  delay(50);
}
