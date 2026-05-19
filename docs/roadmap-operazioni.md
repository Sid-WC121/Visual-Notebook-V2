# Visual Notebook — Espansione delle operazioni

Analisi completa e roadmap per portare il Visual Notebook dal livello
"esplorazione di base" a quello di un tool comparabile a Tableau e
Zeppelin. Le proposte sono ispirate ai pattern usati nell'Assignment 1,
alle funzionalità native di Tableau (calculated fields, table
calculations, level of detail, parameters) e all'approccio "paragraph"
di Zeppelin.

---

# 1. Stato attuale

Il progetto ha **21 operazioni**: 13 data (sort, top-N, drop/rename
column, 6 filtri, drop/keep null, group_by), 6 viz (histogram, scatter,
timeline, bar top-N, heatmap, map), 2 view (schema, row count). Copre
il caso d'uso "esplorazione di base", ma manca di tutto ciò che serve
per un'analisi vera — quella che hai fatto in Assignment 1 e che
Tableau offre nativamente.

# 2. Gap analysis — cosa manca davvero

Dal tuo Assignment 1 emergono pattern ricorrenti che oggi nel Visual
Notebook **non sono esprimibili**:

- Creare colonne derivate (efficienza, distanza haversine, pct_dev,
  total_diff)
- Datetime accessor (anno/mese/ora, floor to day)
- Conditional logic (`np.where` per riparare mta_tax)
- Pivot/melt per cambiare forma
- `groupby().transform()` per broadcasting
- Merge tra tabelle (stazioni + qualità aria + geo)
- Z-score, correlazioni, percentuali normalizzate
- Categorical ordinate, binning custom
- Choropleth, small-multiples, dual-axis

Da **Tableau** mancano i quattro concetti chiave: calculated fields,
table calculations (running total, % of total), level of detail
(partitioned aggregates), parameters. E i grafici che la gente si
aspetta: stacked bar, box plot, area, pie, treemap, dual-axis.

Da **Zeppelin** mancano: SQL paragraph (per chi sa SQL e vuole
bypassare i form), dynamic forms/parameters condivisi tra celle,
interpreter switching.

---

# 3. Lista completa proposta

## A. Operazioni su stringhe (~10 op)

| ID | Cosa fa |
|---|---|
| `str_to_upper` / `str_to_lower` | Cambia case di una colonna testo |
| `str_trim` | Strip whitespace (left/right/both) |
| `str_length` | Nuova colonna con la lunghezza in caratteri |
| `str_replace` | Sostituisce sottostringa (literal o regex) |
| `str_substring` | Slice `[start:end]` come nuova colonna |
| `str_split` | Splitta per delimitatore — crea N colonne o lista |
| `str_concat` | Concatena 2+ colonne con separatore |
| `str_regex_extract` | Estrae match regex (group 1) in nuova colonna |
| `str_starts_with` / `str_ends_with` | Filtri varianti di `contains` |
| `str_pad` / `str_left` / `str_right` | Padding e take-N caratteri |

## B. Colonne derivate / calculated fields (~12 op)

Questo è il pezzo più impattante — equivale ai Calculated Field di
Tableau.

| ID | Cosa fa |
|---|---|
| `compute_arithmetic` | Nuova colonna = `a OP b` con OP in `{+, -, *, /, %, **}`. `a` e `b` possono essere colonne o costanti |
| `compute_unary` | `abs`, `neg`, `log`, `log10`, `sqrt`, `exp`, `round(n)`, `floor`, `ceil`, `sign` |
| `compute_when_then` | Conditional column: `WHEN cond THEN x ELSE y` (Polars `when().then().otherwise()`). CASE SQL |
| `compute_coalesce` | Prima colonna non-null tra N candidate |
| `compute_constant` | Aggiunge colonna costante (literal) — utile per join keys |
| `bin_equal_width` | Discretizza in N bin di pari ampiezza (con etichette `[a, b)`) |
| `bin_equal_frequency` | Quantile binning (deciles, quartiles, etc.) |
| `bin_custom_edges` | Bin con cutpoints custom (es. `[0, 18, 65, ∞]`) |
| `rank` | Rank globale, opzioni: `dense`, `ordinal`, `average`, partitioned by colonna |
| `pct_change` | Variazione percentuale rispetto a riga precedente (richiede sort) |
| `cumulative_sum` / `cumulative_max` / `cumulative_min` | Cumulative, opzionalmente per gruppo |
| `normalize` | Min-max, z-score, o robust (median/MAD) |

## C. Datetime / temporal (~8 op)

| ID | Cosa fa |
|---|---|
| `parse_datetime` | Cast string → datetime con `format=` esplicito |
| `extract_date_part` | Estrae year/month/day/weekday/quarter/week/hour/minute |
| `date_floor` | Tronca a `day` / `week` / `month` / `quarter` / `year` / `hour` |
| `date_diff` | Differenza tra due colonne datetime (`days` / `hours` / `seconds`) |
| `date_offset` | `col + N units` (giorni, mesi, anni) |
| `filter_date_range` | Filter `between` su datetime con date pickers |
| `date_to_period` | Converte a periodo (es. `2024-Q1`, `2024-W12`) |
| `business_days` | Solo giorni lavorativi (lun-ven) |

## D. Tipi e missing data (~6 op)

| ID | Cosa fa |
|---|---|
| `cast_column` | Cambia dtype: → `Int64` / `Float64` / `Utf8` / `Boolean` / `Categorical` con `errors=coerce` |
| `fill_null_value` | Riempi null con costante |
| `fill_null_stat` | Riempi null con mean / median / mode (o per gruppo) |
| `fill_null_forward` / `fill_null_backward` | Ffill / bfill (richiede sort) |
| `drop_duplicates` | Rimuovi righe duplicate (tutte o subset di colonne) |
| `replace_value` | Sostituisci valori specifici (`mapping dict`) |

## E. Aggregazione e reshape avanzati (~10 op)

| ID | Cosa fa |
|---|---|
| `group_by_multi_agg` | Group by + N aggregazioni in una passata (es. `mean(price), sum(qty), count(*)`) |
| `group_by_having` | Group by + filter sul risultato aggregato (`HAVING count > 100`) |
| `pivot_wider` | Long → wide (`pivot(index, columns, values, agg)`) |
| `unpivot_longer` | Wide → long (Polars `melt`) |
| `crosstab` | Tabella di contingenza count tra due categoriche |
| `top_n_per_group` | Top N **dentro ciascun gruppo** (window function) |
| `pct_of_total` | Colonna `value / sum(value)` (globale o per gruppo) — il classico % of total di Tableau |
| `running_total` | Cumulative sum dentro un partition ordinato — il Running Sum di Tableau |
| `lod_aggregate` | Level-of-Detail: aggiunge `mean(x).over([g1, g2])` come colonna — Tableau `{FIXED [g1],[g2]: AVG([x])}` |
| `rolling_window` | Rolling mean/sum/std con `window_size` + `min_periods` |

## F. Joins e unioni (~6 op)

Richiede di gestire più dataset contemporaneamente nello stesso
Controller (estensione architetturale: oggi ce n'è uno solo).

| ID | Cosa fa |
|---|---|
| `join_inner` / `join_left` / `join_right` / `join_outer` | Merge classico con `on=` o `left_on=/right_on=` |
| `join_anti` | Righe in A che **non** matchano in B |
| `join_semi` | Righe in A che **matchano** in B (senza prendere colonne di B) |
| `union_rows` | Concat verticale di due tabelle compatibili |
| `cross_join` | Prodotto cartesiano |
| `self_join` | Join della tabella con se stessa |

## G. Statistiche e analytics (~8 op)

| ID | Cosa fa |
|---|---|
| `summary_stats` | `describe()`: count, mean, std, min, 25%, 50%, 75%, max |
| `correlation_matrix` | Pearson/Spearman corr tra colonne numeriche — output: tabella o heatmap diretta |
| `zscore_column` | Z-score (globale o per gruppo) |
| `outliers_iqr` | Flag outlier `Q1 - 1.5*IQR` / `Q3 + 1.5*IQR` |
| `outliers_zscore` | Flag outlier `|z| > k` |
| `linear_regression` | Fit `y ~ x` (semplice), ritorna slope/intercept/R² + colonna `y_pred` |
| `value_counts` | Distinct values + frequenze + percentuali |
| `haversine_distance` | Distanza great-circle tra `(lat1, lon1)` e `(lat2, lon2)` — dal tuo Assignment 1 |

## H. Sampling e set operations (~4 op)

| ID | Cosa fa |
|---|---|
| `sample_rows` | Random sample (N righe o frazione) con `seed` |
| `stratified_sample` | Sample bilanciato per gruppo |
| `distinct` | Unico — variante di `drop_duplicates` come view |
| `set_intersect` / `set_except` | Tra due stati della history (avanzato) |

## I. Nuovi grafici — ispirati a Tableau + Assignment 1 (~25 chart)

### Priorità alta (servono in qualunque tool serio)

| ID | Cosa mostra |
|---|---|
| `viz_line_multi` | Multi-serie line chart (timeline con `group_by` colore) |
| `viz_bar_stacked` | Bar verticale con `stack` per categoria |
| `viz_bar_grouped` | Bar side-by-side (dodged) |
| `viz_bar_100pct` | Stacked al 100% (composizione percentuale) |
| `viz_area` / `viz_area_stacked` | Area chart, anche stacked |
| `viz_pie` / `viz_donut` | Pie/donut (max 8 fette altrimenti rumoroso) |
| `viz_boxplot` | Box plot — distribuzione per gruppo |
| `viz_violin` | Violin plot — densità per gruppo |
| `viz_density` / `viz_kde` | KDE su variabile numerica |

### Priorità media

| ID | Cosa mostra |
|---|---|
| `viz_bubble` | Scatter con `size` mappato a una terza variabile (4D) |
| `viz_treemap` | Gerarchia rettangolare proporzionale |
| `viz_sunburst` | Treemap radiale gerarchico |
| `viz_sankey` | Flussi tra categorie (sorgente → destinazione) |
| `viz_funnel` | Conversione step-by-step (vendite, processi) |
| `viz_parallel_coords` | N variabili in parallelo (multivariate) |
| `viz_radar` | Radar/spider per profili comparativi |
| `viz_pareto` | Bar + cumulative line (80/20) |
| `viz_calendar_heatmap` | Heatmap su griglia anno×giorno (GitHub-style) |
| `viz_kpi_card` | Big number con delta vs periodo precedente |

### Priorità bassa / specialistici

| ID | Cosa mostra |
|---|---|
| `viz_choropleth` | Mappa colorata per regione (richiede geojson) — dal tuo Olympics |
| `viz_dual_axis` | Combo bar + line con due assi Y |
| `viz_ecdf` | Empirical CDF |
| `viz_qq_plot` | Q-Q vs normale (normality check) |
| `viz_error_bar` | Punti con barra d'errore (CI) |
| `viz_wordcloud` | Frequenze testuali |
| `viz_network` | Grafo nodi+archi (fuori MVP) |

### Overlay sui grafici esistenti (Tableau-style modifiers)

Non sono operazioni nuove ma **estensioni di quelle esistenti**:

- **Trendline** (linear/poly/log) su scatter e line
- **Reference line** (mean/median/quantile/value)
- **Reference band** (range fra due valori)
- **Forecast** (Holt-Winters semplice) su timeline
- **Annotation** (testo puntato a un punto)
- **Small multiples** (`facet_by` colonna): rende qualsiasi viz una
  griglia di N viz piccole

## J. Interattività e pattern Tableau/Zeppelin

Sono feature di architettura, non singole op.

1. **Parameters** (Tableau) — Variabili globali del notebook (numero,
   stringa, data) modificabili da widget e referenziabili in qualunque
   op. Es: `threshold = 100` slider → tutti i filtri che usano
   `threshold` si aggiornano. Richiede nuovo store `parameters.ts` lato
   frontend e campo `params_ref` nei `ParamSpec` lato backend.

2. **Bins, Groups, Sets** (Tableau)
   - **Bins**: coperti da `bin_equal_width` / `bin_custom_edges`.
   - **Groups**: nuova op `group_values` che mappa `{A, B} → "G1"`,
     `{C, D} → "G2"` (è una `Series.map` con dict).
   - **Sets**: colonna boolean derivata da una condizione, riusabile
     come filtro. Caso speciale di `compute_when_then` con output
     `bool`.

3. **SQL paragraph** (Zeppelin) — Una cella speciale dove l'utente
   scrive SQL direttamente (Polars supporta query SQL via
   `pl.SQLContext`). Bypassa i form per gli esperti. `op_id:
   'sql_query'` con un solo param `query: text`.

4. **Cross-chart highlighting** (Tableau Actions) — Click su un punto
   in chart A → evidenzia (non filtra) i corrispondenti in chart B.
   Parzialmente coperto da `fromChartId`, ma in modalità filter.
   Servirebbe una modalità "highlight" che non rebase ma applica solo
   opacità.

5. **Dashboard layout** (Tableau) — Più celle visualizzate side-by-side
   in griglia, con filtri/parametri globali. Nuova vista alternativa al
   notebook lineare. Stretch goal.

---

# 4. Roadmap suggerita per priorità (4 sprint)

## Sprint 1 — Le basi che mancano (1 settimana)

Massimo ROI per minimo sforzo. Tutte queste si esprimono in 1-2 righe
di Polars.

- **Stringhe**: `str_to_upper/lower`, `str_trim`, `str_length`,
  `str_replace`, `str_split`, `str_concat`
- **Calc fields basics**: `compute_arithmetic`, `compute_unary`,
  `compute_when_then`, `compute_constant`
- **Datetime**: `parse_datetime`, `extract_date_part`, `date_floor`,
  `date_diff`, `filter_date_range`
- **Tipi & null**: `cast_column`, `fill_null_value`, `fill_null_stat`,
  `drop_duplicates`, `replace_value`

→ Risultato: ~22 nuove op, +100% catalogo.

## Sprint 2 — Aggregazioni Tableau-style (1 settimana)

Le funzionalità che differenziano un tool da una tabella + filtri.

- `group_by_multi_agg`, `group_by_having`
- `pivot_wider`, `unpivot_longer`, `crosstab`
- `top_n_per_group`, `pct_of_total`, `running_total`, `lod_aggregate`,
  `rolling_window`
- `rank`, `pct_change`, `cumulative_sum`
- `bin_equal_width`, `bin_equal_frequency`, `bin_custom_edges`
- `summary_stats`, `value_counts`, `correlation_matrix`

→ Risultato: tool competitivo con un Tableau base.

## Sprint 3 — Grafici nuovi (1 settimana)

Concentrarsi sui chart core che Tableau ha da sempre.

- `viz_line_multi`, `viz_bar_stacked`, `viz_bar_grouped`,
  `viz_bar_100pct`, `viz_area`, `viz_pie`, `viz_donut`, `viz_boxplot`,
  `viz_kpi_card`
- Aggiungere `facet_by` come parametro extra ai grafici esistenti
  (small multiples)
- Aggiungere `trendline`, `reference_line` come overlay opzionali

→ Risultato: ~10 chart in più + small multiples = copertura ~80%
Tableau base.

## Sprint 4 — Joins e analytics (1 settimana)

Richiede estensione architetturale (multi-dataset per sessione).

- Upload di un **secondo dataset** nella stessa sessione
- `join_inner/left/right/outer`, `union_rows`, `join_anti`
- `zscore_column`, `outliers_iqr`, `linear_regression`,
  `haversine_distance`
- `viz_choropleth` (richiede upload geojson)
- `viz_treemap`, `viz_sankey`, `viz_calendar_heatmap`

## Stretch (post-deadline)

- Parameters globali
- SQL paragraph stile Zeppelin
- Cross-chart highlighting (non solo filter)
- Dashboard view con griglia

---

# 5. Note di design

**Polars vs implementazione**: la maggior parte di queste op è **una
riga** di Polars (`.with_columns`, `.group_by().agg()`, `.melt`,
`.pivot`). Il vero lavoro è il **form** e il `ParamSpec`. Per
accelerare, conviene introdurre due nuovi tipi di `ParamSpec`:

- `formula` (text che accetta `col1 + col2 / 100`)
- `multi_column` (selezione multipla)
- `multi_agg` (lista di `{column, agg_fn}`)

**Calculated field formula**: se introduci un solo op `compute_formula`
con un mini-parser di espressioni (es. via `pl.Expr` parsing o tramite
`eval` ristretto), copri 80% di "compute_*" in una sola op — è il
modello Tableau.

**Multi-dataset**: introdurre il concetto di "tabelle nominate" nella
session (`session.tables: dict[str, History]` invece di una sola
history). Più invasivo ma sblocca tutti i join.

---

# 6. Riepilogo numerico

| Categoria | N. op proposte |
|---|---:|
| A. Stringhe | 10 |
| B. Colonne derivate | 12 |
| C. Datetime | 8 |
| D. Tipi e missing data | 6 |
| E. Aggregazione e reshape | 10 |
| F. Joins e unioni | 6 |
| G. Statistiche e analytics | 8 |
| H. Sampling e set ops | 4 |
| I. Nuovi grafici | 25+ |
| **Totale operazioni dati** | **~64** |
| **Totale grafici** | **~25** |
| **Grand total** | **~89** |

Catalogo finale stimato: dalle 21 op attuali alle ~110 op, con il
Visual Notebook posizionato tra "Tableau Public" e "Zeppelin/Hue".
