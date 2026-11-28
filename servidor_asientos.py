# Servidor TCP con hilos

import argparse
import json
import socketserver
import threading

from config_servidor import CAPACIDAD, CARNE, HOST, PUERTO, TIMEOUT_SEC, MAX_MENSAJE
from inventario_asientos import Inventario
from protocolo_comunicacion import procesar_linea

# Manejador de reservas de asientos con hilos
class ManejadorReservas(socketserver.StreamRequestHandler):
  timeout = TIMEOUT_SEC # Timeout de socket en segundos
  
  # Maneja la conexión con un cliente
  def handle(self):
    origen = f"{self.client_address[0]}:{self.client_address[1]}"
    while True:
      try:
        linea = self.rfile.readline(MAX_MENSAJE)
      except OSError: # Manejo error TCP
        print(f"[SERVIDOR] {origen}: timeout o desconexión del cliente")
        return
      if not linea:
        return # Cierre de conexión por parte del cliente
      if len(linea) >= MAX_MENSAJE and not linea.endswith(b"\n"):
        self._responder({"estado": "ERROR", "mensaje": f"El mensaje excede el tamaño máximo de {MAX_MENSAJE} bytes"})
        return

      print(f"[SERVIDOR] {origen}: {linea.decode('utf-8').strip()}")
      respuesta, cerrar = procesar_linea(linea, self.server.inventario)
      print(f"[SERVIDOR] {origen}: {json.dumps(respuesta)}")
      if not self._responder(respuesta):
        print(f"[SERVIDOR] {origen}: error al enviar la respuesta al cliente")
        return
      
      if cerrar:
        threading.Thread(target=self.server.shutdown, daemon=True).start() # Cierra el servidor
        return

  # Responde al cliente con un mensaje JSON
  def _responder(self, respuesta):
    try:
      self.wfile.write((json.dumps(respuesta) + "\n").encode("utf-8"))
      return True
    except OSError: # Manejo error TCP
      return False

# Servidor TCP con hilos para manejar reservas de asientos
class ServerReservas(socketserver.ThreadingTCPServer):
  allow_reuse_address = True # Reutiliza la dirección del socket
  daemon_threads = True # Hilos demonio para cerrar con el servidor
  request_queue_size = 32 # Tamaño de la cola de solicitudes, mínimo 10    

  def __init__(self, direccion, inventario):
    self.inventario = inventario
    super().__init__(direccion, ManejadorReservas)

def main():
  # Lector de argumentos de línea de comandos
  parser = argparse.ArgumentParser(description="Servidor de reservas de asientos")
  parser.add_argument("--puerto", type=int, default=PUERTO)
  parser.add_argument("--capacidad", type=int, default=CAPACIDAD)
  args = parser.parse_args()

  try:
    servidor = ServerReservas((HOST, args.puerto), Inventario(args.capacidad))
  except OSError as error:
    print(f"No se pudo abrir el puerto {args.puerto}: {error}")
    return 1

  print(f"Servidor de reservas | Carné: {CARNE} | Capacidad: {args.capacidad} | Puerto: {args.puerto}")
  print("Para detener el servidor presione Ctrl+C o envíe el comando CERRAR desde un cliente")

  try:
    servidor.serve_forever()
  except KeyboardInterrupt:
    print("\n[SERVIDOR] Detenido por el usuario")
  finally:
    servidor.server_close()
    print("[SERVIDOR] Cerrado correctamente")
  return 0

if __name__ == "__main__":
  raise SystemExit(main())