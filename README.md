# Flashpoint: Prehistoric Breakfast Rescue

Proyecto de Modelación de Sistemas Multiagentes con Gráficas Computacionales (TC2008B).

Simulación inspirada en Flash Point: Fire Rescue, donde seis cavernícolas rescatan huevos de dinosaurio de una cueva volcánica.

## Equipo

- Víctor Hugo Esquivel Feregrino - A01708849
- Luis Fernando Tena Ortega - A01708712

## Implementación

- Python 3.12 y Mesa 3.5.0.
- Unity 6.6 (6000.6.8f1) y C#.
- Comunicación cliente-servidor mediante HTTP y JSON.
- Estrategias Random y A*.
- Visualización de agentes, lava, puertas y daño estructural.

## Instalación

Desde la raíz del repositorio:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r python\requirements.txt
~~~

## Ejecución

Estrategia Random:

~~~powershell
.\.venv\Scripts\python.exe python\tc2008B_server.py --estrategia random --semilla 27
~~~

Estrategia A*:

~~~powershell
.\.venv\Scripts\python.exe python\tc2008B_server.py --estrategia astar --semilla 1
~~~

Ejecutar un servidor a la vez. Abrir el proyecto Unity ubicado en unity/Flash Point Breakfast Rescue, seleccionar Assets/Scenes/Main.unity y pulsar Play.

El servidor utiliza el puerto 8585.

## Comparación de estrategias

~~~powershell
.\.venv\Scripts\python.exe python\comparar_estrategias.py --semillas 200 --limite 500
~~~

| Métrica | Random | A* |
|---|---:|---:|
| Partidas | 200 | 200 |
| Victorias | 94% | 100% |
| Rescates promedio | 6.845 | 7 |
| Pérdidas promedio | 1.095 | 0.005 |
| Daño promedio | 10.535 | 0.165 |
| Rondas promedio | 92.05 | 13.055 |

Los resultados corresponden a la muestra experimental realizada.

![Comparación de estrategias](python/resultados/comparacion.png)

## Estructura

- unity/: visualización y proyecto Unity.
- python/: modelo, agentes, servidor y experimentación.
- docs/: documentación y referencias.

## Documentación

- [Implementación y consideraciones técnicas](python/README.md)
- [Resultados experimentales](python/resultados/)
- [Referencias](docs/README.md)
- [Documento de avance](https://docs.google.com/document/d/1CgF76q8ODBcBNcsgTugBptV36PMenR7l90USv5Lfjoo/edit?usp=sharing)

## Reconocimiento

OpenAI apoyó en consulta y elaboración y pulido de la simulación en Unity y en pruebas.
