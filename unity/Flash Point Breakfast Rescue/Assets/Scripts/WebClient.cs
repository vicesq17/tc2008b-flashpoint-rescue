// TC2008B Modelación de Sistemas Multiagentes con gráficas computacionales
// C# client to interact with Python server via POST
// Sergio Ruiz-Loza, Ph.D. March 2021

using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;
using TMPro;
 
// 1. Estructuras de datos que coinciden con el JSON enviado desde Python
[System.Serializable]
public class AgentData
{
    public int id;
    public int x;
    public int y;
    public bool cargando_huevo;
}

[System.Serializable]
public class GameStateData
{
    public int step;
    public List<AgentData> agentes;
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

    [Header("IU")]
    public TextMeshProUGUI rondaText;
    public TextMeshProUGUI rescatadosText;
    public TextMeshProUGUI perdidosText;
    public TextMeshProUGUI derrumbeText;
    public TextMeshProUGUI endgameText;

    private bool simulacionActiva = true;

    private void Start()
    {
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
                Debug.LogWarning("Esperando respuesta del server de python (" + serverUrl + ")...");
            }
            else
            {
                string jsonRecibido = www.downloadHandler.text;
                GameStateData estado = JsonUtility.FromJson<GameStateData>(jsonRecibido);

                if (estado != null)
                {
                    ActualizarUI(estado);
                    ActualizarPosicionCavernicolas(estado);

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
                    endgameText.text = "DERROTA! La cueva se ha derrumbado";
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
                float posX = origenX + (datosAgente.x * espaciado);
                float posZ = invertirZ ? (origenZ - (datosAgente.y * espaciado)) : (origenZ + (datosAgente.y * espaciado));

                cavernicolaObjects[i].transform.position = new Vector3(posX, origenY, posZ);
            }
        }
    }
}
