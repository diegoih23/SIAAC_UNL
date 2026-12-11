import csv,time,resource
from django.contrib.auth import get_user_model
from apps.deteccion.models import Device
from apps.deteccion.inference_manager import default_inference_manager
from apps.monitoreo.camera_acquisition import default_manager

device=Device.objects.get(pk=4); user=get_user_model().objects.order_by('id').first()
react=default_manager.create_consumer(device,user)
yolo=default_inference_manager.start(4)
start=time.monotonic(); path='hardware/esp32/diagnostics/.d2.5-backup/shared_305.csv'
with open(path,'w',newline='') as h:
 fields=['elapsed_s','acq_state','acq_completed','acq_fps','acq_age_ms','acq_duplicates','timeouts','reconnects','active_consumers','yolo_state','yolo_attempts','yolo_completed','yolo_failed','yolo_duplicates','yolo_stale','detections','infer_ms','total_ms','rss_mb']
 w=csv.DictWriter(h,fieldnames=fields);w.writeheader()
 try:
  while time.monotonic()-start<305:
   default_manager.renew_consumer(4,react.consumer_id,user)
   a=default_manager.status(4); y=default_inference_manager.status(4)
   w.writerow({'elapsed_s':round(time.monotonic()-start,2),'acq_state':a.get('acquisition_state'),'acq_completed':a.get('completed_frames'),'acq_fps':a.get('receive_fps'),'acq_age_ms':a.get('frame_age_ms'),'acq_duplicates':a.get('duplicate_frames'),'timeouts':a.get('errors',{}).get('timeout',0),'reconnects':a.get('reconnects'),'active_consumers':a.get('active_consumers'),'yolo_state':y.get('state'),'yolo_attempts':y.get('inference_attempts'),'yolo_completed':y.get('inference_completed'),'yolo_failed':y.get('inference_failed'),'yolo_duplicates':y.get('frames_skipped_duplicate'),'yolo_stale':y.get('frames_skipped_stale'),'detections':y.get('detections_count'),'infer_ms':y.get('inference_duration_ms'),'total_ms':y.get('total_processing_duration_ms'),'rss_mb':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)})
   h.flush();time.sleep(1)
 finally:
  default_inference_manager.stop(4);default_manager.remove_consumer(4,react.consumer_id,user)
print('shared_seconds=',round(time.monotonic()-start,2))
print('final_acq=',default_manager.status(4));print('final_yolo=',default_inference_manager.status(4))
