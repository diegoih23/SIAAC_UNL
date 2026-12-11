import { Camera, Download, Maximize, Play, Square, Brain, Eye, EyeOff } from "lucide-react";
import StatusBadge from "../../../components/ui/StatusBadge";
import { detectionLabel } from "../../../utils/detectionLabels";

const labels = {
  STOPPED: "Detenido", STARTING: "Iniciando", WAITING_IMAGE: "Esperando imagen",
  RUNNING: "Activo", DEGRADED: "Degradado", RECONNECTING: "Reconectando",
  AUTH_ERROR: "Error de autenticación", ERROR: "Error",
};

export default function CameraViewer({ device, camera, onStart, onStop }) {
  const stale = camera.headers.imageState === "STALE" || camera.status?.stale;
  const save = () => {
    if (!camera.imageUrl) return;
    const link = document.createElement("a");
    link.href = camera.imageUrl;
    link.download = `siaac-device-${device.id}-frame-${camera.headers.frameId || "latest"}.jpg`;
    link.click();
  };
  return (
    <section className="camera-panel">
      <div className="camera-panel-header">
        <div><h2><Camera size={19} /> Cámara {device.name}</h2><StatusBadge status={stale ? "PENDING" : camera.phase} label={stale ? "Imagen desactualizada" : (labels[camera.phase] || camera.phase)} /></div>
        <div className="camera-controls">
          {!camera.active ? <button className="btn btn-primary" onClick={onStart}><Play size={15} /> Iniciar</button> : <button className="btn btn-ghost" onClick={onStop}><Square size={15} /> Detener</button>}
          {camera.inference?.state === "IDLE"
            ? <button className="btn btn-ghost" onClick={camera.startInference}><Brain size={15} /> Activar IA</button>
            : <button className="btn btn-ghost" onClick={camera.stopInference}><Brain size={15} /> Detener IA</button>}
          <button className="btn btn-ghost" onClick={() => camera.setShowBoxes((value) => !value)} disabled={!camera.matchingResult}>
            {camera.showBoxes ? <EyeOff size={15} /> : <Eye size={15} />} {camera.showBoxes ? "Ocultar cajas" : "Mostrar cajas"}
          </button>
          <button className="btn btn-ghost" onClick={save} disabled={!camera.imageUrl}><Download size={15} /> Guardar</button>
          <button className="btn btn-ghost" onClick={(event) => event.currentTarget.closest(".camera-panel")?.requestFullscreen()} disabled={!camera.imageUrl} aria-label="Pantalla completa"><Maximize size={15} /></button>
        </div>
      </div>
      <div className={`camera-frame${stale ? " is-stale" : ""}`} style={{ position: "relative" }}>
        {camera.imageUrl ? <img src={camera.imageUrl} onLoad={camera.imageShown} alt={`Vista de ${device.name}`} />
          : <div className="camera-placeholder"><Camera size={32} /><span>{camera.error || labels[camera.phase]}</span></div>}
        {camera.showBoxes && camera.matchingResult?.detections?.map((detection, index) => {
          const [x1, y1, x2, y2] = detection.bbox || [];
          const width = camera.matchingResult.width || 640;
          const height = camera.matchingResult.height || 480;
          if (![x1, y1, x2, y2].every(Number.isFinite)) return null;
          return <div key={`${detection.object_class}-${index}`} className="detection-box" style={{
            position: "absolute", left: `${x1 / width * 100}%`, top: `${y1 / height * 100}%`,
            width: `${(x2 - x1) / width * 100}%`, height: `${(y2 - y1) / height * 100}%`,
            border: "2px solid #b8e986", pointerEvents: "none",
          }}>
            <span style={{ background: "#173d25", color: "#fff", padding: "2px 5px", fontSize: "12px" }}>
              {detectionLabel(detection.object_class)} {(detection.confidence * 100).toFixed(1)}%
            </span>
          </div>;
        })}
      </div>
      <details className="camera-technical-info">
        <summary>Información técnica</summary>
        <div className="camera-metrics">
        <span>Disponibilidad: <strong>{device.status || camera.status?.availability || "—"}</strong></span>
        <span>Adquisición: <strong>{camera.status?.acquisition_state || "—"}</strong></span>
        <span>Frame: <strong>{camera.headers.frameId || "—"}</strong></span>
        <span>Antigüedad: <strong>{camera.headers.frameAgeMs ? `${camera.headers.frameAgeMs} ms` : "—"}</strong></span>
        <span>Recepción: <strong>{camera.receiveFps ? `${camera.receiveFps.toFixed(2)} FPS` : (camera.status?.receive_fps ? `${camera.status.receive_fps.toFixed(2)} FPS` : "—")}</strong></span>
        <span>Visualización: <strong>{camera.displayFps ? `${camera.displayFps.toFixed(2)} FPS` : "—"}</strong></span>
        <span>Resolución: <strong>{camera.status?.width && camera.status?.height ? `${camera.status.width} × ${camera.status.height}` : "—"}</strong></span>
        <span>RSSI: <strong>{camera.status?.rssi ?? "—"} dBm</strong></span>
        <span>IA: <strong>{camera.inference?.state || "IDLE"}</strong></span>
        <span>Detecciones: <strong>{camera.matchingResult?.detections?.length ?? 0}</strong></span>
        <span>Inferencia: <strong>{camera.matchingResult?.inference_duration_ms ?? "—"} ms</strong></span>
        <span>FPS IA: <strong>{camera.inference?.inference_fps ? camera.inference.inference_fps.toFixed(2) : "—"}</strong></span>
        </div>
      </details>
    </section>
  );
}
