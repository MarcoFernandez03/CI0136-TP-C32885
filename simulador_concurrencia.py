import argparse
import json
import socket
import threading

from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from cliente_manual import enviar_comando
from config_servidor import HOST, PUERTO, TIMEOUT_SEC, MAX_MENSAJE, CAPACIDAD, CARNE

# Proceso para un cliente, barrera de espera antes de enviar un mensaje RESERVA
def cliente_reserva(nombre, puerto, barrera, timeout):
  try:
    with socket.create_connection((HOST, puerto), timeout=timeout) as sock:
      barrera.wait(timeout=timeout) # Barrera para forzar envio de mensajes al servidor a la vez
      solicitudJSON = {"comando": "RESERVAR", "cliente": nombre}
      sock.sendall(json.dumps(solicitudJSON).encode("utf-8")+b"\n")
      with sock.makefile("rb") as lector:
        linea = lector.readline()
    respuesta = json.loads(linea)
  except(OSError, ValueError, threading.BrokenBarrierError) as error:
    respuesta = {"estado": "FALLO", "mensaje": str(error)}
  return nombre, respuesta

def ejecutar(puerto, clientes, capacidad, timeout):
  print(f"Simulador de conexiones concurrentes --- Carnet: {CARNE} --- Clientes: {clientes} --- Capacidad esperada de la simulación: {capacidad}")

  # Mensaje de advertencia por si el servidor aún se encuentra corriendo y ya tiene reservas hechas
  revision_previa = enviar_comando(puerto, {"comando": "ESTADO"}, timeout)
  if revision_previa["reservadas"] != 0:
    print("El servidor ya estaba en ejecución y tiene reservas. Reinícielo para una ejecución con datos limpios")
    return 1

  # Barrera con espacio para todos los hilos
  barrera = threading.Barrier(clientes)

  nombres = [f"CLIENTE-{i:02d}" for i in range(1, clientes + 1)]
  # Creación de una pool de hilos de tamaño clientes
  with ThreadPoolExecutor(max_workers=clientes) as pool:
    # Asignación de un nombre n sacado de nombres a cada hilo a ejecutar
    resultados = list(pool.map(lambda n: cliente_reserva(n, puerto, barrera, timeout), nombres))

  # Contador de los distintos estados de los asientos
  contador_estados = Counter(r["estado"] for _, r in resultados)
  clientes_confirmados = [(n, r["asiento"]) for n, r in resultados if r["estado"] == "CONFIRMADA"]
  asientos = [a for _, a in clientes_confirmados]
  for nombre, respuesta in resultados:
    print(f"{nombre}: {respuesta}")

  # Generar solicitudes duplicadas
  es_duplicado = True
  if clientes_confirmados:
    solicitud_repetida = enviar_comando(puerto, {"comando": "RESERVAR", "cliente": clientes_confirmados[0][0]}, timeout)
    es_duplicado = solicitud_repetida["estado"] == "YA_TIENE_RESERVA"
    print(f"Reenvio de solicitud de {clientes_confirmados[0][0]}: {solicitud_repetida}")

  estado_final = enviar_comando(puerto, {"comando": "ESTADO"}, timeout)

  print("Resumen de datos de la simulación")
  print(f"Solicitudes enviadas : {clientes}")
  print(f"Confirmadas          : {contador_estados['CONFIRMADA']} (asientos: {sorted(asientos)}) De {min(capacidad, clientes)} esperadas")
  print(f"Agotado              : {contador_estados['AGOTADO']}")
  print(f"Duplicadas           : {contador_estados['YA_TIENE_RESERVA']}")
  print(f"Fallos de conexión   : {contador_estados['FALLO']}")
  print(f"Capacidad final      : {estado_final['capacidad']} De {estado_final['disponibles'] + estado_final['reservadas']} esperadas "
        f"(reservadas {estado_final['reservadas']}, disponibles {estado_final['disponibles']})")

def main():
  parser = argparse.ArgumentParser(description="Simulador de clientes concurrentes")
  parser.add_argument("--puerto", type=int, default=PUERTO)
  parser.add_argument("--clientes", type=int, default=10)
  parser.add_argument("--capacidad", type=int, default=CAPACIDAD)
  parser.add_argument("--timeout", type=float, default=TIMEOUT_SEC)
  args = parser.parse_args()
  try:
      return ejecutar(args.puerto, args.clientes, args.capacidad, args.timeout)
  except (OSError, ValueError) as error:
      print(f"No se pudo comunicar con el servidor en el puerto {args.puerto}: {error}")
      return 1


if __name__ == "__main__":
    raise SystemExit(main())