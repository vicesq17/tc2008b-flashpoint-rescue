// TC2008B Modelación de Sistemas Multiagentes con gráficas computacionales
// C# client to interact with Python server via POST
// Sergio Ruiz-Loza, Ph.D. March 2021

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;
using TMPro;
 
[System.Serializable]
public class CoordData
{
    public int x;
    public int y;
}

// 1. Estructuras de datos que coinciden con el JSON enviado desde Python
[System.Serializable]
public class AgentData
{
    public int id;
    public int x;
    public int y;
    public bool cargando_huevo;
    public List<CoordData> ruta;
}

[System.Serializable]
public class EstructuraData
{
    public string borde;
    public int estado;
}

[System.Serializable]
public class GameStateData
{
    public List<EstructuraData> estructuras;
    public int step;
    public List<AgentData> agentes;
    public List<CoordData> humo;
    public List<CoordData> lava;
    public List<CoordData> nidos;
    public List<CoordData> huevos_rotos;
    public int huevos_rescatados;
    public int huevos_perdidos;
    public int dano_estructura;
    public bool game_over;
    public bool victoria;
}

public class WebClient : MonoBehaviour
{
    [Header("Configuracion de red")]
    public string serverUrl = "http://localhost:8585";
    public float tiempoEntreTurnos = 1.0f; // Segundos entre cada paso

    [Header("Conversión del mapa 3D")]
    public float origenX = -44.0f; // Coordenada X de la casilla (0,0)
    public float origenY = 1.0f; // Altura del suelo Y
    public float origenZ = 35.0f; // Coordenada Z de la casilla (0,0)
    public float espaciado = 10.0f; // Tamaño de casilla (10x10)
    public bool invertirZ = false; // Marcar True en Inspector si el eje Z avanza invertido

    [Header("Agentes")]
    public GameObject[] cavernicolaObjects;

    [Header("Prefabs del tablero")]
    public GameObject humoPrefab;
    public GameObject lavaPrefab;
    public GameObject nidoPrefab;
    public GameObject huevoEnteroPrefab;
    public GameObject huevoRotoPrefab;
    public float alturaSuelo = 1.2f;
    public float alturaHuevoCargado = 1.1f;

    private List<GameObject> Humos = new List<GameObject>();
    private List<GameObject> Lavas = new List<GameObject>();
    private List<GameObject> Nidos = new List<GameObject>();
    private List<GameObject> HuevosRotos = new List<GameObject>();
    private GameObject[] huevosCargados;
    private Coroutine[] corrutinasMovimiento;

    [Header("IU")]
    public TextMeshProUGUI rondaText;
    public TextMeshProUGUI rescatadosText;
    public TextMeshProUGUI perdidosText;
    public TextMeshProUGUI derrumbeText;
    public TextMeshProUGUI endgameText;

    public GameObject paredIntacta, paredDanada, paredDestruida, puertaCerrada, puertaAbierta;
    private Dictionary<string, Transform> estructuras = new Dictionary<string, Transform>();
    private Dictionary<string, int> estados = new Dictionary<string, int>();

    void RegistrarEstructuras(string grupo)
    {
        foreach (Transform estructura in GameObject.Find(grupo).transform)
        {
            string borde = estructura.name.Substring(estructura.name.IndexOf('_') + 1);
            estructuras.Add(borde, estructura);
            estados.Add(borde, 0);
        }
    }

    void ActualizarEstructuras(List<EstructuraData> cambios)
    {
        if (cambios == null) return;
        foreach (var dato in cambios)
        {
            // Las cuatro entradas exteriores abiertas son huecos en Main.
            if (!estructuras.TryGetValue(dato.borde, out Transform original)) continue;
            if (estados[dato.borde] == dato.estado) continue;
            GameObject referencia;
            if (original.parent.name == "Puertas")
                referencia = dato.estado == 0 ? puertaCerrada : puertaAbierta;
            else
                referencia = dato.estado == 0 ? paredIntacta : dato.estado == 1 ? paredDanada : paredDestruida;

            foreach (Transform piedra in referencia.transform)
            {
                Transform instancia = original.Find(piedra.name);
                instancia.localPosition = piedra.localPosition;
                instancia.localRotation = piedra.localRotation;
                instancia.localScale = piedra.localScale;
            }
            estados[dato.borde] = dato.estado;
        }
    }

    private bool simulacionActiva = true;

    private void Start()
    {
        if (cavernicolaObjects != null) corrutinasMovimiento = new Coroutine[cavernicolaObjects.Length];
        RegistrarEstructuras("/Environment/Paredes");
        RegistrarEstructuras("/Environment/Puertas");
        InicializarHuevosCargados();
        StartCoroutine(LoopSimulacion());
    }

    IEnumerator LoopSimulacion()
    {
        yield return StartCoroutine(PedirEstadoAlServidor("init"));
        yield return new WaitForSeconds(tiempoEntreTurnos);

        while (simulacionActiva)
        {
            yield return StartCoroutine(PedirEstadoAlServidor("step"));
            yield return new WaitForSeconds(tiempoEntreTurnos);
        }
    }

    IEnumerator PedirEstadoAlServidor(string accion)
    {
        WWWForm form = new WWWForm();
        form.AddField("request", accion);
        using (UnityWebRequest www = UnityWebRequest.Post(serverUrl, form))
        {
            www.SetRequestHeader("Content-Type", "application/json");
            yield return www.SendWebRequest();
            if (www.result != UnityWebRequest.Result.Success)
            {
                if (www.responseCode >= 500)
                {
                    simulacionActiva = false;
                    if (endgameText != null) endgameText.text = "Partida interrumpida";
                    Debug.LogError("Turno interrumpido: HTTP " + www.responseCode + " - " + www.error);
                    yield break;
                }
                Debug.LogWarning("Esperando respuesta del server de python (" + serverUrl + ")...");
            }
            else
            {
                string jsonRecibido = www.downloadHandler.text;
                GameStateData estado = JsonUtility.FromJson<GameStateData>(jsonRecibido);

                if (estado != null)
                {
                    ActualizarEstructuras(estado.estructuras);
                    ActualizarUI(estado);
                    ActualizarPosicionCavernicolas(estado);
                    SincronizarCapa(estado.humo, humoPrefab, Humos);
                    SincronizarCapa(estado.lava, lavaPrefab, Lavas);
                    SincronizarCapa(estado.nidos, nidoPrefab, Nidos);
                    SincronizarCapa(estado.huevos_rotos, huevoRotoPrefab, HuevosRotos);

                    if (estado.game_over)
                    {
                        simulacionActiva = false;
                    }
                }
            }
        }
    }

    void ActualizarUI(GameStateData estado)
    {
        if (rondaText != null) rondaText.text = "Ronda: " + estado.step;
        if (rescatadosText != null) rescatadosText.text = "Rescatados: " + estado.huevos_rescatados + " / 7";
        if (perdidosText != null) perdidosText.text = "Perdidos: " + estado.huevos_perdidos + " / 4";
        if (derrumbeText != null) derrumbeText.text = "Derrumbe: " + estado.dano_estructura + " / 25";
        if (endgameText != null)
        {
            if (estado.game_over)
            {
                if (estado.victoria)
                {
                    endgameText.text = "VICTORIA! Ya tienes qué desayunar";
                }
                else
                {
                    endgameText.text = estado.huevos_perdidos >= 4
                        ? "DERROTA! Se perdieron cuatro huevos"
                        : "DERROTA! La cueva se ha derrumbado";
                }
            }
            else
            {
                endgameText.text = "Juego en curso...";
            }
        }
    }

    void ActualizarPosicionCavernicolas(GameStateData estado)
{
    if (estado.agentes == null || cavernicolaObjects == null) return;

    for (int i = 0; i < estado.agentes.Count; i++)
    {
        AgentData datosAgente = estado.agentes[i];
        if (i < cavernicolaObjects.Length && cavernicolaObjects[i] != null)
        {
            if (huevosCargados != null && i < huevosCargados.Length && huevosCargados[i] != null)
            {
                huevosCargados[i].SetActive(datosAgente.cargando_huevo);
            }

            if (corrutinasMovimiento != null && corrutinasMovimiento[i] != null)
            {
                StopCoroutine(corrutinasMovimiento[i]);
            }

            corrutinasMovimiento[i] = StartCoroutine(MoverPorRuta(cavernicolaObjects[i].transform, datosAgente));
        }
    }
}

IEnumerator MoverPorRuta(Transform agenteTransform, AgentData datos)
{
    List<Vector3> puntos = new List<Vector3>();

    if (datos.ruta != null && datos.ruta.Count > 0)
    {
        foreach (CoordData paso in datos.ruta)
        {
            float px = origenX + (paso.x * espaciado);
            float pz = invertirZ ? (origenZ - (paso.y * espaciado)) : (origenZ + (paso.y * espaciado));
            puntos.Add(new Vector3(px, origenY, pz));
        }
    }
    else
    {
        float px = origenX + (datos.x * espaciado);
        float pz = invertirZ ? (origenZ - (datos.y * espaciado)) : (origenZ + (datos.y * espaciado));
        puntos.Add(new Vector3(px, origenY, pz));
    }

    // Usa el 85% del tiempo del tiempo del turno para recorrer la ruta antes de la siguiente petición
    float duracionTotal = Mathf.Max(0.1f, tiempoEntreTurnos * 0.85f);
    float tiempoPorCasilla = duracionTotal / puntos.Count;

    foreach (Vector3 destino in puntos)
    {
        Vector3 inicio = agenteTransform.position;
        float transcurrido = 0f;

        Vector3 direccion = destino - inicio;
        direccion.y = 0f;
        if (direccion.sqrMagnitude > 0.001f)
        {
            agenteTransform.rotation = Quaternion.LookRotation(direccion);
        }

        while (transcurrido < tiempoPorCasilla)
        {
            transcurrido += Time.deltaTime;
            float t = Mathf.Clamp01(transcurrido / tiempoPorCasilla);
            agenteTransform.position = Vector3.Lerp(inicio, destino, t);
            yield return null;
        }

        agenteTransform.position = destino;
    }
}

    void InicializarHuevosCargados()
    {
        if (cavernicolaObjects == null || huevoEnteroPrefab == null) return;

        huevosCargados = new GameObject[cavernicolaObjects.Length];
        for (int i = 0; i < cavernicolaObjects.Length; i++)
        {
            if (cavernicolaObjects[i] != null)
            {
                GameObject huevo = Instantiate(huevoEnteroPrefab, cavernicolaObjects[i].transform);
                huevo.transform.localPosition = new Vector3(0f, alturaHuevoCargado, 0f);
                huevo.SetActive(false);
                huevosCargados[i] = huevo;
            }
        }
    }

    void SincronizarCapa(List<CoordData> coords, GameObject prefab, List<GameObject> pool)
    {
        if (prefab == null) return;
        int total = (coords != null) ? coords.Count : 0;

        while (pool.Count < total)
        {
            pool.Add(Instantiate(prefab));
        }

        for (int i = 0; i < pool.Count; i++)
        {
            if (i < total)
            {
                float posX = origenX + (coords[i].x * espaciado);
                float posZ = invertirZ ? (origenZ - (coords[i].y * espaciado)) : (origenZ + (coords[i].y * espaciado));
                pool[i].SetActive(true);
                pool[i].transform.position = new Vector3(posX, alturaSuelo, posZ);
            }
            else
            {
                pool[i].SetActive(false);
            }
        }
    }
}
