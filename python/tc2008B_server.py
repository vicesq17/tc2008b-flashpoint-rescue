# TC2008B Modelación de Sistemas Multiagentes con gráficas computacionales
# Python server to interact with Unity via POST
# Sergio Ruiz-Loza, Ph.D. March 2021

from http.server import BaseHTTPRequestHandler, HTTPServer
import logging
import json
from simulacion import CuevaModel, CavernicolaRandom

# Instancia del modelo del juego
modelo_juego = CuevaModel(num_cavernicolas=6)

class Server(BaseHTTPRequestHandler):
    
    def _set_response(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
    def do_GET(self):
        self._set_response()
        self.wfile.write(json.dumps({"status": "Servidor activo"}).encode('utf-8'))

    def do_POST(self):
        global modelo_juego

        content_length = int(self.headers.get('Content-Length', 0))
        post_body = self.rfile.read(content_length).decode('utf-8') if content_length > 0 else ""

        # Al darle play en Unity, reinicia la partida desde cero
        if "init" in post_body:
            modelo_juego = CuevaModel(num_cavernicolas=6)
        elif not modelo_juego.game_over:
            modelo_juego.step()

        # Extrae la posición de los 6 agentes
        lista_agentes = []
        for agente in modelo_juego.agents:
            if isinstance(agente, CavernicolaRandom):
                lista_agentes.append({
                    "id": agente.unique_id,
                    "x": agente.pos[0],
                    "y": agente.pos[1],
                    "cargando_huevo": agente.cargando_huevo,
                    "ruta": [{"x": paso[0], "y": paso[1]} for paso in agente.ruta_turno]
                })
        lista_humo = []
        lista_lava = []
        for (x, y), estado in modelo_juego.estado_casillas.items():
            if estado == "humo":
                lista_humo.append({"x": x, "y": y})
            elif estado == "lava":
                lista_lava.append({"x": x, "y": y})
        lista_nidos = [{"x": x, "y": y} for (x, y) in modelo_juego.puntos_interes.keys()]
        lista_huevos_rotos = [{"x": x, "y": y} for (x, y) in modelo_juego.huevos_rotos]

        # Estructuración de la información que se enviará a Unity
        estado_juego = {
            "step": modelo_juego.steps,
            "agentes": lista_agentes,
            "humo": lista_humo,
            "lava": lista_lava,
            "nidos": lista_nidos,
            "huevos_rotos": lista_huevos_rotos,
            "huevos_rescatados": modelo_juego.huevos_rescatados,
            "huevos_perdidos": modelo_juego.huevos_perdidos,
            "dano_estructura": modelo_juego.dano_estructura,
            "game_over": modelo_juego.game_over,
            "victoria": modelo_juego.victoria
        }

        self._set_response()
        self.wfile.write(json.dumps(estado_juego).encode('utf-8'))


def run(server_class=HTTPServer, handler_class=Server, port=8585):
    logging.basicConfig(level=logging.INFO)
    server_address = ('', port)
    httpd = HTTPServer(server_address, Server)
    logging.info("Starting httpd...\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    httpd.server_close()
    logging.info("Stopping httpd...\n")

if __name__ == '__main__':
    from sys import argv
    if len(argv) == 2:
        run(port=int(argv[1]))
    else:
        run()