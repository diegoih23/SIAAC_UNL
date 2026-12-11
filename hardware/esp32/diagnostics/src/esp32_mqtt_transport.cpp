#include "esp32_mqtt_transport.h"

Esp32MqttTransport::Esp32MqttTransport(
    WiFiClient &network, const char *host, uint16_t port,
    const char *username, const char *password, const char *clientId)
    : client_(network), host_(host), port_(port), username_(username),
      password_(password), clientId_(clientId) {
  client_.setBufferSize(4096);
  client_.setSocketTimeout(1);
}

bool Esp32MqttTransport::connected() { return client_.connected(); }

bool Esp32MqttTransport::reconnect() {
  if (connected() || !host_ || !clientId_ || !username_ || !password_) return connected();
  const uint32_t now = millis();
  if (now - lastReconnectAttemptMs_ < reconnectIntervalMs_) return false;
  lastReconnectAttemptMs_ = now;
  client_.setServer(host_, port_);
  return client_.connect(clientId_, username_, password_);
}

bool Esp32MqttTransport::publish(const String &topic, const String &payload) {
  if (!connected() || payload.length() > 4096) return false;
  return client_.publish(topic.c_str(), payload.c_str(), false);
}

void Esp32MqttTransport::service() {
  if (connected()) client_.loop();
  else reconnect();
}

void Esp32MqttTransport::setReconnectInterval(uint32_t intervalMs) {
  reconnectIntervalMs_ = max<uint32_t>(1000, intervalMs);
}
