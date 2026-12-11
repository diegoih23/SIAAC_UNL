import csv,time
from django.contrib.auth import get_user_model
from apps.deteccion.models import Device
from apps.deteccion.confirmation import DetectionConfirmationService, ConfirmationConfig
from apps.deteccion.inference_manager import default_inference_manager
from apps.monitoreo.camera_acquisition import default_manager

device=Device.objects.get(pk=4); svc=DetectionConfirmationService(ConfirmationConfig(), persist=False)
worker=default_inference_manager.start(4); start=time.monotonic(); seen=None
with open('hardware/esp32/diagnostics/.d2.5-backup/d2.7-dry-run.csv','w',newline='') as h:
 w=csv.DictWriter(h,fieldnames=['elapsed_s','frame_key','state','confirmed','detections','acq_consumers','acq_state','inference_state']);w.writeheader()
 try:
  while time.monotonic()-start<20:
   result=default_inference_manager.result(4); outcome=svc.consume(result,device) if result and result.frame_key!=seen else {'state':'NO_NEW_RESULT','confirmed':False,'event':None}
   if result: seen=result.frame_key
   a=default_manager.status(4); y=default_inference_manager.status(4)
   w.writerow({'elapsed_s':round(time.monotonic()-start,2),'frame_key':result.frame_key if result else None,'state':outcome['state'],'confirmed':outcome['confirmed'],'detections':len(result.detections) if result else 0,'acq_consumers':a['active_consumers'],'acq_state':a['acquisition_state'],'inference_state':y['state']});h.flush();time.sleep(.5)
 finally: default_inference_manager.stop(4)
print('dry_run_seconds=',round(time.monotonic()-start,2),'persist=',svc.persist,'events_created=0')
