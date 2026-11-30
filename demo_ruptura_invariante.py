# Demo de la invariante del proyecto siendo rota, vendiendo el mismo asiento a varias personas
import threading
import time

from inventario_asientos import Inventario

class InventarioSinLock(Inventario):
  def reservar(self, cliente):
    if cliente in self._reservas:
      return {"estado": "YA_TIENE_RESERVA", "asiento": self._reservas[cliente]}
    libres = self._libres()
    if not libres:
      return {"estado": "AGOTADO"}
    # Permitir a los hilos consultar la misma información
    time.sleep(0.01)
    asiento = libres[0]
    self._reservas[cliente] = asiento
    return {"estado": "CONFIRMADA", "asiento": asiento}


def main():
  # Prueba con 10 clientes concurrentes
  clientes = 10
  inventario = InventarioSinLock(3)
  barrera = threading.Barrier(clientes)

  def intentar(i):
    barrera.wait(timeout=5)
    inventario.reservar(f"CLIENTE-{i:02d}")

  hilos = [threading.Thread(target=intentar, args=(i,)) for i in range(1, clientes + 1)]
  for hilo in hilos:
    hilo.start()
  for hilo in hilos:
    hilo.join()

  asientos = list(inventario._reservas.values())
  print(f"Capacidad: {inventario.capacidad} --- Reservas confirmadas: {len(asientos)} -- Asientos: {sorted(asientos)}")
  print("Invariantes:", "OK" if inventario.revisar_invariantes() else "INVARIANTE VIOLADA hay sobreventa o asientos repetidos")


if __name__ == "__main__":
  main()