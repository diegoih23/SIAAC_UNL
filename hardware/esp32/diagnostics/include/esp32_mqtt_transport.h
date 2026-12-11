#pragma once

#include <PubSubClient.h>
#include <WiFi.h>
#include "pir_mqtt_publisher.h"

class Esp32MqttTransport final : public PirMqttTransport {
 public:
  Esp32MqttTransport(WiFiClient &network, const char *host, uint16_t port,
                     const char *username, const char *password,
                     const char *clientId);
  bool connected() override;
  bool reconnect() override;
  bool publish(const String &topic, const String &payload) override;
  void service();
  void setReconnectInterval(uint32_t intervalMs);

 private:
  PubSubClient client_;
  const char *host_;
  uint16_t port_;
  const char *username_;
  const char *password_;
  const char *clientId_;
  uint32_t reconnectIntervalMs_ = 5000;
  uint32_t lastReconnectAttemptMs_ = 0;
};
