import api from "../../../api/client";
import { endpoints } from "../../../api/endpoints";

const detectionService = {
  listEvents: (params) => api.get(endpoints.detection.events, { params }),
  analyzeImage: (image) => {
    const formData = new FormData();
    formData.append("image", image);
    return api.post(endpoints.detection.analyze, formData);
  },
  getEvent: (id) => api.get(`${endpoints.detection.events}${id}/`),
  reviewEvent: (id, payload) => api.post(`${endpoints.detection.events}${id}/review/`, payload),
  statistics: () => api.get(endpoints.detection.statistics),
  listDevices: (params) => api.get(endpoints.detection.devices, { params }),
  createDevice: (payload) => api.post(endpoints.detection.devices, payload),
  updateDevice: (id, payload) => api.patch(`${endpoints.detection.devices}${id}/`, payload),
  checkConnection: (payload) => api.post(endpoints.detection.checkDevice, payload),
  heartbeat: (id, payload) => api.post(`${endpoints.detection.devices}${id}/heartbeat/`, payload),
  hardwareStatus: (id) => api.get(endpoints.detection.hardwareStatus(id)),
  listModels: () => api.get(endpoints.detection.models),
  startInference: (id) => api.post(endpoints.detection.inference(id)),
  stopInference: (id) => api.delete(endpoints.detection.inference(id)),
  inferenceStatus: (id) => api.get(endpoints.detection.inference(id)),
  inferenceResult: (id) => api.get(endpoints.detection.inferenceResult(id)),
  surveillanceConfig: (id) => api.get(endpoints.detection.surveillanceConfig(id)),
  updateSurveillanceConfig: (id, payload) => api.patch(endpoints.detection.surveillanceConfig(id), payload),
  surveillanceStatus: (id) => api.get(endpoints.detection.surveillanceStatus(id)),
};

export default detectionService;
