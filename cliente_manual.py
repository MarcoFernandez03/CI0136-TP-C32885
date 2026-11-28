import argparse
import json
import socket

from config_servidor import HOST, PUERTO, TIMEOUT_SEC, MAX_MENSAJE

# Abre conexión, envía una línea y recibe una línea de respuesta
def enviar_linea(puerto, texto, timeout=TIMEOUT_SEC):
  with socket.create_connection((HOST, puerto), timeout=timeout) as sock:
    sock.sendall(texto.encode("utf-8") + b"\n") # Envío de datagramas
    with sock.makefile("rb") as lector:
      linea = lector.readline().decode("utf-8").strip()
    if not linea:
      raise ConnectionError("No se recibió respuesta del servidor o el servidor cerró la conexión sin responder")
    return linea

# Envía un comando JSON y recibe la respuesta JSON
def enviar_comando(puerto, comando, timeout=TIMEOUT_SEC):
  return json.loads(enviar_linea(puerto, json.dumps(comando), timeout))

def main():
  parser = argparse.ArgumentParser(description="Cliente manual para el servidor de reservas de asientos")
  parser.add_argument("accion", help="Acción a realizar: RESERVAR, ESTADO o CERRAR, texto libre con --crudo")
  parser.add_argument("cliente", nargs="?", help="Nombre del cliente o identificador para la acción RESERVAR")
  parser.add_argument("--crudo", action="store_true", help="Envía el texto tal cual, sin procesar como JSON")
  parser.add_argument("--puerto", type=int, default=PUERTO)
  args = parser.parse_args()

  try:
    if args.crudo:
      print(enviar_linea(args.puerto, args.accion))
    else:
      comando = {"comando": args.accion}
      if args.cliente:
        comando["cliente"] = args.cliente
      print(enviar_comando(args.puerto, comando))
  except(OSError, ConnectionError) as error:
    print(f"No se pudo conectar con el servidor en {HOST}:{args.puerto}: {error}")
    return 1
  return 0

if __name__ == "__main__":
  raise SystemExit(main())
        