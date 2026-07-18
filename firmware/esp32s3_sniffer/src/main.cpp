#include <Arduino.h>
#include <NimBLEDevice.h>

#ifndef NODE_ID
#define NODE_ID "A"
#endif

#ifndef TARGET_MAC
#define TARGET_MAC "aa:bb:cc:dd:ee:ff"
#endif

static const char* kNodeId = NODE_ID;
static const char* kTargetMac = TARGET_MAC;
static NimBLEScan* gScan = nullptr;

class SentryScanCallbacks : public NimBLEAdvertisedDeviceCallbacks {
  void onResult(NimBLEAdvertisedDevice advertisedDevice) override {
    const String address = advertisedDevice.getAddress().toString().c_str();
    if (!address.equalsIgnoreCase(kTargetMac)) {
      return;
    }

    const int rawRssi = advertisedDevice.getRSSI();
    Serial.printf("{\"node\":\"%s\",\"rssi\":%d}\n", kNodeId, rawRssi);
  }
};

void setup() {
  Serial.begin(115200);
  delay(1200);

  NimBLEDevice::init("");
  NimBLEDevice::setPower(ESP_PWR_LVL_P9);

  gScan = NimBLEDevice::getScan();
  gScan->setAdvertisedDeviceCallbacks(new SentryScanCallbacks(), false);
  gScan->setActiveScan(true);
  gScan->setInterval(100);
  gScan->setWindow(99);
  gScan->setDuplicateFilter(false);

  Serial.printf("[BOOT] NODE=%s TARGET=%s\n", kNodeId, kTargetMac);
}

void loop() {
  if (gScan == nullptr) {
    delay(100);
    return;
  }

  gScan->start(1, false, false);
  gScan->clearResults();
  delay(10);
}