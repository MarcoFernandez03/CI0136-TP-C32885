# Protocolo de comunicación json entre servidor y cliente

import json

# Manejador generico de errores.
def _error(mensaje):
  return {"estado": "ERROR", "mensaje": mensaje}

# Procesador de línea JSON a respuesta.
def procesar_linea(linea, inventario):
  try:
    if isinstance(linea, bytes):
      linea = linea.decode("utf-8")
    mensaje = json.loads(linea)
  except ValueError:
    return _error("No es un mensaje JSON valido"), False

  if not isinstance(mensaje, dict):
    return _error("La solicitud debe ser un objeto JSON"), False

  comando = mensaje.get("comando")

  # Comando de reserva de asiento
  if comando == "RESERVAR":
    cliente = mensaje.get("cliente")
    if not isinstance(cliente, str) or not cliente.strip():
      return _error("El campo 'cliente' debe ser una cadena no vacía"), False
    return inventario.reservar(cliente), False

  # Comando de obtención del estado
  if comando == "ESTADO":
    return {"estado": "OK", **inventario.estado()}, False

  # Comando de cierre del servidor
  if comando == "CERRAR":
    return {"estado": "OK", "mensaje": "Servidor cerrando"}, True

  return _error(f"Comando desconocido: {comando!r}"), False