#pragma once

#include <Arduino.h>

struct PirMqttMessage {
  String payload;
  uint32_t createdAtMs = 0;
};

class PirMqttTransport {
 public:
  virtual ~PirMqttTransport() = default;
  virtual bool connected() = 0;
  virtual bool reconnect() = 0;
  virtual bool publish(const String &topic, const String &payload) = 0;
};

class PirMqttPublisher {
 public:
  PirMqttPublisher(PirMqttTransport &transport, String topic, String bootId,
                   uint32_t maxQueue = 8, uint32_t maxAgeMs = 120000UL);

  bool enqueue(uint32_t deviceId, bool movement, const String &occurredAt,
               const String &eventId, const String &connectionState,
               uint32_t queuedAtMs);
  void service(uint32_t nowMs);
  size_t pending() const { return queueSize_; }
  uint32_t dropped() const { return dropped_; }
  uint32_t published() const { return published_; }
  uint32_t publishFailures() const { return publishFailures_; }

 private:
  static constexpr size_t QUEUE_CAPACITY = 8;
  bool duplicate(const String &eventId) const;
  void remember(const String &eventId);
  String topic_;
  String bootId_;
  PirMqttTransport &transport_;
  PirMqttMessage queue_[QUEUE_CAPACITY];
  String recentIds_[QUEUE_CAPACITY];
  size_t queueSize_ = 0;
  size_t recentSize_ = 0;
  uint32_t maxAgeMs_;
  uint32_t dropped_ = 0;
  uint32_t published_ = 0;
  uint32_t publishFailures_ = 0;
};
