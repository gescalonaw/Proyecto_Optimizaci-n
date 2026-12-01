"""Genera las tablas LaTeX de la presentacion a partir de los resultados de las corridas.

Lee resultados/tabla.csv, instancias/resumen.csv e instancias/oficiales.txt y escribe en
presentacion/tablas/:
  instancias.tex      caracteristicas de las 9 instancias oficiales, agrupadas por caracteristica
  resultados.tex      las tres metricas de la rubrica (tiempo, mejor objetivo, MIPGap) REPORTADAS POR
                      EL SOLVER, corridas oficiales (modelo v1, 3600 s, 8 hilos)
  analisis.tex        costo real verificado, cota, nodos y razon de costos CPLEX/Gurobi
  evolucion.tex       costo real a los 10 min vs 1 h para cada solver
  v1v2.tex            piloto de 10 min: formulacion v1 vs v2 (por que se eligio v1)
  grafico_costos.tex  grafico de barras (pgfplots) del costo real por instancia y solver

Las tablas usan el estilo clasico (lineas verticales y \\hline). Usan \\pct (definido en main.tex) en
vez de \\% porque babel-spanish agrega un espacio antes del signo de porcentaje.
Asi ningun numero de las tablas se escribe a mano: si cambia tabla.csv, se vuelve a correr.

Uso (desde la raiz del repo):
    python src/tablas_latex.py
"""
import csv

from comun import RAIZ

TABLA = RAIZ / "resultados" / "tabla.csv"
RESUMEN = RAIZ / "instancias" / "resumen.csv"
OFICIALES = RAIZ / "instancias" / "oficiales.txt"
MEJORES = RAIZ / "instancias" / "mejores_conocidas.csv"  # cotas publicadas (Ceschia et al., 2023)
SALIDA = RAIZ / "presentacion" / "tablas"

MODELO, LIMITE, HILOS = "v1-base", "3600", "8"
GRUPOS_TAMANO = [("pequena", "Pequeñas"), ("mediana", "Medianas"), ("grande", "Grandes")]
GUROBI = "\\textcolor{blue}{Gurobi 13.0.3}"
CPLEX = "\\textcolor{red}{CPLEX 22.2}"


# ---------------------------------------------------------------- formato
def es(x, dec=0):
    """Numero con formato chileno: 3.600 y 54,17; el signo menos va en modo matematico."""
    s = f"{abs(x):,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("$-$" if x < 0 else "") + s


def negrita(s, si=True):
    return f"\\textbf{{{s}}}" if si else s


# ---------------------------------------------------------------- datos
def leer_oficiales():
    """[(instancia, {'tamano':..., 'ocupacion':..., 'conflictos':...})] en el orden del archivo."""
    salida = []
    for linea in OFICIALES.read_text(encoding="utf-8").splitlines():
        nombre, _, comentario = linea.partition("#")
        nombre = nombre.strip()
        if not nombre:
            continue
        niveles = {"tamano": None, "ocupacion": None, "conflictos": None}
        for parte in comentario.split("|"):
            palabras = parte.split()
            if not palabras:
                continue
            if palabras[-1] in ("pequena", "mediana", "grande"):
                niveles["tamano"] = palabras[-1]
            elif len(palabras) >= 2 and palabras[-2] == "ocupacion":
                niveles["ocupacion"] = palabras[-1]
            elif len(palabras) >= 2 and palabras[-2] == "conflictos":
                niveles["conflictos"] = palabras[-1]
        salida.append((nombre, niveles))
    return salida


def leer_corridas(limite, modelo=MODELO):
    """Ultima corrida sin error de cada (instancia, solver) con el modelo, limite e hilos pedidos."""
    ultimas = {}
    with open(TABLA, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["estado"] == "ERROR" or r["modelo"] != modelo or r["limite_s"] != limite or r["hilos"] != HILOS:
                continue
            ultimas[(r["instancia"], r["solver"])] = r
    return ultimas


def leer_resumen():
    with open(RESUMEN, newline="", encoding="utf-8") as f:
        return {r["archivo"].split("/")[-1].removesuffix(".ctt"): r for r in csv.DictReader(f)}


def por_grupo(oficiales):
    """[(etiqueta del grupo de tamano, [instancias])] en el orden de GRUPOS_TAMANO."""
    return [(etq, [i for i, n in oficiales if n["tamano"] == g]) for g, etq in GRUPOS_TAMANO]


def filas_con_grupo(grupos, generar):
    """Filas con la primera columna = grupo de tamano (multirow) y \\hline entre grupos."""
    lineas = []
    for k, (etq, insts) in enumerate(grupos):
        for j, inst in enumerate(insts):
            celda = f"\\multirow{{{len(insts)}}}{{*}}{{{etq}}}" if j == 0 else ""
            lineas.append(f"{celda} & {generar(inst)} \\\\")
        if k < len(grupos) - 1:
            lineas.append("\\hline")
    return lineas


# ---------------------------------------------------------------- tablas
def tabla_instancias(oficiales, resumen):
    nivel = {"alta": "Alta", "baja": "Baja", "altos": "Altos", "bajos": "Bajos", None: "--",
             "pequena": "Pequeña", "mediana": "Mediana", "grande": "Grande"}
    filas = []
    for inst, n in oficiales:
        r = resumen[inst]
        filas.append(
            f"{inst} & {r['cursos']} & {r['clases']} & {es(int(r['variables_x']))} & {nivel[n['tamano']]} & "
            f"{r['salas']}$\\times${r['slots']} & {es(float(r['ocupacion_%']), 1)} & {nivel[n['ocupacion']]} & "
            f"{es(float(r['vecinos_conflicto']), 1)} & {es(float(r['indisponible_%']), 1)} & {nivel[n['conflictos']]} \\\\")
    return "\n".join([
        "\\begin{tabular}{l|rrrl|rrl|rrl}",
        " & \\multicolumn{4}{c|}{Tamaño} & \\multicolumn{3}{c|}{Ocupación de salas} "
        "& \\multicolumn{3}{c}{Conflictos} \\\\",
        "Instancia & Cursos & Clases & Var.\\ $x$ & Nivel & Salas$\\times$per. & \\pct{} & Nivel "
        "& Vecinos & Indisp.\\ \\pct{} & Nivel \\\\",
        "\\hline",
        *filas,
        "\\end{tabular}",
    ])


def tabla_tamano(oficiales, resumen):
    """Tamano del modelo v1 (el de las corridas oficiales) por instancia: variables, restricciones y
    no nulos, calculados por src/resumen_instancias.py igual que los arma modelo_gurobi.py."""
    def celdas(inst):
        r = resumen[inst]
        return " & ".join([inst] + [es(int(r[k])) for k in
                                    ("var_binarias", "var_continuas", "var_total", "restricciones", "no_nulos")])

    return "\n".join([
        "\\begin{tabular}{l|l|rrr|rr}",
        "\\multicolumn{2}{c|}{} & \\multicolumn{3}{c|}{Variables} & & \\\\",
        "Tamaño & Instancia & Binarias & Continuas & Total & Restricciones & No nulos \\\\",
        "\\hline",
        *filas_con_grupo(por_grupo(oficiales), celdas),
        "\\end{tabular}",
    ])


def tabla_resultados(oficiales, corridas):
    def celdas(inst):
        g, c = corridas[(inst, "gurobi")], corridas[(inst, "cplex")]
        ambos_optimos = g["estado"] == c["estado"] == "OPTIMO"
        tg, tc = float(g["tiempo_s"]), float(c["tiempo_s"])
        cg, cc = int(g["costo_verif"]), int(c["costo_verif"])
        salida = []
        for r, t, costo, otro_t, otro_costo in ((g, tg, cg, tc, cc), (c, tc, cc, tg, cg)):
            if r["estado"] == "OPTIMO":
                tiempo = negrita(es(t, 1), ambos_optimos and t < otro_t)
            else:
                tiempo = es(round(t)) + ("\\textsuperscript{\\ddag}" if t > float(LIMITE) + 1 else "")
            obj = negrita(es(float(r["objetivo"])), not ambos_optimos and costo < otro_costo)
            if r["verif_ok"] == "SOBREESTIMA":
                obj += "\\textsuperscript{\\dag}"
            salida += [tiempo, obj, es(float(r["gap_pct"]), 2)]
        return " & ".join([inst] + salida)

    return "\n".join([
        "\\begin{tabular}{l|l|rrr|rrr}",
        f"\\multicolumn{{2}}{{c|}}{{}} & \\multicolumn{{3}}{{c|}}{{{GUROBI}}} & \\multicolumn{{3}}{{c}}{{{CPLEX}}} \\\\",
        "Tamaño & Instancia & Tiempo (s) & Mejor obj. & MIPGap (\\pct) & Tiempo (s) & Mejor obj. & MIPGap (\\pct) \\\\",
        "\\hline",
        *filas_con_grupo(por_grupo(oficiales), celdas),
        "\\end{tabular}",
    ])


def tabla_analisis(oficiales, corridas):
    def celdas(inst):
        g, c = corridas[(inst, "gurobi")], corridas[(inst, "cplex")]
        cg, cc = int(g["costo_verif"]), int(c["costo_verif"])
        zg, zc = float(g["cota"]), float(c["cota"])
        razon = "--" if cg == 0 else es(cc / cg, 1)
        return " & ".join([
            inst,
            negrita(es(cg), cg < cc), negrita(es(zg, 1), zg > zc), es(int(g["nodos"])),
            negrita(es(cc), cc < cg), negrita(es(zc, 1), zc > zg), es(int(c["nodos"])),
            razon])

    return "\n".join([
        "\\begin{tabular}{l|l|rrr|rrr|r}",
        f"\\multicolumn{{2}}{{c|}}{{}} & \\multicolumn{{3}}{{c|}}{{{GUROBI}}} & \\multicolumn{{3}}{{c|}}{{{CPLEX}}} & \\\\",
        "Tamaño & Instancia & Costo real & Cota & Nodos & Costo real & Cota & Nodos & CPLEX/Gurobi \\\\",
        "\\hline",
        *filas_con_grupo(por_grupo(oficiales), celdas),
        "\\end{tabular}",
    ])


def tabla_literatura(oficiales, corridas):
    """Costo real a 1 h de cada solver versus las mejores cotas publicadas (instancias/mejores_conocidas.csv,
    tomadas de Ceschia et al., 2023). Si la cota inferior publicada = mejor conocida, ese valor es el optimo."""
    with open(MEJORES, newline="", encoding="utf-8") as f:
        lit = {r["instancia"]: r for r in csv.DictReader(f)}

    def celdas(inst):
        lb, ub = int(lit[inst]["cota_inferior"]), int(lit[inst]["mejor_conocida"])
        publicado = f"{es(ub)} (ópt.)" if lb == ub else f"[{es(lb)}, {es(ub)}]"
        salida = [inst, publicado]
        for s in ("gurobi", "cplex"):
            costo = int(corridas[(inst, s)]["costo_verif"])
            veces = costo / ub if ub else None
            salida += [es(costo), "--" if veces is None else es(veces, 1 if veces < 100 else 0)]
        return " & ".join(salida)

    return "\n".join([
        "\\begin{tabular}{l|l|r|rr|rr}",
        f"\\multicolumn{{2}}{{c|}}{{}} & Literatura & \\multicolumn{{2}}{{c|}}{{{GUROBI}}} "
        f"& \\multicolumn{{2}}{{c}}{{{CPLEX}}} \\\\",
        "Tamaño & Instancia & Mejor conocida & Costo 1 h & Veces & Costo 1 h & Veces \\\\",
        "\\hline",
        *filas_con_grupo(por_grupo(oficiales), celdas),
        "\\end{tabular}",
    ])


def tabla_evolucion(oficiales, corridas):
    cortas = leer_corridas("600")

    def celdas(inst):
        salida = [inst]
        for s in ("gurobi", "cplex"):
            a, b = cortas[(inst, s)], corridas[(inst, s)]
            c10, c60 = int(a["costo_verif"]), int(b["costo_verif"])
            if a["estado"] == b["estado"] == "OPTIMO":
                salida += [f"{es(c10)} (ópt.)", f"{es(c60)} (ópt.)"]
            else:  # negrita = mejoro entre los 10 min y la hora
                salida += [es(c10), negrita(es(c60), c60 < c10)]
        return " & ".join(salida)

    return "\n".join([
        "\\begin{tabular}{l|l|rr|rr}",
        f"\\multicolumn{{2}}{{c|}}{{}} & \\multicolumn{{2}}{{c|}}{{{GUROBI}}} & \\multicolumn{{2}}{{c}}{{{CPLEX}}} \\\\",
        "Tamaño & Instancia & 10 min & 1 h & 10 min & 1 h \\\\",
        "\\hline",
        *filas_con_grupo(por_grupo(oficiales), celdas),
        "\\end{tabular}",
    ])


def tabla_v1v2(oficiales):
    v1, v2 = leer_corridas("600", "v1-base"), leer_corridas("600", "v2-exacto")
    gana_v1 = {"gurobi": 0, "cplex": 0}

    def celda(r):
        costo = es(int(r["costo_verif"]))
        return f"{costo} ({es(float(r['tiempo_s']), 1)} s)" if r["estado"] == "OPTIMO" else costo

    def mejor_v1(a, b):
        """v1 gana si su costo real es menor, o si empatan y demostro el optimo antes."""
        ca, cb = int(a["costo_verif"]), int(b["costo_verif"])
        return ca < cb or (ca == cb and float(a["tiempo_s"]) <= float(b["tiempo_s"]))

    filas = []
    for inst, _ in oficiales:
        celdas = [inst]
        for s in ("gurobi", "cplex"):
            a, b = v1[(inst, s)], v2[(inst, s)]
            g1 = mejor_v1(a, b)
            gana_v1[s] += g1
            celdas += [negrita(celda(a), g1), negrita(celda(b), not g1)]
        filas.append(" & ".join(celdas) + " \\\\")
    n = len(oficiales)
    return "\n".join([
        "\\begin{tabular}{l|rr|rr}",
        f" & \\multicolumn{{2}}{{c|}}{{{GUROBI}}} & \\multicolumn{{2}}{{c}}{{{CPLEX}}} \\\\",
        "Instancia & v1 (base) & v2 (exacta) & v1 (base) & v2 (exacta) \\\\",
        "\\hline",
        *filas,
        "\\hline",
        f"v1 mejor & \\multicolumn{{2}}{{c|}}{{{gana_v1['gurobi']} de {n}}} "
        f"& \\multicolumn{{2}}{{c}}{{{gana_v1['cplex']} de {n}}} \\\\",
        "\\end{tabular}",
    ])


def grafico_costos(oficiales, corridas):
    """Barras agrupadas en escala logaritmica: costo real del mejor horario en 1 h.
    Los costos 0 no se pueden dibujar en escala log: se anotan con un texto."""
    insts = [i for i, _ in oficiales]
    puntos, ceros = {}, []
    for s in ("gurobi", "cplex"):
        puntos[s] = " ".join(f"({k},{int(corridas[(i, s)]['costo_verif'])})"
                             for k, i in enumerate(insts, 1) if int(corridas[(i, s)]["costo_verif"]) > 0)
    for k, i in enumerate(insts, 1):
        if all(int(corridas[(i, s)]["costo_verif"]) == 0 for s in ("gurobi", "cplex")):
            ceros.append(k)

    # separadores y etiquetas de los grupos de tamano
    extra, inicio = [], 1
    grupos = [(etq, len(ins)) for etq, ins in por_grupo(oficiales)]
    for j, (etq, n) in enumerate(grupos):
        centro = inicio + (n - 1) / 2
        # etiqueta del grupo bajo los nombres de las instancias (no tapa las barras)
        extra.append(f"\\node[font=\\scriptsize, text=gray, yshift=-2.4em] at (axis cs:{centro},1) {{{etq}}};")
        if j < len(grupos) - 1:
            borde = inicio + n - 0.5
            extra.append(f"\\draw[gray, dashed] (axis cs:{borde},1) -- (axis cs:{borde},60000);")
        inicio += n
    for k in ceros:
        extra.append(f"\\node[font=\\tiny, align=center, anchor=south] at (axis cs:{k},1) {{costo 0\\\\en ambos}};")

    return "\n".join([
        "\\begin{tikzpicture}",
        "\\begin{axis}[",
        "  width=\\linewidth, height=4.2cm,",
        "  ybar, bar width=8pt,",
        "  ymode=log, log origin=infty, ymin=1, ymax=60000, tick pos=left,",
        f"  xmin=0.4, xmax={len(insts) + 0.6},",
        f"  xtick={{1,...,{len(insts)}}}, xticklabels={{{','.join(insts)}}},",
        "  ytick={1,10,100,1000,10000}, yticklabels={1,10,100,1.000,10.000},",
        "  tick label style={font=\\scriptsize},",
        "  ylabel={Costo real del mejor horario}, ylabel style={font=\\scriptsize},",
        "  legend style={at={(0.5,1.03)}, anchor=south, legend columns=2, font=\\scriptsize},",
        "  nodes near coords, point meta=rawy,",
        "  nodes near coords style={font=\\tiny, rotate=90, anchor=west,",
        "    /pgf/number format/.cd, fixed, precision=0, 1000 sep={.}},",
        "  clip=false,",
        "]",
        f"\\addplot[fill=blue!60, draw=blue!80!black, area legend] coordinates {{{puntos['gurobi']}}};",
        f"\\addplot[fill=red!60, draw=red!80!black, area legend] coordinates {{{puntos['cplex']}}};",
        "\\legend{Gurobi 13.0.3, CPLEX 22.2}",
        *extra,
        "\\end{axis}",
        "\\end{tikzpicture}",
    ])


def main():
    global TABLA
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument("--tabla", type=Path, default=TABLA, help="tabla de corridas (por defecto resultados/tabla.csv)")
    TABLA = ap.parse_args().tabla

    oficiales = leer_oficiales()
    resumen = leer_resumen()
    tablas = {  # estas dos solo dependen de las instancias
        "instancias.tex": tabla_instancias(oficiales, resumen),
        "tamano.tex": tabla_tamano(oficiales, resumen),
    }
    if TABLA.exists():
        corridas = leer_corridas(LIMITE)
        faltan = [(i, s) for i, _ in oficiales for s in ("gurobi", "cplex") if (i, s) not in corridas]
        if faltan:
            raise SystemExit(f"Faltan corridas oficiales en {TABLA.name}: {faltan}")
        tablas.update({
            "resultados.tex": tabla_resultados(oficiales, corridas),
            "analisis.tex": tabla_analisis(oficiales, corridas),
            "literatura.tex": tabla_literatura(oficiales, corridas),
            "evolucion.tex": tabla_evolucion(oficiales, corridas),
            "v1v2.tex": tabla_v1v2(oficiales),
            "grafico_costos.tex": grafico_costos(oficiales, corridas),
        })
    else:
        print(f"AVISO: no existe {TABLA}; solo se escriben las tablas de instancias "
              "(traer tabla.csv desde Chome para regenerar el resto)")

    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, contenido in tablas.items():
        (SALIDA / nombre).write_text("% generado por src/tablas_latex.py: no editar a mano\n" + contenido + "\n",
                                     encoding="utf-8")
        print(f"escrita {SALIDA.relative_to(RAIZ).as_posix()}/{nombre}")


if __name__ == "__main__":
    main()
