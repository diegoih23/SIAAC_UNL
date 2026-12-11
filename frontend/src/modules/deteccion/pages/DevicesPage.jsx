import { useEffect, useState } from "react";
import { Cpu, Plus, RefreshCw, Wifi, X, Pencil } from "lucide-react";
import Card from "../../../components/ui/Card";
import EmptyState from "../../../components/ui/EmptyState";
import StatusBadge from "../../../components/ui/StatusBadge";
import { useApi } from "../../../hooks/useApi";
import { endpoints } from "../../../api/endpoints";
import detectionService from "../services/detectionService";
import { useFeedback } from "../../../components/ui/Feedback";
import { useAuthStore } from "../../../store/authStore";

const EMPTY = {
  name: "", device_type: "ESP32", serial_number: "", zone: "", ip_address: "",
  metadata: { mac: "", hardware_monitoring_enabled: true },
};

function Form({ value, zones, onChange, onSubmit, onCancel, checking, onCheck, editing }) {
  const set = (key, next) => onChange({ ...value, [key]: next });
  const setMeta = (key, next) => onChange({
    ...value, metadata: { ...(value.metadata || {}), [key]: next },
  });
  return (
    <Card title={editing ? "Editar dispositivo" : "Nuevo dispositivo"}
      subtitle="La API key se mantiene protegida y se genera automáticamente al registrar.">
      <div className="create-form-head">
        <span className="form-step"><span>1</span> Información y conectividad</span>
        <button type="button" className="btn btn-ghost" onClick={onCancel}><X size={16} /> Cancelar</button>
      </div>
      <form className="form-grid form-inline create-form" onSubmit={onSubmit}>
        <label>Nombre *<input required value={value.name} onChange={(e) => set("name", e.target.value)} /></label>
        <label>Tipo<select value={value.device_type} onChange={(e) => set("device_type", e.target.value)}>
          <option value="ESP32">ESP32</option><option value="RPI">Raspberry Pi</option><option value="CAMERA">Cámara IP</option>
        </select></label>
        <label>Número de serie *<input required value={value.serial_number} onChange={(e) => set("serial_number", e.target.value)} /></label>
        <label>Zona<select value={value.zone || ""} onChange={(e) => set("zone", e.target.value || null)}>
          <option value="">Sin zona</option>{zones.map((zone) => <option key={zone.id} value={zone.id}>{zone.code} - {zone.name}</option>)}
        </select></label>
        <label>Dirección IP {value.device_type === "ESP32" && "*"}
          <input required={value.device_type === "ESP32"} value={value.ip_address || ""} onChange={(e) => set("ip_address", e.target.value)} placeholder="192.168.x.x" />
        </label>
        <label>MAC verificada<input value={value.metadata?.mac || ""} onChange={(e) => setMeta("mac", e.target.value)} placeholder="AA:BB:CC:DD:EE:FF" /></label>
        <label className="form-checkbox"><input type="checkbox" checked={Boolean(value.metadata?.hardware_monitoring_enabled)}
          onChange={(e) => setMeta("hardware_monitoring_enabled", e.target.checked)} /> Supervisar hardware</label>
        <div className="form-actions">
          {!editing && <button type="button" className="btn btn-ghost" disabled={!value.ip_address || checking} onClick={onCheck}><Wifi size={14} /> {checking ? "Comprobando…" : "Comprobar conexión"}</button>}
          <button className="btn btn-primary">{editing ? "Guardar cambios" : "Registrar dispositivo"} <span>→</span></button>
        </div>
      </form>
    </Card>
  );
}

function SurveillancePanel({ device, canManage }) {
  const [config, setConfig] = useState(null);
  const [status, setStatus] = useState(null);
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    let active = true;
    Promise.all([detectionService.surveillanceConfig(device.id), detectionService.surveillanceStatus(device.id)])
      .then(([configResponse, statusResponse]) => {
        if (active) { setConfig(configResponse.data); setStatus(statusResponse.data); }
      }).catch(() => { if (active) setConfig(null); });
    return () => { active = false; };
  }, [device.id]);
  if (!config) return <small className="muted">Configuración de vigilancia no disponible.</small>;
  const update = (key, value) => setConfig((current) => ({ ...current, [key]: value }));
  const motionMode = ["MOTION", "HYBRID"].includes(config.surveillance_mode);
  const hybridMode = config.surveillance_mode === "HYBRID";
  const save = async () => {
    setSaving(true);
    try {
      const { data } = await detectionService.updateSurveillanceConfig(device.id, config);
      setConfig(data);
    } finally { setSaving(false); }
  };
  return <section className="device-surveillance">
    <strong>Vigilancia autónoma</strong>
    <small className="muted">Estado: {status?.surveillance_state || "DISABLED"} · PIR: {config.pir_available ? "verificado" : "no verificado"}</small>
    <label>Modo<select disabled={!canManage || saving} value={config.surveillance_mode}
      onChange={(e) => update("surveillance_mode", e.target.value)}>
      {["DISABLED", "MANUAL", "MOTION", "HYBRID", "CONTINUOUS"].map((mode) => <option key={mode} value={mode}>{mode}</option>)}
    </select></label>
    {motionMode && <div className="form-grid">
      <label>Ventana (s)<input type="number" min="5" max="300" disabled={!canManage || saving}
        value={config.analysis_window_seconds} onChange={(e) => update("analysis_window_seconds", Number(e.target.value))} /></label>
      <label>Extensión (s)<input type="number" min="0" max="120" disabled={!canManage || saving}
        value={config.movement_extension_seconds} onChange={(e) => update("movement_extension_seconds", Number(e.target.value))} /></label>
      <label>Cooldown (s)<input type="number" min="0" max="600" disabled={!canManage || saving}
        value={config.cooldown_seconds} onChange={(e) => update("cooldown_seconds", Number(e.target.value))} /></label>
      {hybridMode && <label>Respaldo (s)<input type="number" min="5" max="3600" disabled={!canManage || saving}
        value={config.fallback_interval_seconds} onChange={(e) => update("fallback_interval_seconds", Number(e.target.value))} /></label>}
    </div>}
    {canManage && <button type="button" className="btn btn-ghost" disabled={saving} onClick={save}>{saving ? "Guardando…" : "Guardar configuración"}</button>}
  </section>;
}

export default function DevicesPage() {
  const { run, notify } = useFeedback();
  const canManage = useAuthStore((state) => state.user?.role === "ADMIN");
  const { items, reload, loading } = useApi(endpoints.detection.devices);
  const { items: zones } = useApi(endpoints.crops.zones);
  const [form, setForm] = useState(EMPTY);
  const [editing, setEditing] = useState(null);
  const [checking, setChecking] = useState(false);
  const [checkingId, setCheckingId] = useState(null);

  const close = () => { setEditing(null); setForm(EMPTY); };
  const checkConnection = async () => {
    setChecking(true);
    try {
      const { data } = await detectionService.checkConnection({ ip_address: form.ip_address, device_type: form.device_type });
      const status = data.data?.status || {};
      const existing = data.existing_device;
      if (existing) notify(`Ya registrado como ${existing.name} (ID ${existing.id}).`, "error");
      else {
        setForm((current) => ({ ...current, serial_number: current.serial_number || status.mac || "", metadata: {
          ...(current.metadata || {}), mac: status.mac || current.metadata?.mac || "",
          model: status.chip, flash_bytes: status.flash_bytes, psram_bytes: status.psram_bytes,
        }}));
        notify("Conexión e identidad verificadas. Revise los campos antes de guardar.", "success");
      }
    } catch (error) { notify(error.response?.data?.error || "No se pudo comprobar el dispositivo.", "error"); }
    finally { setChecking(false); }
  };
  const submit = async (event) => {
    event.preventDefault();
    const payload = { ...form, zone: form.zone || null };
    const ok = await run(() => editing
      ? detectionService.updateDevice(editing.id, payload)
      : detectionService.createDevice(payload), editing ? "Dispositivo actualizado." : "Dispositivo registrado.");
    if (ok) { close(); reload(); }
  };
  const edit = (device) => {
    setEditing(device);
    setForm({ ...device, metadata: { ...(device.metadata || {}), mac: device.mac_address || device.metadata?.mac || "" } });
  };
  const checkDevice = async (device) => {
    setCheckingId(device.id);
    try { const { data } = await detectionService.hardwareStatus(device.id); notify(data.ok ? "ONLINE: comunicación física confirmada." : "OFFLINE.", data.ok ? "success" : "error"); }
    catch (error) { notify(error.response?.data?.device?.status === "OFFLINE" ? "OFFLINE: la ESP32 no responde." : "No se pudo comprobar el estado.", "error"); }
    finally { setCheckingId(null); reload(); }
  };
  return <div className="page">
    <header className="page-header"><div><h1>Dispositivos</h1><p>Registro, identidad física y monitoreo de equipos.</p></div>
      <div className="page-actions"><button className="btn btn-ghost" onClick={reload}><RefreshCw size={16} /> Actualizar</button>
        {canManage && <button className="btn btn-primary" onClick={() => { close(); setEditing(false); }}><Plus size={16} /> Registrar</button>}</div>
    </header>
    {canManage && editing !== null && <Form value={form} zones={zones} onChange={setForm} onSubmit={submit} onCancel={close}
      checking={checking} onCheck={checkConnection} editing={Boolean(editing)} />}
    <div className="device-grid">{items.map((device) => <article className="device-card" key={device.id}>
      <header><span className="device-icon"><Cpu size={22} /></span><StatusBadge status={device.status} label={device.status} /></header>
      <h3>{device.name}</h3><p className="muted">{device.device_type_display} · {device.serial_number}</p>
       <dl><div><dt>Zona</dt><dd>{device.zone_name || "—"}</dd></div><div><dt>IP</dt><dd>{device.ip_address || "—"}</dd></div>
        <div><dt>MAC</dt><dd>{device.mac_address || "—"}</dd></div><div><dt>Última señal</dt><dd>{device.last_seen ? new Date(device.last_seen).toLocaleString("es-CO") : "—"}</dd></div>
       </dl>
       <SurveillancePanel device={device} canManage={canManage} />
      {device.hardware_capabilities?.camera && <small>{device.hardware_capabilities.camera} · {device.hardware_capabilities.resolution || "—"}</small>}
      {canManage && <footer><button className="btn btn-ghost" disabled={checkingId === device.id} onClick={() => checkDevice(device)}><Wifi size={14} /> {checkingId === device.id ? "Comprobando…" : "Comprobar estado"}</button>
        <button className="btn btn-ghost" onClick={() => edit(device)}><Pencil size={14} /> Editar</button></footer>}
    </article>)}</div>
    {items.length === 0 && !loading && <EmptyState title="Sin dispositivos" description="Registra el equipo del prototipo." />}
  </div>;
}
