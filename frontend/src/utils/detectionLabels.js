const labels = {
  bird: "Ave",
  squirrel: "Ardilla (modelo pendiente)",
  cow: "Vaca",
  dog: "Perro",
  horse: "Caballo",
};

export function detectionLabel(value) {
  return labels[value] || "No identificado";
}
