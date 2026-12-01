"""Grafico de escalabilidad para la presentacion: MIPGap reportado a 1 h versus tamano del modelo.

Eje x: variables totales del modelo v1 (instancias/resumen.csv, columna var_total).
Eje y: MIPGap reportado por el solver (resultados/tabla.csv, columna gap_pct), SIN recortar: sobre
100 % significa que la cota del solver es negativa (ver lamina "MIPGap sobre 100 %").
Las instancias resueltas quedan en 0 % y se anota el tiempo hasta el optimo.

Colores y simbolos iguales a los de la presentacion: Gurobi azul (circulo), CPLEX rojo (cuadrado).

Uso (desde la raiz del repo):
    python src/grafico_escalabilidad.py                      # lee resultados/tabla.csv
    python src/grafico_escalabilidad.py --tabla otra.csv     # otra tabla con las mismas columnas
Escribe presentacion/figuras/escalabilidad.png
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

import tablas_latex as tl
from comun import RAIZ

SALIDA = RAIZ / "presentacion" / "figuras" / "escalabilidad.png"
SERIES = {  # mismo azul y rojo que las tablas (blue/red de LaTeX), validados para daltonismo
    # CPLEX (cuadrado grande) se dibuja debajo y Gurobi (circulo) encima: si coinciden se ven ambos
    "cplex": {"etiqueta": "CPLEX 22.2", "color": "#ff4d4d", "marca": "s", "tam": 95, "z": 3},
    "gurobi": {"etiqueta": "Gurobi 13.0.3", "color": "#4d4dff", "marca": "o", "tam": 60, "z": 4},
}
TINTA, TINTA_SUAVE, GRILLA = "#222222", "#666666", "#e6e6e6"


def miles(x, _=None):
    """10000 -> '10.000' (formato chileno)."""
    return f"{x:,.0f}".replace(",", ".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tabla", type=Path, default=tl.TABLA)
    args = ap.parse_args()
    tl.TABLA = args.tabla

    oficiales = tl.leer_oficiales()
    resumen = tl.leer_resumen()
    corridas = tl.leer_corridas(tl.LIMITE)
    insts = [i for i, _ in oficiales]
    faltan = [(i, s) for i in insts for s in SERIES if (i, s) not in corridas]
    if faltan:
        raise SystemExit(f"Faltan corridas oficiales en {args.tabla}: {faltan}")
    if "var_total" not in next(iter(resumen.values())):
        raise SystemExit("instancias/resumen.csv no tiene var_total: correr antes src/resumen_instancias.py")
    tam = {i: int(resumen[i]["var_total"]) for i in insts}

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(10, 4.4), dpi=200)

    # grupos de tamano: separadores y nombre del grupo arriba
    grupos = [(etq, ins) for etq, ins in tl.por_grupo(oficiales) if ins]
    for k, (etq, ins) in enumerate(grupos):
        xs = [tam[i] for i in ins]
        ax.text((min(xs) + max(xs)) / 2, 168, etq, ha="center", va="bottom", color=TINTA_SUAVE, fontsize=10)
        if k < len(grupos) - 1:
            sig = min(tam[i] for i in grupos[k + 1][1])
            ax.axvline((max(xs) + sig) / 2, color=GRILLA, lw=1.5, ls="--", zorder=0)

    # 100 %: la cota del solver es <= 0, no informa nada
    ax.axhline(100, color=TINTA_SUAVE, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(0.01, 101.5, "100 %: la cota del solver es ≤ 0", transform=ax.get_yaxis_transform(),
            ha="left", va="bottom", color=TINTA_SUAVE, fontsize=9)

    for s, est in SERIES.items():
        xs = [tam[i] for i in insts]
        ys = [float(corridas[(i, s)]["gap_pct"]) for i in insts]
        ax.scatter(xs, ys, s=est["tam"], marker=est["marca"], color=est["color"], edgecolor="white",
                   linewidth=1.5, zorder=est["z"], label=est["etiqueta"])

    # nombre de cada instancia bajo su par de puntos; si dos quedan muy juntas se separan a cada lado
    orden = sorted(insts, key=tam.get)
    for k, i in enumerate(orden):
        ya = min(float(corridas[(i, s)]["gap_pct"]) for s in SERIES)
        cerca_izq = k > 0 and tam[i] - tam[orden[k - 1]] < 2500
        cerca_der = k < len(orden) - 1 and tam[orden[k + 1]] - tam[i] < 2500
        ha = "left" if cerca_izq else "right" if cerca_der else "center"
        ax.text(tam[i], ya - 7, i, ha=ha, va="top", fontsize=8.5, color=TINTA_SUAVE)

    # instancias resueltas: un solo recuadro con los tiempos hasta el optimo
    resueltas = [i for i in orden if all(corridas[(i, s)]["estado"] == "OPTIMO" for s in SERIES)]
    if resueltas:
        lineas = ["Óptimo demostrado (Gurobi / CPLEX):"] + [
            f"{i}: {miles(float(corridas[(i, 'gurobi')]['tiempo_s']))} s / "
            f"{miles(float(corridas[(i, 'cplex')]['tiempo_s']))} s" for i in resueltas]
        ax.annotate("\n".join(lineas), xy=(max(tam[i] for i in resueltas) + 500, 2),
                    xytext=(max(tam[i] for i in resueltas) + 3500, 4), ha="left", va="bottom",
                    fontsize=8.5, color=TINTA, linespacing=1.25,
                    arrowprops={"arrowstyle": "-", "color": TINTA_SUAVE, "lw": 0.8})

    ax.set_xlim(0, max(tam.values()) * 1.06)
    ax.set_ylim(-22, 180)
    ax.set_yticks([0, 25, 50, 75, 100, 125, 150])
    ax.xaxis.set_major_formatter(FuncFormatter(miles))
    ax.set_xlabel("Tamaño del modelo (variables totales, formulación v1)", color=TINTA)
    ax.set_ylabel("MIPGap reportado a 1 h (%)", color=TINTA)
    ax.grid(axis="y", color=GRILLA, lw=0.8, zorder=0)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color("#bbbbbb")
    ax.tick_params(colors=TINTA_SUAVE)
    manejadores, etiquetas = ax.get_legend_handles_labels()
    ax.legend(manejadores[::-1], etiquetas[::-1], loc="upper left", frameon=False, ncol=2, bbox_to_anchor=(0, 1.13), handletextpad=0.3,
              columnspacing=1.5, labelcolor=TINTA)

    fig.tight_layout()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA, facecolor="white")
    print(f"escrita {SALIDA.relative_to(RAIZ).as_posix()}")


if __name__ == "__main__":
    main()
