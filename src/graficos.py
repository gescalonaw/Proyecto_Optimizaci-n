"""Graficos de la comparacion Gurobi vs CPLEX a partir de resultados/tabla.csv.

Genera en resultados/figuras/ (pensados para una diapositiva cada uno):
  costo_tamano.png       mejor horario de cada solver, instancias agrupadas por tamano
  costo_ocupacion.png    lo mismo, agrupadas por ocupacion de salas
  costo_conflictos.png   lo mismo, agrupadas por nivel de conflictos
  evolucion.png          10 min vs 1 h: cuanto mejoro cada solver con mas tiempo
  gap.png                gap final de cada solver (cota recortada en 0)
  tiempo.png             tiempo hasta el optimo, donde alguno lo demostro
  resumen.md             los numeros en una tabla

Usa la ultima corrida sin error de cada (instancia, solver) con el modelo e hilos pedidos.
Los grupos de cada instancia salen del comentario de instancias/oficiales.txt.

Uso (desde la raiz del repo):
    python src/graficos.py                              # 1 h vs 10 min, modelo v1, 8 hilos
    python src/graficos.py --tiempo 3600 --corto 600
"""
import argparse
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from comun import RAIZ  # noqa: E402

TABLA = RAIZ / "resultados" / "tabla.csv"
SALIDA = RAIZ / "resultados" / "figuras"
OFICIALES = RAIZ / "instancias" / "oficiales.txt"

# azul / naranjo (paleta validada); el naranjo tiene poco contraste con el blanco,
# por eso cada barra lleva su valor escrito y hay leyenda
SOLVERS = {"gurobi": ("Gurobi 13", "#257de0", "o"), "cplex": ("CPLEX 22.2", "#f47230", "s")}
TEXTO, TEXTO_2, GRILLA = "#191919", "#666666", "#e6e6e6"

# caracteristica -> (titulo, [(nivel, etiqueta), ...]); los niveles son las palabras de oficiales.txt
CARACTERISTICAS = {
    "tamano": ("Tamaño del modelo", [("pequena", "Pequeñas\n5–10 mil variables"),
                                     ("mediana", "Medianas\n10–28 mil variables"),
                                     ("grande", "Grandes\n39–52 mil variables")]),
    "ocupacion": ("Ocupación de salas", [("ocupacion baja", "Ocupación baja\n(< 56 %)"),
                                         ("ocupacion alta", "Ocupación alta\n(> 80 %)")]),
    "conflictos": ("Conflictos entre cursos", [("conflictos bajos", "Pocos conflictos"),
                                               ("conflictos altos", "Muchos conflictos\ny horarios prohibidos")]),
}

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRILLA, "axes.labelcolor": TEXTO_2,
    "xtick.color": TEXTO, "ytick.color": TEXTO_2, "axes.titlesize": 14, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
})


def leer_oficiales():
    """[(instancia, {etiquetas})] en el orden del archivo."""
    salida = []
    if not OFICIALES.exists():
        return salida
    for linea in OFICIALES.read_text(encoding="utf-8").splitlines():
        nombre, _, comentario = linea.partition("#")
        nombre = nombre.strip()
        if not nombre:
            continue
        partes = [p.strip() for p in comentario.split("|")]
        etiquetas = {partes[0].split()[-1]} if partes and partes[0] else set()
        etiquetas |= {p for p in partes[1:] if p}
        salida.append((nombre, etiquetas))
    return salida


def cargar(modelo, tiempo, hilos):
    datos = {}
    with open(TABLA, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (r["estado"] != "ERROR" and r["modelo"] == modelo and r["limite_s"] == tiempo
                    and r["hilos"] == hilos and r["costo_verif"] != ""):
                costo = float(r["costo_verif"])
                cota = max(float(r["cota"]), 0.0) if r["cota"] else 0.0
                datos[(r["instancia"], r["solver"])] = {
                    "costo": costo, "cota": cota, "tiempo": float(r["tiempo_s"]),
                    "optimo": r["estado"] == "OPTIMO",
                    "gap": 100 * (costo - cota) / costo if costo > 0 else 0.0}
    return datos


def fmt(x):
    return f"{x:,.0f}".replace(",", ".")


def leyenda_arriba(ax, ncol=2, extra=()):
    manejadores = [Patch(color=c, label=n) for n, c, _ in SOLVERS.values()] + list(extra)
    ax.legend(handles=manejadores, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=ncol + len(extra),
              frameon=False, fontsize=11, borderaxespad=0.3)


def guardar(fig, nombre, pie):
    fig.text(0.01, 0.01, pie, fontsize=8, color=TEXTO_2)
    fig.savefig(SALIDA / nombre, dpi=200)
    plt.close(fig)


# ------------------------------------------------------------------ costo por caracteristica
def grafico_caracteristica(clave, oficiales, datos, pie):
    titulo, niveles = CARACTERISTICAS[clave]
    grupos = [(etiqueta, [i for i, tags in oficiales if nivel in tags and any((i, s) in datos for s in SOLVERS)])
              for nivel, etiqueta in niveles]
    grupos = [(e, insts) for e, insts in grupos if insts]
    if not grupos:
        return None

    fig, ax = plt.subplots(figsize=(11, 6.2))
    ancho, x, centros, xticks, xlabels = 0.38, 0.0, [], [], []
    techo = max(d["costo"] for d in datos.values()) * 4
    for g, (etiqueta, insts) in enumerate(grupos):
        inicio = x
        for inst in insts:
            g_, c_ = datos.get((inst, "gurobi")), datos.get((inst, "cplex"))
            ambos_opt = bool(g_ and c_ and g_["optimo"] and c_["optimo"])
            for j, s in enumerate(SOLVERS):
                if (inst, s) not in datos:
                    continue
                d = datos[(inst, s)]
                xb = x + (j - 0.5) * ancho
                if d["costo"] > 0:
                    ax.bar(xb, d["costo"], width=ancho * 0.92, color=SOLVERS[s][1], zorder=2)
                if not ambos_opt:
                    ax.text(xb, max(d["costo"], 1) * 1.12, fmt(d["costo"]), ha="center", va="bottom",
                            fontsize=9.5, color=TEXTO)
            # cuantas veces mas caro es el horario de CPLEX (solo si ninguno es optimo y la diferencia es clara)
            if g_ and c_ and g_["costo"] > 0 and not ambos_opt:
                razon = c_["costo"] / g_["costo"]
                if razon >= 1.5:
                    ax.text(x, max(g_["costo"], c_["costo"]) * 2.6, f"CPLEX\n×{razon:.0f}" if razon >= 10
                            else f"CPLEX\n×{razon:.1f}".replace(".", ","), ha="center", va="bottom",
                            fontsize=10, fontweight="bold", color=TEXTO)
            elif ambos_opt:
                lento = "gurobi" if g_["tiempo"] > c_["tiempo"] else "cplex"
                rapido = "cplex" if lento == "gurobi" else "gurobi"
                veces = datos[(inst, lento)]["tiempo"] / max(datos[(inst, rapido)]["tiempo"], 1e-9)
                ax.text(x, max(g_["costo"], 1) * 1.25,
                        f"{fmt(g_['costo'])}\nambos\nóptimos\n\n{SOLVERS[rapido][0].split()[0]}\n"
                        f"{veces:.0f}× más\nrápido", ha="center", va="bottom", fontsize=9, color=TEXTO,
                        linespacing=1.05)
            xticks.append(x)
            xlabels.append(inst)
            x += 1.0
        centros.append(((inicio + x - 1.0) / 2, etiqueta))
        if g < len(grupos) - 1:
            ax.axvline(x - 0.25, color=GRILLA, linewidth=1.2, zorder=1)
            x += 0.5

    ax.set_yscale("log")
    ax.set_ylim(1, techo * 3)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt(v)))
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=10)
    ax.tick_params(axis="x", length=0, pad=4)
    for cx, etiqueta in centros:
        ax.annotate(etiqueta, (cx, 0), xycoords=("data", "axes fraction"), xytext=(0, -34),
                    textcoords="offset points", ha="center", va="top", fontsize=11, fontweight="bold",
                    color=TEXTO)
    ax.grid(axis="y", color=GRILLA, linewidth=1, zorder=0)
    ax.set_ylabel("costo del mejor horario (escala log, menor es mejor)")
    ax.set_xlim(-0.7, x - 0.3)
    leyenda_arriba(ax)
    ax.set_title(f"Mejor horario encontrado en 1 h · {titulo}", loc="left", pad=36)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.84, bottom=0.2)
    guardar(fig, f"costo_{clave}.png", pie)
    return f"costo_{clave}.png"


# ------------------------------------------------------------------ 10 min vs 1 h
def grafico_evolucion(oficiales, largo, corto, t_corto, t_largo, pie):
    insts = [i for i, _ in oficiales
             if all((i, s) in largo and (i, s) in corto for s in SOLVERS)
             and not all(largo[(i, s)]["optimo"] and corto[(i, s)]["optimo"] for s in SOLVERS)]
    if not insts:
        return None
    fig, axes = plt.subplots(1, 2, figsize=(11, 1.6 + 0.62 * len(insts)), sharey=True, sharex=True)
    for ax, (s, (nombre, color, marca)) in zip(axes, SOLVERS.items()):
        for k, inst in enumerate(insts):
            a, b = corto[(inst, s)]["costo"], largo[(inst, s)]["costo"]
            if abs(a - b) < 0.5:
                ax.plot(b, k, marca, color=color, markersize=9, zorder=3)
                ax.annotate(f"{fmt(b)}  sin mejora", (b, k), xytext=(9, 0), textcoords="offset points",
                            va="center", fontsize=9, color=TEXTO)
            else:
                ax.plot([a, b], [k, k], color=color, lw=2, zorder=2)
                ax.plot(a, k, marca, markerfacecolor="white", markeredgecolor=color, markeredgewidth=2,
                        markersize=9, zorder=3)
                ax.plot(b, k, marca, color=color, markersize=9, zorder=4)
                ax.annotate(f"{fmt(a)} → {fmt(b)}", (b, k), xytext=(0, 9), textcoords="offset points",
                            ha="center", fontsize=8.5, color=TEXTO_2)
        ax.set_xscale("log")
        ax.grid(axis="x", color=GRILLA, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        ax.set_title(nombre, loc="left", fontsize=12, color=color, pad=8)
        ax.set_xlabel("costo del mejor horario (escala log)")
    axes[0].set_yticks(range(len(insts)))
    axes[0].set_yticklabels(insts)
    axes[0].invert_yaxis()
    lo = min(min(corto[(i, s)]["costo"], largo[(i, s)]["costo"]) for i in insts for s in SOLVERS)
    hi = max(max(corto[(i, s)]["costo"], largo[(i, s)]["costo"]) for i in insts for s in SOLVERS)
    axes[0].set_xlim(max(lo / 2, 1), hi * 12)
    axes[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt(v)))
    largo_txt = "1 h" if t_largo == 60 else f"{t_largo} min"
    fig.suptitle(f"¿Cuánto mejoró cada solver entre los {t_corto} min y {largo_txt}?", x=0.01, y=0.985,
                 ha="left", fontsize=14, fontweight="bold")
    fig.text(0.01, 0.905, f"marcador vacío = mejor horario a los {t_corto} min  ·  marcador lleno = al "
             f"terminar {largo_txt}  ·  más a la izquierda = mejor", fontsize=9.5, color=TEXTO_2)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.8, bottom=0.14, wspace=0.08)
    guardar(fig, "evolucion.png", pie)
    return "evolucion.png"


# ------------------------------------------------------------------ gap
def grafico_gap(oficiales, datos, pie):
    insts = [i for i, _ in oficiales if any((i, s) in datos for s in SOLVERS)]
    fig, ax = plt.subplots(figsize=(11, 1.4 + 0.55 * len(insts)))
    alto = 0.38
    for j, (s, (nombre, color, _)) in enumerate(SOLVERS.items()):
        for k, inst in enumerate(insts):
            if (inst, s) not in datos:
                continue
            d = datos[(inst, s)]
            y = k + (j - 0.5) * alto
            sin_cota = d["cota"] <= 0 and d["costo"] > 0
            ax.barh(y, max(d["gap"], 0.6), height=alto * 0.9, color="white" if sin_cota else color,
                    edgecolor=color, hatch="///" if sin_cota else None, linewidth=1.2)
            txt = "óptimo" if d["optimo"] else ("sin cota útil" if sin_cota else f"{d['gap']:.0f} %")
            ax.annotate(txt, (max(d["gap"], 0.6), y), xytext=(5, 0), textcoords="offset points",
                        va="center", fontsize=9, color=TEXTO)
    ax.set_yticks(range(len(insts)))
    ax.set_yticklabels(insts)
    ax.invert_yaxis()
    ax.set_xlim(0, 118)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRILLA)
    ax.set_axisbelow(True)
    ax.set_xlabel("gap al terminar (%): cuánto podría estar lejos del óptimo · 0 % = óptimo demostrado")
    leyenda_arriba(ax, extra=[Patch(facecolor="white", edgecolor=TEXTO_2, hatch="///",
                                    label="sin cota útil (100 %)")])
    ax.set_title("Gap al terminar el tiempo límite (menor es mejor)", loc="left", pad=30)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.86, bottom=0.12)
    guardar(fig, "gap.png", pie)


# ------------------------------------------------------------------ tiempo
def grafico_tiempo(oficiales, datos, limite, pie):
    insts = [i for i, _ in oficiales if any((i, s) in datos and datos[(i, s)]["optimo"] for s in SOLVERS)]
    if not insts:
        return
    fig, ax = plt.subplots(figsize=(11, 1.6 + 0.9 * len(insts)))
    alto = 0.36
    tmax = max(datos[(i, s)]["tiempo"] for i in insts for s in SOLVERS if (i, s) in datos)
    for j, (s, (nombre, color, _)) in enumerate(SOLVERS.items()):
        for k, inst in enumerate(insts):
            if (inst, s) not in datos:
                continue
            d = datos[(inst, s)]
            y = k + (j - 0.5) * (alto + 0.04)
            ax.barh(y, d["tiempo"], height=alto, color=color if d["optimo"] else "white",
                    edgecolor=color, hatch=None if d["optimo"] else "//", linewidth=1.5)
            ax.annotate(f"{d['tiempo']:,.0f} s".replace(",", ".") + ("" if d["optimo"] else " (no cerró)"),
                        (d["tiempo"], y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=10)
    ax.set_yticks(range(len(insts)))
    ax.set_yticklabels(insts)
    ax.invert_yaxis()
    ax.set_xlim(0, tmax * 1.2)
    ax.grid(axis="x", color=GRILLA)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("segundos hasta demostrar el óptimo (menor es mejor)")
    leyenda_arriba(ax)
    ax.set_title("Tiempo hasta el óptimo en las instancias que se resolvieron", loc="left", pad=30)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.78, bottom=0.2)
    guardar(fig, "tiempo.png", pie)


def tabla_md(oficiales, largo, corto, pie):
    cab = ["Instancia", "Grupos"]
    for s in SOLVERS:
        n = SOLVERS[s][0].split()[0]
        cab += [f"{n}: costo 10 min", f"{n}: costo 1 h", f"{n}: gap 1 h", f"{n}: tiempo (s)"]
    lineas = [f"Resultados: {pie}. Costo = costo real verificado; gap con la cota recortada en 0.", "",
              "| " + " | ".join(cab) + " |", "|" + " --- |" * len(cab)]
    for inst, tags in oficiales:
        if not any((inst, s) in largo for s in SOLVERS):
            continue
        fila = [inst, ", ".join(sorted(tags))]
        for s in SOLVERS:
            c, l = corto.get((inst, s)), largo.get((inst, s))
            fila += [fmt(c["costo"]) if c else "-",
                     (fmt(l["costo"]) + (" (óptimo)" if l["optimo"] else "")) if l else "-",
                     f"{l['gap']:.0f} %" if l else "-", f"{l['tiempo']:.0f}" if l else "-"]
        lineas.append("| " + " | ".join(fila) + " |")
    (SALIDA / "resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default="v1-base")
    ap.add_argument("--tiempo", default="3600", help="corridas principales (s)")
    ap.add_argument("--corto", default="600", help="corridas cortas para comparar la evolucion (s)")
    ap.add_argument("--hilos", default="8")
    args = ap.parse_args()

    largo = cargar(args.modelo, args.tiempo, args.hilos)
    corto = cargar(args.modelo, args.corto, args.hilos)
    if not largo:
        raise SystemExit(f"No hay corridas con modelo={args.modelo}, tiempo={args.tiempo}, hilos={args.hilos}")
    oficiales = leer_oficiales() or sorted({(i, frozenset()) for i, _ in largo})
    SALIDA.mkdir(parents=True, exist_ok=True)
    for viejo in ("costo.png",):  # nombre de la version anterior
        (SALIDA / viejo).unlink(missing_ok=True)
    pie = f"Servidor Chome · {args.hilos} hilos · modelo {args.modelo} · costo real verificado"

    for clave in CARACTERISTICAS:
        grafico_caracteristica(clave, oficiales, largo, pie)
    if corto:
        grafico_evolucion(oficiales, largo, corto, int(float(args.corto)) // 60, int(float(args.tiempo)) // 60, pie)
    grafico_gap(oficiales, largo, pie + f" · límite {int(float(args.tiempo)) // 60} min")
    grafico_tiempo(oficiales, largo, float(args.tiempo), pie)
    tabla_md(oficiales, largo, corto, pie)

    print(f"Listo. Figuras en {SALIDA.relative_to(RAIZ)}/")
    for f in sorted(SALIDA.iterdir()):
        print("  ", f.name)


if __name__ == "__main__":
    main()
