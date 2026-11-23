# Archivo de configuración del servidor para el proyecto

CARNE = "C32885"

# Capacidad = 2 + (ultimo dígito del carné % 3)
CAPACIDAD = 2 + (int(CARNE[-1]) % 3)

# Host en localhost
HOST = "127.0.0.1"

# Puerto configurable
PUERTO = 5000

# Timeout TCP
TIMEOUT_SEC = 10

# Maximo de línea por mensaje
MAX_MENSAJE = 4096