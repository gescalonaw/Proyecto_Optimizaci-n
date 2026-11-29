# Guion de la presentación final (15 min)

Reparto sugerido: cada integrante habla entre 3 y 4 minutos y aparece en un bloque continuo, para que los cambios de expositor sean pocos. Ajusten nombres y tiempos si lo deciden distinto.

| # | Diapositiva | Expone | Tiempo | Mensaje que no puede faltar |
|---|---|---|---|---|
| 1 | Portada | Benjamín V. | 0:15 | Presenta al equipo y el tema. |
| 2 | Contenido | Benjamín V. | 0:15 | Las 5 partes. |
| 3 | El problema | Benjamín V. | 1:00 | Es NP-difícil (contiene el coloreo de grafos) y el MIPGap certifica la calidad, algo que una planilla no puede hacer. |
| 4 | Cambios desde la inicial | Benjamín J. | 1:00 | Cada cambio con su motivo, **incluido el comentario de la profesora**. |
| 5 | Literatura | Benjamín J. | 1:00 | Qué tomamos de cada trabajo: estructura (Daskalaki), instancias y pesos (Di Gaspero), contraste (Lach y Lübbecke). |
| 6 | Conjuntos y parámetros | Alan | 0:45 | El dominio $\mathcal{A}$ ya excluye las ternas no disponibles. |
| 7 | Variables | Alan | 0:45 | Binarias x, y, v y continuas w, e; qué representa cada una. |
| 8 | Función objetivo y duras | Alan | 1:00 | Los 4 términos del objetivo con sus pesos y las restricciones R1–R4. |
| 9 | Blandas y naturaleza | Alan | 0:50 | Linealización de las blandas (R5–R8) y por qué es **PLEM**. |
| 10 | Supuestos | Alan | 0:45 | Cada supuesto con su impacto en la validez, no solo listado. |
| 11 | Instancias | Gabriela | 1:00 | 3 características, criterios numéricos, al menos 3 por nivel; reconocer la limitación de la confusión de efectos. |
| 12 | Protocolo | Gabriela | 0:45 | Mismo modelo, mismos parámetros, verificador independiente con 0 violaciones. |
| 13 | Resultados | Gabriela | 1:00 | Las 3 métricas para ambos solvers; explicar † y ‡. |
| 14 | Calidad | Gabriela | 0:30 | Gurobi entre 1,2 y 46,6 veces mejor. |
| 15 | MIPGap > 100 % | Benjamín V. | 0:45 | Cota negativa, causa en (R8) y desigualdad válida propuesta. |
| 16 | Nodo raíz | Benjamín V. | 0:45 | CPLEX no ramifica en 5 de 7 instancias: todo se decide en la raíz. |
| 17 | Escalabilidad | Benjamín V. | 0:45 | La dificultad depende del tamaño **y** de la estructura (comp18). |
| 18 | Limitaciones | Benjamín J. | 1:00 | comp20: por qué la conclusión no cambia; corridas en paralelo. |
| 19 | Conclusiones | Benjamín J. | 0:45 | Las 4 conclusiones, en una frase cada una. |
| 20–21 | Referencias y cierre | Benjamín V. | 0:15 | Abrir preguntas. |

Total: unos 14:45. Los anexos (A–D) no se presentan: quedan para responder preguntas.

## Antes de presentar

- [ ] Reemplazar las marcas rojas `\completar{...}`: comentario de la profesora (diapositiva 4) y roles reales (Anexo C).
- [ ] Ajustar `\fecha` en `main.tex`.
- [ ] Confirmar el año de la versión de CPLEX en la referencia de IBM (hoy dice "s.f.").
- [ ] Compilar en Overleaf con pdfLaTeX y revisar que ninguna diapositiva se corte.
- [ ] Dos ensayos completos con cronómetro, con el banco de preguntas de abajo.
- [ ] Zip `BENJAMIN_VILLARROEL_final.zip` (PDF de las slides, código `.py` y conversaciones con IA) enviado hasta las 23:59 del día anterior.
- [ ] Coevaluación y autoevaluación completadas.

## Banco de preguntas probables

**1. ¿Por qué PLEM y no PLE, como dijeron en la presentación inicial?**
Porque `w` y `e` son continuas. Igual toman valores enteros en el óptimo: dadas las binarias, `w = max(0, m - días)` y `e = max(0, z_t - suma de vecinos)` son enteros. Se podrían declarar enteras sin cambiar el óptimo, pero así quedaron implementadas.

**2. ¿Por qué usaron la versión v1 si puede sobreestimar el objetivo?**
Porque en el piloto de 10 minutos fue mejor en 6 de 9 instancias con Gurobi y 7 de 9 con CPLEX, y demostró antes el óptimo (CPLEX en comp01: 36 s contra 99 s). Ambas versiones tienen el mismo óptimo. La sobreestimación solo afecta soluciones no óptimas, y por eso se informa también el costo verificado.

**3. ¿Cómo un gap puede superar el 100 %?**
MIPGap = (obj − cota) / obj. Si la cota es negativa, el numerador es mayor que el objetivo. La cota es negativa porque en la relajación la suma de los `v` de un curso puede ser menor que 1, y entonces el término de estabilidad baja de 0.

**4. ¿Qué es la desigualdad válida y por qué no la usaron?**
Es Σ_r v_cr ≥ 1 para cada curso: todo curso usa al menos una sala, así que no elimina ningún horario factible, pero sí las soluciones fraccionarias que dan cotas negativas. No la usamos porque la detectamos con las corridas ya hechas; cambiar el modelo habría obligado a repetir las 18 corridas.

**5. ¿Por qué Gurobi es tanto mejor?**
En 5 de las 7 instancias no resueltas, CPLEX no exploró ningún nodo, y Gurobi tampoco salió de la raíz en las grandes. Entonces el resultado depende de lo que cada solver logra en el nodo raíz (relajación, cortes y heurísticas). Gurobi consigue ahí mejores soluciones y mejores cotas. No podemos atribuirlo a una componente específica sin un análisis de los logs, y eso queda declarado.

**6. ¿Por qué comp20 dura más de una hora?**
Gurobi estaba en el nodo raíz, donde revisa el límite de tiempo con menos frecuencia. Lo mismo pasó en el piloto (comp04: 669 s; comp07: 602 s). Como Gurobi es determinista con los mismos parámetros, a los 600 s tenía 459, así que a los 3.600 s tenía entre 170 y 459. Sigue siendo al menos 17 veces mejor que CPLEX (7.918).

**7. ¿Correr en paralelo no invalida la comparación?**
Afecta los tiempos absolutos de ambos solvers. Pero las diferencias observadas son de uno o más órdenes de magnitud (hasta 46 veces en costo y 24 veces en tiempo), y la carga registrada fue moderada (10 a 28 de 80 hilos).

**8. ¿Por qué esas 9 instancias?**
Para cubrir 3 características (tamaño, ocupación y conflictos) con al menos 3 instancias por nivel, según criterios numéricos calculados con `resumen_instancias.py`. Su limitación es que ocupación baja y conflictos altos caen en las mismas tres instancias, así que esos dos efectos no se pueden separar.

**9. ¿Cómo saben que el modelo está bien?**
Por tres vías. Un verificador independiente del solver recalcula las restricciones y el costo de cada horario, con 0 violaciones en las 18 corridas. En las instancias de juguete (`toy` y `toytoy`), Gurobi y CPLEX llegan al mismo óptimo y el verificador lo confirma. Y en comp01 ambos solvers llegan al óptimo 5, que coincide con el mejor valor reportado para esa instancia.

**10. ¿Por qué tantas variables?**
Porque `x` se indexa por curso, sala y periodo: en comp07 son 131 × 20 × 25 ternas, menos las no disponibles, es decir 52.160 variables `x`. A eso se suman `y`, `v`, `w` y `e`, hasta llegar a 57.491.

**11. ¿Cómo incorporarían salas con equipamiento?**
Quitando del dominio 𝒜 las ternas (curso, sala, periodo) donde la sala no tiene lo que el curso necesita. No agrega variables; al contrario, achica el modelo.

**12. ¿Por qué 8 hilos?**
Para dar los mismos recursos a ambos solvers en un servidor compartido de 80 hilos, sin acaparar la máquina.

**13. ¿Por qué no usaron la descomposición de Lach y Lübbecke?**
Porque el objetivo era comparar dos solvers sobre el mismo modelo exacto. La descomposición mejoraría la escalabilidad y queda como trabajo futuro.

**14. ¿Sus resultados en las instancias grandes son competitivos con la literatura?**
No, y es esperable: la literatura obtiene mejores horarios con métodos especializados (heurísticas y descomposición). Nuestro aporte es la comparación de solvers sobre el modelo completo y mostrar dónde deja de escalar.
