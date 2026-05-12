/*
 * ============================================================
 *  SMART GYM - Leitor RFID
 *  Le cartoes MIFARE 13.56MHz e envia o UID via Serial.
 *  Compativel com Arduino UNO/Nano/Mega + Modulo MFRC522.
 * ============================================================
 *
 *  Hardware: Arduino UNO + Modulo MFRC522
 *
 *  CONEXOES (MFRC522  ->  Arduino UNO):
 *    SDA (SS) -> Pino 10
 *    SCK      -> Pino 13
 *    MOSI     -> Pino 11
 *    MISO     -> Pino 12
 *    IRQ      -> (nao conecta)
 *    GND      -> GND
 *    RST      -> Pino 9
 *    3.3V     -> 3.3V    ⚠️ NUNCA conecte em 5V! O modulo queima.
 *
 *  PROTOCOLO SERIAL:
 *    - Baud: 9600
 *    - Formato do UID enviado: "XX:XX:XX:XX\n" (ex: F9:39:53:73)
 *    - Mensagem inicial: "Smart Gym - Aproxime seu cartao..."
 *
 *  BIBLIOTECA NECESSARIA:
 *    MFRC522 (de Miguel Balboa) - instale via Library Manager
 * ============================================================
 */

#include <SPI.h>
#include <MFRC522.h>

// === CONFIGURACAO DE PINOS ===
#define SS_PIN   10    // SDA do MFRC522
#define RST_PIN  9     // RST do MFRC522
#define LED_PIN  13    // LED embutido do Arduino (pisca quando le cartao)

// Tempo (ms) que o LED fica aceso ao detectar cartao
#define LED_BLINK_MS 200

// Delay apos uma leitura bem sucedida (evita leituras duplicadas)
#define DEBOUNCE_MS  1000

MFRC522 rfid(SS_PIN, RST_PIN);

void setup() {
  Serial.begin(9600);
  SPI.begin();
  rfid.PCD_Init();

  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  // Aguarda Serial inicializar (importante para placas com chip CH340/CH341)
  delay(100);

  Serial.println("Smart Gym - Aproxime seu cartao...");
}

void loop() {
  // Verifica se ha um novo cartao presente
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
    return;
  }

  // === Monta a string do UID no formato "XX:XX:XX:XX" ===
  // O UID tem normalmente 4 bytes (cartoes MIFARE Classic 1K).
  // Se for cartao de 7 bytes, esse codigo so envia os 4 primeiros.
  String strID = "";
  for (byte i = 0; i < 4; i++) {
    if (rfid.uid.uidByte[i] < 0x10) strID += "0";
    strID += String(rfid.uid.uidByte[i], HEX);
    if (i != 3) strID += ":";
  }
  strID.toUpperCase();

  // === Envia o UID via Serial para o Python ===
  Serial.println(strID);

  // === Feedback visual: pisca o LED embutido ===
  digitalWrite(LED_PIN, HIGH);
  delay(LED_BLINK_MS);
  digitalWrite(LED_PIN, LOW);

  // Finaliza comunicacao com o cartao
  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();

  // Aguarda antes de aceitar nova leitura (evita spam)
  delay(DEBOUNCE_MS - LED_BLINK_MS);
}
