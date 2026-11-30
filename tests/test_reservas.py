import json
import socket
import sys
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config_servidor import CAPACIDAD, HOST
from inventario_asientos import Inventario
from servidor_asientos import ServerReservas


def enviar_texto(puerto, texto):
  with socket.create_connection((HOST, puerto), timeout=5) as conexion:
    conexion.sendall(texto.encode("utf-8") + b"\n")
    with conexion.makefile("rb") as lector:
      return json.loads(lector.readline())


def enviar(puerto, comando):
  return enviar_texto(puerto, json.dumps(comando))


class PruebasReservas(unittest.TestCase):
  def setUp(self):
    # Inventario y servidor nuevos en cada prueba (puerto 0 = puerto libre automático)
    self.inventario = Inventario(CAPACIDAD)
    self.servidor = ServerReservas((HOST, 0), self.inventario)
    self.puerto = self.servidor.server_address[1]
    self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
    self.hilo.start()

  def tearDown(self):
    self.servidor.shutdown()
    self.servidor.server_close()
    self.hilo.join(timeout=5)

  def reservar(self, cliente):
    return enviar(self.puerto, {"comando": "RESERVAR", "cliente": cliente})

  # Test reservar correctamente
  def test_1_reserva_correcta_devuelve_asiento_valido(self):
    respuesta = self.reservar("CLIENTE-01")
    self.assertEqual(respuesta["estado"], "CONFIRMADA")
    self.assertIn(respuesta["asiento"], [f"A{i}" for i in range(1, CAPACIDAD + 1)])

  # Test preservación de asientos cuando hay más clientes que asientos
  def test_2_mas_clientes_que_asientos(self):
    extra = 3
    estados = [self.reservar(f"CLIENTE-{i:02d}")["estado"] for i in range(1, CAPACIDAD + extra + 1)]
    self.assertEqual(estados.count("CONFIRMADA"), CAPACIDAD)
    self.assertEqual(estados.count("AGOTADO"), extra)
    self.assertTrue(self.inventario.revisar_invariantes())

  # Test reservas duplicadas
  def test_3_mismo_cliente_no_genera_dos_reservas(self):
    primera = self.reservar("CLIENTE-01")
    segunda = self.reservar("CLIENTE-01")
    self.assertEqual(primera["estado"], "CONFIRMADA")
    self.assertEqual(segunda["estado"], "YA_TIENE_RESERVA")
    self.assertEqual(self.inventario.estado()["reservadas"], 1)

  # Test protección ante comandos invalidos
  def test_4_comandos_invalidos_dan_error_y_el_servidor_sigue_vivo(self):
    invalidos = [
      "esto no es json",
      "[1, 2]",
      '{"comando": "VOLAR"}',
      '{"comando": "RESERVAR"}',
      '{"comando": "RESERVAR", "cliente": 5}',
    ]
    for texto in invalidos:
      with self.subTest(texto=texto):
        self.assertEqual(enviar_texto(self.puerto, texto)["estado"], "ERROR")
    self.assertEqual(enviar(self.puerto, {"comando": "ESTADO"})["estado"], "OK")


  # Test cierre de conexion - servidor vivo 
  def test_5_desconexion_a_mitad_de_solicitud_no_detiene_el_servidor(self):
    conexion = socket.create_connection((HOST, self.puerto), timeout=5)
    conexion.sendall(b'{"comando": "RES')  # línea incompleta
    conexion.close()
    self.assertEqual(enviar(self.puerto, {"comando": "ESTADO"})["estado"], "OK")

  # Test de invariante bajo concurrencia
  def test_6_diez_solicitudes_concurrentes_sin_sobreventa(self):
    clientes = 10
    barrera = threading.Barrier(clientes)

    def intentar(i):
      with socket.create_connection((HOST, self.puerto), timeout=5) as conexion:
        barrera.wait(timeout=5)
        solicitud = {"comando": "RESERVAR", "cliente": f"CLIENTE-{i:02d}"}
        conexion.sendall(json.dumps(solicitud).encode("utf-8") + b"\n")
        with conexion.makefile("rb") as lector:
          return json.loads(lector.readline())

    with ThreadPoolExecutor(max_workers=clientes) as pool:
      respuestas = list(pool.map(intentar, range(1, clientes + 1)))

    confirmadas = [r for r in respuestas if r["estado"] == "CONFIRMADA"]
    agotadas = [r for r in respuestas if r["estado"] == "AGOTADO"]
    asientos = [r["asiento"] for r in confirmadas]
    self.assertEqual(len(confirmadas), CAPACIDAD)
    self.assertEqual(len(agotadas), clientes - CAPACIDAD)
    self.assertEqual(len(set(asientos)), len(asientos))
    self.assertTrue(self.inventario.revisar_invariantes())

  # Test coincidendencia entre reservas e inventario 
  def test_7_estado_coincide_con_inventario_y_reservas(self):
    self.reservar("CLIENTE-01")
    self.reservar("CLIENTE-02")
    estado = enviar(self.puerto, {"comando": "ESTADO"})
    self.assertEqual(estado["capacidad"], CAPACIDAD)
    self.assertEqual(estado["reservadas"], 2)
    self.assertEqual(estado["disponibles"], CAPACIDAD - 2)
    self.assertEqual(len(estado["asientos_disponibles"]), estado["disponibles"])
    self.assertEqual(set(estado["reservas"]), {"CLIENTE-01", "CLIENTE-02"})
    self.assertEqual(estado["reservas"], self.inventario.estado()["reservas"])


if __name__ == "__main__":
  unittest.main()