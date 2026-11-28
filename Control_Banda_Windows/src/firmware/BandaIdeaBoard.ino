#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

// IdeaBoard CRCibernetica, puente H integrado. Confirmar conector antes de cargar.
constexpr int MOTOR = 1;       // 1 o 2, segun el conector fisico
constexpr bool INVERTIR = true; // true si D mueve la banda hacia la izquierda
constexpr int PWM_MARCHA = 255; // velocidad del modo estaciones, 0..255
constexpr uint32_t WATCHDOG_MS = 200;
static_assert(MOTOR == 1 || MOTOR == 2, "Motor debe ser 1 o 2");
constexpr int A = MOTOR == 1 ? 12 : 13;
constexpr int B = MOTOR == 1 ? 14 : 15;
int aplicado = 0, ultimoSentido = 0;
uint32_t ultimo = 0, tParada = 0;
enum Modo { SIN_SESION, AUTO, PWM }; 
Modo modo = SIN_SESION;
bool armado = false;
char linea[64]; size_t n = 0; bool overflow = false;

void parar() {
  analogWrite(A, 0); analogWrite(B, 0);
  if (aplicado != 0) { ultimoSentido = aplicado > 0 ? 1 : -1; tParada = millis(); }
  aplicado = 0;
}
void aplicar(int duty) {
  if (!duty) { parar(); return; }
  if (duty == aplicado) return;
  int sentido = duty > 0 ? 1 : -1;
  if (aplicado && ((aplicado > 0) != (duty > 0))) parar();
  if (!aplicado && ultimoSentido && ultimoSentido != sentido) {
    uint32_t dt = millis() - tParada;
    if (dt < 25) delay(25 - dt); // pausa electrica antes de invertir
  }
  int fisico = INVERTIR ? -duty : duty;
  if (fisico > 0) { analogWrite(B, 0); analogWrite(A, fisico); }
  else { analogWrite(A, 0); analogWrite(B, -fisico); }
  aplicado = duty;
}
void fallo() { parar(); armado = false; }
void watchdog() {
  if (armado && (modo == PWM || aplicado != 0) && uint32_t(millis() - ultimo) >= WATCHDOG_MS) fallo();
}
void comandoSimple(char c) {
  if (c == 'S') {
    parar();
    // S permite volver a armar el modo automatico; en PWM requiere HELLO.
    armado = (modo == AUTO); ultimo = millis();
    if (modo == AUTO) Serial.println("OK,S");
    return;
  }
  if (modo != AUTO || !armado) { fallo(); Serial.println("ERR,ARM"); return; }
  aplicar(c == 'D' ? PWM_MARCHA : -PWM_MARCHA); ultimo = millis();
  Serial.printf("OK,%c\n", c);
}
void procesarLinea() {
  if (!strcmp(linea, "AUTO")) {
    parar(); modo = AUTO; armado = true; ultimo = millis(); Serial.println("BANDA_AUTO_V1"); return;
  }
  if (!strcmp(linea, "HELLO")) {
    parar(); modo = PWM; armado = true; ultimo = millis(); Serial.println("BANDA_PWM_V1"); return;
  }
  if (!strcmp(linea, "S")) { comandoSimple('S'); return; }
  if (modo != PWM || strncmp(linea,"P,",2)) { fallo(); return; }
  char *end; long seq = strtol(linea+2,&end,10);
  if (end == linea+2 || *end != ',' || seq < 1) { fallo(); return; }
  char *p = end+1; long d = strtol(p,&end,10);
  if (end == p || *end || d < -255 || d > 255 || (!armado && d != 0)) { fallo(); return; }
  aplicar((int)d); ultimo = millis();
  Serial.printf("ACK,%ld,%ld,%lu\n",seq,d,(unsigned long)micros());
}
void setup() {
  pinMode(A,OUTPUT); pinMode(B,OUTPUT); digitalWrite(A,LOW); digitalWrite(B,LOW);
  // Inicializa PWM de 8 bits (compatible con Arduino-ESP32 2.x/3.x).
  analogWrite(A,0); analogWrite(B,0); parar();
  Serial.begin(115200);
}
void loop() {
  watchdog();
  for (int i=0; i<64 && Serial.available(); ++i) {
    watchdog(); char c = Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      if (!overflow && n) { linea[n]='\0'; procesarLinea(); }
      n=0; overflow=false; continue;
    }
    if (!n && !overflow && (c=='D'||c=='I'||c=='S')) { comandoSimple(c); continue; }
    if (!overflow && n < sizeof(linea)-1) linea[n++]=c;
    else { overflow=true; fallo(); }
  }
  delay(1);
}
