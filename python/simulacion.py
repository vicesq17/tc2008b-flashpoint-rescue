# Requiere Mesa == 3.5
# Importamos las clases que se requieren para manejar los agentes (Agent) y su entorno (Model).
# Cada modelo puede contener múltiples agentes.
from mesa import Agent, Model

# Debido a que pueden haber más de un agente por celda, elegimos ''MultiGrid''.
from mesa.space import MultiGrid

# Haremos uso de ''DataCollector'' para obtener información de cada paso de la simulación.
from mesa.datacollection import DataCollector

# Haremos uso de ''batch_run'' para ejecutar varias simulaciones
from mesa.batchrunner import batch_run

# Importamos los siguientes paquetes para el mejor manejo de valores numéricos.
import heapq
from time import perf_counter
import numpy as np
import pandas as pd
import seaborn as sns


class CavernicolaRandom(Agent):
    def __init__(self, model, pos_inicial=None):
        super().__init__(model)
        self.pos_inicial = pos_inicial
        self.estado = "buscandoHuevo" # buscandoHuevo/extrayendoHuevo/extinguiendoLava/demoliendo
        self.cargando_huevo = False
        self.puntos_accion = 0
        # Métricas de seguimiento
        self.huevos_rescatados = 0
        self.pasos_dados = 0
        self.ruta_turno = []

    def move(self, destino, costo):
        self.model.grid.move_agent(self, destino)
        self.ruta_turno.append(destino)
        self.puntos_accion -= costo
        self.pasos_dados += 1

        self.model.revelar_punto_interes(self.pos, self)

        if self.cargando_huevo and self.model.es_campamento(self.pos):
            self.cargando_huevo = False
            self.estado = "buscandoHuevo"
            self.huevos_rescatados += 1
            self.model.registrar_rescate()

    def step(self):
        self.ruta_turno = []
        self.puntos_accion += 4
        while self.puntos_accion > 0 and not self.model.game_over:
            acciones_disponibles = []
            movimientos = self.obtener_movimientos_validos()
            if movimientos:
                acciones_disponibles.append("mover")
            puerta = self.puertas_cerradas_vecinas()
            if puerta:
                acciones_disponibles.append("abrir_puerta")
            lavas = self.lava_vecina()
            if lavas:
                acciones_disponibles.append("extinguir_lava")

            if not acciones_disponibles:
                break
            accion = self.random.choice(acciones_disponibles)
            if accion=="mover":
                destino, costo = self.random.choice(movimientos)
                self.move(destino, costo)
            elif accion=="abrir_puerta":
                self.abre_puerta(puerta)
            elif accion=="extinguir_lava":
                lava = self.random.choice(lavas)
                self.extingue_lava(lava)

    # Obtiene las casillas vecinas válidad y su costo
    def obtener_movimientos_validos(self):
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)
        opciones = []
        for vecino in vecinos:
            # Comprueba con el modelo si no hay un muro o una puerta que se interponga
            if self.model.puede_ir(self.pos, vecino):
                costo = self.costo_movimiento(vecino)
                if self.puntos_accion >= costo:
                    opciones.append((vecino, costo))
        return opciones

    def costo_movimiento(self, vecino):
        return 1 + int(self.cargando_huevo) + int(self.model.es_lava(vecino))

    def puertas_cerradas_vecinas(self):
        if self.puntos_accion < 1:
            return
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)
        puerta_cerrada = None
        for vecino in vecinos:
            if self.model.es_puerta_cerrada(self.pos, vecino):
                puerta_cerrada = vecino
        return puerta_cerrada

    def lava_vecina(self):
        if self.puntos_accion < 2:
            return []
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=True)
        charcos_lava = [pos for pos in vecinos if self.model.es_lava(pos) and (pos == self.pos or self.model.puede_ir(self.pos, pos))]
        return charcos_lava

    def abre_puerta(self, puerta):
        self.model.abrir_puerta(self.pos, puerta)
        self.puntos_accion -= 1

    def extingue_lava(self, casilla_lava):
        self.model.extinguir_lava(casilla_lava)
        self.puntos_accion -= 2


class CavernicolaAStar(CavernicolaRandom):
    def siguiente_paso(self, objetivos):
        # Un movimiento siempre cuesta al menos un PA. Manhattan no sobreestima.
        def heuristica(pos):
            return min(abs(pos[0]-x) + abs(pos[1]-y) for x, y in objetivos)

        pendientes = [(heuristica(self.pos), 0, self.pos)]
        costos = {self.pos: 0}
        anterior = {}
        while pendientes:
            _, costo, pos = heapq.heappop(pendientes)
            if costo != costos[pos]:
                continue
            if pos in objetivos:
                while pos in anterior and anterior[pos] != self.pos:
                    pos = anterior[pos]
                return pos
            for vecino in self.model.grid.get_neighborhood(pos, False):
                puerta = self.model.es_puerta_cerrada(pos, vecino)
                if not puerta and not self.model.puede_ir(pos, vecino):
                    continue
                nuevo = costo + self.costo_movimiento(vecino) + int(puerta)
                if nuevo < costos.get(vecino, float("inf")):
                    anterior[vecino] = pos
                    costos[vecino] = nuevo
                    heapq.heappush(pendientes, (nuevo + heuristica(vecino), nuevo, vecino))
        return None

    def step(self):
        self.ruta_turno = []
        self.puntos_accion += 4
        while self.puntos_accion > 0 and not self.model.game_over:
            objetivos = ({pos for pos in self.model.estado_casillas if self.model.es_campamento(pos)}
                         if self.cargando_huevo else set(self.model.puntos_interes))
            objetivos.discard(self.pos)
            destino = self.siguiente_paso(objetivos) if objetivos else None
            if destino and self.model.es_puerta_cerrada(self.pos, destino):
                self.abre_puerta(destino)
                continue
            movimientos = dict(self.obtener_movimientos_validos())
            if destino in movimientos:
                self.move(destino, movimientos[destino])
            elif destino is not None:
                break  # Acumular PA para el siguiente turno.
            elif movimientos:
                destino = self.random.choice(list(movimientos))
                self.move(destino, movimientos[destino])
            else:
                break


class CuevaModel(Model):
    def __init__(self, num_cavernicolas=6, estrategia="random", rng=None):
        super().__init__(rng=rng)
        self.inicio = perf_counter()
        clase_agente = {"random": CavernicolaRandom, "astar": CavernicolaAStar}[estrategia]
        self.num_cavernicolas = num_cavernicolas
        self.grid = MultiGrid(width=10, height=8, torus=False)
        self.paredes = {}
        self.impactos_pared = {}
        self.estado_casillas = {}
        self.puntos_interes = {}
        self.huevos_rotos = set()
        self.huevos_rescatados = 0
        self.huevos_perdidos = 0
        self.dano_estructura = 0
        self.game_over = False
        self.victoria = False
        self.config_inicial()

        posiciones_iniciales = [(6, 0), (0, 2), (0, 3), (9, 4), (9, 5), (3, 7)]
        for i in range(self.num_cavernicolas):
            agente = clase_agente(self, pos_inicial=posiciones_iniciales[i])
            self.grid.place_agent(agente, posiciones_iniciales[i])

        self.datacollector = DataCollector(model_reporters={"Rescatados": "huevos_rescatados",
                                                            "Perdidos": "huevos_perdidos",
                                                            "Daño": "dano_estructura",
                                                            "Resultado": lambda m: ("victoria" if m.victoria else "derrota") if m.game_over else "limite",
                                                            "Rondas": "steps",
                                                            "Segundos": lambda m: perf_counter() - m.inicio})

    # Registra todos los muros y puertas entre dos casillas
    def agregar_pared(self, pos1, pos2, tipo):
        llave = tuple(sorted([pos1, pos2]))
        self.paredes[llave] = tipo

    # Configura todos los elementos para el inicio de una partida
    def config_inicial(self):
        for x in range(10):
            for y in range(8):
                self.estado_casillas[(x, y)] = "limpio"
        # Puntos de interés iniciales
        pi_iniciales = {(2, 2): "huevo", (6, 2): "falsa_alarma", (5, 2): "huevo"}
        for pos, tipo in pi_iniciales.items():
            self.puntos_interes[pos] = tipo
        # Colocación de todas las paredes y puertas del tablero
        estructuras = [((1, 0), (1, 1), "muro"), ((2, 0), (2, 1), "muro"), ((3, 0), (3, 1), "muro"), ((4, 0), (4, 1), "muro"), ((5, 0), (5, 1), "muro"), ((6, 0), (6, 1), "puerta_abierta"), ((7, 0), (7, 1), "muro"), ((8, 0), (8, 1), "muro"), ((0, 1), (1, 1), "muro"), ((3, 1), (4, 1), "puerta_cerrada"), ((5, 1), (6, 1), "muro"), ((8, 1), (9, 1), "muro"), ((0, 2), (1, 2), "muro"), ((3, 2), (4, 2), "muro"), ((5, 2), (6, 2), "puerta_cerrada"), ((8, 2), (9, 2), "muro"), ((3, 2), (3, 3), "muro"), ((4, 2), (4, 3), "muro"), ((5, 2), (5, 3), "muro"), ((6, 2), (6, 3), "muro"), ((7, 2), (7, 3), "muro"), ((8, 2), (8, 3), "puerta_cerrada"), ((0, 3), (1, 3), "puerta_abierta"), ((2, 3), (3, 3), "puerta_cerrada"), ((6, 3), (7, 3), "muro"), ((8, 3), (9, 3), "muro"), ((0, 4), (1, 4), "muro"), ((2, 4), (3, 4), "muro"), ((6, 4), (7, 4), "puerta_cerrada"), ((8, 4), (9, 4), "puerta_abierta"), ((1, 4), (1, 5), "muro"), ((2, 4), (2, 5), "muro"), ((3, 4), (3, 5), "muro"), ((4, 4), (4, 5), "puerta_cerrada"), ((5, 4), (5, 5), "muro"), ((6, 4), (6, 5), "muro"), ((7, 4), (7, 5), "muro"), ((8, 4), (8, 5), "muro"), ((0, 5), (1, 5), "muro"), ((5, 5), (6, 5), "muro"), ((7, 5), (8, 5), "muro"), ((8, 5), (9, 5), "muro"), ((0, 6), (1, 6), "muro"), ((5, 6), (6, 6), "puerta_cerrada"), ((7, 6), (8, 6), "puerta_cerrada"), ((8, 6), (9, 6), "muro"), ((1, 6), (1, 7), "muro"), ((2, 6), (2, 7), "muro"), ((3, 6), (3, 7), "puerta_abierta"), ((4, 6), (4, 7), "muro"), ((5, 6), (5, 7), "muro"), ((6, 6), (6, 7), "muro"), ((7, 6), (7, 7), "muro"), ((8, 6), (8, 7), "muro")]
        for pos1, pos2, tipo in estructuras:
            self.agregar_pared(pos1, pos2, tipo)

    def puede_ir(self, pos1, pos2):
        llave = tuple(sorted([pos1, pos2]))
        obstaculo = self.paredes.get(llave, "libre")
        if obstaculo == "muro" or obstaculo == "puerta_cerrada":
            return False
        return True

    def es_puerta_cerrada(self, pos1, pos2):
        llave = tuple(sorted([pos1, pos2]))
        return self.paredes.get(llave) == "puerta_cerrada"

    def es_lava(self, pos):
        return self.estado_casillas.get(pos) == "lava"

    def es_campamento(self, pos):
        x, y = pos
        return x==0 or x==9 or y==0 or y==7

    def abrir_puerta(self, pos1, pos2):
        llave = tuple(sorted([pos1, pos2]))
        if self.paredes.get(llave) == "puerta_cerrada":
            self.paredes[llave] = "puerta_abierta"

    def extinguir_lava(self, pos):
        self.estado_casillas[pos] = "limpio"

    def revelar_punto_interes(self, pos, agente):
        if pos in self.puntos_interes:
            tipo = self.puntos_interes[pos]
            del self.puntos_interes[pos] # Lo elimina del mapa
            if tipo == "falsa_alarma":
                self.huevos_rotos.add(pos)
                # Se revela que era un huevo roto
                print("Falsa alarma, el huevo estaba roto")
            elif tipo == "huevo":
                agente.cargando_huevo = True
                agente.estado = "extrayendoHuevo"

    def registrar_rescate(self):
        self.huevos_rescatados += 1
        if self.huevos_rescatados >= 7:
            self.victoria = True
            self.game_over = True

    def propagar_lava(self):
        if self.game_over:
            return
        x = self.random.randint(1, 8)
        y = self.random.randint(1, 6)
        destino = (x, y)
        estado_actual = self.estado_casillas.get(destino, "limpio")

        if estado_actual == "limpio":
            self.estado_casillas[destino] = "humo"
        elif estado_actual == "humo":
            self.estado_casillas[destino] = "lava"
            self.huevos_rotos.discard(destino)
        elif estado_actual == "lava":
            self.explota(destino)
        self.propagacion()

    def propagacion(self):
        cambio = True
        while cambio:
            cambio = False
            for pos, estado in list(self.estado_casillas.items()):
                if estado == "humo":
                    vecinos = self.grid.get_neighborhood(pos, moore=False, include_center=False)
                    if any(self.estado_casillas.get(v) == "lava" and self.puede_ir(pos, v) for v in vecinos):
                        self.estado_casillas[pos] = "lava"
                        self.huevos_rotos.discard(pos)
                        cambio = True

    def explota(self, pos_origen):
        agentes_en_casilla = self.grid.get_cell_list_contents([pos_origen])
        for agente in agentes_en_casilla:
            if isinstance(agente, CavernicolaRandom):
                if agente.cargando_huevo:
                    agente.cargando_huevo = False
                    agente.estado = "buscandoHuevo"
                    self.huevos_perdidos += 1
                    if self.huevos_perdidos >= 4:
                        self.game_over = True
                    print(f'un huevo que cargaba el agente {agente.unique_id} fue quebrado')
                self.grid.move_agent(agente, agente.pos_inicial)
                agente.ruta_turno.append(agente.pos_inicial)
                print(f'El agente {agente.unique_id} fue alcanzado por una explosion')
        
        if self.game_over:
            return

        direcciones = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        for dx, dy in direcciones:
            x, y = pos_origen
            nx, ny = x+dx, y+dy
            pos_vecina = (nx, ny)
            if not (1 <= nx <= 8 and 1 <= ny <= 6):
                continue
            llave_pared = tuple(sorted([pos_origen, pos_vecina]))
            estado_pared = self.paredes.get(llave_pared, "libre")
            if estado_pared in ["muro", "puerta_cerrada"]:
                self.dano_estructura += 1
                if estado_pared == "muro":
                    self.impactos_pared[llave_pared] = self.impactos_pared.get(llave_pared, 0) + 1
                if estado_pared == "puerta_cerrada":
                    self.paredes[llave_pared] = "puerta_abierta"
                if self.dano_estructura >= 25:
                    self.game_over = True
                    self.victoria = False
                    print("La cueva se ha derrumbado")
                    break
            else:
                self.estado_casillas[pos_vecina] = "lava"
                self.huevos_rotos.discard(pos_vecina)
                if pos_vecina in self.puntos_interes:
                    if self.puntos_interes[pos_vecina] == "huevo":
                        self.huevos_perdidos += 1
                        print(f'un huevo se ha quemado en {pos_vecina}. Perdidos: {self.huevos_perdidos}')
                        if self.huevos_perdidos >= 4:
                            self.game_over = True
                            self.victoria = False
                            print("Se han quemado ya 4 huevos")
                            break
                    del self.puntos_interes[pos_vecina]

    def reponer_pi(self):
        if len(self.puntos_interes) < 3:
            casillas_disponibles = [(x, y) for x in range(1, 9)
                                    for y in range(1, 7)
                                    if self.estado_casillas.get((x, y)) == "limpio" and (x, y) not in self.puntos_interes and (x, y) not in self.huevos_rotos]
            if casillas_disponibles:
                nueva_pos = self.random.choice(casillas_disponibles)
                tipo_pi = self.random.choice(["huevo", "falsa_alarma"])
                self.puntos_interes[nueva_pos] = tipo_pi
                print(f'nuevo punto de interes en {nueva_pos}')

    def step(self):
        if self.game_over:
            return

        self.huevos_rotos.clear()
        self.agents.do("step")
        self.propagar_lava()
        if not self.game_over:
            self.reponer_pi()
        self.running = not self.game_over
        self.datacollector.collect(self)