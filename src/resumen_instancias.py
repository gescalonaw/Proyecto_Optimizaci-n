"""Calcula las caracteristicas de cada instancia y las guarda en instancias/resumen.csv.
Sirve para elegir y justificar las instancias oficiales (iteracion 4).

Caracteristicas:
  tamano        cursos, clases y variables x del modelo (indices (c, r, t) permitidos)
  ocupacion_%   clases / (salas * slots): que tan llenas quedan las salas
  conflictos    vecinos_conflicto = promedio de cursos con los que cada curso no puede coincidir
                (mismo curriculo o profesor); indisponible_% = pares (curso, slot) prohibidos

  modelo v1     var_binarias, var_continuas, restricciones y no_nulos del modelo v1 (el de las
                corridas oficiales), contados igual que los arma modelo_gurobi.py con exacto=False

Uso (desde la raiz del repo):  python src/resumen_instancias.py
"""
import csv
from collections import Counter
from pathlib import Path

from comun import preparar
from leer_ctt import leer_ctt

RAIZ = Path(__file__).resolve().parent.parent


def tamano_v1(inst, S):
    """Variables, restricciones y no nulos del modelo v1, sin construirlo con un solver.

    Replica construir_modelo(..., exacto=False) de modelo_gurobi.py / modelo_cplex.py:
      variables  x (|X|), y (|C||D|), v (|C||R|) binarias; w (|C|), e (|Q||T|) continuas
      R1 clases (|C|), R2 sala (pares (r,t) con variables), R3 curso_slot (pares (c,t)),
      R4 conflicto (|grupos||T|), R5 dia_usado (|C||D|), R6 dias_min (|C|),
      R7 aislada (|Q||T|), R8 usa_sala (|X|)
    """
    C, R, D, T, X = S["C"], S["R"], S["D"], S["T"], S["X"]
    Q = inst["curriculos"]
    n_ct = Counter((c, t) for c, _, t in X)          # variables x de cada (curso, slot)
    n_rt = Counter((r, t) for _, r, t in X)          # variables x de cada (sala, slot)
    n_c = Counter(c for c, _, _ in X)
    z = {(q, t): sum(n_ct[c, t] for c in cs) for q, cs in Q.items() for t in T}

    restr = {
        "R1": (len(C), sum(n_c.values())),
        "R2": (len(n_rt), sum(n_rt.values())),
        "R3": (len(n_ct), sum(n_ct.values())),
        "R4": (len(S["grupos"]) * len(T),
               sum(n_ct[c, t] for cs in S["grupos"].values() for t in T for c in set(cs))),
        "R5": (len(C) * len(D),
               sum(1 + sum(n_ct[c, t] for t in S["slots_dia"][d]) for c in C for d in D)),
        "R6": (len(C), len(C) * (1 + len(D))),
        "R7": (len(Q) * len(T),
               sum(1 + z[q, t] + sum(z[q, s] for s in S["vecinos"][t]) for q in Q for t in T)),
        "R8": (len(X), 2 * len(X)),
    }
    binarias = len(X) + len(C) * len(D) + len(C) * len(R)
    continuas = len(C) + len(Q) * len(T)
    return {"var_binarias": binarias, "var_continuas": continuas, "var_total": binarias + continuas,
            "restricciones": sum(n for n, _ in restr.values()),
            "no_nulos": sum(nz for _, nz in restr.values())}


filas = []
for ruta in sorted((RAIZ / "instancias").rglob("*.ctt")):
    i = leer_ctt(ruta)
    S = preparar(i)
    C = len(i["cursos"])
    clases = sum(c["clases"] for c in i["cursos"].values())
    slots, salas = len(i["slots"]), len(i["salas"])
    pares = {(a, b) for cs in S["grupos"].values() for a in cs for b in cs if a < b}
    filas.append({
        "archivo": ruta.relative_to(RAIZ / "instancias").as_posix(),
        "nombre": i["Name"],
        "cursos": C,
        "clases": clases,
        "salas": salas,
        "dias": i["Days"],
        "periodos_dia": i["Periods_per_day"],
        "slots": slots,
        "curriculos": len(i["curriculos"]),
        "variables_x": len(S["X"]),
        "ocupacion_%": round(100 * clases / (salas * slots), 1),
        "vecinos_conflicto": round(2 * len(pares) / C, 1),
        "indisponible_%": round(100 * i["Constraints"] / (C * slots), 1),
        **tamano_v1(i, S),
    })

with open(RAIZ / "instancias" / "resumen.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)

print(f"{'archivo':<22}{'cursos':>7}{'clases':>7}{'salas':>6}{'slots':>6}{'x':>7}{'ocup%':>7}{'confl':>6}{'indisp%':>8}")
for f in filas:
    print(f"{f['archivo']:<22}{f['cursos']:>7}{f['clases']:>7}{f['salas']:>6}{f['slots']:>6}{f['variables_x']:>7}"
          f"{f['ocupacion_%']:>7}{f['vecinos_conflicto']:>6}{f['indisponible_%']:>8}")
