"""Comparación emparejada de Random y A* en el tablero original."""
import argparse
import contextlib
import os
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from mesa import batch_run
from simulacion import CuevaModel


def comparar(semillas, limite):
    with open(os.devnull, "w") as salida, contextlib.redirect_stdout(salida):
        filas = batch_run(CuevaModel, parameters={"estrategia": ["random", "astar"]},
                          rng=list(range(semillas)), number_processes=1,
                          max_steps=limite, data_collection_period=-1, display_progress=False)
    datos = pd.DataFrame(filas).rename(columns={"rng": "Semilla"})
    datos["Victoria"] = datos.Resultado.eq("victoria")
    resumen = datos.groupby("estrategia")[["Victoria", "Rescatados", "Perdidos", "Daño",
                                            "Rondas", "Segundos"]].mean()
    carpeta = Path(__file__).parent / "resultados"
    carpeta.mkdir(exist_ok=True)
    datos.to_csv(carpeta / "partidas.csv", index=False)
    resumen.to_csv(carpeta / "promedios.csv")
    fig, ejes = plt.subplots(2, 3, figsize=(11, 6))
    titulos = ["Victorias (%)", "Huevos rescatados", "Huevos perdidos",
               "Daño estructural", "Rondas", "Segundos de cálculo"]
    for columna, titulo, eje in zip(resumen.columns, titulos, ejes.flat):
        valores = resumen[columna] * (100 if columna == "Victoria" else 1)
        barras = eje.bar(["A*", "Random"], valores, color=["#356653", "#995627"])
        eje.bar_label(barras, fmt="%.2f")
        eje.margins(y=0.18)
        eje.set_title(titulo)
    fig.suptitle(f"{semillas} partidas por estrategia · límite de {limite} rondas")
    fig.tight_layout()
    fig.savefig(carpeta / "comparacion.png", dpi=150)
    plt.close(fig)
    print(resumen)
    print(datos.groupby(["estrategia", "Resultado"]).size())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--semillas", type=int, default=200)
    parser.add_argument("--limite", type=int, default=500)
    args = parser.parse_args()
    comparar(args.semillas, args.limite)
