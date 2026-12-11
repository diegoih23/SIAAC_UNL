import csv, time, resource
from apps.deteccion.inference_manager import default_inference_manager
from apps.monitoreo.camera_acquisition import default_manager

path='hardware/esp32/diagnostics/.d2.5-backup/yolo_120.csv'
# start() creates the sole internal consumer and shares the existing CameraStore.
worker=default_inference_manager.start(4)
started=time.monotonic(); warmup_done=False
with open(path,'w',newline='') as handle:
    fields=['elapsed_s','state','last_frame_id','attempts','completed','failed','duplicates','stale','replaced','detections','infer_ms','decode_ms','total_ms','result_age_ms','active_workers','active_consumers','acq_state','acq_completed','acq_duplicates','acq_errors','rss_mb']
    writer=csv.DictWriter(handle,fieldnames=fields); writer.writeheader()
    try:
        while time.monotonic()-started < 120:
            s=default_inference_manager.status(4); a=default_manager.status(4)
            if s.get('inference_completed',0)>0: warmup_done=True
            row={
              'elapsed_s':round(time.monotonic()-started,2),'state':s.get('state'),
              'last_frame_id':s.get('last_inference_frame_id'),'attempts':s.get('inference_attempts'),
              'completed':s.get('inference_completed'),'failed':s.get('inference_failed'),
              'duplicates':s.get('frames_skipped_duplicate'),'stale':s.get('frames_skipped_stale'),
              'replaced':s.get('frames_skipped_replaced'),'detections':s.get('detections_count'),
              'infer_ms':s.get('inference_duration_ms'),'decode_ms':s.get('decode_duration_ms'),
              'total_ms':s.get('total_processing_duration_ms'),'result_age_ms':s.get('last_result_age_ms'),
              'active_workers':s.get('active_inference_workers'),'active_consumers':a.get('active_consumers'),
              'acq_state':a.get('acquisition_state'),'acq_completed':a.get('completed_frames'),
              'acq_duplicates':a.get('duplicate_frames'),'acq_errors':a.get('errors'),
              'rss_mb':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
            }
            writer.writerow(row); handle.flush(); time.sleep(1)
    finally:
        default_inference_manager.stop(4)
print('yolo_test_seconds=',round(time.monotonic()-started,2),'warmup_done=',warmup_done)
print('final_inference=',default_inference_manager.status(4))
print('final_acquisition=',default_manager.status(4))
