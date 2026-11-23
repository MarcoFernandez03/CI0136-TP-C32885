# Manejador de inventario de asientos en memoria

import threading

class Inventario:
  def __init__(self, capacidad):
    if capacidad < 1:
      raise ValueError("La capacidad debe ser al menos 1")
    self.capacidad = capacidad
    self._asientos = [f"A{i}" for i in range (1, capacidad + 1)]
    self._reservas = {} # Forma cliente -> asiento
    self._lock = threading.Lock() # Lock para proteger asientos

  # Devuelve la lista de asientos libres
  def _libres(self):
    asignados = set(self._reservas.values())
    return [asiento for asiento in self._asientos if asiento not in asignados]

  # Reserva un asiento para un cliente, devuelve un mensaje de estado de reserva
  def reservar(self, cliente):
    with self._lock:
      if cliente in self._reservas:
        return {"estado": "YA_TIENE_RESERVA", "asiento": self._reservas[cliente]}
      libres = self._libres()
      if not libres:
        return {"estado": "AGOTADO"}
      asiento = libres[0]
      self._reservas[cliente] = asiento
      return {"estado": "CONFIRMADA", "asiento": asiento}

  # Mensaje de estado del inventario de asientos
  def estado(self):
    with self._lock:
      libres = self._libres()
      return {
        "capacidad": self.capacidad,
        "reservadas": len(self._reservas),
        "disponibles": len(libres),
        "asientos_disponibles": libres,
        "reservas": dict(self._reservas)
      }

  # Revisa las invariantes del inventario de asientos
  def revisar_invariantes(self):
    with self._lock:
      asignados = list(self._reservas.values())
      return (
        len(asignados) <= self.capacidad and
        len(set(asignados)) == len(asignados) and
        len(self._libres()) + len(asignados) == self.capacidad
      )