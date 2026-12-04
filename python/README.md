# Python / Mesa

Base para implementar la simulación con Mesa y la comunicación con Unity.

Desde la raíz del repositorio, ejecuta una estrategia a la vez en PowerShell.

~~~powershell
.\.venv\Scripts\python.exe python\tc2008B_server.py --estrategia random --semilla 27
.\.venv\Scripts\python.exe python\tc2008B_server.py --estrategia astar --semilla 1
~~~

Abre `Assets/Scenes/Main.unity` y pulsa Play. Unity envía `init` al puerto 8585 y pide un turno por POST. Para cambiar de estrategia, sal de Play, cierra el servidor con Ctrl+C, ejecuta el segundo comando y vuelve a pulsar Play. Sin argumentos se usa Random y una semilla nueva. El argumento posicional del puerto sigue disponible.

Random y A* usan las mismas acciones, el mismo presupuesto y las mismas reglas. A* planifica sobre vecinos ortogonales con una cola de prioridad. Suma el costo de moverse, el recargo de llevar huevo o entrar a lava y el PA de abrir una puerta cerrada. Estima lo que falta con la distancia Manhattan al objetivo más cercano. Busca las coordenadas de los puntos de interés sin consultar su contenido. Al cargar un huevo busca el perímetro de rescate definido por el modelo.

Cada impacto contra un muro se cuenta por borde en Mesa. El primero muestra el muro dañado y el segundo muestra los escombros. Esta distinción es visual: se conserva la regla original de paso y explosión del muro. Las puertas abiertas sí cambian la transitabilidad. Unity aplica los transforms del prefab al cambiar el estado y mantiene los objetos originales de la escena.

Para reproducir la comparación con Mesa 3.5.0:

~~~powershell
.\.venv\Scripts\python.exe python\comparar_estrategias.py --semillas 200 --limite 500
~~~

Cada estrategia usa las semillas 0 a 199. Las acciones y el entorno consumen el generador del modelo, por lo que una misma semilla no impone la misma secuencia de incendios una vez que las decisiones divergen. Se registra la última observación de cada partida. `limite` indica que la partida seguía activa al alcanzar el tope. Los segundos miden inicialización y cálculo del modelo en un proceso, sin la animación ni el servidor. Los resultados se escriben en `python/resultados`.
