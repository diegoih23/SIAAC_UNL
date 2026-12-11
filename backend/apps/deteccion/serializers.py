import re

from rest_framework import serializers

from .models import AIModel, DetectionEvent, Device


class DeviceSerializer(serializers.ModelSerializer):
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    device_type_display = serializers.CharField(source="get_device_type_display", read_only=True)
    mac_address = serializers.SerializerMethodField()
    hardware_capabilities = serializers.SerializerMethodField()

    class Meta:
        model = Device
        fields = (
            "id", "name", "device_type", "device_type_display", "serial_number",
            "zone", "zone_name", "ip_address", "firmware_version",
            "status", "last_seen", "metadata", "created_at", "updated_at",
            "mac_address", "hardware_capabilities",
        )
        read_only_fields = ("last_seen", "created_at", "updated_at")

    def get_mac_address(self, obj):
        return (obj.metadata or {}).get("mac")

    def get_hardware_capabilities(self, obj):
        metadata = obj.metadata or {}
        return {
            key: metadata.get(key)
            for key in ("model", "camera", "resolution", "rssi", "flash_bytes",
                        "psram_bytes", "hardware_monitoring_enabled")
            if key in metadata
        }

    def validate(self, attrs):
        metadata = dict(attrs.get("metadata") or getattr(self.instance, "metadata", {}) or {})
        mac = metadata.get("mac")
        if mac:
            normalized = re.sub(r"[^0-9a-f]", "", str(mac).lower())
            if len(normalized) != 12:
                raise serializers.ValidationError({"metadata": {"mac": "MAC inválida."}})
            metadata["mac"] = ":".join(normalized[index:index + 2].upper() for index in range(0, 12, 2))
            duplicate = Device.objects.exclude(pk=getattr(self.instance, "pk", None)).filter(
                metadata__mac__iexact=metadata["mac"]
            ).exists()
            if duplicate:
                raise serializers.ValidationError(
                    {"metadata": {"mac": "Ya existe un dispositivo con esta MAC."}}
                )
            attrs["metadata"] = metadata
        return attrs


class SurveillanceConfigSerializer(serializers.Serializer):
    surveillance_enabled = serializers.BooleanField(required=False, default=False)
    surveillance_mode = serializers.ChoiceField(
        choices=("DISABLED", "MANUAL", "MOTION", "HYBRID", "CONTINUOUS"),
        required=False, default="DISABLED",
    )
    pir_available = serializers.BooleanField(required=False, default=False)
    analysis_window_seconds = serializers.IntegerField(required=False, min_value=5, max_value=300, default=30)
    movement_extension_seconds = serializers.IntegerField(required=False, min_value=0, max_value=120, default=15)
    cooldown_seconds = serializers.IntegerField(required=False, min_value=0, max_value=600, default=10)
    fallback_interval_seconds = serializers.IntegerField(required=False, min_value=5, max_value=3600, default=60)
    max_analysis_window_seconds = serializers.IntegerField(required=False, min_value=30, max_value=900, default=120)

    def validate(self, attrs):
        instance = self.context.get("device")
        if attrs.get("surveillance_enabled") is True:
            raise serializers.ValidationError(
                {"surveillance_enabled": "La activación operativa está bloqueada durante esta fase."}
            )
        mode = attrs.get("surveillance_mode", "DISABLED")
        pir = attrs.get("pir_available", False)
        verified = bool((instance.metadata or {}).get("pir_available_verified", False)) if instance else False
        if pir and not verified:
            raise serializers.ValidationError(
                {"pir_available": "No puede marcarse disponible sin capacidad verificada."}
            )
        if mode in {"MOTION", "HYBRID"} and not (pir and verified):
            raise serializers.ValidationError(
                {"surveillance_mode": "MOTION/HYBRID requieren capacidad PIR verificada."}
            )
        if attrs.get("max_analysis_window_seconds", 120) < attrs.get("analysis_window_seconds", 30):
            raise serializers.ValidationError(
                {"max_analysis_window_seconds": "Debe ser mayor o igual que la ventana inicial."}
            )
        if mode == "DISABLED" and attrs.get("surveillance_enabled", False):
            raise serializers.ValidationError({"surveillance_mode": "DISABLED no puede estar habilitado."})
        return attrs

class AIModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIModel
        fields = "__all__"
        read_only_fields = ("created_at", "updated_at")


class DetectionEventSerializer(serializers.ModelSerializer):
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    device_name = serializers.CharField(source="device.name", read_only=True)
    object_class_display = serializers.CharField(source="get_object_class_display", read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = DetectionEvent
        fields = (
            "id", "zone", "zone_name", "device", "device_name", "camera", "ai_model",
            "object_class", "object_class_display", "confidence", "bbox", "image",
            "image_url", "detected_at", "status", "reviewed_by", "reviewed_at",
            "notes", "disuasion_triggered", "created_at",
        )
        read_only_fields = ("reviewed_by", "reviewed_at", "created_at", "disuasion_triggered")

    def get_image_url(self, obj) -> str | None:
        request = self.context.get("request")
        if not obj.image:
            return None
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url

class DetectionIngestSerializer(serializers.ModelSerializer):
    """Payload enviado por la Raspberry Pi tras ejecutar YOLO."""

    device_serial = serializers.CharField(write_only=True)

    class Meta:
        model = DetectionEvent
        fields = (
            "device_serial", "zone", "camera", "object_class", "confidence",
            "bbox", "image", "detected_at",
        )
        extra_kwargs = {
            "zone": {"required": False},
            "camera": {"required": False},
            "image": {"required": False},
            "detected_at": {"required": False},
        }

    def validate(self, attrs):
        request = self.context.get("request")
        key = request.headers.get("X-Device-Key") if request else None
        serial = attrs.pop("device_serial")
        try:
            device = Device.objects.get(serial_number=serial)
        except Device.DoesNotExist:
            raise serializers.ValidationError({"device_serial": "Dispositivo no registrado."})
        if key != device.api_key:
            raise serializers.ValidationError({"device_serial": "API key del dispositivo inválida."})
        attrs["device"] = device
        attrs.setdefault("zone", device.zone)
        if attrs["zone"] is None:
            raise serializers.ValidationError({"zone": "La zona es obligatoria."})
        return attrs
