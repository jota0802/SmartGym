/*
 * Smart Gym - Simulacao de RFID com Botoes
 * Exercicio: Desenvolvimento de Ombro (Shoulder Press)
 *
 * Usar quando nao tiver modulo RFID disponivel.
 * Cada botao simula a leitura de um cartao diferente.
 *
 * Hardware: Arduino UNO + 2 Push Buttons
 * Conexoes:
 *   Botao 1 -> Pino 7 e GND (simula Lucca)
 *   Botao 2 -> Pino 6 e GND (simula Ruan)
 *   (usando pull-up interno, sem resistor externo necessario)
 */

#define BTN_LUCCA 7
#define BTN_RUAN 6

void setup() {
  Serial.begin(9600);
  pinMode(BTN_LUCCA, INPUT_PULLUP);
  pinMode(BTN_RUAN, INPUT_PULLUP);
  Serial.println("Smart Gym - Simulador de RFID pronto!");
}

void loop() {
  // Botao 1 - Perfil Lucca
  if (digitalRead(BTN_LUCCA) == LOW) {
    delay(50); // Debounce
    Serial.println("4A B9 3B 1B");
    while (digitalRead(BTN_LUCCA) == LOW);
    delay(200);
  }

  // Botao 2 - Perfil Ruan
  if (digitalRead(BTN_RUAN) == LOW) {
    delay(50); // Debounce
    Serial.println("B3 22 A1 0C");
    while (digitalRead(BTN_RUAN) == LOW);
    delay(200);
  }
}
