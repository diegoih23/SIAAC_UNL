import csv, time
from django.contrib.auth import get_user_model
from apps.deteccion.models import Device
from apps.monitoreo.camera_acquisition import default_manager

device = Device.objects.get(pk=4)
user = get_user_model().objects.order_by('id').first()
assert user is not None
consumer = default_manager.create_consumer(device, user)
path = 'hardware/esp32/diagnostics/.d2.5-backup/monitoring_305_renewed.csv'
started = time.monotonic()
with open(path, 'w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=['elapsed_s','state','frame_id','frame_age_ms','receive_fps','interval_ms','duplicates','timeouts','reconnects','backoff_s','active_consumers','rssi','width','height'])
    writer.writeheader()
    try:
        while time.monotonic() - started < 305:
            default_manager.renew_consumer(4, consumer.consumer_id, user)
            s = default_manager.status(4)
            writer.writerow({k: s.get(k) for k in writer.fieldnames} | {'elapsed_s': round(time.monotonic()-started, 2), 'timeouts': s.get('errors', {}).get('timeout', 0)})
            handle.flush()
            time.sleep(1)
    finally:
        default_manager.remove_consumer(4, consumer.consumer_id, user)
print('monitoring_test_seconds=', round(time.monotonic()-started, 2))
print('final_status=', default_manager.status(4))
