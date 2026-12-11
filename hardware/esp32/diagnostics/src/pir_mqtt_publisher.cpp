#include "pir_mqtt_publisher.h"

PirMqttPublisher::PirMqttPublisher(PirMqttTransport &transport, String topic,
                                   String bootId, uint32_t maxQueue,
                                   uint32_t maxAgeMs)
    : topic_(topic), bootId_(bootId), transport_(transport), maxAgeMs_(maxAgeMs) {
  (void)maxQueue;
}

bool PirMqttPublisher::duplicate(const String &eventId) const {
  for (size_t i = 0; i < recentSize_; ++i) {
    if (recentIds_[i] == eventId) return true;
  }
  return false;
}

void PirMqttPublisher::remember(const String &eventId) {
  if (recentSize_ < QUEUE_CAPACITY) {
    recentIds_[recentSize_++] = eventId;
    return;
  }
  for (size_t i = 1; i < QUEUE_CAPACITY; ++i) recentIds_[i - 1] = recentIds_[i];
  recentIds_[QUEUE_CAPACITY - 1] = eventId;
}

bool PirMqttPublisher::enqueue(uint32_t deviceId, bool movement,
                               const String &occurredAt, const String &eventId,
                               const String &connectionState,
                               uint32_t queuedAtMs) {
  if (eventId.isEmpty() || eventId.length() > 128 || duplicate(eventId) ||
      queueSize_ >= QUEUE_CAPACITY || connectionState.isEmpty()) {
    ++dropped_;
    return false;
  }
  String payload = "{\"device_id\":" + String(deviceId) +
                   ",\"event_id\":\"" + eventId +
                   "\",\"boot_id\":\"" + bootId_ +
                   "\",\"movement\":" + (movement ? "true" : "false") +
                   ",\"occurred_at\":\"" + occurredAt +
                   ",\"connection_state\":\"" + connectionState + "\"}";
  if (payload.length() > 4096) {
    ++dropped_;
    return false;
  }
  queue_[queueSize_].payload = payload;
  queue_[queueSize_].createdAtMs = queuedAtMs;
  ++queueSize_;
  remember(eventId);
  return true;
}

void PirMqttPublisher::service(uint32_t nowMs) {
  if (queueSize_ == 0) return;
  if (nowMs - queue_[0].createdAtMs > maxAgeMs_) {
    for (size_t i = 1; i < queueSize_; ++i) queue_[i - 1] = queue_[i];
    --queueSize_;
    ++dropped_;
    return;
  }
  if (!transport_.connected() && !transport_.reconnect()) {
    ++publishFailures_;
    return;
  }
  if (!transport_.publish(topic_, queue_[0].payload)) {
    ++publishFailures_;
    return;
  }
  ++published_;
  for (size_t i = 1; i < queueSize_; ++i) queue_[i - 1] = queue_[i];
  --queueSize_;
}
