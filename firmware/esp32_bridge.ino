#include <BLEDevice.h>
#include <BLEAdvertising.h>

#define BLE_BROADCAST_CHANNEL 5

BLEAdvertising *pybricksAdvertising = NULL;

int8_t lx = 0, ly = 0, rx = 0, ry = 0;
uint16_t button_mask = 0;
int16_t p_int = 0, y_int = 0, r_int = 0;
uint8_t gear_idx = 0;

void setupBLEBroadcast() {
  BLEDevice::init("JoyCon-Bridge");
  pybricksAdvertising = BLEDevice::getAdvertising();
  pybricksAdvertising->setMinInterval(32); 
  pybricksAdvertising->setMaxInterval(48); 
  pybricksAdvertising->setScanResponse(false);
  pybricksAdvertising->setMinPreferred(0x06);
}

void broadcastToPybricks() {
  uint8_t payload[32];
  int idx = 0;

  payload[idx++] = 0x97;
  payload[idx++] = 0x03;
  payload[idx++] = BLE_BROADCAST_CHANNEL;

  auto addInt8 = [&](int8_t val) {
    payload[idx++] = (3 << 5) | 1; 
    payload[idx++] = (uint8_t)val;
  };

  auto addInt16 = [&](int16_t val) {
    payload[idx++] = (3 << 5) | 2; 
    payload[idx++] = val & 0xFF;
    payload[idx++] = (val >> 8) & 0xFF;
  };

  addInt8(lx);
  addInt8(ly);
  addInt8(rx);
  addInt8(ry);
  addInt16(button_mask);
  addInt16(p_int);
  addInt16(y_int);
  addInt16(r_int);
  addInt8(gear_idx); // Added gear index to BLE broadcast

  String manufacturerData;
  for (int i = 0; i < idx; i++) {
    manufacturerData += (char)payload[i];
  }

  BLEAdvertisementData advData;
  advData.setManufacturerData(manufacturerData);
  pybricksAdvertising->setAdvertisementData(advData);
  pybricksAdvertising->start();
}

void setup() {
  Serial.begin(115200);
  setupBLEBroadcast();
  pinMode(21, OUTPUT);
}

void loop() {
  // Look for our packet start marker (0xAA) to ensure it's real binary telemetry
  if (Serial.available() > 0) {
    if (Serial.peek() == 0xAA) { // Check the first byte without removing it yet
      
      // Ensure we have the full 14 bytes (1 header byte + 13 data bytes)
      if (Serial.available() >= 14) {
        uint8_t dummy_header = Serial.read(); // Read and discard the 0xAA header
        
        uint8_t buffer[13];
        Serial.readBytes(buffer, 13);

        lx = (int8_t)buffer[0];
        ly = (int8_t)buffer[1];
        rx = (int8_t)buffer[2];
        ry = (int8_t)buffer[3];
        button_mask = buffer[4] | ((uint16_t)buffer[5] << 8);
        p_int = buffer[6] | ((int16_t)buffer[7] << 8);
        y_int = buffer[8] | ((int16_t)buffer[9] << 8);
        r_int = buffer[10] | ((int16_t)buffer[11] << 8);
        gear_idx = buffer[12]; // Unpack gear index

        digitalWrite(21, HIGH);
        broadcastToPybricks();
        digitalWrite(21, LOW);
      }
    } else {
      // If the incoming byte is NOT our header (e.g. text like "stat"), throw it away!
      Serial.read(); 
    }
  }
}
