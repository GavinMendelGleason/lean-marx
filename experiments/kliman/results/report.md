# Austrian diagnostic under both controls

Deterministic report generated from the same computation that writes `results/scorecard.json`. Complete per-draw statistics are represented by compact summaries and canonical SHA-256 digests of draw indices, null-score arrays and sorted overlap distributions; full draw and null-score arrays are not stored.

## Scope, warnings and limits

- This is an Austrian diagnostic, not a replication of Kliman's US definitions, data period, exclusions or specifications.
- Percentile ranks and permutation p-values are conditional diagnostics unless exchangeability is defended.
- The 5% trigger is a predeclared project decision and does not establish a causal mechanism.
- H and V are gross embodied-hour quantities that count intermediate activity repeatedly and are not national income estimates.
- Foreign labour and the history of fixed capital are missing from the accounting boundary; no independent physical unit prices are predicted.
- The cost proxy and simultaneous domestic Leontief measure are design choices fixed before scores; the two cost recomputations are reported alongside the primary proxy.
- Supply-chain position, imports and labour intensity can remain confounded within strata even after stratifying by domestic intermediate input share.
- The level and log adjusted error quantities are never mixed; dividing by costs and partialling out log costs by regression are distinct operations.

- Unresolved: Exchangeability of the within-stratum and unrestricted permutations is not assumed or defended; percentile ranks remain conditional diagnostics.
- Unresolved: Energy and freight real alternatives are not included because no independent physical measures mapped to the same products and period are stored.
- Unresolved: Imports and foreign labour remain outside the direct resource accounting boundary; missing fixed-capital history is not reconstructed.
- Unresolved: Leave-one-output-out results are descriptive sensitivity checks and do not re-fit alpha or upstream quantities.

Percentile ranks are conditional diagnostics unless exchangeability is defended. The 5% rule is a project decision and is not a causal mechanism. The Austrian diagnostic is not a replication.

## Fixed readings and assumptions

- Supplier order is the 74-product table order in tables.codes; scored-sample order is the subsequence of tables.codes matching each sample; all vector and matrix positions use these frozen orders.
- Strata are the frozen validation-report strata assignments by supplier index.
- Quantities use tables.load_tables() verbatim: P = P_euros, h = h_hours, ell = h/P, A, G = L^T, v = G ell, H = P * v; alpha = sum(P over primary_21) / sum(H over primary_21) is computed once and frozen for both panels; V = alpha * H on all 74 products; C is C0, C_tax or C_imp.
- E2 log quantities: x = log(V/C), y = log(P/C), e = log(P/V) = y - x on scored products; z^0 = z - mean(z); S(z) = sum z_i^0^2; B(a,b) = sum a_i^0 b_i^0; sd(z) = sqrt(S(z)/n) with population denominator n; rho(a,b) = B(a,b)/sqrt(S(a)S(b)) only when S(a)S(b) > 0.
- Adjusted log correlation is rho(x,y) = corr(log(V/C), log(P/C)); adjusted level correlation is rho(P/C, V/C); raw level correlation is rho(P,V); raw log correlation is rho(log P, log V).
- D = sd(e), D^2 = S(e)/n, and max relative deviation is max_i |P_i/V_i - 1| requiring positive V.
- A series z is constant when max(z) - min(z) == 0.0 in float64; a varying series is numerically near-degenerate when S(z) <= 1e-20 * max(1.0, sum z_i^2); a correlation is near-degenerate if either operand series is so flagged or S(a)S(b) <= 1e-40 * max(1.0, (sum a_i^2)(sum b_i^2)).
- Equality and identity comparisons use abs(lhs-rhs) <= 1e-12 * max(1.0, abs(lhs), abs(rhs)); raw float values and residuals are stored alongside comparisons.
- The main regression is OLS of log P on an intercept, log V and log C; the separate adjusted-margin regression is OLS of log(P/C) on an intercept and log(V/C); rank is checked by SVD with tolerance max(shape) * eps * sigma_max and any collinearity is named from the null space.
- Control A holds P and C fixed, permutes x = log(V/C) across scored positions, forms V* = C * exp(x_sigma), and recomputes the published E2 correlation and dispersion list for every draw; OLS regressions are reported only in the E2 panel.
- Control A draws are 9,999 permutations from NumPy Generator(PCG64(3519)) in sample order primary_21 then all_eligible_74, rng.permutation(n) per draw in draw order; the same per-sample draw array is used for all three cost conventions.
- Control A permutation identity: var_x = S(x)/n, var_y = S(y)/n, cov_xy = B(x,y)/n; theoretical E_sigma[D(P,V*)^2] = var_x + var_y and E_sigma[D(P,V*)^2] - D^2 = 2*cov_xy; one lower-tail D test p = (1 + #{D* <= D_obs})/10000 is stored and adjusted correlation is not double-counted.
- Control B draws use NumPy Generator(PCG64(3520)); within-stratum primary draws are generated first (9,999 draws, ascending stratum 1..4, ascending supplier index within stratum, rng.permutation(group_size) per group), then unrestricted 74-way draws (rng.permutation(74)); the same draw arrays are used for G, I and I + A^T.
- Control B holds G and P fixed, permutes ell = h/P across the 74 supplier positions (b[i] = ell[sigma[i]]), propagates full 74x74 M in {G, I, I + A^T} with scoring rows restricted and all supplier columns retained, and reports D_b = sd(log(M b)), direct dispersion sd(log b) over all 74 suppliers, H(Mb,M1) with c = 1 on scored rows, and dispersion changes relative to I.
- Network overlap uses W_ij = M_ij/(M1)_i with c = 1; overlap(i,k) = sum_j min(W_ij,W_kj) over all 74 supplier columns; tau(W) = 1 - min overlap; the least-overlapping pair uses the smallest (i,k) supplier indices as deterministic tie-break; distributions are reported for all 74 rows, primary_21 rows and all_eligible_74 rows.
- Every D null summary uses p = (1 + #{D* <= D_obs})/10000, median gap median(D* - D_obs), and linear 2.5/50/97.5 quantiles; p-values are stored only for smaller-is-closer D, not for H, direct dispersion or dispersion changes.
- If a null draw has an undefined primary score the run stops with a diagnostic; draws are never dropped or substituted.
- Leave-one-output-out keeps A, G, L, ell, v, H, V, alpha, all 74 supplier positions, strata and draw sequences intact; only the scoring set drops one product. Control A reduced draws delete the omitted target position from the ascending remaining-position list and delete the omitted value from the draw's value list, pair in order and rerank values to 0..n-2; control B reuses the frozen 74-supplier draw arrays and full 74x74 M and only restricts scoring rows.
- Predeclared raw-survives-A reading: for each raw correlation, null_substantial = null median >= 0.5; observed_within_null_bulk = observed lies inclusively within the control A null 2.5th-97.5th percentile interval; survives = both; raw_survives_A requires both raw level and raw log survival.
- Predeclared many-draws-close reading: under within_stratum_primary, primary_21 and G, close_fraction = #{D* <= D_obs}/9999 and many_draws_close = close_fraction >= 0.5; propagation_reduction_fraction = #{D_G* < sd(log b)}/9999 with sd(log b) over all 74 suppliers; diffs sd(log b)-D_G* and D_I*-D_G* are reported with median and 2.5/50/97.5 quantiles.
- Predeclared 5% trigger: p_B <= 0.05 under control B primary within-stratum G on primary_21 and the same direction D_obs < median(unrestricted D*) against the unrestricted 74-way median; it is a project decision, not a causal mechanism.

## Provenance

### Input content SHA-256 hashes

| input | sha256 |
| --- | --- |
| `experiments/kliman/DESIGN.md` | `a2da108b5157b5994995c8a7239b8ddf69fb72f95674afb10b4c21de9b188cbc` |
| `experiments/kliman/data/extracts/manifest.json` | `37455c71854392e0b81bf871c7e5ab435a908c0198fb74d203897f51bee29bd2` |
| `experiments/kliman/data/tables.py` | `90c3a52e214c1ec230678655c1e33da58f338215ee81fefadc11cbf91d075b90` |
| `experiments/kliman/data/validation_report.json` | `43d6b13c98b54c8711e298bc4f96d09afacb2ab126dc8c44b05ea18b4992805d` |

### Data vintage

- Archive URL: https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip
- Archive SHA-256: `cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe`
- Fetch date (UTC): 2026-12-16T20:27:48Z
- Validation inverse max abs error: 2.20962020382e-10 (threshold 1e-07)
- Validation report contains scores: false

| extract | SHA-256 | archive member |
| --- | --- | --- |
| `experiments/kliman/data/extracts/statistik_austria/E_tab27.xlsx` | `c716f530898700ba8b1284006f86ee374fe4c120d1d25cb8acf98d008bdf8646` | `Online_Input-Output-Tabellen/E_tab27.xlsx` |
| `experiments/kliman/data/extracts/statistik_austria/E_tab29.xlsx` | `9855b10b8016e142786485dc2d4ed7e5bb5e4720be0b7a18c3f4312a660a9115` | `Online_Input-Output-Tabellen/E_tab29.xlsx` |
| `experiments/kliman/data/extracts/statistik_austria/E_tab32.xlsx` | `bb3001723e65a8b4d52d4a6ddd9f263c90c844fb9309c303ca0541c7f9b8e399` | `Online_Input-Output-Tabellen/E_tab32.xlsx` |
| `experiments/kliman/data/extracts/statistik_austria/E_tab34.xlsx` | `7208dda8e50281749cc89cdab74860e4d9a52db7704b3dc57a5a8ef2c468670f` | `Online_Input-Output-Tabellen/E_tab34.xlsx` |

### Tool versions

- numpy: 2.5.3
- openpyxl: 3.1.5
- python: 3.14.8
- scipy: 1.18.1

### Seeds, RNG, draw serialization and draw hashes

- Seeds: control A = 3519, control B = 3520
- RNG: numpy.random.Generator with PCG64; control A `np.random.Generator(np.random.PCG64(3519))`; control B `np.random.Generator(np.random.PCG64(3520))`
- Draw serialization: little-endian C-order int64 tobytes(); full draw arrays stored: false

| control | sample/family | label | shape | SHA-256 | draw rule |
| --- | --- | --- | --- | --- | --- |
| control_a | primary_21 | `control_a_permutation_indices_primary_21` | [9999, 21] | `8268c7e78cefb4d74686e6d391f9c5bc88c0beda6a9792c2d23b64eb60660163` | rng.permutation(n) per draw in draw order; sample order primary_21 then all_eligible_74; same per-sample array for all three cost conventions |
| control_a | all_eligible_74 | `control_a_permutation_indices_all_eligible_74` | [9999, 74] | `37f9278aa59201c3e223d616091fd2bced4458ad1a2e3be462ae39709621af23` | rng.permutation(n) per draw in draw order; sample order primary_21 then all_eligible_74; same per-sample array for all three cost conventions |
| control_b | within_stratum_primary | `control_b_supplier_permutation_indices_within_stratum_primary` | [9999, 74] | `945340021fc6dac4341d0c05d489fe13665a8b471fa5403ea259bd838f66900f` | generated first: for each draw, ascending stratum ids 1..4 and ascending supplier index within stratum, rng.permutation(group_size) per group; full 74-supplier permutation array stored as hash only |
| control_b | unrestricted_74 | `control_b_supplier_permutation_indices_unrestricted_74` | [9999, 74] | `fca942b3afd14eb7ede35cea2a746700363582be0f0ff4d6fb8b4efc305cdee9` | generated after the within-stratum draws: rng.permutation(74) per draw; full 74-supplier permutation array stored as hash only |

### Frozen alpha, samples and strata

- Alpha value: 97.7586980519
- Alpha formula: sum_{i in primary_21} P_i / sum_{i in primary_21} H_i
- Frozen scalar: true; applied: V = alpha * H on all 74 products and both scoring panels

- Primary scored sample (21 products): `10`, `13`, `14`, `15`, `16`, `17`, `18`, `20`, `21`, `22`, `23`, `24`, `25`, `26`, `27`, `28`, `29`, `30`, `31`, `32`, `33`
- All-eligible panel (74 products): `01`, `02`, `03`, `05-07`, `08-09`, `10`, `11-12`, `13`, `14`, `15`, `16`, `17`, `18`, `19`, `20`, `21`, `22`, `23`, `24`, `25`, `26`, `27`, `28`, `29`, `30`, `31`, `32`, `33`, `35`, `36`, `37-39`, `41`, `42`, `43`, `45`, `46`, `47`, `49`, `50`, `51`, `52`, `53`, `55-56`, `58`, `59`, `60`, `61`, `62-63`, `64`, `65`, `66`, `68`, `69`, `70`, `71`, `72`, `73`, `74-75`, `77`, `78`, `79`, `80-82`, `84`, `85`, `86`, `87-88`, `90`, `91`, `92`, `93`, `94`, `95`, `96`, `97`
- Upstream retention: true; retained groups: `11-12`, `19`
- Exclusions from primary (53 products, retained upstream): `01`, `02`, `03`, `05-07`, `08-09`, `11-12`, `19`, `35`, `36`, `37-39`, `41`, `42`, `43`, `45`, `46`, `47`, `49`, `50`, `51`, `52`, `53`, `55-56`, `58`, `59`, `60`, `61`, `62-63`, `64`, `65`, `66`, `68`, `69`, `70`, `71`, `72`, `73`, `74-75`, `77`, `78`, `79`, `80-82`, `84`, `85`, `86`, `87-88`, `90`, `91`, `92`, `93`, `94`, `95`, `96`, `97`

- Strata rule: sort ascending by (s_j, trimmed CPA string); rank r = 0..73; stratum = 1 + floor(4 * r / 74)
- Strata sizes: [19, 18, 19, 18]; tie count: 0
- Strata assignments SHA-256: `c97b1bfcd980f835b16e0dd4ff83897a30a7cc31443ea8aa3c052ed742cc1b16`

| CPA | share | rank | stratum |
| --- | --- | --- | --- |
| `97` | 0 | 0 | 1 |
| `78` | 0.115805719549 | 1 | 1 |
| `85` | 0.124169067143 | 2 | 1 |
| `19` | 0.146249367504 | 3 | 1 |
| `26` | 0.148944370074 | 4 | 1 |
| `72` | 0.166751378975 | 5 | 1 |
| `90` | 0.166952001625 | 6 | 1 |
| `15` | 0.175357705458 | 7 | 1 |
| `86` | 0.200796591269 | 8 | 1 |
| `77` | 0.218363202897 | 9 | 1 |
| `29` | 0.221959612773 | 10 | 1 |
| `27` | 0.225796546057 | 11 | 1 |
| `32` | 0.228834398388 | 12 | 1 |
| `95` | 0.229384898602 | 13 | 1 |
| `20` | 0.229863144902 | 14 | 1 |
| `96` | 0.236966090441 | 15 | 1 |
| `21` | 0.242706412435 | 16 | 1 |
| `87-88` | 0.24685168199 | 17 | 1 |
| `13` | 0.249868071265 | 18 | 1 |
| `84` | 0.250444637479 | 19 | 2 |
| `14` | 0.253572739143 | 20 | 2 |
| `46` | 0.262285007264 | 21 | 2 |
| `05-07` | 0.264216376404 | 22 | 2 |
| `22` | 0.267142433055 | 23 | 2 |
| `28` | 0.282097363645 | 24 | 2 |
| `55-56` | 0.284449264345 | 25 | 2 |
| `30` | 0.286412874356 | 26 | 2 |
| `69` | 0.298610810075 | 27 | 2 |
| `80-82` | 0.300778775752 | 28 | 2 |
| `93` | 0.303807493001 | 29 | 2 |
| `94` | 0.308899438891 | 30 | 2 |
| `68` | 0.314921141593 | 31 | 2 |
| `62-63` | 0.318122991878 | 32 | 2 |
| `33` | 0.318200771053 | 33 | 2 |
| `92` | 0.319661008558 | 34 | 2 |
| `47` | 0.32200733429 | 35 | 2 |
| `59` | 0.32586787322 | 36 | 2 |
| `61` | 0.328100556488 | 37 | 3 |
| `45` | 0.330086114365 | 38 | 3 |
| `51` | 0.332584166523 | 39 | 3 |
| `79` | 0.332614364356 | 40 | 3 |
| `64` | 0.332748848391 | 41 | 3 |
| `11-12` | 0.341871365881 | 42 | 3 |
| `31` | 0.342723909151 | 43 | 3 |
| `52` | 0.348365483325 | 44 | 3 |
| `60` | 0.35165007146 | 45 | 3 |
| `36` | 0.352218133131 | 46 | 3 |
| `71` | 0.364785256078 | 47 | 3 |
| `17` | 0.368653274278 | 48 | 3 |
| `25` | 0.373073938225 | 49 | 3 |
| `18` | 0.373101728553 | 50 | 3 |
| `23` | 0.388170362412 | 51 | 3 |
| `49` | 0.390486029378 | 52 | 3 |
| `74-75` | 0.391776581622 | 53 | 3 |
| `24` | 0.392161592501 | 54 | 3 |
| `91` | 0.396570951907 | 55 | 3 |
| `65` | 0.402286293562 | 56 | 4 |
| `43` | 0.403856892796 | 57 | 4 |
| `53` | 0.412571591161 | 58 | 4 |
| `70` | 0.420009311145 | 59 | 4 |
| `03` | 0.424518733288 | 60 | 4 |
| `02` | 0.46357028418 | 61 | 4 |
| `08-09` | 0.465472626572 | 62 | 4 |
| `01` | 0.467101842929 | 63 | 4 |
| `16` | 0.469316979797 | 64 | 4 |
| `58` | 0.476444826715 | 65 | 4 |
| `73` | 0.503690494033 | 66 | 4 |
| `10` | 0.524547948286 | 67 | 4 |
| `66` | 0.526145034126 | 68 | 4 |
| `37-39` | 0.548987324402 | 69 | 4 |
| `41` | 0.571873937005 | 70 | 4 |
| `50` | 0.591755011169 | 71 | 4 |
| `42` | 0.663415821362 | 72 | 4 |
| `35` | 0.716836596436 | 73 | 4 |

## E2 statistics and regressions

### E2: primary_21 / C0

n = 21; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.683934428979 | true |  | false | 8.34424859021e+20 | 1.65933404631e+21 | 8.0477596144e+20 |
| raw_log | 0.895402942722 | true |  | false | 21.9490123654 | 20.4068380771 | 18.950203068 |
| adjusted_level | 0.0626251436399 | true |  | false | 0.030318769763 | 5.20822244709 | 0.0248856669758 |
| adjusted_log | 0.0839925167594 | true |  | false | 4.48691626128 | 0.0270345652038 | 0.0292532600255 |

- D = 0.460612651359; D^2 = 0.212164014592; max relative deviation = 1.97455266322
- S(x) = 4.48691626128; S(y) = 0.0270345652038; S(e) = 4.45544430643; B(x,y) = 0.0292532600255; B(y,e) = -0.00221869482176
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 21 | 585895000 | 23457277000 | 8415125285.71 | 2.32152586408e+21 | 8.34424859021e+20 | false | false |
| P_over_C | 21 | 0.972681624369 | 1.13889597682 | 1.05413312577 | 23.3654483534 | 0.030318769763 | false | false |
| V | 21 | 706417457.607 | 40938022389 | 8415125285.71 | 3.14643505137e+21 | 1.65933404631e+21 | false | false |
| V_over_C | 21 | 0.353712925402 | 2.58345224513 | 1.10354543199 | 30.7822853767 | 5.20822244709 | false | false |
| e | 21 | -0.905222941181 | 1.09009366239 | 0.0550936316479 | 4.51918577965 | 4.45544430643 | false | false |
| log_P | 21 | 20.1886511506 | 23.8784466035 | 22.456673175 | 10612.2945843 | 21.9490123654 | false | false |
| log_V | 21 | 20.3757169204 | 24.4353251109 | 22.4015795434 | 10558.8529249 | 20.4068380771 | false | false |
| x | 21 | -1.03926964003 | 0.949126584009 | -0.00302041107729 | 4.48710784183 | 4.48691626128 | false | false |
| y | 21 | -0.0276984606502 | 0.13005935178 | 0.0520732205706 | 0.0839785915163 | 0.0270345652038 | false | false |

#### K2 bound block

- Applicable: true (S(e) < S(x) and S(y) > 0); reason if not: null
- S(x) = 4.48691626128; S(y) = 0.0270345652038; S(e) = 4.45544430643; rho(x,y) = 0.0839925167594
- rhs = 0.0837505904489; positive_rhs = true; holds = true
- Equality B(y,e) == 0: false; B(y,e) = -0.00221869482176
- Polynomial identity 1 residual: 2.28983498829e-16 (within tolerance true)
- Polynomial identity 2 residual: 7.50810004446e-18 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 4.45544430643; S(x)+S(y) = 4.51395082649; residual = -0.0585065200511; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 21; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [145.397936444, 1.49784461352, 0.198527411666]; condition number = 732.382169413; residual SS = 0.0260063039988; total SS = 21.9490123654; explained SS = 21.9230060614; fitted values SS = 10612.268578; R^2 = 0.998815149239
- Coefficients: {intercept: -0.0934664717199, log_C: 0.995791374601, log_V: 0.0107060424135}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 21; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [4.58260227773, 2.11822194446]; condition number = 2.16341931954; residual SS = 0.0268438432976; total SS = 0.0270345652038; explained SS = 0.000190721906158; fitted values SS = 0.0571347482187; R^2 = 0.00705474287158
- Coefficients: {intercept: 0.0520929126855, log_V_over_C: 0.00651968040455}; reason: null

### E2: primary_21 / C_tax

n = 21; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.683934428979 | true |  | false | 8.34424859021e+20 | 1.65933404631e+21 | 8.0477596144e+20 |
| raw_log | 0.895402942722 | true |  | false | 21.9490123654 | 20.4068380771 | 18.950203068 |
| adjusted_level | 0.0520469823654 | true |  | false | 0.0286126782502 | 5.15639479392 | 0.0199916155211 |
| adjusted_log | 0.0865210465956 | true |  | false | 4.48850110453 | 0.0255962377735 | 0.0293265179323 |

- D = 0.460612651359; D^2 = 0.212164014592; max relative deviation = 1.97455266322
- S(x) = 4.48850110453; S(y) = 0.0255962377735; S(e) = 4.45544430643; B(x,y) = 0.0293265179323; B(y,e) = -0.00373028015879
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 21 | 585895000 | 23457277000 | 8415125285.71 | 2.32152586408e+21 | 8.34424859021e+20 | false | false |
| P_over_C | 21 | 0.975333861893 | 1.12621269103 | 1.05170104308 | 23.2561894425 | 0.0286126782502 | false | false |
| V | 21 | 706417457.607 | 40938022389 | 8415125285.71 | 3.14643505137e+21 | 1.65933404631e+21 | false | false |
| V_over_C | 21 | 0.353590001368 | 2.57322187461 | 1.10091663977 | 30.6087611959 | 5.15639479392 | false | false |
| e | 21 | -0.905222941181 | 1.09009366239 | 0.0550936316479 | 4.51918577965 | 4.45544430643 | false | false |
| log_P | 21 | 20.1886511506 | 23.8784466035 | 22.456673175 | 10612.2945843 | 21.9490123654 | false | false |
| log_V | 21 | 20.3757169204 | 24.4353251109 | 22.4015795434 | 10558.8529249 | 20.4068380771 | false | false |
| x | 21 | -1.03961722529 | 0.945158761455 | -0.00529622401605 | 4.48909015429 | 4.48850110453 | false | false |
| y | 21 | -0.0249754441427 | 0.118860402669 | 0.0497974076319 | 0.0776716557175 | 0.0255962377735 | false | false |

#### K2 bound block

- Applicable: true (S(e) < S(x) and S(y) > 0); reason if not: null
- S(x) = 4.48850110453; S(y) = 0.0255962377735; S(e) = 4.45544430643; rho(x,y) = 0.0865210465956
- rhs = 0.0858182638711; positive_rhs = true; holds = true
- Equality B(y,e) == 0: false; B(y,e) = -0.00373028015879
- Polynomial identity 1 residual: -2.8449465006e-16 (within tolerance true)
- Polynomial identity 2 residual: 1.13502414932e-18 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 4.45544430643; S(x)+S(y) = 4.5140973423; residual = -0.0586530358647; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 21; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [145.406140322, 1.49810043471, 0.198934462211]; condition number = 730.924841812; residual SS = 0.0254014462195; total SS = 21.9490123654; explained SS = 21.9236109191; fitted values SS = 10612.2691828; R^2 = 0.998842706642
- Coefficients: {intercept: 0.0408801439053, log_C: 0.993597539882, log_V: 0.00680203786069}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 21; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [4.58265743541, 2.11857050484]; condition number = 2.16308941569; residual SS = 0.0254046271147; total SS = 0.0255962377735; explained SS = 0.000191610658883; fitted values SS = 0.0522670286028; R^2 = 0.00748589150399
- Coefficients: {intercept: 0.0498320115687, log_V_over_C: 0.00653369961361}; reason: null

### E2: primary_21 / C_imp

n = 21; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.683934428979 | true |  | false | 8.34424859021e+20 | 1.65933404631e+21 | 8.0477596144e+20 |
| raw_log | 0.895402942722 | true |  | false | 21.9490123654 | 20.4068380771 | 18.950203068 |
| adjusted_level | -0.113443437826 | true |  | false | 0.0372609729418 | 4.94250943752 | -0.0486833245312 |
| adjusted_log | -0.116389194652 | true |  | false | 4.3305925521 | 0.0346632702128 | -0.0450942420633 |

- D = 0.460612651359; D^2 = 0.212164014592; max relative deviation = 1.97455266322
- S(x) = 4.3305925521; S(y) = 0.0346632702128; S(e) = 4.45544430643; B(x,y) = -0.0450942420633; B(y,e) = 0.0797575122762
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 21 | 585895000 | 23457277000 | 8415125285.71 | 2.32152586408e+21 | 8.34424859021e+20 | false | false |
| P_over_C | 21 | 0.949178452564 | 1.11918842524 | 1.04320567632 | 22.891100718 | 0.0372609729418 | false | false |
| V | 21 | 706417457.607 | 40938022389 | 8415125285.71 | 3.14643505137e+21 | 1.65933404631e+21 | false | false |
| V_over_C | 21 | 0.353712925402 | 2.56698293467 | 1.08828190687 | 29.8140171226 | 4.94250943752 | false | false |
| e | 21 | -0.905222941181 | 1.09009366239 | 0.0550936316479 | 4.51918577965 | 4.45544430643 | false | false |
| log_P | 21 | 20.1886511506 | 23.8784466035 | 22.456673175 | 10612.2945843 | 21.9490123654 | false | false |
| log_V | 21 | 20.3757169204 | 24.4353251109 | 22.4015795434 | 10558.8529249 | 20.4068380771 | false | false |
| x | 21 | -1.03926964003 | 0.942731253899 | -0.0136169482805 | 4.33448639899 | 4.3305925521 | false | false |
| y | 21 | -0.0521584553057 | 0.112603802317 | 0.0414766833675 | 0.0707898907393 | 0.0346632702128 | false | false |

#### K2 bound block

- Applicable: false (S(e) < S(x) and S(y) > 0); reason if not: S(e) >= S(x)
- S(x) = 4.3305925521; S(y) = 0.0346632702128; S(e) = 4.45544430643; rho(x,y) = -0.116389194652
- rhs = null; positive_rhs = null; holds = null
- Equality B(y,e) == 0: null; B(y,e) = 0.0797575122762
- Polynomial identity 1 residual: 8.32667268469e-17 (within tolerance true)
- Polynomial identity 2 residual: -1.30104260698e-17 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 4.45544430643; S(x)+S(y) = 4.36525582231; residual = 0.0901884841266; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 21; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [145.430988779, 1.47143211238, 0.197844983152]; condition number = 735.075443723; residual SS = 0.0296542999515; total SS = 21.9490123654; explained SS = 21.9193580654; fitted values SS = 10612.26493; R^2 = 0.998648946046
- Coefficients: {intercept: -0.298716972047, log_C: 1.016502386, log_V: -0.0013262711764}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 21; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [4.58311085866, 2.08076458452]; condition number = 2.20260902784; residual SS = 0.0341937061421; total SS = 0.0346632702128; explained SS = 0.000469564070691; fitted values SS = 0.0365961845971; R^2 = 0.0135464446317
- Coefficients: {intercept: 0.0413348907711, log_V_over_C: -0.0104129496185}; reason: null

### E2: all_eligible_74 / C0

n = 74; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.779486875453 | true |  | false | 7.85392079554e+21 | 1.90040820371e+22 | 9.52303792877e+21 |
| raw_log | 0.899277036648 | true |  | false | 129.956123422 | 144.255372551 | 123.128297923 |
| adjusted_level | 0.427664161428 | true |  | false | 1.7859978593 | 114.434835956 | 6.1139579898 |
| adjusted_log | 0.424308965498 | true |  | false | 32.0435385851 | 1.22229921159 | 2.65546883529 |

- D = 0.614629091911; D^2 = 0.377768920623; max relative deviation = 5.20779389539
- S(x) = 32.0435385851; S(y) = 1.22229921159; S(e) = 27.9549001261; B(x,y) = 2.65546883529; B(y,e) = -1.4331696237
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 74 | 97607000 | 56598404000 | 9979246608.11 | 1.52232376476e+22 | 7.85392079554e+21 | false | false |
| P_over_C | 74 | 0.841577823836 | 1.57178811406 | 1.13799987999 | 97.619233646 | 1.7859978593 | false | false |
| V | 74 | 140923297.77 | 68247271644.5 | 14764389326.5 | 3.51351342587e+22 | 1.90040820371e+22 | false | false |
| V_over_C | 74 | 0.180551681502 | 6.44715820733 | 1.86598055369 | 372.094209535 | 114.434835956 | false | false |
| e | 74 | -1.79604298503 | 1.82580558249 | -0.300485936716 | 34.6364931903 | 27.9549001261 | false | false |
| log_P | 74 | 18.3964597701 | 24.7592466239 | 22.3934580124 | 37238.5112932 | 129.956123422 | false | false |
| log_V | 74 | 18.7637263129 | 24.9464032943 | 22.6939439491 | 38255.3721781 | 144.255372551 | false | false |
| x | 74 | -1.71173821808 | 1.86363944571 | 0.421176024916 | 45.1703426384 | 32.0435385851 | false | false |
| y | 74 | -0.17247678735 | 0.452213897431 | 0.120690088199 | 2.30019041842 | 1.22229921159 | false | false |

#### K2 bound block

- Applicable: true (S(e) < S(x) and S(y) > 0); reason if not: null
- S(x) = 32.0435385851; S(y) = 1.22229921159; S(e) = 27.9549001261; rho(x,y) = 0.424308965498
- rhs = 0.357206308323; positive_rhs = true; holds = true
- Equality B(y,e) == 0: false; B(y,e) = -1.4331696237
- Polynomial identity 1 residual: 1.7763568394e-15 (within tolerance true)
- Polynomial identity 2 residual: -1.7763568394e-15 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 27.9549001261; S(x)+S(y) = 33.2658377967; residual = -5.31093767058; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 74; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [274.141102368, 3.98939881496, 0.503531785822]; condition number = 544.436538243; residual SS = 1.00211370756; total SS = 129.956123422; explained SS = 128.954009714; fitted values SS = 37237.5091795; R^2 = 0.992288830405
- Coefficients: {intercept: 0.107932216665, log_C: 0.916422660078, log_V: 0.0825884020665}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 74; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [9.69145126356, 5.02455122816]; condition number = 1.92881927628; residual SS = 1.0022387861; total SS = 1.22229921159; explained SS = 0.220060425489; fitted values SS = 1.29795163232; R^2 = 0.180038098202
- Coefficients: {intercept: 0.0857869577175, log_V_over_C: 0.0828706488904}; reason: null

### E2: all_eligible_74 / C_tax

n = 74; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.779486875453 | true |  | false | 7.85392079554e+21 | 1.90040820371e+22 | 9.52303792877e+21 |
| raw_log | 0.899277036648 | true |  | false | 129.956123422 | 144.255372551 | 123.128297923 |
| adjusted_level | 0.516835122566 | true |  | false | 1.88484937131 | 136.597356735 | 8.29299668195 |
| adjusted_log | 0.470194352723 | true |  | false | 32.7916116489 | 1.29766860581 | 3.06719006428 |

- D = 0.614629091911; D^2 = 0.377768920623; max relative deviation = 5.20779389539
- S(x) = 32.7916116489; S(y) = 1.29766860581; S(e) = 27.9549001261; B(x,y) = 3.06719006428; B(y,e) = -1.76952145847
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 74 | 97607000 | 56598404000 | 9979246608.11 | 1.52232376476e+22 | 7.85392079554e+21 | false | false |
| P_over_C | 74 | 0.838892952368 | 1.63089550737 | 1.13382229733 | 97.0157715135 | 1.88484937131 | false | false |
| V | 74 | 140923297.77 | 68247271644.5 | 14764389326.5 | 3.51351342587e+22 | 1.90040820371e+22 | false | false |
| V_over_C | 74 | 0.180924901493 | 8.37327842179 | 1.87919551564 | 397.919164899 | 136.597356735 | false | false |
| e | 74 | -1.79604298503 | 1.82580558249 | -0.300485936716 | 34.6364931903 | 27.9549001261 | false | false |
| log_P | 74 | 18.3964597701 | 24.7592466239 | 22.3934580124 | 37238.5112932 | 129.956123422 | false | false |
| log_V | 74 | 18.7637263129 | 24.9464032943 | 22.6939439491 | 38255.3721781 | 144.255372551 | false | false |
| x | 74 | -1.70967324269 | 2.125045495 | 0.416964930949 | 45.6572334183 | 32.7916116489 | false | false |
| y | 74 | -0.175672170205 | 0.489129254985 | 0.116478994233 | 2.30165295702 | 1.29766860581 | false | false |

#### K2 bound block

- Applicable: true (S(e) < S(x) and S(y) > 0); reason if not: null
- S(x) = 32.7916116489; S(y) = 1.29766860581; S(e) = 27.9549001261; rho(x,y) = 0.470194352723
- rhs = 0.384055254832; positive_rhs = true; holds = true
- Equality B(y,e) == 0: false; B(y,e) = -1.76952145847
- Polynomial identity 1 residual: 7.9936057773e-15 (within tolerance true)
- Polynomial identity 2 residual: 9.32587340685e-15 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 27.9549001261; S(x)+S(y) = 34.0892802547; residual = -6.13438012857; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 74; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [274.167506744, 4.03721270949, 0.504345193635]; condition number = 543.610824895; residual SS = 1.00901463465; total SS = 129.956123422; explained SS = 128.947108787; fitted values SS = 37237.5022786; R^2 = 0.992235728428
- Coefficients: {intercept: 0.160460463782, log_C: 0.903890873139, log_V: 0.0924052486289}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 74; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [9.68415014118, 5.08669533799]; condition number = 1.90381957198; residual SS = 1.01077648867; total SS = 1.29766860581; explained SS = 0.286892117142; fitted values SS = 1.29087646835; R^2 = 0.221082729333
- Coefficients: {intercept: 0.0774778403078, log_V_over_C: 0.0935358132783}; reason: null

### E2: all_eligible_74 / C_imp

n = 74; availability all positive = true; no epsilon or log substitution.

| correlation | value | defined | reason | near_degenerate | S_a | S_b | B_ab |
| --- | --- | --- | --- | --- | --- | --- | --- |
| raw_level | 0.779486875453 | true |  | false | 7.85392079554e+21 | 1.90040820371e+22 | 9.52303792877e+21 |
| raw_log | 0.899277036648 | true |  | false | 129.956123422 | 144.255372551 | 123.128297923 |
| adjusted_level | -0.0525119016217 | true |  | false | 1.11563074137 | 69.3802796758 | -0.461993648852 |
| adjusted_log | 0.00489150670505 | true |  | false | 27.0025661752 | 1.00325301408 | 0.0254595315985 |

- D = 0.614629091911; D^2 = 0.377768920623; max relative deviation = 5.20779389539
- S(x) = 27.0025661752; S(y) = 1.00325301408; S(e) = 27.9549001261; B(x,y) = 0.0254595315985; B(y,e) = 0.977793482479
- Constant series: []; near-degenerate series: []; near-degenerate correlations: []; undefined correlations: []

#### Series flags

| series | n | min | max | mean | sum_sq | S | constant | near_degenerate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P | 74 | 97607000 | 56598404000 | 9979246608.11 | 1.52232376476e+22 | 7.85392079554e+21 | false | false |
| P_over_C | 74 | 0.707229287778 | 1.44194395497 | 1.07186926451 | 86.1345060359 | 1.11563074137 | false | false |
| V | 74 | 140923297.77 | 68247271644.5 | 14764389326.5 | 3.51351342587e+22 | 1.90040820371e+22 | false | false |
| V_over_C | 74 | 0.180551681502 | 5.52530976627 | 1.694542332 | 281.86933458 | 69.3802796758 | false | false |
| e | 74 | -1.79604298503 | 1.82580558249 | -0.300485936716 | 34.6364931903 | 27.9549001261 | false | false |
| log_P | 74 | 18.3964597701 | 24.7592466239 | 22.3934580124 | 37238.5112932 | 129.956123422 | false | false |
| log_V | 74 | 18.7637263129 | 24.9464032943 | 22.6939439491 | 38255.3721781 | 144.255372551 | false | false |
| x | 74 | -1.71173821808 | 1.70933931213 | 0.363219965564 | 36.7652931857 | 27.0025661752 | false | false |
| y | 74 | -0.346400354803 | 0.365992171929 | 0.062734028848 | 1.29448433386 | 1.00325301408 | false | false |

#### K2 bound block

- Applicable: false (S(e) < S(x) and S(y) > 0); reason if not: S(e) >= S(x)
- S(x) = 27.0025661752; S(y) = 1.00325301408; S(e) = 27.9549001261; rho(x,y) = 0.00489150670505
- rhs = null; positive_rhs = null; holds = null
- Equality B(y,e) == 0: null; B(y,e) = 0.977793482479
- Polynomial identity 1 residual: 6.77236045021e-15 (within tolerance true)
- Polynomial identity 2 residual: 5.99520433298e-15 (within tolerance true)
- Exactly-zero condition when both vary: S(e) = 27.9549001261; S(x)+S(y) = 28.0058191893; residual = -0.050919063197; both_vary = true; zero_requires = false

#### Regression: main_log_price_on_log_value_log_cost

- Response: log_P; columns: [intercept, log_V, log_C]; n = 74; rank = 3; rank deficient = false; collinear columns = []
- Singular values: [274.492235706, 3.66043891349, 0.503307698035]; condition number = 545.376589268; residual SS = 1.00295889155; total SS = 129.956123422; explained SS = 128.95316453; fitted values SS = 37237.5083343; R^2 = 0.992282326795
- Coefficients: {intercept: 0.0949511370084, log_C: 0.997929418953, log_V: 0.00061780648211}; reason: null

#### Regression: adjusted_margin_log_ratio

- Response: log_P_over_C; columns: [intercept, log_V_over_C]; n = 74; rank = 2; rank deficient = false; collinear columns = []
- Singular values: [9.38503812855, 4.76301926423]; condition number = 1.9703968445; residual SS = 1.00322900941; total SS = 1.00325301408; explained SS = 2.40046721858e-05; fitted values SS = 0.291255324459; R^2 = 2.39268378455e-05
- Coefficients: {intercept: 0.0623915647232, log_V_over_C: 0.000942856002399}; reason: null

## Control A: permutation of x = log(V/C), seed 3519

### Control A: primary_21 / C0

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_primary_21`; shape [9999, 21]; SHA-256 `8268c7e78cefb4d74686e6d391f9c5bc88c0beda6a9792c2d23b64eb60660163`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.460612651359; p = 0.3499 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 3498; close_fraction = 0.349834983498; median gap = 0.00334922023851; null quantiles {2.5: 0.448285448699, 50: 0.463961871598, 97.5: 0.479385581315}; min = 0.434478117023; max = 0.49044941946; mean = 0.463732432035

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | 0.0292532600255 | -0.00326107886954 | -0.15603521029 | -0.00326107886954 | 0.1468970563 | -0.0325143388951 | -0.268701233772 | 0.274877454439 | -0.00169382202752 |
| B_ye_star | -0.00221869482176 | 0.0302956440733 | -0.119862491096 | 0.0302956440733 | 0.183069775493 | 0.0325143388951 | -0.247842889235 | 0.295735798975 | 0.0287283872313 |
| D | 0.460612651359 | 0.463961871598 | 0.448285448699 | 0.463961871598 | 0.479385581315 | 0.00334922023851 | 0.434478117023 | 0.49044941946 | 0.463732432035 |
| D_squared | 0.212164014592 | 0.215260618296 | 0.200959843518 | 0.215260618296 | 0.229810535575 | 0.00309660370429 | 0.188771234172 | 0.240540633049 | 0.21511135574 |
| S_e_star | 4.45544430643 | 4.52047298423 | 4.22015671389 | 4.52047298423 | 4.82602124707 | 0.0650286777902 | 3.96419591761 | 5.05135329403 | 4.51733847054 |
| S_x_star | 4.48691626128 | 4.48691626128 | 4.48691626128 | 4.48691626128 | 4.48691626128 | 0 | 4.48691626128 | 4.48691626128 | 4.48691626128 |
| S_y | 0.0270345652038 | 0.0270345652038 | 0.0270345652038 | 0.0270345652038 | 0.0270345652038 | 0 | 0.0270345652038 | 0.0270345652038 | 0.0270345652038 |
| adjusted_level_correlation | 0.0626251436399 | -0.0110369987538 | -0.431862157072 | -0.0110369987538 | 0.438778016562 | -0.0736621423937 | -0.739893189279 | 0.759971112608 | -0.0042008463013 |
| adjusted_log_correlation | 0.0839925167594 | -0.00936327169569 | -0.448011264518 | -0.00936327169569 | 0.42177362292 | -0.0933557884551 | -0.771500094729 | 0.789233377019 | -0.00486333403215 |
| max_relative_deviation | 1.97455266322 | 1.95496360674 | 1.74991823741 | 1.95496360674 | 2.21983138029 | -0.0195890564793 | 1.74991823741 | 2.21983138029 | 1.98219560809 |
| raw_level_correlation | 0.683934428979 | 0.831302841115 | 0.670868827565 | 0.831302841115 | 0.924062943768 | 0.147368412136 | 0.553706376554 | 0.962410247363 | 0.820783786483 |
| raw_log_correlation | 0.895402942722 | 0.909558451831 | 0.88874556107 | 0.909558451831 | 0.946533118967 | 0.0141555091089 | 0.881153874189 | 0.979443428443 | 0.911825093962 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.683934428979; null median 0.831302841115; null quantiles {2.5: 0.670868827565, 50: 0.831302841115, 97.5: 0.924062943768}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.895402942722; null median 0.909558451831; null quantiles {2.5: 0.88874556107, 50: 0.909558451831, 97.5: 0.946533118967}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.213662679109; var_y = 0.0012873602478; cov_xy = 0.00139301238217; theoretical E[D*^2] = 0.214950039356; theoretical E[D*^2]-D^2 = 0.00278602476434; 2*cov_xy = 0.00278602476434; identity residual = -2.77555756156e-17; within tolerance = true; empirical mean D*^2 = 0.21511135574; empirical minus theory = 0.000161316383573; empirical minus (D^2+2cov) = 0.000161316383573
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 3.58046925442e-15
- K2 per-draw summary: applicable 4250; not applicable 5749; holds 4250; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 3.71924713249e-15); polynomial identity 2 violations 0 (max residual 1.03216046821e-16)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

### Control A: primary_21 / C_tax

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_primary_21`; shape [9999, 21]; SHA-256 `8268c7e78cefb4d74686e6d391f9c5bc88c0beda6a9792c2d23b64eb60660163`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.460612651359; p = 0.3451 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 3450; close_fraction = 0.34503450345; median gap = 0.00333696599404; null quantiles {2.5: 0.448499673503, 50: 0.463949617353, 97.5: 0.478749730974}; min = 0.436316610066; max = 0.489840425727; mean = 0.463759558051

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | 0.0293265179323 | -0.00306842699339 | -0.149565030496 | -0.00306842699339 | 0.144953121257 | -0.0323949449257 | -0.262359576955 | 0.258140736849 | -0.0018492814169 |
| B_ye_star | -0.00373028015879 | 0.0286646647669 | -0.119356883483 | 0.0286646647669 | 0.175161268269 | 0.0323949449257 | -0.232544499075 | 0.287955814729 | 0.0274455191904 |
| D | 0.460612651359 | 0.463949617353 | 0.448499673503 | 0.463949617353 | 0.478749730974 | 0.00333696599404 | 0.436316610066 | 0.489840425727 | 0.463759558051 |
| D_squared | 0.212164014592 | 0.215249247442 | 0.201151957133 | 0.215249247442 | 0.229201304919 | 0.00308523285007 | 0.190372184219 | 0.239943642677 | 0.21513313834 |
| S_e_star | 4.45544430643 | 4.52023419629 | 4.22419109979 | 4.52023419629 | 4.81322740329 | 0.0647898898515 | 3.9978158686 | 5.03881649621 | 4.51779590513 |
| S_x_star | 4.48850110453 | 4.48850110453 | 4.48850110453 | 4.48850110453 | 4.48850110453 | 0 | 4.48850110453 | 4.48850110453 | 4.48850110453 |
| S_y | 0.0255962377735 | 0.0255962377735 | 0.0255962377735 | 0.0255962377735 | 0.0255962377735 | 0 | 0.0255962377735 | 0.0255962377735 | 0.0255962377735 |
| adjusted_level_correlation | 0.0520469823654 | -0.0131376213371 | -0.43327743927 | -0.0131376213371 | 0.44552411585 | -0.0651846037026 | -0.753750566669 | 0.745138591309 | -0.0047305028902 |
| adjusted_log_correlation | 0.0865210465956 | -0.00905267769882 | -0.441256715252 | -0.00905267769882 | 0.427650353423 | -0.0955737242944 | -0.774030699277 | 0.761583996186 | -0.00545587321377 |
| max_relative_deviation | 1.97455266322 | 1.95042286306 | 1.75837511841 | 1.95042286306 | 2.18508070554 | -0.0241298001614 | 1.75837511841 | 2.18508070554 | 1.97642964264 |
| raw_level_correlation | 0.683934428979 | 0.832328343027 | 0.672078980381 | 0.832328343027 | 0.924185245176 | 0.148393914049 | 0.555064797727 | 0.962371056863 | 0.821571722805 |
| raw_log_correlation | 0.895402942722 | 0.910377294855 | 0.889961351971 | 0.910377294855 | 0.946902176686 | 0.0149743521325 | 0.882461596025 | 0.980318974877 | 0.912682739251 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.683934428979; null median 0.832328343027; null quantiles {2.5: 0.672078980381, 50: 0.832328343027, 97.5: 0.924185245176}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.895402942722; null median 0.910377294855; null quantiles {2.5: 0.889961351971, 50: 0.910377294855, 97.5: 0.946902176686}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.213738147835; var_y = 0.00121886846541; cov_xy = 0.00139650085392; theoretical E[D*^2] = 0.2149570163; theoretical E[D*^2]-D^2 = 0.00279300170784; 2*cov_xy = 0.00279300170784; identity residual = 0; within tolerance = true; empirical mean D*^2 = 0.21513313834; empirical minus theory = 0.000176122039705; empirical minus (D^2+2cov) = 0.000176122039705
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 3.88578058619e-15
- K2 per-draw summary: applicable 4206; not applicable 5793; holds 4206; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 3.33066907388e-15); polynomial identity 2 violations 0 (max residual 9.54097911787e-17)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

### Control A: primary_21 / C_imp

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_primary_21`; shape [9999, 21]; SHA-256 `8268c7e78cefb4d74686e6d391f9c5bc88c0beda6a9792c2d23b64eb60660163`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.460612651359; p = 0.6819 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 6818; close_fraction = 0.681868186819; median gap = -0.00429275164884; null quantiles {2.5: 0.437977720906, 50: 0.45631989971, 97.5: 0.473220948002}; min = 0.423571786738; max = 0.487317259657; mean = 0.456025655586

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | -0.0450942420633 | -0.00376452299826 | -0.168721777962 | -0.00376452299826 | 0.168470828928 | 0.0413297190651 | -0.31089226022 | 0.298790796686 | -0.00180501282206 |
| B_ye_star | 0.0797575122762 | 0.0384277932111 | -0.133807558715 | 0.0384277932111 | 0.203385048175 | -0.0413297190651 | -0.264127526474 | 0.345555530433 | 0.0364682830349 |
| D | 0.460612651359 | 0.45631989971 | 0.437977720906 | 0.45631989971 | 0.473220948002 | -0.00429275164884 | 0.423571786738 | 0.487317259657 | 0.456025655586 |
| D_squared | 0.212164014592 | 0.208227850872 | 0.191824484022 | 0.208227850872 | 0.22393806563 | -0.00393616372048 | 0.179413058521 | 0.237478111559 | 0.208041230855 |
| S_e_star | 4.45544430643 | 4.3727848683 | 4.02831416445 | 4.3727848683 | 4.70269937823 | -0.0826594381301 | 3.76767422894 | 4.98704034275 | 4.36886584795 |
| S_x_star | 4.3305925521 | 4.3305925521 | 4.3305925521 | 4.3305925521 | 4.3305925521 | -8.881784197e-16 | 4.3305925521 | 4.3305925521 | 4.3305925521 |
| S_y | 0.0346632702128 | 0.0346632702128 | 0.0346632702128 | 0.0346632702128 | 0.0346632702128 | 0 | 0.0346632702128 | 0.0346632702128 | 0.0346632702128 |
| adjusted_level_correlation | -0.113443437826 | -0.00649270050857 | -0.448980715786 | -0.00649270050857 | 0.418472560572 | 0.106950737317 | -0.835493196653 | 0.756812517725 | -0.00460179988576 |
| adjusted_log_correlation | -0.116389194652 | -0.00971631365708 | -0.435474485404 | -0.00971631365708 | 0.434826780628 | 0.106672880995 | -0.802419513774 | 0.771185379873 | -0.00465877635554 |
| max_relative_deviation | 1.97455266322 | 1.93520692325 | 1.68347121182 | 1.93520692325 | 2.1641151478 | -0.0393457399771 | 1.68347121182 | 2.1641151478 | 1.95110996714 |
| raw_level_correlation | 0.683934428979 | 0.834364535205 | 0.674116088848 | 0.834364535205 | 0.927210804934 | 0.150430106226 | 0.556530771747 | 0.964348929859 | 0.824196223359 |
| raw_log_correlation | 0.895402942722 | 0.910691489752 | 0.890180253001 | 0.910691489752 | 0.947126192723 | 0.0152885470292 | 0.881097442986 | 0.97985689162 | 0.912909894854 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.683934428979; null median 0.834364535205; null quantiles {2.5: 0.674116088848, 50: 0.834364535205, 97.5: 0.927210804934}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.895402942722; null median 0.910691489752; null quantiles {2.5: 0.890180253001, 50: 0.910691489752, 97.5: 0.947126192723}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.206218692957; var_y = 0.0016506319149; cov_xy = -0.00214734486016; theoretical E[D*^2] = 0.207869324872; theoretical E[D*^2]-D^2 = -0.00429468972032; 2*cov_xy = -0.00429468972032; identity residual = 0; within tolerance = true; empirical mean D*^2 = 0.208041230855; empirical minus theory = 0.000171905983053; empirical minus (D^2+2cov) = 0.000171905983053
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 3.16413562018e-15
- K2 per-draw summary: applicable 4123; not applicable 5876; holds 4123; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 4.02455846427e-15); polynomial identity 2 violations 0 (max residual 1.2490009027e-16)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

### Control A: all_eligible_74 / C0

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_all_eligible_74`; shape [9999, 74]; SHA-256 `37f9278aa59201c3e223d616091fd2bced4458ad1a2e3be462ae39709621af23`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.614629091911; p = 0.0001 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 0; close_fraction = 0; median gap = 0.0557714576369; null quantiles {2.5: 0.64061865414, 50: 0.670400549548, 97.5: 0.699705465079}; min = 0.616970433669; max = 0.725227211106; mean = 0.670314073763

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | 2.65546883529 | 0.00375371549422 | -1.48182740329 | 0.00375371549422 | 1.4484052761 | -2.6517151198 | -2.82739788759 | 2.54877580555 | -0.000260702380525 |
| B_ye_star | -1.4331696237 | 1.2185454961 | -0.226106064507 | 1.2185454961 | 2.70412661488 | 2.6517151198 | -1.32647659396 | 4.04969709918 | 1.22255991397 |
| D | 0.614629091911 | 0.670400549548 | 0.64061865414 | 0.670400549548 | 0.699705465079 | 0.0557714576369 | 0.616970433669 | 0.725227211106 | 0.670314073763 |
| D_squared | 0.377768920623 | 0.449436896834 | 0.410392260061 | 0.449436896834 | 0.489587737882 | 0.0716679762107 | 0.380652516022 | 0.525954507728 | 0.449545394614 |
| S_e_star | 27.9549001261 | 33.2583303657 | 30.3690272445 | 33.2583303657 | 36.2294926033 | 5.3034302396 | 28.1682861856 | 38.9206335719 | 33.2663592015 |
| S_x_star | 32.0435385851 | 32.0435385851 | 32.0435385851 | 32.0435385851 | 32.0435385851 | 0 | 32.0435385851 | 32.0435385851 | 32.0435385851 |
| S_y | 1.22229921159 | 1.22229921159 | 1.22229921159 | 1.22229921159 | 1.22229921159 | 0 | 1.22229921159 | 1.22229921159 | 1.22229921159 |
| adjusted_level_correlation | 0.427664161428 | -0.0040260448019 | -0.218277901402 | -0.0040260448019 | 0.245146469972 | -0.43169020623 | -0.383384157669 | 0.482407512302 | 0.000119398604813 |
| adjusted_log_correlation | 0.424308965498 | 0.00059979432519 | -0.236776513503 | 0.00059979432519 | 0.231436097519 | -0.423709171173 | -0.451780964925 | 0.407260823764 | -4.16568087388e-05 |
| max_relative_deviation | 5.20779389539 | 5.04734754351 | 4.29819206246 | 5.04734754351 | 7.57093190902 | -0.160446351882 | 3.66114641989 | 7.70547480362 | 5.29135879506 |
| raw_level_correlation | 0.779486875453 | 0.72525568281 | 0.57337449853 | 0.72525568281 | 0.84248879918 | -0.0542311926434 | 0.447781697885 | 0.90902761205 | 0.720358689214 |
| raw_log_correlation | 0.899277036648 | 0.892023478219 | 0.87138358102 | 0.892023478219 | 0.915269119736 | -0.00725355842928 | 0.857678557923 | 0.935769015066 | 0.892442061175 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.779486875453; null median 0.72525568281; null quantiles {2.5: 0.57337449853, 50: 0.72525568281, 97.5: 0.84248879918}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.899277036648; null median 0.892023478219; null quantiles {2.5: 0.87138358102, 50: 0.892023478219, 97.5: 0.915269119736}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.433020791691; var_y = 0.0165175569134; cov_xy = 0.0358847139904; theoretical E[D*^2] = 0.449538348604; theoretical E[D*^2]-D^2 = 0.0717694279809; 2*cov_xy = 0.0717694279809; identity residual = 0; within tolerance = true; empirical mean D*^2 = 0.449545394614; empirical minus theory = 7.04601028445e-06; empirical minus (D^2+2cov) = 7.04601028445e-06
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 1.51961776496e-15
- K2 per-draw summary: applicable 2058; not applicable 7941; holds 2058; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 2.35367281221e-14); polynomial identity 2 violations 0 (max residual 2.6645352591e-14)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

### Control A: all_eligible_74 / C_tax

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_all_eligible_74`; shape [9999, 74]; SHA-256 `37f9278aa59201c3e223d616091fd2bced4458ad1a2e3be462ae39709621af23`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.614629091911; p = 0.0001 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 0; close_fraction = 0; median gap = 0.0639488181054; null quantiles {2.5: 0.648361806099, 50: 0.678577910016, 97.5: 0.70883308062}; min = 0.61863740724; max = 0.734823294362; mean = 0.678549140285

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | 3.06719006428 | 0.00732486874279 | -1.54580031175 | 0.00732486874279 | 1.49083795781 | -3.05986519554 | -2.93407500832 | 2.88428718681 | -1.91988506154e-05 |
| B_ye_star | -1.76952145847 | 1.29034373707 | -0.193169352002 | 1.29034373707 | 2.84346891756 | 3.05986519554 | -1.586618581 | 4.23174361413 | 1.29768780466 |
| D | 0.614629091911 | 0.678577910016 | 0.648361806099 | 0.678577910016 | 0.70883308062 | 0.0639488181054 | 0.61863740724 | 0.734823294362 | 0.678549140285 |
| D_squared | 0.377768920623 | 0.460467979962 | 0.420373031609 | 0.460467979962 | 0.502444336192 | 0.0826990593389 | 0.382712241636 | 0.539965273937 | 0.460666468276 |
| S_e_star | 27.9549001261 | 34.0746305172 | 31.1076043391 | 34.0746305172 | 37.1808808782 | 6.11973039108 | 28.3207058811 | 39.9574302713 | 34.0893186524 |
| S_x_star | 32.7916116489 | 32.7916116489 | 32.7916116489 | 32.7916116489 | 32.7916116489 | 7.1054273576e-15 | 32.7916116489 | 32.7916116489 | 32.7916116489 |
| S_y | 1.29766860581 | 1.29766860581 | 1.29766860581 | 1.29766860581 | 1.29766860581 | 0 | 1.29766860581 | 1.29766860581 | 1.29766860581 |
| adjusted_level_correlation | 0.516835122566 | -0.00692151640772 | -0.215248750349 | -0.00692151640772 | 0.248942443868 | -0.523756638974 | -0.371041739539 | 0.484670887061 | 0.000203710230214 |
| adjusted_log_correlation | 0.470194352723 | 0.00112288832616 | -0.236968222311 | 0.00112288832616 | 0.228542598892 | -0.469071464397 | -0.449788070013 | 0.442155692489 | -2.94314696806e-06 |
| max_relative_deviation | 5.20779389539 | 4.94221511059 | 4.21000584199 | 4.94221511059 | 7.44131331455 | -0.2655787848 | 3.63669149711 | 8.01421249322 | 5.25443744824 |
| raw_level_correlation | 0.779486875453 | 0.705282817277 | 0.542289192898 | 0.705282817277 | 0.835333338146 | -0.0742040581764 | 0.427716110309 | 0.900726884578 | 0.700651113972 |
| raw_log_correlation | 0.899277036648 | 0.890414171392 | 0.869424740805 | 0.890414171392 | 0.91423213309 | -0.00886286525604 | 0.853097510838 | 0.935643396245 | 0.890829334047 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.779486875453; null median 0.705282817277; null quantiles {2.5: 0.542289192898, 50: 0.705282817277, 97.5: 0.835333338146}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.899277036648; null median 0.890414171392; null quantiles {2.5: 0.869424740805, 50: 0.890414171392, 97.5: 0.91423213309}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.443129887147; var_y = 0.0175360622407; cov_xy = 0.0414485143822; theoretical E[D*^2] = 0.460665949388; theoretical E[D*^2]-D^2 = 0.0828970287644; 2*cov_xy = 0.0828970287644; identity residual = -5.55111512313e-17; within tolerance = true; empirical mean D*^2 = 0.460666468276; empirical minus theory = 5.18887854517e-07; empirical minus (D^2+2cov) = 5.18887854462e-07
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 1.56819002228e-15
- K2 per-draw summary: applicable 2035; not applicable 7964; holds 2035; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 2.73114864058e-14); polynomial identity 2 violations 0 (max residual 3.35287353437e-14)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

### Control A: all_eligible_74 / C_imp

Draws: 9999 from PCG64 seed 3519; label `control_a_permutation_indices_all_eligible_74`; shape [9999, 74]; SHA-256 `37f9278aa59201c3e223d616091fd2bced4458ad1a2e3be462ae39709621af23`; same per-sample draw array for C0, C_tax and C_imp.

- Primary D test: observed 0.614629091911; p = 0.4774 via (1 + #{D* <= D_observed}) / 10000; count_le_observed = 4773; close_fraction = 0.477347734773; median gap = 0.000716767135016; null quantiles {2.5: 0.587863260294, 50: 0.615345859046, 97.5: 0.640879693759}; min = 0.562276271204; max = 0.660336030891; mean = 0.615061332141

| statistic | observed | null_median | q2.5 | q50 | q97.5 | median_gap | min | max | mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B_xy_star | 0.0254595315985 | -0.00715987640587 | -1.19398133503 | -0.00715987640587 | 1.21633072062 | -0.0326194080044 | -2.13070633196 | 2.30518920377 | -0.00104690135073 |
| B_ye_star | 0.977793482479 | 1.01041289048 | -0.213077706544 | 1.01041289048 | 2.19723434911 | 0.0326194080044 | -1.30193618969 | 3.13395934604 | 1.00429991543 |
| D | 0.614629091911 | 0.615345859046 | 0.587863260294 | 0.615345859046 | 0.640879693759 | 0.000716767135016 | 0.562276271204 | 0.660336030891 | 0.615061332141 |
| D_squared | 0.377768920623 | 0.378650526245 | 0.345583212812 | 0.378650526245 | 0.410726781884 | 0.000881605621739 | 0.316154605159 | 0.436043673692 | 0.378485310703 |
| S_e_star | 27.9549001261 | 28.0201389421 | 25.5731577481 | 28.0201389421 | 30.3937818594 | 0.0652388160087 | 23.3954407818 | 32.2672318532 | 28.007912992 |
| S_x_star | 27.0025661752 | 27.0025661752 | 27.0025661752 | 27.0025661752 | 27.0025661752 | 0 | 27.0025661752 | 27.0025661752 | 27.0025661752 |
| S_y | 1.00325301408 | 1.00325301408 | 1.00325301408 | 1.00325301408 | 1.00325301408 | 0 | 1.00325301408 | 1.00325301408 | 1.00325301408 |
| adjusted_level_correlation | -0.0525119016217 | -0.00184231986022 | -0.22725897459 | -0.00184231986022 | 0.240391109649 | 0.0506695817614 | -0.416731156877 | 0.425083808705 | -0.000153902145737 |
| adjusted_log_correlation | 0.00489150670505 | -0.00137561774501 | -0.229398081556 | -0.00137561774501 | 0.233692039952 | -0.00626712445006 | -0.409369837342 | 0.44289300465 | -0.000201139795397 |
| max_relative_deviation | 5.20779389539 | 4.82802214219 | 3.10790456386 | 4.82802214219 | 6.76624572422 | -0.379771753199 | 2.91704625455 | 6.98632249214 | 4.92910467244 |
| raw_level_correlation | 0.779486875453 | 0.769440526409 | 0.618166079165 | 0.769440526409 | 0.873975697418 | -0.0100463490434 | 0.511868708199 | 0.921436044213 | 0.763313973207 |
| raw_log_correlation | 0.899277036648 | 0.906248880927 | 0.889565852522 | 0.906248880927 | 0.925764729914 | 0.00697184427826 | 0.877611473396 | 0.943321056802 | 0.906655609033 |

- Raw survives A: true; raw level survives = true; raw log survives = true
  - raw_level: observed 0.779486875453; null median 0.769440526409; null quantiles {2.5: 0.618166079165, 50: 0.769440526409, 97.5: 0.873975697418}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true
  - raw_log: observed 0.899277036648; null median 0.906248880927; null quantiles {2.5: 0.889565852522, 50: 0.906248880927, 97.5: 0.925764729914}; threshold 0.5; null_substantial = true; observed_within_null_bulk = true

- K6 expectation identity: var_x = 0.364899542909; var_y = 0.0135574731632; cov_xy = 0.000344047724304; theoretical E[D*^2] = 0.378457016072; theoretical E[D*^2]-D^2 = 0.000688095448608; 2*cov_xy = 0.000688095448608; identity residual = -1.11022302463e-16; within tolerance = true; empirical mean D*^2 = 0.378485310703; empirical minus theory = 2.82946311009e-05; empirical minus (D^2+2cov) = 2.82946311008e-05
- K6 rank equivalence: checked draws = 9999; excluded draws = 0; violation count = 0; ordering violations = 0; algebraic violations = 0; max abs algebraic residual = 1.39818712164e-15
- K2 per-draw summary: applicable 2074; not applicable 7925; holds 2074; holds violations 0; equality B(y,e)=0 0; zero-condition true 0; polynomial identity 1 violations 0 (max residual 1.54321000423e-14); polynomial identity 2 violations 0 (max residual 1.50990331349e-14)
- Per-draw flags: constant series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate series counts {P: 0, P_over_C: 0, V_star: 0, V_star_over_C: 0, e_star: 0, log_P: 0, log_V_star: 0, x_star: 0, y: 0}; near-degenerate correlation counts {adjusted_level: 0, adjusted_log: 0, raw_level: 0, raw_log: 0}

## Control B: permutation of ell across 74 suppliers, seed 3520

- Seeds: 3520; generator: PCG64; draws: 9999
- Direct dispersion observed (sd(log ell) over all 74 suppliers): 0.892448754211
- within_stratum_primary: label `control_b_supplier_permutation_indices_within_stratum_primary`; shape [9999, 74]; SHA-256 `945340021fc6dac4341d0c05d489fe13665a8b471fa5403ea259bd838f66900f`
- unrestricted_74: label `control_b_supplier_permutation_indices_unrestricted_74`; shape [9999, 74]; SHA-256 `fca942b3afd14eb7ede35cea2a746700363582be0f0ff4d6fb8b4efc305cdee9`

### Control B: primary_21

- Classification: p_B = 0.0625; B_unusual = false; D_obs(G) = 0.460612651359; unrestricted D* median = 0.537299678223; unrestricted_same_direction = true; trigger = false

#### Control B: primary_21 / within_stratum_primary / G (G = L^T)

- D: observed 0.460612651359; p = 0.0625 via (1 + #{D* <= D_observed}) / 10000; count_le = 624; close_fraction = 0.0624062406241; median gap = 0.122038975552; quantiles {2.5: 0.429004319937, 50: 0.582651626911, 97.5: 0.739948107654}; min = 0.279071475687; max = 0.850777997114; mean = 0.582956940963
- H(Mb, M1): observed 1.67034591747; null median 2.37159279287; median gap 0.701246875399; quantiles {2.5: 1.58595979625, 50: 2.37159279287, 97.5: 3.2581564237}; min 1.0051371297; max 3.67093228445; mean 2.37665373942
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.0851828854203; shuffled median -0.329123496945; median gap -0.243940611525; quantiles {2.5: -0.552565994488, 50: -0.329123496945, 97.5: -0.164732444169}; min -0.678209450511; max -0.0776465612938; mean -0.347702225676

#### Control B: primary_21 / within_stratum_primary / I (I)

- D: observed 0.545795536779; p = 0.0018 via (1 + #{D* <= D_observed}) / 10000; count_le = 17; close_fraction = 0.001700170017; median gap = 0.378333833469; quantiles {2.5: 0.636538652472, 50: 0.924129370248, 97.5: 1.20587144439}; min = 0.452041195635; max = 1.36031783517; mean = 0.930659166639
- H(Mb, M1): observed 2.40191477716; null median 3.88875628466; median gap 1.4868415075; quantiles {2.5: 2.37811304057, 50: 3.88875628466, 97.5: 5.43656446944}; min 1.57296136976; max 5.43656446944; mean 4.01782726373
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed 0; shuffled median 0; median gap 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; min 0; max 0; mean 0

#### Control B: primary_21 / within_stratum_primary / I_plus_A_T (I + A^T)

- D: observed 0.483600933825; p = 0.0198 via (1 + #{D* <= D_observed}) / 10000; count_le = 197; close_fraction = 0.019701970197; median gap = 0.17633942246; quantiles {2.5: 0.490522197219, 50: 0.659940356285, 97.5: 0.83278052779}; min = 0.336975494493; max = 0.94545445811; mean = 0.660989786152
- H(Mb, M1): observed 1.8526348037; null median 2.70509299786; median gap 0.852458194166; quantiles {2.5: 1.81722387355, 50: 2.70509299786, 97.5: 3.71267755421}; min 1.17127023337; max 4.19240428166; mean 2.71431785971
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.0621946029547; shuffled median -0.247333185895; median gap -0.18513858294; quantiles {2.5: -0.452633044104, 50: -0.247333185895, 97.5: -0.113797388821}; min -0.569707097857; max -0.0555691849109; mean -0.269669380487

#### Control B: primary_21 / unrestricted_74 / G (G = L^T)

- D: observed 0.460612651359; p = 0.1806 via (1 + #{D* <= D_observed}) / 10000; count_le = 1805; close_fraction = 0.180518051805; median gap = 0.0766870268641; quantiles {2.5: 0.378115362045, 50: 0.537299678223, 97.5: 0.702229401418}; min = 0.254470539663; max = 0.854260428193; mean = 0.537677975874
- H(Mb, M1): observed 1.67034591747; null median 2.1132856007; median gap 0.442939683235; quantiles {2.5: 1.35331041309, 50: 2.1132856007, 97.5: 2.91870950055}; min 0.938314140412; max 3.55737367667; mean 2.11133476285
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.0851828854203; shuffled median -0.290050581379; median gap -0.204867695958; quantiles {2.5: -0.577398366115, 50: -0.290050581379, 97.5: -0.123697626798}; min -0.717917220616; max -0.0496124462398; mean -0.321370217006

#### Control B: primary_21 / unrestricted_74 / I (I)

- D: observed 0.545795536779; p = 0.0153 via (1 + #{D* <= D_observed}) / 10000; count_le = 152; close_fraction = 0.015201520152; median gap = 0.292948321324; quantiles {2.5: 0.568589296907, 50: 0.838743858104, 97.5: 1.17932165728}; min = 0.42751753473; max = 1.31008941733; mean = 0.859048192879
- H(Mb, M1): observed 2.40191477716; null median 3.53657215617; median gap 1.13465737901; quantiles {2.5: 2.10049549639, 50: 3.53657215617, 97.5: 5.43656446944}; min 1.47592843321; max 5.43656446944; mean 3.70260428317
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed 0; shuffled median 0; median gap 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; min 0; max 0; mean 0

#### Control B: primary_21 / unrestricted_74 / I_plus_A_T (I + A^T)

- D: observed 0.483600933825; p = 0.0845 via (1 + #{D* <= D_observed}) / 10000; count_le = 844; close_fraction = 0.0844084408441; median gap = 0.123577796868; quantiles {2.5: 0.433405960766, 50: 0.607178730692, 97.5: 0.78887040908}; min = 0.307485938198; max = 0.944909325039; mean = 0.608047377224
- H(Mb, M1): observed 1.8526348037; null median 2.45079810075; median gap 0.598163297049; quantiles {2.5: 1.59115269055, 50: 2.45079810075, 97.5: 3.35871742812}; min 1.15573177894; max 4.04211367253; mean 2.45377752258
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.0621946029547; shuffled median -0.219367408215; median gap -0.157172805261; quantiles {2.5: -0.482252143752, 50: -0.219367408215, 97.5: -0.0886237008591}; min -0.623592347511; max -0.0346105064014; mean -0.251000815656

### Control B: all_eligible_74

- Classification: p_B = 0.8423; B_unusual = false; D_obs(G) = 0.614629091911; unrestricted D* median = 0.567137432932; unrestricted_same_direction = false; trigger = false

#### Control B: all_eligible_74 / within_stratum_primary / G (G = L^T)

- D: observed 0.614629091911; p = 0.8423 via (1 + #{D* <= D_observed}) / 10000; count_le = 8422; close_fraction = 0.842284228423; median gap = -0.0334389223052; quantiles {2.5: 0.528460482953, 50: 0.581190169606, 97.5: 0.720069986883}; min = 0.491125602003; max = 0.760436824357; mean = 0.587391671653
- H(Mb, M1): observed 3.72996621034; null median 3.07675410977; median gap -0.653212100561; quantiles {2.5: 2.6444609761, 50: 3.07675410977, 97.5: 5.25532090341}; min 2.295025577; max 5.37175771913; mean 3.22431474179
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.277819662301; shuffled median -0.311258584606; median gap -0.0334389223052; quantiles {2.5: -0.363988271258, 50: -0.311258584606, 97.5: -0.172378767328}; min -0.401323152208; max -0.132011929854; mean -0.305057082558

#### Control B: all_eligible_74 / within_stratum_primary / I (I)

- D: observed 0.892448754211; p = 0.6838 via (1 + #{D* <= D_observed}) / 10000; count_le = 6837; close_fraction = 0.683768376838; median gap = 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min = 0.892448754211; max = 0.892448754211; mean = 0.892448754211
- H(Mb, M1): observed 5.43656446944; null median 5.43656446944; median gap 0; quantiles {2.5: 5.43656446944, 50: 5.43656446944, 97.5: 5.43656446944}; min 5.43656446944; max 5.43656446944; mean 5.43656446944
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed 0; shuffled median 0; median gap 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; min 0; max 0; mean 0

#### Control B: all_eligible_74 / within_stratum_primary / I_plus_A_T (I + A^T)

- D: observed 0.693930955523; p = 0.9223 via (1 + #{D* <= D_observed}) / 10000; count_le = 9222; close_fraction = 0.922292229223; median gap = -0.0491946818678; quantiles {2.5: 0.594220044662, 50: 0.644736273655, 97.5: 0.753676097332}; min = 0.556501737831; max = 0.793622474516; mean = 0.649131205224
- H(Mb, M1): observed 4.12985176364; null median 3.48403297539; median gap -0.645818788253; quantiles {2.5: 3.00721483834, 50: 3.48403297539, 97.5: 5.32191485776}; min 2.72341239887; max 5.3978566447; mean 3.5864098687
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.198517798689; shuffled median -0.247712480557; median gap -0.0491946818678; quantiles {2.5: -0.29822870955, 50: -0.247712480557, 97.5: -0.13877265688}; min -0.335947016381; max -0.0988262796955; mean -0.243317548988

#### Control B: all_eligible_74 / unrestricted_74 / G (G = L^T)

- D: observed 0.614629091911; p = 0.9178 via (1 + #{D* <= D_observed}) / 10000; count_le = 9177; close_fraction = 0.917791779178; median gap = -0.0474916589787; quantiles {2.5: 0.510011911014, 50: 0.567137432932, 97.5: 0.646103456755}; min = 0.456031799685; max = 0.7584731566; mean = 0.569754491693
- H(Mb, M1): observed 3.72996621034; null median 2.80750085939; median gap -0.922465350942; quantiles {2.5: 2.38635774695, 50: 2.80750085939, 97.5: 3.75864815466}; min 2.04729997166; max 5.32961251828; mean 2.88111864198
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.277819662301; shuffled median -0.325311321279; median gap -0.0474916589787; quantiles {2.5: -0.382436843197, 50: -0.325311321279, 97.5: -0.246345297456}; min -0.436416954527; max -0.133975597611; mean -0.322694262518

#### Control B: all_eligible_74 / unrestricted_74 / I (I)

- D: observed 0.892448754211; p = 0.6576 via (1 + #{D* <= D_observed}) / 10000; count_le = 6575; close_fraction = 0.657565756576; median gap = 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min = 0.892448754211; max = 0.892448754211; mean = 0.892448754211
- H(Mb, M1): observed 5.43656446944; null median 5.43656446944; median gap 0; quantiles {2.5: 5.43656446944, 50: 5.43656446944, 97.5: 5.43656446944}; min 5.43656446944; max 5.43656446944; mean 5.43656446944
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed 0; shuffled median 0; median gap 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; min 0; max 0; mean 0

#### Control B: all_eligible_74 / unrestricted_74 / I_plus_A_T (I + A^T)

- D: observed 0.693930955523; p = 0.9696 via (1 + #{D* <= D_observed}) / 10000; count_le = 9695; close_fraction = 0.969596959696; median gap = -0.0629064667107; quantiles {2.5: 0.576757241741, 50: 0.631024488812, 97.5: 0.698230642358}; min = 0.523186737958; max = 0.790639653257; mean = 0.632630229156
- H(Mb, M1): observed 4.12985176364; null median 3.22764646933; median gap -0.902205294312; quantiles {2.5: 2.78759970005, 50: 3.22764646933, 97.5: 4.09567279645}; min 2.4573686415; max 5.39190078377; mean 3.29880361378
- Direct dispersion sd(log b) over all 74 suppliers: observed 0.892448754211; null median 0.892448754211; median gap 0; quantiles {2.5: 0.892448754211, 50: 0.892448754211, 97.5: 0.892448754211}; min 0.892448754211; max 0.892448754211; mean 0.892448754211
- Dispersion change relative to I: observed -0.198517798689; shuffled median -0.261424265399; median gap -0.0629064667107; quantiles {2.5: -0.315691512471, 50: -0.261424265399, 97.5: -0.194218111854}; min -0.369262016253; max -0.101809100954; mean -0.259818525055

## Network and overlap diagnostics

W_ij = M_ij/(M1)_i with c = 1; row-stochastic; overlap(i,k) = sum_j min(W_ij,W_kj) over all 74 supplier columns; tau(W) = 1 - min_{i<k} overlap(i,k); least-overlapping pair tie-broken by smallest (i,k) supplier indices

### Overlap: G (G = L^T)

- Shape: [74, 74]; row-stochastic max row-sum error: 8.881784197e-16

- all_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.39783319753; mean 0.143382828552; quantiles {2.5: 0, 50: 0.144014512807, 97.5: 0.231079286195}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [394, 2067, 232, 8, 0, 0, 0, 0, 0, 0]; overlap distribution digest `57359123008cb3539e1f87d0ab114a5b1c8bce4c382e2ce1661ebbefcc088b61`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0.09422971233; max 0.263316771663; mean 0.169275016042; quantiles {2.5: 0.104865338907, 50: 0.172272038165, 97.5: 0.242783167884}; tau = 0.90577028767; least pair (7, 20) = (`13`, `26`) overlap 0.09422971233
  - histogram bins 10 over [0,1]: [2, 168, 40, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `6c341fdbb36cb9e5b9d205c335f41432b66423f53baeb9daae08a6f1b9c3fd08`; shape [210]; dtype float64; serialization little-endian C-order float64 tobytes()
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.39783319753; mean 0.143382828552; quantiles {2.5: 0, 50: 0.144014512807, 97.5: 0.231079286195}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [394, 2067, 232, 8, 0, 0, 0, 0, 0, 0]; overlap distribution digest `57359123008cb3539e1f87d0ab114a5b1c8bce4c382e2ce1661ebbefcc088b61`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()

### Overlap: I (I)

- Shape: [74, 74]; row-stochastic max row-sum error: 0

- all_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (0, 1) = (`01`, `02`) overlap 0
  - histogram bins 10 over [0,1]: [2701, 0, 0, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `6e0c6387af690d13bfc9eae3d5e5c6b50c7ac3b85b6b08e994d1b4c332ee6dc2`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (5, 7) = (`10`, `13`) overlap 0
  - histogram bins 10 over [0,1]: [210, 0, 0, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `065cc6b2b996ca729f6aa0208e13ac4b494dd0d74a4c4df6053d08b0c11da865`; shape [210]; dtype float64; serialization little-endian C-order float64 tobytes()
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (0, 1) = (`01`, `02`) overlap 0
  - histogram bins 10 over [0,1]: [2701, 0, 0, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `6e0c6387af690d13bfc9eae3d5e5c6b50c7ac3b85b6b08e994d1b4c332ee6dc2`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()

### Overlap: I_plus_A_T (I + A^T)

- Shape: [74, 74]; row-stochastic max row-sum error: 6.66133814775e-16

- all_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.2544795091; mean 0.0714277469957; quantiles {2.5: 0, 50: 0.0707570957175, 97.5: 0.133004521192}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [2310, 385, 6, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `953d70615c52676299cb9df02361b8ca976acd26eddf45679bfeb4dbaafebdcb`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0.0456306848599; max 0.157599601319; mean 0.0936989200057; quantiles {2.5: 0.0531712497376, 50: 0.095019303319, 97.5: 0.148101437993}; tau = 0.95436931514; least pair (7, 23) = (`13`, `29`) overlap 0.0456306848599
  - histogram bins 10 over [0,1]: [137, 73, 0, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `1ae860fd06d1c308b1193d11bc85dd8c4c1f153c0fffde76acc477afebe051df`; shape [210]; dtype float64; serialization little-endian C-order float64 tobytes()
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.2544795091; mean 0.0714277469957; quantiles {2.5: 0, 50: 0.0707570957175, 97.5: 0.133004521192}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [2310, 385, 6, 0, 0, 0, 0, 0, 0, 0]; overlap distribution digest `953d70615c52676299cb9df02361b8ca976acd26eddf45679bfeb4dbaafebdcb`; shape [2701]; dtype float64; serialization little-endian C-order float64 tobytes()

## Leave-one-output-out sensitivity

- Definition: Leave-one-output-out keeps A, G, L, ell, v, H, V, alpha, all 74 supplier positions, strata and frozen draw sequences intact; only the scoring set drops one product.
- Control A reduced draw rule: delete the omitted target position from the ascending remaining-position list and delete the omitted value from the draw's value list, pair in order and rerank values to 0..n-2
- Control B reuse rule: reuse the frozen 74-supplier draw arrays and full 74x74 M; only restrict scoring rows
- Cost-convention switches: 1; omission switches: 18

### Leave-one-output-out: primary_21

#### Ranges and flips

- Control A C0: p_A range [0.2301, 0.5129]; D_observed range [0.408084426903, 0.471936233241]; switch count 2; flips {p_A_le_0_05: [], raw_survives_A: [28], survives_A_raw_level: [28], survives_A_raw_log: []}
- Control A C_tax: p_A range [0.2313, 0.5177]; D_observed range [0.408084426903, 0.471936233241]; switch count 2; flips {p_A_le_0_05: [], raw_survives_A: [28], survives_A_raw_level: [28], survives_A_raw_log: []}
- Control A C_imp: p_A range [0.5544, 0.8026]; D_observed range [0.408084426903, 0.471936233241]; switch count 4; flips {p_A_le_0_05: [], raw_survives_A: [25, 28], survives_A_raw_level: [25, 28], survives_A_raw_log: []}
- Control B within_stratum_primary/G: D_observed range [0.408084426903, 0.471936233241]; p_value range [0.0145, 0.1239]; close_fraction range [0.014401440144, 0.123812381238]
- Control B within_stratum_primary/I: D_observed range [0.431103572638, 0.559260168461]; p_value range [0.0001, 0.0063]; close_fraction range [0, 0.00620062006201]
- Control B within_stratum_primary/I_plus_A_T: D_observed range [0.409110048431, 0.495263784706]; p_value range [0.0028, 0.0477]; close_fraction range [0.002700270027, 0.047604760476]
- Control B unrestricted_74/G: D_observed range [0.408084426903, 0.471936233241]; p_value range [0.0651, 0.2426]; close_fraction range [0.0650065006501, 0.242524252425]
- Control B unrestricted_74/I: D_observed range [0.431103572638, 0.559260168461]; p_value range [0.0006, 0.0263]; close_fraction range [0.000500050005001, 0.026202620262]
- Control B unrestricted_74/I_plus_A_T: D_observed range [0.409110048431, 0.495263784706]; p_value range [0.0158, 0.1231]; close_fraction range [0.015701570157, 0.12301230123]
- Control B flips by variable: {p_B_le_0_05: [10, 20, 31], trigger: [10, 20, 31]}
- Influential omissions: [10, 20, 25, 28, 31]

### Leave-one-output-out: all_eligible_74

#### Ranges and flips

- Control A C0: p_A range [0.0001, 0.0005]; D_observed range [0.56582890355, 0.618824484536]; switch count 2; flips {p_A_le_0_05: [], raw_survives_A: [68], survives_A_raw_level: [68], survives_A_raw_log: []}
- Control A C_tax: p_A range [0.0001, 0.0003]; D_observed range [0.56582890355, 0.618824484536]; switch count 2; flips {p_A_le_0_05: [], raw_survives_A: [68], survives_A_raw_level: [68], survives_A_raw_log: []}
- Control A C_imp: p_A range [0.2222, 0.6918]; D_observed range [0.56582890355, 0.618824484536]; switch count 0; flips {p_A_le_0_05: [], raw_survives_A: [], survives_A_raw_level: [], survives_A_raw_log: []}
- Control B within_stratum_primary/G: D_observed range [0.56582890355, 0.618824484536]; p_value range [0.3774, 0.873]; close_fraction range [0.377337733773, 0.87298729873]
- Control B within_stratum_primary/I: D_observed range [0.799260857536, 0.898540600321]; p_value range [0.0298, 0.9988]; close_fraction range [0.029702970297, 0.998799879988]
- Control B within_stratum_primary/I_plus_A_T: D_observed range [0.638243983273, 0.698667740582]; p_value range [0.4799, 0.9313]; close_fraction range [0.479847984798, 0.931293129313]
- Control B unrestricted_74/G: D_observed range [0.56582890355, 0.618824484536]; p_value range [0.5057, 0.9323]; close_fraction range [0.505650565057, 0.932293229323]
- Control B unrestricted_74/I: D_observed range [0.799260857536, 0.898540600321]; p_value range [0.0097, 0.9996]; close_fraction range [0.00960096009601, 0.999599959996]
- Control B unrestricted_74/I_plus_A_T: D_observed range [0.638243983273, 0.698667740582]; p_value range [0.6138, 0.9754]; close_fraction range [0.613761376138, 0.975397539754]
- Control B flips by variable: {p_B_le_0_05: [], trigger: []}
- Influential omissions: [68]

### Compact leave-one-output-out summary

| sample | omitted CPA | cost | p_A | D_observed | D_null_median | D_median_gap | raw_survives_A | p_B | trigger | switch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| primary_21 | `10` | C0 | 0.3044 | 0.417559935242 | 0.42201777344 | 0.00445783819865 | true | 0.0145 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `10` | C_tax | 0.2879 | 0.417559935242 | 0.422265622123 | 0.00470568688156 | true | 0.0145 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `10` | C_imp | 0.6914 | 0.417559935242 | 0.412824824245 | -0.00473511099721 | true | 0.0145 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `13` | C0 | 0.3665 | 0.471283110186 | 0.474218159892 | 0.00293504970598 | true | 0.1126 | false | none |
| primary_21 | `13` | C_tax | 0.37 | 0.471283110186 | 0.474111323272 | 0.00282821308676 | true | 0.1126 | false | none |
| primary_21 | `13` | C_imp | 0.694 | 0.471283110186 | 0.466520736333 | -0.00476237385294 | true | 0.1126 | false | none |
| primary_21 | `14` | C0 | 0.2915 | 0.461914835215 | 0.466632167428 | 0.00471733221277 | true | 0.063 | false | none |
| primary_21 | `14` | C_tax | 0.319 | 0.461914835215 | 0.465988930231 | 0.00407409501558 | true | 0.063 | false | none |
| primary_21 | `14` | C_imp | 0.5544 | 0.461914835215 | 0.460737360924 | -0.00117747429179 | true | 0.063 | false | none |
| primary_21 | `15` | C0 | 0.3576 | 0.471797014604 | 0.474943646798 | 0.00314663219396 | true | 0.1239 | false | none |
| primary_21 | `15` | C_tax | 0.3597 | 0.471797014604 | 0.474836202309 | 0.0030391877048 | true | 0.1239 | false | none |
| primary_21 | `15` | C_imp | 0.6781 | 0.471797014604 | 0.467152527991 | -0.00464448661295 | true | 0.1239 | false | none |
| primary_21 | `16` | C0 | 0.4623 | 0.464662727746 | 0.465364729288 | 0.000702001541771 | true | 0.0643 | false | none |
| primary_21 | `16` | C_tax | 0.4588 | 0.464662727746 | 0.465569014421 | 0.000906286674826 | true | 0.0643 | false | none |
| primary_21 | `16` | C_imp | 0.7763 | 0.464662727746 | 0.457428640503 | -0.00723408724361 | true | 0.0643 | false | none |
| primary_21 | `17` | C0 | 0.3487 | 0.471882577443 | 0.474904208364 | 0.00302163092101 | true | 0.0717 | false | none |
| primary_21 | `17` | C_tax | 0.3415 | 0.471882577443 | 0.474941050954 | 0.00305847351164 | true | 0.0717 | false | none |
| primary_21 | `17` | C_imp | 0.706 | 0.471882577443 | 0.467065339171 | -0.00481723827148 | true | 0.0717 | false | none |
| primary_21 | `18` | C0 | 0.2301 | 0.464768590491 | 0.470236961428 | 0.00546837093718 | true | 0.0605 | false | none |
| primary_21 | `18` | C_tax | 0.2313 | 0.464768590491 | 0.470247687337 | 0.00547909684651 | true | 0.0605 | false | none |
| primary_21 | `18` | C_imp | 0.6001 | 0.464768590491 | 0.462482402954 | -0.00228618753675 | true | 0.0605 | false | none |
| primary_21 | `20` | C0 | 0.346 | 0.408084426903 | 0.411684155907 | 0.00359972900336 | true | 0.0197 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `20` | C_tax | 0.3293 | 0.408084426903 | 0.411899733512 | 0.00381530660836 | true | 0.0197 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `20` | C_imp | 0.6638 | 0.408084426903 | 0.404007053384 | -0.00407737351948 | true | 0.0197 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `21` | C0 | 0.3108 | 0.465278332677 | 0.469535133688 | 0.00425680101123 | true | 0.0993 | false | none |
| primary_21 | `21` | C_tax | 0.3159 | 0.465278332677 | 0.469346386149 | 0.00406805347262 | true | 0.0993 | false | none |
| primary_21 | `21` | C_imp | 0.6314 | 0.465278332677 | 0.462051756069 | -0.00322657660759 | true | 0.0993 | false | none |
| primary_21 | `22` | C0 | 0.3576 | 0.471936233241 | 0.475212304141 | 0.00327607090014 | true | 0.0795 | false | none |
| primary_21 | `22` | C_tax | 0.3512 | 0.471936233241 | 0.475260226822 | 0.00332399358135 | true | 0.0795 | false | none |
| primary_21 | `22` | C_imp | 0.6812 | 0.471936233241 | 0.467313659753 | -0.00462257348783 | true | 0.0795 | false | none |
| primary_21 | `23` | C0 | 0.3356 | 0.469899826707 | 0.473584675956 | 0.00368484924854 | true | 0.0678 | false | none |
| primary_21 | `23` | C_tax | 0.3299 | 0.469899826707 | 0.473714330264 | 0.00381450355707 | true | 0.0678 | false | none |
| primary_21 | `23` | C_imp | 0.6673 | 0.469899826707 | 0.465619982209 | -0.00427984449871 | true | 0.0678 | false | none |
| primary_21 | `24` | C0 | 0.386 | 0.466867990193 | 0.469392752002 | 0.00252476180898 | true | 0.0661 | false | none |
| primary_21 | `24` | C_tax | 0.3975 | 0.466867990193 | 0.46901612576 | 0.00214813556749 | true | 0.0661 | false | none |
| primary_21 | `24` | C_imp | 0.6941 | 0.466867990193 | 0.46199225487 | -0.00487573532282 | true | 0.0661 | false | none |
| primary_21 | `25` | C0 | 0.3458 | 0.46681789457 | 0.470428434324 | 0.00361053975349 | true | 0.0655 | false | none |
| primary_21 | `25` | C_tax | 0.3391 | 0.46681789457 | 0.470327455606 | 0.00350956103546 | true | 0.0655 | false | none |
| primary_21 | `25` | C_imp | 0.6794 | 0.46681789457 | 0.462365192965 | -0.00445270160522 | false | 0.0655 | false | raw_survives_A, survives_A_raw_level |
| primary_21 | `26` | C0 | 0.2469 | 0.448265709048 | 0.454221279819 | 0.00595557077059 | true | 0.087 | false | none |
| primary_21 | `26` | C_tax | 0.2382 | 0.448265709048 | 0.454248687307 | 0.00598297825891 | true | 0.087 | false | none |
| primary_21 | `26` | C_imp | 0.5659 | 0.448265709048 | 0.446665206796 | -0.00160050225202 | true | 0.087 | false | none |
| primary_21 | `27` | C0 | 0.4043 | 0.467936995694 | 0.470131945825 | 0.00219495013036 | true | 0.1103 | false | none |
| primary_21 | `27` | C_tax | 0.3927 | 0.467936995694 | 0.4702127465 | 0.00227575080538 | true | 0.1103 | false | none |
| primary_21 | `27` | C_imp | 0.7167 | 0.467936995694 | 0.462548520315 | -0.00538847537942 | true | 0.1103 | false | none |
| primary_21 | `28` | C0 | 0.3594 | 0.471152956287 | 0.474279586673 | 0.0031266303859 | false | 0.0774 | false | raw_survives_A, survives_A_raw_level |
| primary_21 | `28` | C_tax | 0.359 | 0.471152956287 | 0.474148926923 | 0.00299597063529 | false | 0.0774 | false | raw_survives_A, survives_A_raw_level |
| primary_21 | `28` | C_imp | 0.6795 | 0.471152956287 | 0.466542119951 | -0.0046108363368 | false | 0.0774 | false | raw_survives_A, survives_A_raw_level |
| primary_21 | `29` | C0 | 0.5129 | 0.434980248186 | 0.434699209278 | -0.000281038908453 | true | 0.0537 | false | none |
| primary_21 | `29` | C_tax | 0.5177 | 0.434980248186 | 0.43464647483 | -0.000333773356492 | true | 0.0537 | false | none |
| primary_21 | `29` | C_imp | 0.7943 | 0.434980248186 | 0.427295040677 | -0.00768520750903 | true | 0.0537 | false | none |
| primary_21 | `30` | C0 | 0.3775 | 0.469144736742 | 0.471857391222 | 0.00271265448061 | true | 0.0774 | false | none |
| primary_21 | `30` | C_tax | 0.3796 | 0.469144736742 | 0.471730177983 | 0.00258544124141 | true | 0.0774 | false | none |
| primary_21 | `30` | C_imp | 0.6897 | 0.469144736742 | 0.464307789489 | -0.00483694725209 | true | 0.0774 | false | none |
| primary_21 | `31` | C0 | 0.3864 | 0.449846021762 | 0.452460127378 | 0.00261410561683 | true | 0.0426 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `31` | C_tax | 0.3391 | 0.449846021762 | 0.453420367145 | 0.00357434538344 | true | 0.0426 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `31` | C_imp | 0.6353 | 0.449846021762 | 0.446322197533 | -0.00352382422855 | true | 0.0426 | true | B:p_B_le_0_05, B:trigger |
| primary_21 | `32` | C0 | 0.3732 | 0.471493391587 | 0.474428514954 | 0.0029351233672 | true | 0.1155 | false | none |
| primary_21 | `32` | C_tax | 0.3651 | 0.471493391587 | 0.474517070271 | 0.00302367868442 | true | 0.1155 | false | none |
| primary_21 | `32` | C_imp | 0.6842 | 0.471493391587 | 0.466793127827 | -0.00470026375958 | true | 0.1155 | false | none |
| primary_21 | `33` | C0 | 0.4962 | 0.46796787431 | 0.468060725445 | 9.2851134782e-05 | true | 0.0757 | false | none |
| primary_21 | `33` | C_tax | 0.4734 | 0.46796787431 | 0.468487391805 | 0.000519517495092 | true | 0.0757 | false | none |
| primary_21 | `33` | C_imp | 0.8026 | 0.46796787431 | 0.460547633649 | -0.00742024066179 | true | 0.0757 | false | none |
| all_eligible_74 | `01` | C0 | 0.0001 | 0.593198546542 | 0.652847177982 | 0.0596486314401 | true | 0.6445 | false | none |
| all_eligible_74 | `01` | C_tax | 0.0001 | 0.593198546542 | 0.652080926864 | 0.0588823803219 | true | 0.6445 | false | none |
| all_eligible_74 | `01` | C_imp | 0.2222 | 0.593198546542 | 0.603187030554 | 0.0099884840122 | true | 0.6445 | false | none |
| all_eligible_74 | `02` | C0 | 0.0005 | 0.60590230598 | 0.657480768454 | 0.0515784624733 | true | 0.7837 | false | none |
| all_eligible_74 | `02` | C_tax | 0.0001 | 0.60590230598 | 0.664330752831 | 0.0584284468507 | true | 0.7837 | false | none |
| all_eligible_74 | `02` | C_imp | 0.3778 | 0.60590230598 | 0.610240163767 | 0.00433785778696 | true | 0.7837 | false | none |
| all_eligible_74 | `03` | C0 | 0.0002 | 0.618774522256 | 0.674744383987 | 0.0559698617307 | true | 0.8525 | false | none |
| all_eligible_74 | `03` | C_tax | 0.0001 | 0.618774522256 | 0.683093272811 | 0.0643187505546 | true | 0.8525 | false | none |
| all_eligible_74 | `03` | C_imp | 0.4852 | 0.618774522256 | 0.619361918977 | 0.000587396720614 | true | 0.8525 | false | none |
| all_eligible_74 | `05-07` | C0 | 0.0001 | 0.608176507409 | 0.665259916726 | 0.0570834093169 | true | 0.783 | false | none |
| all_eligible_74 | `05-07` | C_tax | 0.0001 | 0.608176507409 | 0.674010926967 | 0.0658344195576 | true | 0.783 | false | none |
| all_eligible_74 | `05-07` | C_imp | 0.4395 | 0.608176507409 | 0.610388626902 | 0.0022121194929 | true | 0.783 | false | none |
| all_eligible_74 | `08-09` | C0 | 0.0001 | 0.618213420578 | 0.67397246868 | 0.0557590481013 | true | 0.85 | false | none |
| all_eligible_74 | `08-09` | C_tax | 0.0001 | 0.618213420578 | 0.682410382653 | 0.0641969620751 | true | 0.85 | false | none |
| all_eligible_74 | `08-09` | C_imp | 0.4819 | 0.618213420578 | 0.6189169742 | 0.000703553621921 | true | 0.85 | false | none |
| all_eligible_74 | `10` | C0 | 0.0002 | 0.614707677478 | 0.671546730551 | 0.056839053073 | true | 0.8332 | false | none |
| all_eligible_74 | `10` | C_tax | 0.0001 | 0.614707677478 | 0.679932055205 | 0.0652243777278 | true | 0.8332 | false | none |
| all_eligible_74 | `10` | C_imp | 0.4785 | 0.614707677478 | 0.615455422533 | 0.000747745055178 | true | 0.8332 | false | none |
| all_eligible_74 | `11-12` | C0 | 0.0001 | 0.617806865008 | 0.674429100526 | 0.0566222355172 | true | 0.8442 | false | none |
| all_eligible_74 | `11-12` | C_tax | 0.0001 | 0.617806865008 | 0.682757625906 | 0.0649507608974 | true | 0.8442 | false | none |
| all_eligible_74 | `11-12` | C_imp | 0.4758 | 0.617806865008 | 0.618669689877 | 0.000862824868268 | true | 0.8442 | false | none |
| all_eligible_74 | `13` | C0 | 0.0001 | 0.618161244935 | 0.674112364083 | 0.055951119148 | true | 0.8653 | false | none |
| all_eligible_74 | `13` | C_tax | 0.0001 | 0.618161244935 | 0.682392026913 | 0.064230781978 | true | 0.8653 | false | none |
| all_eligible_74 | `13` | C_imp | 0.4813 | 0.618161244935 | 0.618870768171 | 0.000709523235852 | true | 0.8653 | false | none |
| all_eligible_74 | `14` | C0 | 0.0001 | 0.618773110748 | 0.674614614472 | 0.0558415037244 | true | 0.8545 | false | none |
| all_eligible_74 | `14` | C_tax | 0.0001 | 0.618773110748 | 0.683007027664 | 0.064233916916 | true | 0.8545 | false | none |
| all_eligible_74 | `14` | C_imp | 0.4877 | 0.618773110748 | 0.619201648052 | 0.000428537303989 | true | 0.8545 | false | none |
| all_eligible_74 | `15` | C0 | 0.0001 | 0.617833677166 | 0.673343763692 | 0.0555100865257 | true | 0.8686 | false | none |
| all_eligible_74 | `15` | C_tax | 0.0001 | 0.617833677166 | 0.681879290893 | 0.0640456137275 | true | 0.8686 | false | none |
| all_eligible_74 | `15` | C_imp | 0.4923 | 0.617833677166 | 0.618075450946 | 0.000241773780491 | true | 0.8686 | false | none |
| all_eligible_74 | `16` | C0 | 0.0002 | 0.618824167951 | 0.674704931884 | 0.0558807639332 | true | 0.8535 | false | none |
| all_eligible_74 | `16` | C_tax | 0.0001 | 0.618824167951 | 0.683063339445 | 0.0642391714941 | true | 0.8535 | false | none |
| all_eligible_74 | `16` | C_imp | 0.4814 | 0.618824167951 | 0.619470665389 | 0.000646497438028 | true | 0.8535 | false | none |
| all_eligible_74 | `17` | C0 | 0.0001 | 0.617035623806 | 0.673162694154 | 0.0561270703488 | true | 0.8392 | false | none |
| all_eligible_74 | `17` | C_tax | 0.0001 | 0.617035623806 | 0.681524483964 | 0.0644888601583 | true | 0.8392 | false | none |
| all_eligible_74 | `17` | C_imp | 0.4712 | 0.617035623806 | 0.61809845375 | 0.00106282994454 | true | 0.8392 | false | none |
| all_eligible_74 | `18` | C0 | 0.0001 | 0.618824437555 | 0.674483478673 | 0.0556590411181 | true | 0.8508 | false | none |
| all_eligible_74 | `18` | C_tax | 0.0001 | 0.618824437555 | 0.682933642744 | 0.0641092051893 | true | 0.8508 | false | none |
| all_eligible_74 | `18` | C_imp | 0.4911 | 0.618824437555 | 0.619085179014 | 0.000260741458503 | true | 0.8508 | false | none |
| all_eligible_74 | `19` | C0 | 0.0001 | 0.56582890355 | 0.626413029332 | 0.060584125782 | true | 0.3774 | false | none |
| all_eligible_74 | `19` | C_tax | 0.0001 | 0.56582890355 | 0.635645752088 | 0.0698168485388 | true | 0.3774 | false | none |
| all_eligible_74 | `19` | C_imp | 0.4075 | 0.56582890355 | 0.569164491602 | 0.00333558805187 | true | 0.3774 | false | none |
| all_eligible_74 | `20` | C0 | 0.0002 | 0.59673425517 | 0.65245567659 | 0.0557214214199 | true | 0.7143 | false | none |
| all_eligible_74 | `20` | C_tax | 0.0001 | 0.59673425517 | 0.661109621966 | 0.0643753667964 | true | 0.7143 | false | none |
| all_eligible_74 | `20` | C_imp | 0.4985 | 0.59673425517 | 0.596789220981 | 5.49658109645e-05 | true | 0.7143 | false | none |
| all_eligible_74 | `21` | C0 | 0.0002 | 0.613275713568 | 0.66917782411 | 0.0559021105421 | true | 0.8406 | false | none |
| all_eligible_74 | `21` | C_tax | 0.0002 | 0.613275713568 | 0.67745809516 | 0.0641823815924 | true | 0.8406 | false | none |
| all_eligible_74 | `21` | C_imp | 0.4785 | 0.613275713568 | 0.614043634241 | 0.000767920673222 | true | 0.8406 | false | none |
| all_eligible_74 | `22` | C0 | 0.0001 | 0.617636755976 | 0.673175671444 | 0.0555389154677 | true | 0.8485 | false | none |
| all_eligible_74 | `22` | C_tax | 0.0001 | 0.617636755976 | 0.681436688168 | 0.0637999321917 | true | 0.8485 | false | none |
| all_eligible_74 | `22` | C_imp | 0.4823 | 0.617636755976 | 0.618169640664 | 0.000532884687186 | true | 0.8485 | false | none |
| all_eligible_74 | `23` | C0 | 0.0001 | 0.618529863192 | 0.674185452012 | 0.0556555888205 | true | 0.847 | false | none |
| all_eligible_74 | `23` | C_tax | 0.0001 | 0.618529863192 | 0.682250402153 | 0.0637205389618 | true | 0.847 | false | none |
| all_eligible_74 | `23` | C_imp | 0.4831 | 0.618529863192 | 0.619061903426 | 0.000532040233842 | true | 0.847 | false | none |
| all_eligible_74 | `24` | C0 | 0.0001 | 0.613945219133 | 0.668630340369 | 0.0546851212364 | true | 0.8218 | false | none |
| all_eligible_74 | `24` | C_tax | 0.0001 | 0.613945219133 | 0.676905271688 | 0.0629600525551 | true | 0.8218 | false | none |
| all_eligible_74 | `24` | C_imp | 0.5047 | 0.613945219133 | 0.61381710721 | -0.000128111922668 | true | 0.8218 | false | none |
| all_eligible_74 | `25` | C0 | 0.0001 | 0.618794762129 | 0.674594874299 | 0.0558001121699 | true | 0.851 | false | none |
| all_eligible_74 | `25` | C_tax | 0.0001 | 0.618794762129 | 0.682964705553 | 0.0641699434238 | true | 0.851 | false | none |
| all_eligible_74 | `25` | C_imp | 0.4876 | 0.618794762129 | 0.619196228289 | 0.000401466159888 | true | 0.851 | false | none |
| all_eligible_74 | `26` | C0 | 0.0001 | 0.607491619207 | 0.663725831839 | 0.0562342126321 | true | 0.8295 | false | none |
| all_eligible_74 | `26` | C_tax | 0.0001 | 0.607491619207 | 0.672295423452 | 0.0648038042453 | true | 0.8295 | false | none |
| all_eligible_74 | `26` | C_imp | 0.4634 | 0.607491619207 | 0.608726171346 | 0.00123455213995 | true | 0.8295 | false | none |
| all_eligible_74 | `27` | C0 | 0.0001 | 0.614427986213 | 0.669455425869 | 0.0550274396559 | true | 0.8499 | false | none |
| all_eligible_74 | `27` | C_tax | 0.0001 | 0.614427986213 | 0.677919696872 | 0.0634917106596 | true | 0.8499 | false | none |
| all_eligible_74 | `27` | C_imp | 0.5028 | 0.614427986213 | 0.614367304678 | -6.06815345436e-05 | true | 0.8499 | false | none |
| all_eligible_74 | `28` | C0 | 0.0003 | 0.616255411319 | 0.671484266224 | 0.0552288549051 | true | 0.8418 | false | none |
| all_eligible_74 | `28` | C_tax | 0.0003 | 0.616255411319 | 0.67987761464 | 0.063622203321 | true | 0.8418 | false | none |
| all_eligible_74 | `28` | C_imp | 0.4913 | 0.616255411319 | 0.616537228851 | 0.000281817531623 | true | 0.8418 | false | none |
| all_eligible_74 | `29` | C0 | 0.0001 | 0.603667289583 | 0.658145630387 | 0.0544783408041 | true | 0.7968 | false | none |
| all_eligible_74 | `29` | C_tax | 0.0001 | 0.603667289583 | 0.666711192441 | 0.0630439028584 | true | 0.7968 | false | none |
| all_eligible_74 | `29` | C_imp | 0.5227 | 0.603667289583 | 0.602791040264 | -0.000876249318675 | true | 0.7968 | false | none |
| all_eligible_74 | `30` | C0 | 0.0002 | 0.615021250617 | 0.670129802891 | 0.0551085522742 | true | 0.833 | false | none |
| all_eligible_74 | `30` | C_tax | 0.0002 | 0.615021250617 | 0.678300856505 | 0.063279605888 | true | 0.833 | false | none |
| all_eligible_74 | `30` | C_imp | 0.4879 | 0.615021250617 | 0.615416217969 | 0.000394967351964 | true | 0.833 | false | none |
| all_eligible_74 | `31` | C0 | 0.0001 | 0.618018539986 | 0.674511192698 | 0.056492652712 | true | 0.8462 | false | none |
| all_eligible_74 | `31` | C_tax | 0.0001 | 0.618018539986 | 0.683054687618 | 0.0650361476318 | true | 0.8462 | false | none |
| all_eligible_74 | `31` | C_imp | 0.472 | 0.618018539986 | 0.619056797902 | 0.00103825791593 | true | 0.8462 | false | none |
| all_eligible_74 | `32` | C0 | 0.0001 | 0.618057747573 | 0.673903056927 | 0.0558453093534 | true | 0.864 | false | none |
| all_eligible_74 | `32` | C_tax | 0.0001 | 0.618057747573 | 0.682132099215 | 0.0640743516423 | true | 0.864 | false | none |
| all_eligible_74 | `32` | C_imp | 0.4848 | 0.618057747573 | 0.61859231294 | 0.000534565366479 | true | 0.864 | false | none |
| all_eligible_74 | `33` | C0 | 0.0001 | 0.618739020969 | 0.674721117612 | 0.0559820966431 | true | 0.8547 | false | none |
| all_eligible_74 | `33` | C_tax | 0.0001 | 0.618739020969 | 0.683166197083 | 0.0644271761149 | true | 0.8547 | false | none |
| all_eligible_74 | `33` | C_imp | 0.4786 | 0.618739020969 | 0.619508775927 | 0.000769754958921 | true | 0.8547 | false | none |
| all_eligible_74 | `35` | C0 | 0.0002 | 0.612959170379 | 0.667828130118 | 0.054868959739 | true | 0.8419 | false | none |
| all_eligible_74 | `35` | C_tax | 0.0002 | 0.612959170379 | 0.676083455051 | 0.0631242846719 | true | 0.8419 | false | none |
| all_eligible_74 | `35` | C_imp | 0.5036 | 0.612959170379 | 0.612814274211 | -0.000144896168654 | true | 0.8419 | false | none |
| all_eligible_74 | `36` | C0 | 0.0001 | 0.617084513083 | 0.673932080494 | 0.056847567411 | true | 0.8384 | false | none |
| all_eligible_74 | `36` | C_tax | 0.0001 | 0.617084513083 | 0.682450546596 | 0.065366033513 | true | 0.8384 | false | none |
| all_eligible_74 | `36` | C_imp | 0.4651 | 0.617084513083 | 0.618285803684 | 0.00120129060083 | true | 0.8384 | false | none |
| all_eligible_74 | `37-39` | C0 | 0.0002 | 0.618553628778 | 0.674562356217 | 0.0560087274396 | true | 0.8574 | false | none |
| all_eligible_74 | `37-39` | C_tax | 0.0001 | 0.618553628778 | 0.682909513214 | 0.0643558844365 | true | 0.8574 | false | none |
| all_eligible_74 | `37-39` | C_imp | 0.4683 | 0.618553628778 | 0.619654712387 | 0.00110108360944 | true | 0.8574 | false | none |
| all_eligible_74 | `41` | C0 | 0.0001 | 0.618808568006 | 0.674815778049 | 0.0560072100432 | true | 0.8544 | false | none |
| all_eligible_74 | `41` | C_tax | 0.0001 | 0.618808568006 | 0.683036069944 | 0.0642275019377 | true | 0.8544 | false | none |
| all_eligible_74 | `41` | C_imp | 0.4943 | 0.618808568006 | 0.618995567373 | 0.000186999366847 | true | 0.8544 | false | none |
| all_eligible_74 | `42` | C0 | 0.0001 | 0.618487401402 | 0.674609648116 | 0.056122246714 | true | 0.8586 | false | none |
| all_eligible_74 | `42` | C_tax | 0.0001 | 0.618487401402 | 0.682885464379 | 0.0643980629776 | true | 0.8586 | false | none |
| all_eligible_74 | `42` | C_imp | 0.4756 | 0.618487401402 | 0.619350903322 | 0.000863501920041 | true | 0.8586 | false | none |
| all_eligible_74 | `43` | C0 | 0.0002 | 0.617796443818 | 0.673952323951 | 0.0561558801335 | true | 0.8451 | false | none |
| all_eligible_74 | `43` | C_tax | 0.0001 | 0.617796443818 | 0.682286206718 | 0.0644897629007 | true | 0.8451 | false | none |
| all_eligible_74 | `43` | C_imp | 0.4802 | 0.617796443818 | 0.618505957444 | 0.000709513626914 | true | 0.8451 | false | none |
| all_eligible_74 | `45` | C0 | 0.0001 | 0.617650377023 | 0.67404248045 | 0.0563921034271 | true | 0.8459 | false | none |
| all_eligible_74 | `45` | C_tax | 0.0001 | 0.617650377023 | 0.682273579239 | 0.0646232022168 | true | 0.8459 | false | none |
| all_eligible_74 | `45` | C_imp | 0.4743 | 0.617650377023 | 0.61857245506 | 0.000922078037335 | true | 0.8459 | false | none |
| all_eligible_74 | `46` | C0 | 0.0001 | 0.61879457142 | 0.674529324316 | 0.0557347528964 | true | 0.8555 | false | none |
| all_eligible_74 | `46` | C_tax | 0.0001 | 0.61879457142 | 0.682804623239 | 0.0640100518192 | true | 0.8555 | false | none |
| all_eligible_74 | `46` | C_imp | 0.4972 | 0.61879457142 | 0.618875153273 | 8.05818532404e-05 | true | 0.8555 | false | none |
| all_eligible_74 | `47` | C0 | 0.0002 | 0.614224786283 | 0.670232651859 | 0.0560078655765 | true | 0.8259 | false | none |
| all_eligible_74 | `47` | C_tax | 0.0001 | 0.614224786283 | 0.678882498763 | 0.0646577124803 | true | 0.8259 | false | none |
| all_eligible_74 | `47` | C_imp | 0.4821 | 0.614224786283 | 0.614831817787 | 0.000607031504051 | true | 0.8259 | false | none |
| all_eligible_74 | `49` | C0 | 0.0001 | 0.61760025703 | 0.673739286839 | 0.0561390298093 | true | 0.8411 | false | none |
| all_eligible_74 | `49` | C_tax | 0.0001 | 0.61760025703 | 0.681917517218 | 0.0643172601882 | true | 0.8411 | false | none |
| all_eligible_74 | `49` | C_imp | 0.4861 | 0.61760025703 | 0.618093947159 | 0.000493690129502 | true | 0.8411 | false | none |
| all_eligible_74 | `50` | C0 | 0.0001 | 0.618824484536 | 0.67498457105 | 0.056160086514 | true | 0.8531 | false | none |
| all_eligible_74 | `50` | C_tax | 0.0001 | 0.618824484536 | 0.683385806304 | 0.0645613217672 | true | 0.8531 | false | none |
| all_eligible_74 | `50` | C_imp | 0.4778 | 0.618824484536 | 0.619597738554 | 0.000773254017236 | true | 0.8531 | false | none |
| all_eligible_74 | `51` | C0 | 0.0002 | 0.613975200401 | 0.668149768668 | 0.0541745682662 | true | 0.8221 | false | none |
| all_eligible_74 | `51` | C_tax | 0.0002 | 0.613975200401 | 0.676419614186 | 0.0624444137845 | true | 0.8221 | false | none |
| all_eligible_74 | `51` | C_imp | 0.5184 | 0.613975200401 | 0.613328843635 | -0.000646356766555 | true | 0.8221 | false | none |
| all_eligible_74 | `52` | C0 | 0.0001 | 0.618587851069 | 0.674824849217 | 0.0562369981481 | true | 0.8525 | false | none |
| all_eligible_74 | `52` | C_tax | 0.0001 | 0.618587851069 | 0.682803996784 | 0.064216145715 | true | 0.8525 | false | none |
| all_eligible_74 | `52` | C_imp | 0.4782 | 0.618587851069 | 0.619370719619 | 0.000782868549374 | true | 0.8525 | false | none |
| all_eligible_74 | `53` | C0 | 0.0003 | 0.617375530598 | 0.67357404856 | 0.0561985179618 | true | 0.8544 | false | none |
| all_eligible_74 | `53` | C_tax | 0.0001 | 0.617375530598 | 0.682008888681 | 0.0646333580826 | true | 0.8544 | false | none |
| all_eligible_74 | `53` | C_imp | 0.4826 | 0.617375530598 | 0.617904035427 | 0.000528504828965 | true | 0.8544 | false | none |
| all_eligible_74 | `55-56` | C0 | 0.0001 | 0.615943778609 | 0.669007926632 | 0.0530641480229 | true | 0.8385 | false | none |
| all_eligible_74 | `55-56` | C_tax | 0.0001 | 0.615943778609 | 0.677640422958 | 0.0616966443484 | true | 0.8385 | false | none |
| all_eligible_74 | `55-56` | C_imp | 0.5588 | 0.615943778609 | 0.614085535445 | -0.00185824316442 | true | 0.8385 | false | none |
| all_eligible_74 | `58` | C0 | 0.0001 | 0.618789167393 | 0.674686273881 | 0.0558971064874 | true | 0.8516 | false | none |
| all_eligible_74 | `58` | C_tax | 0.0001 | 0.618789167393 | 0.683104666362 | 0.064315498968 | true | 0.8516 | false | none |
| all_eligible_74 | `58` | C_imp | 0.4822 | 0.618789167393 | 0.619363593423 | 0.00057442602957 | true | 0.8516 | false | none |
| all_eligible_74 | `59` | C0 | 0.0002 | 0.618815605649 | 0.675061078883 | 0.056245473234 | true | 0.8603 | false | none |
| all_eligible_74 | `59` | C_tax | 0.0001 | 0.618815605649 | 0.683187975421 | 0.0643723697719 | true | 0.8603 | false | none |
| all_eligible_74 | `59` | C_imp | 0.4826 | 0.618815605649 | 0.619450744356 | 0.000635138706858 | true | 0.8603 | false | none |
| all_eligible_74 | `60` | C0 | 0.0001 | 0.618497281964 | 0.673888197581 | 0.0553909156171 | true | 0.8482 | false | none |
| all_eligible_74 | `60` | C_tax | 0.0001 | 0.618497281964 | 0.682257683216 | 0.0637604012523 | true | 0.8482 | false | none |
| all_eligible_74 | `60` | C_imp | 0.4903 | 0.618497281964 | 0.618854432111 | 0.000357150147167 | true | 0.8482 | false | none |
| all_eligible_74 | `61` | C0 | 0.0002 | 0.615379091499 | 0.670957180635 | 0.0555780891368 | true | 0.8325 | false | none |
| all_eligible_74 | `61` | C_tax | 0.0002 | 0.615379091499 | 0.679114542588 | 0.0637354510895 | true | 0.8325 | false | none |
| all_eligible_74 | `61` | C_imp | 0.4882 | 0.615379091499 | 0.615855250567 | 0.000476159068784 | true | 0.8325 | false | none |
| all_eligible_74 | `62-63` | C0 | 0.0001 | 0.618798224961 | 0.674802562705 | 0.056004337744 | true | 0.8605 | false | none |
| all_eligible_74 | `62-63` | C_tax | 0.0001 | 0.618798224961 | 0.68312064113 | 0.0643224161695 | true | 0.8605 | false | none |
| all_eligible_74 | `62-63` | C_imp | 0.4874 | 0.618798224961 | 0.619259502193 | 0.000461277232231 | true | 0.8605 | false | none |
| all_eligible_74 | `64` | C0 | 0.0001 | 0.618635276685 | 0.674493723222 | 0.055858446537 | true | 0.8506 | false | none |
| all_eligible_74 | `64` | C_tax | 0.0001 | 0.618635276685 | 0.682492917146 | 0.0638576404608 | true | 0.8506 | false | none |
| all_eligible_74 | `64` | C_imp | 0.4809 | 0.618635276685 | 0.619345430965 | 0.000710154280528 | true | 0.8506 | false | none |
| all_eligible_74 | `65` | C0 | 0.0001 | 0.618817994359 | 0.674828597535 | 0.0560106031764 | true | 0.8531 | false | none |
| all_eligible_74 | `65` | C_tax | 0.0001 | 0.618817994359 | 0.683067456323 | 0.0642494619642 | true | 0.8531 | false | none |
| all_eligible_74 | `65` | C_imp | 0.4915 | 0.618817994359 | 0.619102676933 | 0.00028468257362 | true | 0.8531 | false | none |
| all_eligible_74 | `66` | C0 | 0.0002 | 0.616118005993 | 0.67243511555 | 0.0563171095573 | true | 0.8478 | false | none |
| all_eligible_74 | `66` | C_tax | 0.0001 | 0.616118005993 | 0.680915597856 | 0.064797591863 | true | 0.8478 | false | none |
| all_eligible_74 | `66` | C_imp | 0.4475 | 0.616118005993 | 0.617991616885 | 0.00187361089193 | true | 0.8478 | false | none |
| all_eligible_74 | `68` | C0 | 0.0001 | 0.6127082768 | 0.671854711436 | 0.0591464346357 | false | 0.8177 | false | raw_survives_A, survives_A_raw_level |
| all_eligible_74 | `68` | C_tax | 0.0001 | 0.6127082768 | 0.680155361945 | 0.0674470851448 | false | 0.8177 | false | raw_survives_A, survives_A_raw_level |
| all_eligible_74 | `68` | C_imp | 0.3902 | 0.6127082768 | 0.61637150741 | 0.00366323061037 | true | 0.8177 | false | none |
| all_eligible_74 | `69` | C0 | 0.0002 | 0.617203437198 | 0.668937622174 | 0.0517341849767 | true | 0.8471 | false | none |
| all_eligible_74 | `69` | C_tax | 0.0001 | 0.617203437198 | 0.677546679072 | 0.0603432418747 | true | 0.8471 | false | none |
| all_eligible_74 | `69` | C_imp | 0.5741 | 0.617203437198 | 0.614866963857 | -0.00233647334067 | true | 0.8471 | false | none |
| all_eligible_74 | `70` | C0 | 0.0001 | 0.616416475826 | 0.673480241896 | 0.0570637660693 | true | 0.8393 | false | none |
| all_eligible_74 | `70` | C_tax | 0.0001 | 0.616416475826 | 0.681856523868 | 0.0654400480419 | true | 0.8393 | false | none |
| all_eligible_74 | `70` | C_imp | 0.4652 | 0.616416475826 | 0.617465660368 | 0.0010491845419 | true | 0.8393 | false | none |
| all_eligible_74 | `71` | C0 | 0.0001 | 0.61821779051 | 0.673377149265 | 0.0551593587552 | true | 0.8505 | false | none |
| all_eligible_74 | `71` | C_tax | 0.0001 | 0.61821779051 | 0.681789072975 | 0.0635712824648 | true | 0.8505 | false | none |
| all_eligible_74 | `71` | C_imp | 0.497 | 0.61821779051 | 0.618336381979 | 0.00011859146845 | true | 0.8505 | false | none |
| all_eligible_74 | `72` | C0 | 0.0001 | 0.618605938564 | 0.674551474567 | 0.0559455360027 | true | 0.873 | false | none |
| all_eligible_74 | `72` | C_tax | 0.0001 | 0.618605938564 | 0.683007106145 | 0.0644011675806 | true | 0.873 | false | none |
| all_eligible_74 | `72` | C_imp | 0.4846 | 0.618605938564 | 0.619128024849 | 0.000522086285004 | true | 0.873 | false | none |
| all_eligible_74 | `73` | C0 | 0.0001 | 0.617806010906 | 0.67320707586 | 0.055401064954 | true | 0.8457 | false | none |
| all_eligible_74 | `73` | C_tax | 0.0001 | 0.617806010906 | 0.681505095985 | 0.0636990850781 | true | 0.8457 | false | none |
| all_eligible_74 | `73` | C_imp | 0.4975 | 0.617806010906 | 0.617907777663 | 0.000101766756885 | true | 0.8457 | false | none |
| all_eligible_74 | `74-75` | C0 | 0.0003 | 0.610495078472 | 0.659695487303 | 0.0492004088309 | true | 0.7978 | false | none |
| all_eligible_74 | `74-75` | C_tax | 0.0003 | 0.610495078472 | 0.668156018413 | 0.0576609399408 | true | 0.7978 | false | none |
| all_eligible_74 | `74-75` | C_imp | 0.5142 | 0.610495078472 | 0.610010645757 | -0.000484432714514 | true | 0.7978 | false | none |
| all_eligible_74 | `77` | C0 | 0.0001 | 0.605783556904 | 0.654747477007 | 0.0489639201029 | true | 0.8093 | false | none |
| all_eligible_74 | `77` | C_tax | 0.0001 | 0.605783556904 | 0.663191827338 | 0.0574082704333 | true | 0.8093 | false | none |
| all_eligible_74 | `77` | C_imp | 0.6918 | 0.605783556904 | 0.599114739797 | -0.00666881710761 | true | 0.8093 | false | none |
| all_eligible_74 | `78` | C0 | 0.0001 | 0.61109386397 | 0.668610644935 | 0.0575167809653 | true | 0.8719 | false | none |
| all_eligible_74 | `78` | C_tax | 0.0001 | 0.61109386397 | 0.677580747516 | 0.0664868835461 | true | 0.8719 | false | none |
| all_eligible_74 | `78` | C_imp | 0.484 | 0.61109386397 | 0.611646886995 | 0.000553023025047 | true | 0.8719 | false | none |
| all_eligible_74 | `79` | C0 | 0.0001 | 0.618695040653 | 0.674575959844 | 0.0558809191912 | true | 0.8503 | false | none |
| all_eligible_74 | `79` | C_tax | 0.0001 | 0.618695040653 | 0.682982054769 | 0.0642870141166 | true | 0.8503 | false | none |
| all_eligible_74 | `79` | C_imp | 0.4845 | 0.618695040653 | 0.619219969354 | 0.000524928701085 | true | 0.8503 | false | none |
| all_eligible_74 | `80-82` | C0 | 0.0001 | 0.612923737144 | 0.667821345021 | 0.0548976078765 | true | 0.8228 | false | none |
| all_eligible_74 | `80-82` | C_tax | 0.0001 | 0.612923737144 | 0.676587310516 | 0.0636635733713 | true | 0.8228 | false | none |
| all_eligible_74 | `80-82` | C_imp | 0.533 | 0.612923737144 | 0.611924197064 | -0.000999540080412 | true | 0.8228 | false | none |
| all_eligible_74 | `84` | C0 | 0.0001 | 0.61725546419 | 0.673947239168 | 0.056691774978 | true | 0.8465 | false | none |
| all_eligible_74 | `84` | C_tax | 0.0001 | 0.61725546419 | 0.682337021637 | 0.065081557447 | true | 0.8465 | false | none |
| all_eligible_74 | `84` | C_imp | 0.4733 | 0.61725546419 | 0.618162250351 | 0.000906786161468 | true | 0.8465 | false | none |
| all_eligible_74 | `85` | C0 | 0.0001 | 0.616657555103 | 0.673908445927 | 0.0572508908246 | true | 0.8661 | false | none |
| all_eligible_74 | `85` | C_tax | 0.0001 | 0.616657555103 | 0.682193335094 | 0.065535779991 | true | 0.8661 | false | none |
| all_eligible_74 | `85` | C_imp | 0.4575 | 0.616657555103 | 0.618068714747 | 0.00141115964491 | true | 0.8661 | false | none |
| all_eligible_74 | `86` | C0 | 0.0001 | 0.617898755536 | 0.673910113697 | 0.0560113581617 | true | 0.8642 | false | none |
| all_eligible_74 | `86` | C_tax | 0.0001 | 0.617898755536 | 0.682272304623 | 0.0643735490872 | true | 0.8642 | false | none |
| all_eligible_74 | `86` | C_imp | 0.4847 | 0.617898755536 | 0.618446395591 | 0.000547640055175 | true | 0.8642 | false | none |
| all_eligible_74 | `87-88` | C0 | 0.0001 | 0.611672282443 | 0.670114987076 | 0.0584427046335 | true | 0.8267 | false | none |
| all_eligible_74 | `87-88` | C_tax | 0.0001 | 0.611672282443 | 0.678125958199 | 0.066453675756 | true | 0.8267 | false | none |
| all_eligible_74 | `87-88` | C_imp | 0.4335 | 0.611672282443 | 0.613913912415 | 0.00224162997249 | true | 0.8267 | false | none |
| all_eligible_74 | `90` | C0 | 0.0001 | 0.617228905332 | 0.668631118675 | 0.0514022133427 | true | 0.8666 | false | none |
| all_eligible_74 | `90` | C_tax | 0.0001 | 0.617228905332 | 0.676153518171 | 0.0589246128384 | true | 0.8666 | false | none |
| all_eligible_74 | `90` | C_imp | 0.495 | 0.617228905332 | 0.617386934202 | 0.000158028869806 | true | 0.8666 | false | none |
| all_eligible_74 | `91` | C0 | 0.0001 | 0.616548131618 | 0.67363222535 | 0.0570840937322 | true | 0.8363 | false | none |
| all_eligible_74 | `91` | C_tax | 0.0001 | 0.616548131618 | 0.682113277288 | 0.0655651456702 | true | 0.8363 | false | none |
| all_eligible_74 | `91` | C_imp | 0.4613 | 0.616548131618 | 0.617878281158 | 0.00133014953991 | true | 0.8363 | false | none |
| all_eligible_74 | `92` | C0 | 0.0001 | 0.61880072316 | 0.674803887082 | 0.0560031639214 | true | 0.8539 | false | none |
| all_eligible_74 | `92` | C_tax | 0.0001 | 0.61880072316 | 0.683187503829 | 0.0643867806684 | true | 0.8539 | false | none |
| all_eligible_74 | `92` | C_imp | 0.5002 | 0.61880072316 | 0.618784724099 | -1.59990613905e-05 | true | 0.8539 | false | none |
| all_eligible_74 | `93` | C0 | 0.0001 | 0.61724446776 | 0.671801663701 | 0.0545571959407 | true | 0.8447 | false | none |
| all_eligible_74 | `93` | C_tax | 0.0001 | 0.61724446776 | 0.680347396141 | 0.0631029283815 | true | 0.8447 | false | none |
| all_eligible_74 | `93` | C_imp | 0.5387 | 0.61724446776 | 0.615997524789 | -0.00124694297063 | true | 0.8447 | false | none |
| all_eligible_74 | `94` | C0 | 0.0001 | 0.615436551778 | 0.673285794057 | 0.0578492422786 | true | 0.8361 | false | none |
| all_eligible_74 | `94` | C_tax | 0.0001 | 0.615436551778 | 0.681807632701 | 0.0663710809226 | true | 0.8361 | false | none |
| all_eligible_74 | `94` | C_imp | 0.4548 | 0.615436551778 | 0.61701470481 | 0.00157815303197 | true | 0.8361 | false | none |
| all_eligible_74 | `95` | C0 | 0.0001 | 0.617208561009 | 0.670251030293 | 0.053042469284 | true | 0.8648 | false | none |
| all_eligible_74 | `95` | C_tax | 0.0001 | 0.617208561009 | 0.678822436954 | 0.0616138759456 | true | 0.8648 | false | none |
| all_eligible_74 | `95` | C_imp | 0.5489 | 0.617208561009 | 0.615546705813 | -0.0016618551955 | true | 0.8648 | false | none |
| all_eligible_74 | `96` | C0 | 0.0004 | 0.609389025978 | 0.658352866216 | 0.0489638402384 | true | 0.8175 | false | none |
| all_eligible_74 | `96` | C_tax | 0.0002 | 0.609389025978 | 0.667504582528 | 0.05811555655 | true | 0.8175 | false | none |
| all_eligible_74 | `96` | C_imp | 0.5215 | 0.609389025978 | 0.608606255502 | -0.000782770476253 | true | 0.8175 | false | none |
| all_eligible_74 | `97` | C0 | 0.0001 | 0.596138743647 | 0.657204558764 | 0.0610658151169 | true | 0.8564 | false | none |
| all_eligible_74 | `97` | C_tax | 0.0001 | 0.596138743647 | 0.66572210533 | 0.0695833616828 | true | 0.8564 | false | none |
| all_eligible_74 | `97` | C_imp | 0.4286 | 0.596138743647 | 0.598521975813 | 0.00238323216672 | true | 0.8564 | false | none |

## Interpretation table mapping, adverse results and 5% trigger

### Classification values

- Primary specification: sample primary_21; cost convention for E2 and A C0; control A: PCG64 seed 3519 permutations of x = log(V/C) on primary_21 and C0; lower-tail D test; control B: PCG64 seed 3520 within_stratum_primary permutations of ell with full G on primary_21; cost convention does not enter B
- p_A = 0.3499; p_A <= 0.05 = false; adjusted_ordinary = true
- p_B = 0.0625; p_B <= 0.05 = false; B_unusual = false
- Raw survives A = true; raw level survives = true; raw log survives = true
- Many draws close = false; close_fraction = 0.0624062406241; median gap = 0.122038975552; null quantiles = {2.5: 0.429004319937, 50: 0.582651626911, 97.5: 0.739948107654}; propagation_reduction_fraction = 1; sd(log b)-D_G* median = 0.3097971273 quantiles {2.5: 0.152500646558, 50: 0.3097971273, 97.5: 0.463444434274}; D_I*-D_G* median = 0.329123496945 quantiles {2.5: 0.164732444169, 50: 0.329123496945, 97.5: 0.552565994488}
- Trigger: p_B <= 0.05 = false; unrestricted_same_direction = true; trigger = false
- D_obs primary control B = 0.460612651359; median unrestricted D* = 0.537299678223

### All interpretation rows (applicable and adverse)

| row | finding | applicable | defensible interpretation |
| --- | --- | --- | --- |
| R1 | Raw correlation survives A while the adjusted pairing is ordinary | true | Size and the observed distribution of margins can reproduce the headline result. |
| R2 | Labour is ordinary under B and many draws become close after propagation | false | The network is a plausible contributor to low dispersion. Quantify the extent. |
| R3 | Labour is unusual under B but ordinary under A | false | Its network position is informative even though matching cost-adjusted margins adds little. |
| R4 | Labour is unusual under both | false | Replicate with physical quantities, imported inputs and independent resource alternatives before inferring special status. |
| R5 | Conclusions switch with cost convention or one omitted product | true | Report the conditioning variable or influential sector and limit the claim. |

Applicable rows: [R1, R5]

### Specification-switch details

Cost-convention switches: 1; omission switches: 18
- Cost switch: sample all_eligible_74, variable p_A_le_0_05, values by cost {C0: true, C_imp: false, C_tax: true}
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `10`, variable p_B_le_0_05, baseline false, omitted true
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `10`, variable trigger, baseline false, omitted true
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `20`, variable p_B_le_0_05, baseline false, omitted true
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `20`, variable trigger, baseline false, omitted true
- Omission switch: sample primary_21, cost C_imp, omitted `25`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample primary_21, cost C_imp, omitted `25`, variable survives_A_raw_level, baseline true, omitted false
- Omission switch: sample primary_21, cost C0, omitted `28`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample primary_21, cost C0, omitted `28`, variable survives_A_raw_level, baseline true, omitted false
- Omission switch: sample primary_21, cost C_tax, omitted `28`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample primary_21, cost C_tax, omitted `28`, variable survives_A_raw_level, baseline true, omitted false
- Omission switch: sample primary_21, cost C_imp, omitted `28`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample primary_21, cost C_imp, omitted `28`, variable survives_A_raw_level, baseline true, omitted false
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `31`, variable p_B_le_0_05, baseline false, omitted true
- Omission switch: sample primary_21, cost not_cost_dependent, omitted `31`, variable trigger, baseline false, omitted true
- Omission switch: sample all_eligible_74, cost C0, omitted `68`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample all_eligible_74, cost C0, omitted `68`, variable survives_A_raw_level, baseline true, omitted false
- Omission switch: sample all_eligible_74, cost C_tax, omitted `68`, variable raw_survives_A, baseline true, omitted false
- Omission switch: sample all_eligible_74, cost C_tax, omitted `68`, variable survives_A_raw_level, baseline true, omitted false

### Warnings

- Percentile ranks are conditional diagnostics unless exchangeability is defended.
- The 5% rule is a project decision and is not a causal mechanism.
- The Austrian diagnostic is not a replication of Kliman's US definitions, data period, exclusions or specifications.

Applicable rows count: 2

