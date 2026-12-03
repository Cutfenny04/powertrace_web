/*
  POWERTRACE - Firmware Arduino Uno untuk WEBSITE (Kelompok 9)
  ------------------------------------------------------------
  Setiap kali PZEM-004T menghasilkan pembacaan BARU, Arduino langsung mengirim
  1 baris JSON ke laptop. Jadi 1 titik di grafik website = 1 hasil baca sensor.

  Cara kerja:
  - Arduino mengecek PZEM setiap 200 ms (batas tercepat library PZEM004Tv30).
  - PZEM sendiri memperbarui hasil ukurnya kira-kira tiap 1 detik, jadi sebagian
    besar pengecekan mendapat angka yang sama. Angka yang sama TIDAK dikirim ulang.
  - Begitu angkanya berubah (= hasil ukur baru dari PZEM), langsung dikirim,
    lengkap dengan nomor baca "n" dan waktu Arduino "ms".
  - Kalau 3 detik tidak ada angka baru (beban sangat stabil), tetap dikirim
    sekali supaya website tahu alat masih hidup ("ulang":1).

  Contoh baris: {"n":152,"ms":183420,"v":221.3,"i":0.181,"p":40.8,"e":0.077,"f":50.0,"pf":0.99}

  Persiapan folder (sama seperti sebelumnya):
    folder powertrace_arduino/ berisi powertrace_arduino.ino + PZEM004Tv30.h + PZEM004Tv30.cpp
  Library dari Library Manager: "LiquidCrystal I2C" by Frank de Brabander

  Wiring (sisi tegangan rendah SAJA):
    PZEM 5V  -> 5V      LCD VCC -> 5V
    PZEM GND -> GND     LCD GND -> GND
    PZEM TX  -> D10     LCD SDA -> A4
    PZEM RX  -> D11     LCD SCL -> A5
*/

#include "PZEM004Tv30.h"
#include <SoftwareSerial.h>
#include <Wire.h>
#include "LiquidCrystal_I2C.h"

#define PZEM_RX_PIN 10
#define PZEM_TX_PIN 11
#define CEK_MS 200              // cek PZEM tiap 200 ms
#define DETAK_MS 3000           // kirim ulang bila 3 dtk tanpa angka baru
#define STATUS_TIMEOUT_MS 6000  // status dari laptop dianggap basi setelah 6 dtk

SoftwareSerial pzemSerial(PZEM_RX_PIN, PZEM_TX_PIN);
PZEM004Tv30 pzem(pzemSerial);
LiquidCrystal_I2C lcd(0x27, 16, 2);

unsigned long tCek = 0, tKirim = 0, lastStatus = 0, nomorBaca = 0;
float vL = NAN, iL = NAN, pL = NAN, eL = NAN, pfL = NAN;
char status[17] = "MENUNGGU LAPTOP";

void printNum(const char* key, float v, int dec, bool comma = true) {
  Serial.print('"'); Serial.print(key); Serial.print("\":");
  if (isnan(v)) Serial.print("null"); else Serial.print(v, dec);
  if (comma) Serial.print(',');
}

void lcdLine(uint8_t row, const char* text) {
  char buf[17];
  snprintf(buf, sizeof(buf), "%-16s", text);
  lcd.setCursor(0, row);
  lcd.print(buf);
}

void handleCommand() {
  while (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "RESET") {
      bool ok = pzem.resetEnergy();
      Serial.print(F("{\"info\":\"reset_energy\",\"ok\":"));
      Serial.print(ok ? F("true") : F("false"));
      Serial.println('}');
    } else if (cmd.startsWith("S:")) {
      cmd.substring(2).toCharArray(status, sizeof(status));
      lastStatus = millis();
      lcdLine(1, status);
    }
  }
}

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(30);
  lcd.init();
  lcd.backlight();
  lcdLine(0, "POWERTRACE");
  lcdLine(1, "Menyiapkan...");
  Serial.println(F("{\"info\":\"POWERTRACE ready\"}"));
}

void loop() {
  handleCommand();

  unsigned long now = millis();
  if (now - tCek < CEK_MS) return;
  tCek = now;

  float v = pzem.voltage(), i = pzem.current(), p = pzem.power();
  float e = pzem.energy(), f = pzem.frequency(), pf = pzem.pf();

  if (isnan(v)) {
    if (now - tKirim >= 1000) {           // jangan banjiri serial saat PZEM tidak menjawab
      Serial.println(F("{\"error\":\"pzem_no_response\"}"));
      lcdLine(0, "PZEM tdk respon");
      lcdLine(1, "Cek AC & kabel");
      tKirim = now;
    }
    return;
  }

  bool baru = (v != vL) || (i != iL) || (p != pL) || (e != eL) || (pf != pfL);
  bool detak = (now - tKirim >= DETAK_MS);
  if (!baru && !detak) return;            // angka sama dengan sebelumnya: bukan hasil baca baru

  vL = v; iL = i; pL = p; eL = e; pfL = pf;
  tKirim = now;
  nomorBaca++;

  Serial.print('{');
  Serial.print(F("\"n\":")); Serial.print(nomorBaca); Serial.print(',');
  Serial.print(F("\"ms\":")); Serial.print(now); Serial.print(',');
  if (!baru) Serial.print(F("\"ulang\":1,"));
  printNum("v", v, 1);
  printNum("i", i, 3);
  printNum("p", p, 1);
  printNum("e", e, 3);
  printNum("f", f, 1);
  printNum("pf", pf, 2, false);
  Serial.println('}');

  char line[17], pw[8];
  dtostrf(p, 6, 1, pw);
  snprintf(line, sizeof(line), "P:%sW %3dV", pw, (int)(v + 0.5));
  lcdLine(0, line);
  if (lastStatus == 0 || now - lastStatus > STATUS_TIMEOUT_MS) lcdLine(1, "Laptop: -");
  else lcdLine(1, status);
}
