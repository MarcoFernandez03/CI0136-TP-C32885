# CI0136-TP-C32885
### Variante C: Servidor concurrente de reserva de entradas con capacidad de 4. Estudiante: Marco Fernández Chacón Carné: C32885

## 1. Entorno
- Python 3.12.3 usando bibliteca estándar en Ubuntu 24.04.

## 2. Ejecución 
### Desde la raíz del repositorio
Abrir dos terminales, en este orden:
1. Terminal 1: `python servidor.py [--puerto 12000] [--capacidad 4]`
2. Terminal 2: `python simulador.py [--puerto 12000] [--clientes 10] [--capacidad 4] [--timeout 10]`

Cliente manual (opcional): `python cliente.py RESERVAR CLIENTE-X`, `python cliente.py ESTADO`, `python cliente.py CERRAR`.
Si el puerto 12000 está ocupado, usar `--puerto` en servidor, simulador y cliente.

## 3. Preparación de datos

Este proyecto no necesita archivos de muestra ni carpetas, todos los datos se generan automáticamente al ejecutar.

Los parámetros son definidos en `config_servidor.py`. Los marcados con ✔ se pueden cambiar por argumento sin tocar el código:

| Parámetro | Valor por defecto | Descripción | Argumento |
|---|---|---|---|
| `CARNE` | `C32885` | Carné de estudiante se muestra al iniciar | no |
| `CAPACIDAD` | `4` | Asientos de la función, calculada como 2 + (último dígito del carné % 3) = 2 + (5 % 3) | ✔ `--capacidad` |
| `HOST` | `127.0.0.1` | Dirección donde escucha el servidor (solo localhost) | no |
| `PUERTO` | `12000` | Puerto TCP del servidor | ✔ `--puerto` |
| `TIMEOUT_SEC` | `10` | Segundos de inactividad antes de cerrar una conexión y espera máxima del simulador | ✔ `--timeout` (solo en el simulador) |
| `MAX_MENSAJE` | `4096` | Tamaño máximo de una línea de solicitud, en bytes | no |

**Datos generados automáticamente:**
- Inventario: los asientos `A1` a `A4` se crean en memoria al iniciar el servidor, sin reservas.

- Clientes del simulador: se generan como `CLIENTE-01` hasta `CLIENTE-10`, la cantidad es configurable con el argumento `--clientes`.

- Pruebas automatizadas: cada prueba crea su propio servidor en un puerto libre y con inventario nuevo, y lo cierra al terminar.

**Reinicio de estado:** el inventario existe solo en memoria. Para volver a un estado limpio hay que detener el servidor (Ctrl+C o `CERRAR`) y volver a iniciarlo. El simulador detecta si el servidor ya tiene reservas y se detiene con un aviso.

## 4. Guion de comprobación
Es necesario reiniciar el servidor antes de cada caso (Ctrl + C).

**Caso normal:** servidor en terminal 1; `python cliente.py RESERVAR CLIENTE-01` → `{'estado': 'CONFIRMADA', 'asiento': 'A1'}`.


**Caso límite/concurrente con 10 clientes:** `python simulador.py` → 4 confirmadas, 6 agotadas, asientos únicos, todas las verificaciones `[OK]`. Repetir reiniciando el servidor


**Reintento duplicado:** el simulador lo prueba en su fase 2 → `YA_TIENE_RESERVA`.


**Casos de error:** `python cliente.py VOLAR` → `ERROR` (comando desconocido); `python cliente.py "hola" --crudo` → `ERROR` (JSON inválido); `python cliente.py RESERVAR` → `ERROR` (falta cliente). El servidor sigue funcionando.


**Cierre:** `python cliente.py CERRAR` o Ctrl+C en la terminal del servidor.

## 5. Pruebas automatizadas
`python -m unittest discover -s tests -v`
Cada prueba levanta su propio servidor en un puerto libre y con inventario nuevo, y lo detiene al terminar. No hay que iniciar nada a mano.

## 6. Finalizar y repetir
Ctrl+C o `CERRAR` en el servidor libera el puerto. Para repetir la demo desde cero, iniciar el servidor de nuevo.

## 7. Diseño

**Diagrama**
```mermaid
flowchart TD
    A[simulador_concurrencia.py / cliente_manual.py] -->|Conexión TCP, JSON por línea| B[servidor_asientos.py]
    B -->|Procesa mensaje| C[protocolo_comunicacion.py]
    C -->|Genera Reserva| D[inventario_asientos.py]
    
```

**Resumen de responsabilidades**
- ```servidor.py``` Maneja sockets e hilos.

- ```protocolo.py``` Se encarga de la tradución JSON ↔ operaciones.

- ```inventario.py``` Viven las reglas de negocio y la sincronización.

- ```simulador.py```/```cliente.py``` Vive la lógica de los clientes.

**Decisión de diseño**

El ```Lock``` se encuentra dentro de Inventario y cubre las operaciones de comprobar y asignar en una sola sección crítica. De este modo el servidor no puede olvidarse de sincronizar, permitiendo alta cohesión, y el inventario no depende de sockets, añadiendo bajo acoplamiento.

**Explicación de condición de carrera**

Sin el uso del ```Lock``` dos hilos pueden comprobar a la vez que queda un mismo asiento, por ejemplo A4, ambos ven "disponible" y ambos lo asignan. Si el ```Lock``` solo cubriera la asignación, la comprobación seguiría hecha con información vieja ya posiblemente consumida por otro hilo, por eso debe cubrir verificación y asignación juntas. 

Una demostración de la roptura de esta invariante puede ser vista ejecutando ```demo_sin_lock.py```.

**Protocolo de mensajes**

Cada mensaje es un objeto JSON en una sola línea terminada en `\n` codificado en UTF-8. El servidor responde con una línea JSON por cada solicitud. Una conexión puede enviar varias solicitudes seguidas.

| Comando | Solicitud (cliente → servidor) | Respuesta (servidor → cliente) | Cuándo ocurre |
|---|---|---|---|
| `RESERVAR` | `{"comando": "RESERVAR", "cliente": "CLIENTE-07"}` | `{"estado": "CONFIRMADA", "asiento": "A2"}` | Había asiento libre y el cliente no tenía reserva |
| `RESERVAR` | `{"comando": "RESERVAR", "cliente": "CLIENTE-07"}` | `{"estado": "AGOTADO"}` | No quedan asientos |
| `RESERVAR` | `{"comando": "RESERVAR", "cliente": "CLIENTE-07"}` | `{"estado": "YA_TIENE_RESERVA", "asiento": "A2"}` | El cliente ya tenía un asiento asignado |
| `ESTADO` | `{"comando": "ESTADO"}` | `{"estado": "OK", "capacidad": 4, "reservadas": 2, "disponibles": 2, "asientos_disponibles": ["A3", "A4"], "reservas": {"CLIENTE-07": "A2", "CLIENTE-03": "A1"}}` | Siempre |
| `CERRAR` | `{"comando": "CERRAR"}` | `{"estado": "OK", "mensaje": "Servidor cerrando"}` | Siempre; luego el servidor se detiene de forma controlada |
| *(cualquier otro)* | `{"comando": "VOLAR"}` | `{"estado": "ERROR", "mensaje": "Comando desconocido: 'VOLAR'"}` | Comando no reconocido |
| `RESERVAR` sin cliente | `{"comando": "RESERVAR"}` | `{"estado": "ERROR", "mensaje": "RESERVAR requiere el campo 'cliente' (texto no vacío)"}` | Falta `cliente`, no es texto o está vacío |
| *(texto inválido)* | `esto no es json` | `{"estado": "ERROR", "mensaje": "La solicitud no es JSON válido"}` | La línea no se puede decodificar como JSON |
| *(JSON no objeto)* | `[1, 2]` | `{"estado": "ERROR", "mensaje": "La solicitud debe ser un objeto JSON"}` | El JSON es válido pero no es un objeto |
| *(línea muy larga)* | más de 4096 bytes sin `\n` | `{"estado": "ERROR", "mensaje": "Línea demasiado larga"}` | Se cierra la conexión después de responder |

*Campos de las respuestas*

| Campo | Tipo | Significado |
|---|---|---|
| `estado` | texto | `CONFIRMADA`, `AGOTADO`, `YA_TIENE_RESERVA`, `OK` o `ERROR` |
| `asiento` | texto | Identificador del asiento asignado (`A1`, `A2`, ...) |
| `capacidad` | entero | Total de asientos de la función |
| `reservadas` | entero | Reservas confirmadas hasta el momento |
| `disponibles` | entero | Asientos libres (`disponibles + reservadas = capacidad`) |
| `asientos_disponibles` | lista de texto | Identificadores de los asientos libres |
| `reservas` | objeto | Mapa `cliente → asiento` de las reservas confirmadas |
| `mensaje` | texto | Descripción legible del error o de la acción |

*Comportamiento ante fallos de conexión*

- Si el cliente se desconecta a mitad de una solicitud, el servidor lo registra y sigue atendiendo a los demás.
- Si una conexión permanece inactiva más de 10 segundos (`TIMEOUT_SEGUNDOS`), el servidor la cierra.

**Limitaciones**
- El inventario solo vive en memoria.

- Hay un solo proceso servidor.

- El servidor no presenta autenticación.

- CERRAR puede ser enviado por cualquier cliente local.

- La simultaneidad exacta no está garantizada.


**Uso de herramientas IA**

Se hizo uso de ClaudeAI para generar ideas de código base y ayudar con el formato del ```README.md```. Ningún archivo del repositorio fue generado con inteligencia artificial, el código base generado fue escrito a mano y adaptado según lo necesario para completar el proyecto y para facilitar su comprensión. Todo el código fue leído, probado y comprendido por mi persona.