# Austrian diagnostic under both controls

Deterministic report generated from the same computation that writes `results/scorecard.json`. Complete per-draw statistics are represented by compact summaries and canonical draw-index SHA-256 hashes; full draw arrays are not stored.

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
  - histogram bins 10 over [0,1]: [394, 2067, 232, 8, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0.09422971233; max 0.263316771663; mean 0.169275016042; quantiles {2.5: 0.104865338907, 50: 0.172272038165, 97.5: 0.242783167884}; tau = 0.90577028767; least pair (7, 20) = (`13`, `26`) overlap 0.09422971233
  - histogram bins 10 over [0,1]: [2, 168, 40, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 210 values in scorecard.json
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.39783319753; mean 0.143382828552; quantiles {2.5: 0, 50: 0.144014512807, 97.5: 0.231079286195}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [394, 2067, 232, 8, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json

### Overlap: I (I)

- Shape: [74, 74]; row-stochastic max row-sum error: 0

- all_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (0, 1) = (`01`, `02`) overlap 0
  - histogram bins 10 over [0,1]: [2701, 0, 0, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (5, 7) = (`10`, `13`) overlap 0
  - histogram bins 10 over [0,1]: [210, 0, 0, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 210 values in scorecard.json
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0; mean 0; quantiles {2.5: 0, 50: 0, 97.5: 0}; tau = 1; least pair (0, 1) = (`01`, `02`) overlap 0
  - histogram bins 10 over [0,1]: [2701, 0, 0, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json

### Overlap: I_plus_A_T (I + A^T)

- Shape: [74, 74]; row-stochastic max row-sum error: 6.66133814775e-16

- all_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.2544795091; mean 0.0714277469957; quantiles {2.5: 0, 50: 0.0707570957175, 97.5: 0.133004521192}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [2310, 385, 6, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json
- primary_21: rows 21; pairs 210; supplier columns retained 74; min 0.0456306848599; max 0.157599601319; mean 0.0936989200057; quantiles {2.5: 0.0531712497376, 50: 0.095019303319, 97.5: 0.148101437993}; tau = 0.95436931514; least pair (7, 23) = (`13`, `29`) overlap 0.0456306848599
  - histogram bins 10 over [0,1]: [137, 73, 0, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 210 values in scorecard.json
- all_eligible_74: rows 74; pairs 2701; supplier columns retained 74; min 0; max 0.2544795091; mean 0.0714277469957; quantiles {2.5: 0, 50: 0.0707570957175, 97.5: 0.133004521192}; tau = 1; least pair (0, 73) = (`01`, `97`) overlap 0
  - histogram bins 10 over [0,1]: [2310, 385, 6, 0, 0, 0, 0, 0, 0, 0]; complete sorted distribution has 2701 values in scorecard.json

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

#### Per-omission control A summary

##### Cost convention C0

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `10` | 20 | 0.813081855632 | 0.912642921438 | 0.132408113968 | 0.121205533814 | 0.417559935242 | 0.3044 | true | true | true | false |
| `13` | 20 | 0.672074556956 | 0.886557728226 | 0.0619943814472 | 0.0799706809939 | 0.471283110186 | 0.3665 | true | true | true | false |
| `14` | 20 | 0.669140730477 | 0.872197737338 | 0.10358586372 | 0.132190687576 | 0.461914835215 | 0.2915 | true | true | true | false |
| `15` | 20 | 0.668598048946 | 0.867691806929 | 0.0600394314753 | 0.0865052163397 | 0.471797014604 | 0.3576 | true | true | true | false |
| `16` | 20 | 0.685742134293 | 0.897074186798 | 0.00641822708319 | 0.02345550099 | 0.464662727746 | 0.4623 | true | true | true | false |
| `17` | 20 | 0.682429830596 | 0.895390517308 | 0.0844876051199 | 0.0873275547814 | 0.471882577443 | 0.3487 | true | true | true | false |
| `18` | 20 | 0.674240372015 | 0.891955208242 | 0.1245229282 | 0.175778568661 | 0.464768590491 | 0.2301 | true | true | true | false |
| `20` | 20 | 0.718709175296 | 0.91987606861 | 0.0623135391887 | 0.092562145773 | 0.408084426903 | 0.346 | true | true | true | false |
| `21` | 20 | 0.675246971043 | 0.896325279063 | 0.0976680131085 | 0.11661130376 | 0.465278332677 | 0.3108 | true | true | true | false |
| `22` | 20 | 0.68244559286 | 0.895388577616 | 0.0594174384345 | 0.0849778357152 | 0.471936233241 | 0.3576 | true | true | true | false |
| `23` | 20 | 0.683915240288 | 0.896143891685 | 0.0684708860362 | 0.0970127593643 | 0.469899826707 | 0.3356 | true | true | true | false |
| `24` | 20 | 0.692733333842 | 0.892422955505 | 0.0397584668323 | 0.0638923967443 | 0.466867990193 | 0.386 | true | true | true | false |
| `25` | 20 | 0.666782781952 | 0.892008762483 | 0.0687015058274 | 0.0920671705681 | 0.46681789457 | 0.3458 | true | true | true | false |
| `26` | 20 | 0.686618029302 | 0.905207049381 | 0.125669886433 | 0.160747957859 | 0.448265709048 | 0.2469 | true | true | true | false |
| `27` | 20 | 0.687490365866 | 0.895716237031 | 0.0324878929278 | 0.0580872076728 | 0.467936995694 | 0.4043 | true | true | true | false |
| `28` | 20 | 0.657261661965 | 0.88499051072 | 0.0611318301687 | 0.0832992730426 | 0.471152956287 | 0.3594 | false | true | false | false |
| `29` | 20 | 0.729947134609 | 0.907583299676 | -0.00891554520752 | -0.0133396379924 | 0.434980248186 | 0.5129 | true | true | true | false |
| `30` | 20 | 0.679701772763 | 0.896459314583 | 0.0473558991811 | 0.0721379072787 | 0.469144736742 | 0.3775 | true | true | true | false |
| `31` | 20 | 0.684435011652 | 0.904016055455 | 0.0475472862426 | 0.0702815671484 | 0.449846021762 | 0.3864 | true | true | true | false |
| `32` | 20 | 0.677149968577 | 0.89391602179 | 0.0623154097638 | 0.077805001683 | 0.471493391587 | 0.3732 | true | true | true | false |
| `33` | 20 | 0.684125183411 | 0.895468300149 | -0.00687202216405 | 0.00299968134013 | 0.46796787431 | 0.4962 | true | true | true | false |

##### Cost convention C_tax

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `10` | 20 | 0.813081855632 | 0.912642921438 | 0.128926507579 | 0.130380748196 | 0.417559935242 | 0.2879 | true | true | true | false |
| `13` | 20 | 0.672074556956 | 0.886557728226 | 0.0502475225313 | 0.0783459011226 | 0.471283110186 | 0.37 | true | true | true | false |
| `14` | 20 | 0.669140730477 | 0.872197737338 | 0.0754611608095 | 0.113241345019 | 0.461914835215 | 0.319 | true | true | true | false |
| `15` | 20 | 0.668598048946 | 0.867691806929 | 0.0533648554327 | 0.0840325167532 | 0.471797014604 | 0.3597 | true | true | true | false |
| `16` | 20 | 0.685742134293 | 0.897074186798 | -0.00517032627125 | 0.0259705168869 | 0.464662727746 | 0.4588 | true | true | true | false |
| `17` | 20 | 0.682429830596 | 0.895390517308 | 0.0767244074542 | 0.0903657260525 | 0.471882577443 | 0.3415 | true | true | true | false |
| `18` | 20 | 0.674240372015 | 0.891955208242 | 0.111219281973 | 0.175188174403 | 0.464768590491 | 0.2313 | true | true | true | false |
| `20` | 20 | 0.718709175296 | 0.91987606861 | 0.0554397316045 | 0.10243716472 | 0.408084426903 | 0.3293 | true | true | true | false |
| `21` | 20 | 0.675246971043 | 0.896325279063 | 0.0783653414775 | 0.111717974348 | 0.465278332677 | 0.3159 | true | true | true | false |
| `22` | 20 | 0.68244559286 | 0.895388577616 | 0.04680412641 | 0.0878975794321 | 0.471936233241 | 0.3512 | true | true | true | false |
| `23` | 20 | 0.683915240288 | 0.896143891685 | 0.058914557338 | 0.10277021197 | 0.469899826707 | 0.3299 | true | true | true | false |
| `24` | 20 | 0.692733333842 | 0.892422955505 | 0.0169782235341 | 0.0554372010476 | 0.466867990193 | 0.3975 | true | true | true | false |
| `25` | 20 | 0.666782781952 | 0.892008762483 | 0.0579424887242 | 0.0944643073421 | 0.46681789457 | 0.3391 | true | true | true | false |
| `26` | 20 | 0.686618029302 | 0.905207049381 | 0.118784894991 | 0.168272562473 | 0.448265709048 | 0.2382 | true | true | true | false |
| `27` | 20 | 0.687490365866 | 0.895716237031 | 0.0246318357209 | 0.0634952125492 | 0.467936995694 | 0.3927 | true | true | true | false |
| `28` | 20 | 0.657261661965 | 0.88499051072 | 0.0468744219179 | 0.0836416548027 | 0.471152956287 | 0.359 | false | true | false | false |
| `29` | 20 | 0.729947134609 | 0.907583299676 | -0.0237292813293 | -0.0151966929877 | 0.434980248186 | 0.5177 | true | true | true | false |
| `30` | 20 | 0.679701772763 | 0.896459314583 | 0.0300449820164 | 0.0693620101738 | 0.469144736742 | 0.3796 | true | true | true | false |
| `31` | 20 | 0.684435011652 | 0.904016055455 | 0.0657651821682 | 0.098723474556 | 0.449846021762 | 0.3391 | true | true | true | false |
| `32` | 20 | 0.677149968577 | 0.89391602179 | 0.052041993702 | 0.0833248551418 | 0.471493391587 | 0.3651 | true | true | true | false |
| `33` | 20 | 0.684125183411 | 0.895468300149 | -0.00724351569133 | 0.017572646605 | 0.46796787431 | 0.4734 | true | true | true | false |

##### Cost convention C_imp

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `10` | 20 | 0.813081855632 | 0.912642921438 | -0.130425432344 | -0.120303320852 | 0.417559935242 | 0.6914 | true | true | true | false |
| `13` | 20 | 0.672074556956 | 0.886557728226 | -0.114162918493 | -0.11989571433 | 0.471283110186 | 0.694 | true | true | true | false |
| `14` | 20 | 0.669140730477 | 0.872197737338 | -0.0561548462794 | -0.0387117058929 | 0.461914835215 | 0.5544 | true | true | true | false |
| `15` | 20 | 0.668598048946 | 0.867691806929 | -0.116300751942 | -0.11503343542 | 0.471797014604 | 0.6781 | true | true | true | false |
| `16` | 20 | 0.685742134293 | 0.897074186798 | -0.17408453241 | -0.182160050441 | 0.464662727746 | 0.7763 | true | true | true | false |
| `17` | 20 | 0.682429830596 | 0.895390517308 | -0.108982827513 | -0.132296661393 | 0.471882577443 | 0.706 | true | true | true | false |
| `18` | 20 | 0.674240372015 | 0.891955208242 | -0.0785274102704 | -0.0611679581984 | 0.464768590491 | 0.6001 | true | true | true | false |
| `20` | 20 | 0.718709175296 | 0.91987606861 | -0.103619288072 | -0.104886317981 | 0.408084426903 | 0.6638 | true | true | true | false |
| `21` | 20 | 0.675246971043 | 0.896325279063 | -0.0785876916021 | -0.0854993411284 | 0.465278332677 | 0.6314 | true | true | true | false |
| `22` | 20 | 0.68244559286 | 0.895388577616 | -0.114220012094 | -0.116204035091 | 0.471936233241 | 0.6812 | true | true | true | false |
| `23` | 20 | 0.683915240288 | 0.896143891685 | -0.110725600338 | -0.111108117417 | 0.469899826707 | 0.6673 | true | true | true | false |
| `24` | 20 | 0.692733333842 | 0.892422955505 | -0.127277994397 | -0.128170760887 | 0.466867990193 | 0.6941 | true | true | true | false |
| `25` | 20 | 0.666782781952 | 0.892008762483 | -0.110443062783 | -0.113398630301 | 0.46681789457 | 0.6794 | false | true | false | false |
| `26` | 20 | 0.686618029302 | 0.905207049381 | -0.051810738325 | -0.0445179446112 | 0.448265709048 | 0.5659 | true | true | true | false |
| `27` | 20 | 0.687490365866 | 0.895716237031 | -0.13435872574 | -0.134155768659 | 0.467936995694 | 0.7167 | true | true | true | false |
| `28` | 20 | 0.657261661965 | 0.88499051072 | -0.110043218329 | -0.114113946224 | 0.471152956287 | 0.6795 | false | true | false | false |
| `29` | 20 | 0.729947134609 | 0.907583299676 | -0.169935124383 | -0.196811457344 | 0.434980248186 | 0.7943 | true | true | true | false |
| `30` | 20 | 0.679701772763 | 0.896459314583 | -0.121772298409 | -0.122443133793 | 0.469144736742 | 0.6897 | true | true | true | false |
| `31` | 20 | 0.684435011652 | 0.904016055455 | -0.0774522024689 | -0.0850785373545 | 0.449846021762 | 0.6353 | true | true | true | false |
| `32` | 20 | 0.677149968577 | 0.89391602179 | -0.113446450383 | -0.11665511885 | 0.471493391587 | 0.6842 | true | true | true | false |
| `33` | 20 | 0.684125183411 | 0.895468300149 | -0.184469201431 | -0.19881171371 | 0.46796787431 | 0.8026 | true | true | true | false |

#### Per-omission control B summary

| omitted | D_obs_G | p_wsp_G | p_unres_G | p_wsp_I | p_unres_I | p_wsp_IplusAT | p_unres_IplusAT | p_B<=0.05 | trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `10` | 0.417559935242 | 0.0145 | 0.0799 | 0.0023 | 0.0235 | 0.0064 | 0.0487 | true | true |
| `13` | 0.471283110186 | 0.1126 | 0.2334 | 0.0053 | 0.0222 | 0.0434 | 0.1188 | false | false |
| `14` | 0.461914835215 | 0.063 | 0.192 | 0.0012 | 0.0131 | 0.0175 | 0.0874 | false | false |
| `15` | 0.471797014604 | 0.1239 | 0.2426 | 0.0059 | 0.0219 | 0.0459 | 0.1231 | false | false |
| `16` | 0.464662727746 | 0.0643 | 0.2016 | 0.0029 | 0.0263 | 0.0248 | 0.111 | false | false |
| `17` | 0.471882577443 | 0.0717 | 0.2194 | 0.0028 | 0.0221 | 0.0251 | 0.1146 | false | false |
| `18` | 0.464768590491 | 0.0605 | 0.1958 | 0.0023 | 0.0205 | 0.0195 | 0.1003 | false | false |
| `20` | 0.408084426903 | 0.0197 | 0.0651 | 0.0001 | 0.0006 | 0.0028 | 0.0158 | true | true |
| `21` | 0.465278332677 | 0.0993 | 0.2076 | 0.0057 | 0.0218 | 0.0391 | 0.1076 | false | false |
| `22` | 0.471936233241 | 0.0795 | 0.2289 | 0.0029 | 0.0234 | 0.0286 | 0.1186 | false | false |
| `23` | 0.469899826707 | 0.0678 | 0.2149 | 0.0032 | 0.0238 | 0.0256 | 0.1125 | false | false |
| `24` | 0.466867990193 | 0.0661 | 0.2138 | 0.0017 | 0.0168 | 0.0186 | 0.1007 | false | false |
| `25` | 0.46681789457 | 0.0655 | 0.2109 | 0.0025 | 0.0211 | 0.023 | 0.1088 | false | false |
| `26` | 0.448265709048 | 0.087 | 0.1716 | 0.0046 | 0.0205 | 0.0337 | 0.0918 | false | false |
| `27` | 0.467936995694 | 0.1103 | 0.221 | 0.0061 | 0.0258 | 0.0477 | 0.1141 | false | false |
| `28` | 0.471152956287 | 0.0774 | 0.2226 | 0.0033 | 0.0241 | 0.0294 | 0.1182 | false | false |
| `29` | 0.434980248186 | 0.0537 | 0.1269 | 0.0024 | 0.0133 | 0.0177 | 0.0615 | false | false |
| `30` | 0.469144736742 | 0.0774 | 0.219 | 0.0032 | 0.0247 | 0.0276 | 0.1144 | false | false |
| `31` | 0.449846021762 | 0.0426 | 0.1527 | 0.0009 | 0.0125 | 0.0104 | 0.0688 | true | true |
| `32` | 0.471493391587 | 0.1155 | 0.2281 | 0.0063 | 0.0231 | 0.0441 | 0.114 | false | false |
| `33` | 0.46796787431 | 0.0757 | 0.2138 | 0.0031 | 0.0211 | 0.0251 | 0.1058 | false | false |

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

#### Per-omission control A summary

##### Cost convention C0

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01` | 73 | 0.799684349517 | 0.906115461818 | 0.499149708687 | 0.452366844725 | 0.593198546542 | 0.0001 | true | true | true | true |
| `02` | 73 | 0.779254464811 | 0.903337901953 | 0.39604973862 | 0.400003759588 | 0.60590230598 | 0.0005 | true | true | true | true |
| `03` | 73 | 0.776822691314 | 0.88633559445 | 0.426782047644 | 0.425015082666 | 0.618774522256 | 0.0002 | true | true | true | true |
| `05-07` | 73 | 0.776933449571 | 0.895299007905 | 0.431514253224 | 0.433014311041 | 0.608176507409 | 0.0001 | true | true | true | true |
| `08-09` | 73 | 0.777375900158 | 0.897744950794 | 0.42497802939 | 0.422262050928 | 0.618213420578 | 0.0001 | true | true | true | true |
| `10` | 73 | 0.781763105656 | 0.898741503903 | 0.434461104317 | 0.4338497317 | 0.614707677478 | 0.0002 | true | true | true | true |
| `11-12` | 73 | 0.779234134254 | 0.899598697622 | 0.433587739493 | 0.428917232783 | 0.617806865008 | 0.0001 | true | true | true | true |
| `13` | 73 | 0.777429424262 | 0.897954721204 | 0.425545771767 | 0.422712654621 | 0.618161244935 | 0.0001 | true | true | true | true |
| `14` | 73 | 0.777078828006 | 0.895753031239 | 0.426323741918 | 0.425635012045 | 0.618773110748 | 0.0001 | true | true | true | true |
| `15` | 73 | 0.777077932747 | 0.895777765045 | 0.424247292927 | 0.421295671773 | 0.617833677166 | 0.0001 | true | true | true | true |
| `16` | 73 | 0.779426287686 | 0.899103780648 | 0.427243800047 | 0.424332596703 | 0.618824167951 | 0.0002 | true | true | true | true |
| `17` | 73 | 0.779133605323 | 0.899834809439 | 0.427948312933 | 0.424902571713 | 0.617035623806 | 0.0001 | true | true | true | true |
| `18` | 73 | 0.777559690264 | 0.898251582263 | 0.425111913256 | 0.42485941051 | 0.618824437555 | 0.0001 | true | true | true | true |
| `19` | 73 | 0.778979606752 | 0.913769589216 | 0.431106182955 | 0.45612536841 | 0.56582890355 | 0.0001 | true | true | true | true |
| `20` | 73 | 0.785619384753 | 0.906188329763 | 0.4236485832 | 0.423134247843 | 0.59673425517 | 0.0002 | true | true | true | true |
| `21` | 73 | 0.77808705463 | 0.900365917327 | 0.426261281526 | 0.423692132861 | 0.613275713568 | 0.0002 | true | true | true | true |
| `22` | 73 | 0.779018060209 | 0.899645702312 | 0.424243148962 | 0.421178416918 | 0.617636755976 | 0.0001 | true | true | true | true |
| `23` | 73 | 0.779040670133 | 0.899368868915 | 0.424710463495 | 0.422451436346 | 0.618529863192 | 0.0001 | true | true | true | true |
| `24` | 73 | 0.783805935588 | 0.900498727534 | 0.422782220325 | 0.4184646921 | 0.613945219133 | 0.0001 | true | true | true | true |
| `25` | 73 | 0.779400281756 | 0.898607366069 | 0.425768917718 | 0.42386209601 | 0.618794762129 | 0.0001 | true | true | true | true |
| `26` | 73 | 0.780329898457 | 0.902765630443 | 0.426915562995 | 0.426265007523 | 0.607491619207 | 0.0001 | true | true | true | true |
| `27` | 73 | 0.780879881268 | 0.900634642985 | 0.422372981989 | 0.417855981001 | 0.614427986213 | 0.0001 | true | true | true | true |
| `28` | 73 | 0.783766942209 | 0.899154361842 | 0.424324650402 | 0.420890875888 | 0.616255411319 | 0.0003 | true | true | true | true |
| `29` | 73 | 0.787895703438 | 0.903983523806 | 0.420742439046 | 0.415023402251 | 0.603667289583 | 0.0001 | true | true | true | true |
| `30` | 73 | 0.778756808972 | 0.900325923918 | 0.423237582073 | 0.419251471094 | 0.615021250617 | 0.0002 | true | true | true | true |
| `31` | 73 | 0.778386107676 | 0.899459718739 | 0.428405953554 | 0.427243165429 | 0.618018539986 | 0.0001 | true | true | true | true |
| `32` | 73 | 0.778039178251 | 0.899126101066 | 0.425850515456 | 0.422928023687 | 0.618057747573 | 0.0001 | true | true | true | true |
| `33` | 73 | 0.77952788098 | 0.899136826146 | 0.428088543688 | 0.424483493728 | 0.618739020969 | 0.0001 | true | true | true | true |
| `35` | 73 | 0.794365752918 | 0.899979024534 | 0.422749253514 | 0.418375970693 | 0.612959170379 | 0.0002 | true | true | true | true |
| `36` | 73 | 0.777235247477 | 0.897271206101 | 0.448332132237 | 0.43941761831 | 0.617084513083 | 0.0001 | true | true | true | true |
| `37-39` | 73 | 0.779331558674 | 0.899319980037 | 0.427438287303 | 0.424212580138 | 0.618553628778 | 0.0002 | true | true | true | true |
| `41` | 73 | 0.77588057271 | 0.897654320913 | 0.431677621818 | 0.425229764881 | 0.618808568006 | 0.0001 | true | true | true | true |
| `42` | 73 | 0.779518485474 | 0.899044942141 | 0.427641095209 | 0.429409521138 | 0.618487401402 | 0.0001 | true | true | true | true |
| `43` | 73 | 0.767916384008 | 0.896894508863 | 0.42800032952 | 0.425267768857 | 0.617796443818 | 0.0002 | true | true | true | true |
| `45` | 73 | 0.779796190982 | 0.899092688158 | 0.428516697017 | 0.426547380192 | 0.617650377023 | 0.0001 | true | true | true | true |
| `46` | 73 | 0.764510924402 | 0.896571765835 | 0.432781554923 | 0.425722088102 | 0.61879457142 | 0.0001 | true | true | true | true |
| `47` | 73 | 0.781361902092 | 0.897844223759 | 0.427900235783 | 0.423940358607 | 0.614224786283 | 0.0002 | true | true | true | true |
| `49` | 73 | 0.777978780753 | 0.89816979135 | 0.427479436551 | 0.423836173925 | 0.61760025703 | 0.0001 | true | true | true | true |
| `50` | 73 | 0.776839558505 | 0.888207465237 | 0.428452809742 | 0.424317485131 | 0.618824484536 | 0.0001 | true | true | true | true |
| `51` | 73 | 0.778357082149 | 0.900409278223 | 0.420366928585 | 0.414337709708 | 0.613975200401 | 0.0002 | true | true | true | true |
| `52` | 73 | 0.779817174338 | 0.899009940647 | 0.427678653089 | 0.424346763988 | 0.618587851069 | 0.0001 | true | true | true | true |
| `53` | 73 | 0.778495637508 | 0.899692560251 | 0.428977450761 | 0.427286738665 | 0.617375530598 | 0.0003 | true | true | true | true |
| `55-56` | 73 | 0.769126497536 | 0.896824881105 | 0.414556199728 | 0.409922558249 | 0.615943778609 | 0.0001 | true | true | true | true |
| `58` | 73 | 0.778293137416 | 0.899168821391 | 0.427718316277 | 0.424285071515 | 0.618789167393 | 0.0001 | true | true | true | true |
| `59` | 73 | 0.777499844428 | 0.898106110146 | 0.427628943607 | 0.424316308822 | 0.618815605649 | 0.0002 | true | true | true | true |
| `60` | 73 | 0.777381230574 | 0.897716345483 | 0.423989143817 | 0.42185151367 | 0.618497281964 | 0.0001 | true | true | true | true |
| `61` | 73 | 0.779171853546 | 0.900324933183 | 0.424261348019 | 0.420732402939 | 0.615379091499 | 0.0002 | true | true | true | true |
| `62-63` | 73 | 0.775868118416 | 0.89768896566 | 0.427347710598 | 0.424444407394 | 0.618798224961 | 0.0001 | true | true | true | true |
| `64` | 73 | 0.779637073461 | 0.898633649488 | 0.426696040692 | 0.423824918249 | 0.618635276685 | 0.0001 | true | true | true | true |
| `65` | 73 | 0.779254922045 | 0.899212610444 | 0.42869105544 | 0.42446566345 | 0.618817994359 | 0.0001 | true | true | true | true |
| `66` | 73 | 0.779034935443 | 0.900131677976 | 0.428241561317 | 0.424975660096 | 0.616118005993 | 0.0002 | true | true | true | true |
| `68` | 73 | 0.830017237244 | 0.8988154061 | 0.4661821456 | 0.459961547548 | 0.6127082768 | 0.0001 | false | true | false | true |
| `69` | 73 | 0.779717186746 | 0.899565776858 | 0.41589511296 | 0.409007429973 | 0.617203437198 | 0.0002 | true | true | true | true |
| `70` | 73 | 0.78019988465 | 0.898873809771 | 0.4328348804 | 0.434287882572 | 0.616416475826 | 0.0001 | true | true | true | true |
| `71` | 73 | 0.779413338504 | 0.898752764014 | 0.427228777986 | 0.42138033236 | 0.61821779051 | 0.0001 | true | true | true | true |
| `72` | 73 | 0.779808435979 | 0.898812970035 | 0.434653885741 | 0.427674723561 | 0.618605938564 | 0.0001 | true | true | true | true |
| `73` | 73 | 0.779448736265 | 0.899460694482 | 0.42636540457 | 0.420895456818 | 0.617806010906 | 0.0001 | true | true | true | true |
| `74-75` | 73 | 0.7789601819 | 0.90189143222 | 0.374249027669 | 0.389858048432 | 0.610495078472 | 0.0003 | true | true | true | true |
| `77` | 73 | 0.781584651921 | 0.903358458845 | 0.410884268736 | 0.384516934893 | 0.605783556904 | 0.0001 | true | true | true | true |
| `78` | 73 | 0.782228567634 | 0.901241620837 | 0.437821804048 | 0.433763882781 | 0.61109386397 | 0.0001 | true | true | true | true |
| `79` | 73 | 0.777946943459 | 0.898949753322 | 0.426632589707 | 0.426853187397 | 0.618695040653 | 0.0001 | true | true | true | true |
| `80-82` | 73 | 0.783164475733 | 0.900111616737 | 0.420229341989 | 0.416049891947 | 0.612923737144 | 0.0001 | true | true | true | true |
| `84` | 73 | 0.772458721567 | 0.897299253673 | 0.43060562835 | 0.431282047589 | 0.61725546419 | 0.0001 | true | true | true | true |
| `85` | 73 | 0.777165107967 | 0.897919060072 | 0.432494057569 | 0.434228519482 | 0.616657555103 | 0.0001 | true | true | true | true |
| `86` | 73 | 0.769529497857 | 0.897025501947 | 0.427214831752 | 0.422925083601 | 0.617898755536 | 0.0001 | true | true | true | true |
| `87-88` | 73 | 0.783988453371 | 0.900545753288 | 0.443462940946 | 0.443156110428 | 0.611672282443 | 0.0001 | true | true | true | true |
| `90` | 73 | 0.778141859173 | 0.899582460355 | 0.415318345791 | 0.408431070542 | 0.617228905332 | 0.0001 | true | true | true | true |
| `91` | 73 | 0.777287374517 | 0.898135124744 | 0.432362657286 | 0.433539243353 | 0.616548131618 | 0.0001 | true | true | true | true |
| `92` | 73 | 0.777204064536 | 0.896778538053 | 0.431792498431 | 0.425370417031 | 0.61880072316 | 0.0001 | true | true | true | true |
| `93` | 73 | 0.778199692233 | 0.899613017778 | 0.423292401232 | 0.416971145626 | 0.61724446776 | 0.0001 | true | true | true | true |
| `94` | 73 | 0.779214418445 | 0.900338181843 | 0.436340778688 | 0.439488685433 | 0.615436551778 | 0.0001 | true | true | true | true |
| `95` | 73 | 0.777485256335 | 0.898644547663 | 0.419131487401 | 0.412081599492 | 0.617208561009 | 0.0001 | true | true | true | true |
| `96` | 73 | 0.780562073374 | 0.902157694307 | 0.370516056176 | 0.388444673265 | 0.609389025978 | 0.0004 | true | true | true | true |
| `97` | 73 | 0.777025362058 | 0.902828429761 | 0.49636467524 | 0.46458937879 | 0.596138743647 | 0.0001 | true | true | true | true |

##### Cost convention C_tax

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01` | 73 | 0.799684349517 | 0.906115461818 | 0.505925329302 | 0.441670291741 | 0.593198546542 | 0.0001 | true | true | true | true |
| `02` | 73 | 0.779254464811 | 0.903337901953 | 0.479020046157 | 0.440595852246 | 0.60590230598 | 0.0001 | true | true | true | true |
| `03` | 73 | 0.776822691314 | 0.88633559445 | 0.516179282593 | 0.470935776916 | 0.618774522256 | 0.0001 | true | true | true | true |
| `05-07` | 73 | 0.776933449571 | 0.895299007905 | 0.522216226049 | 0.481562523738 | 0.608176507409 | 0.0001 | true | true | true | true |
| `08-09` | 73 | 0.777375900158 | 0.897744950794 | 0.514942275242 | 0.468568358722 | 0.618213420578 | 0.0001 | true | true | true | true |
| `10` | 73 | 0.781763105656 | 0.898741503903 | 0.523069725149 | 0.479643974212 | 0.614707677478 | 0.0001 | true | true | true | true |
| `11-12` | 73 | 0.779234134254 | 0.899598697622 | 0.525522675525 | 0.47668714499 | 0.617806865008 | 0.0001 | true | true | true | true |
| `13` | 73 | 0.777429424262 | 0.897954721204 | 0.51559089269 | 0.469159262344 | 0.618161244935 | 0.0001 | true | true | true | true |
| `14` | 73 | 0.777078828006 | 0.895753031239 | 0.516066330035 | 0.471309787807 | 0.618773110748 | 0.0001 | true | true | true | true |
| `15` | 73 | 0.777077932747 | 0.895777765045 | 0.515208963119 | 0.468678492906 | 0.617833677166 | 0.0001 | true | true | true | true |
| `16` | 73 | 0.779426287686 | 0.899103780648 | 0.51651776852 | 0.470220394927 | 0.618824167951 | 0.0001 | true | true | true | true |
| `17` | 73 | 0.779133605323 | 0.899834809439 | 0.517849016856 | 0.471490055572 | 0.617035623806 | 0.0001 | true | true | true | true |
| `18` | 73 | 0.777559690264 | 0.898251582263 | 0.515335515452 | 0.470991163306 | 0.618824437555 | 0.0001 | true | true | true | true |
| `19` | 73 | 0.778979606752 | 0.913769589216 | 0.521314416004 | 0.506843646882 | 0.56582890355 | 0.0001 | true | true | true | true |
| `20` | 73 | 0.785619384753 | 0.906188329763 | 0.514311911431 | 0.471764367774 | 0.59673425517 | 0.0001 | true | true | true | true |
| `21` | 73 | 0.77808705463 | 0.900365917327 | 0.515587630117 | 0.469493618436 | 0.613275713568 | 0.0002 | true | true | true | true |
| `22` | 73 | 0.779018060209 | 0.899645702312 | 0.514049111444 | 0.467233938252 | 0.617636755976 | 0.0001 | true | true | true | true |
| `23` | 73 | 0.779040670133 | 0.899368868915 | 0.514536530509 | 0.468539309154 | 0.618529863192 | 0.0001 | true | true | true | true |
| `24` | 73 | 0.783805935588 | 0.900498727534 | 0.512742519627 | 0.46448896926 | 0.613945219133 | 0.0001 | true | true | true | true |
| `25` | 73 | 0.779400281756 | 0.898607366069 | 0.515436367947 | 0.469870756441 | 0.618794762129 | 0.0001 | true | true | true | true |
| `26` | 73 | 0.780329898457 | 0.902765630443 | 0.516891588812 | 0.473437461349 | 0.607491619207 | 0.0001 | true | true | true | true |
| `27` | 73 | 0.780879881268 | 0.900634642985 | 0.513033606199 | 0.465057780156 | 0.614427986213 | 0.0001 | true | true | true | true |
| `28` | 73 | 0.783766942209 | 0.899154361842 | 0.514130267614 | 0.467016058616 | 0.616255411319 | 0.0003 | true | true | true | true |
| `29` | 73 | 0.787895703438 | 0.903983523806 | 0.511677732227 | 0.463059962267 | 0.603667289583 | 0.0001 | true | true | true | true |
| `30` | 73 | 0.778756808972 | 0.900325923918 | 0.513250265294 | 0.465480186968 | 0.615021250617 | 0.0002 | true | true | true | true |
| `31` | 73 | 0.778386107676 | 0.899459718739 | 0.517720353703 | 0.473569405454 | 0.618018539986 | 0.0001 | true | true | true | true |
| `32` | 73 | 0.778039178251 | 0.899126101066 | 0.515195313715 | 0.468739312027 | 0.618057747573 | 0.0001 | true | true | true | true |
| `33` | 73 | 0.77952788098 | 0.899136826146 | 0.517031975843 | 0.470266861422 | 0.618739020969 | 0.0001 | true | true | true | true |
| `35` | 73 | 0.794365752918 | 0.899979024534 | 0.512826175411 | 0.464650921269 | 0.612959170379 | 0.0002 | true | true | true | true |
| `36` | 73 | 0.777235247477 | 0.897271206101 | 0.534066485949 | 0.483379842541 | 0.617084513083 | 0.0001 | true | true | true | true |
| `37-39` | 73 | 0.779331558674 | 0.899319980037 | 0.516580813525 | 0.470035638314 | 0.618553628778 | 0.0001 | true | true | true | true |
| `41` | 73 | 0.77588057271 | 0.897654320913 | 0.520787428866 | 0.471205628272 | 0.618808568006 | 0.0001 | true | true | true | true |
| `42` | 73 | 0.779518485474 | 0.899044942141 | 0.517687320437 | 0.475574841137 | 0.618487401402 | 0.0001 | true | true | true | true |
| `43` | 73 | 0.767916384008 | 0.896894508863 | 0.517235857279 | 0.47155429773 | 0.617796443818 | 0.0001 | true | true | true | true |
| `45` | 73 | 0.779796190982 | 0.899092688158 | 0.517844812526 | 0.473110211387 | 0.617650377023 | 0.0001 | true | true | true | true |
| `46` | 73 | 0.764510924402 | 0.896571765835 | 0.521705741585 | 0.471652103338 | 0.61879457142 | 0.0001 | true | true | true | true |
| `47` | 73 | 0.781361902092 | 0.897844223759 | 0.518385440758 | 0.471700585251 | 0.614224786283 | 0.0001 | true | true | true | true |
| `49` | 73 | 0.777978780753 | 0.89816979135 | 0.516990114062 | 0.470664985109 | 0.61760025703 | 0.0001 | true | true | true | true |
| `50` | 73 | 0.776839558505 | 0.888207465237 | 0.517602995183 | 0.470217484295 | 0.618824484536 | 0.0001 | true | true | true | true |
| `51` | 73 | 0.778357082149 | 0.900409278223 | 0.511186212716 | 0.46117708983 | 0.613975200401 | 0.0002 | true | true | true | true |
| `52` | 73 | 0.779817174338 | 0.899009940647 | 0.516399367139 | 0.469929250262 | 0.618587851069 | 0.0001 | true | true | true | true |
| `53` | 73 | 0.778495637508 | 0.899692560251 | 0.518353860688 | 0.473974811932 | 0.617375530598 | 0.0001 | true | true | true | true |
| `55-56` | 73 | 0.769126497536 | 0.896824881105 | 0.508664680287 | 0.458105392157 | 0.615943778609 | 0.0001 | true | true | true | true |
| `58` | 73 | 0.778293137416 | 0.899168821391 | 0.51695848537 | 0.470150604604 | 0.618789167393 | 0.0001 | true | true | true | true |
| `59` | 73 | 0.777499844428 | 0.898106110146 | 0.516985413563 | 0.470171448247 | 0.618815605649 | 0.0001 | true | true | true | true |
| `60` | 73 | 0.777381230574 | 0.897716345483 | 0.514107644942 | 0.46808627039 | 0.618497281964 | 0.0001 | true | true | true | true |
| `61` | 73 | 0.779171853546 | 0.900324933183 | 0.513904350493 | 0.466604905979 | 0.615379091499 | 0.0002 | true | true | true | true |
| `62-63` | 73 | 0.775868118416 | 0.89768896566 | 0.516404622619 | 0.470440721573 | 0.618798224961 | 0.0001 | true | true | true | true |
| `64` | 73 | 0.779637073461 | 0.898633649488 | 0.514453996098 | 0.468723145793 | 0.618635276685 | 0.0001 | true | true | true | true |
| `65` | 73 | 0.779254922045 | 0.899212610444 | 0.517431981477 | 0.470285692564 | 0.618817994359 | 0.0001 | true | true | true | true |
| `66` | 73 | 0.779034935443 | 0.900131677976 | 0.517697782611 | 0.471537699062 | 0.616118005993 | 0.0001 | true | true | true | true |
| `68` | 73 | 0.830017237244 | 0.8988154061 | 0.553012297228 | 0.504361487048 | 0.6127082768 | 0.0001 | false | true | false | true |
| `69` | 73 | 0.779717186746 | 0.899565776858 | 0.512759048766 | 0.458150954479 | 0.617203437198 | 0.0001 | true | true | true | true |
| `70` | 73 | 0.78019988465 | 0.898873809771 | 0.522332430228 | 0.481203707698 | 0.616416475826 | 0.0001 | true | true | true | true |
| `71` | 73 | 0.779413338504 | 0.898752764014 | 0.516879862706 | 0.467987155575 | 0.61821779051 | 0.0001 | true | true | true | true |
| `72` | 73 | 0.779808435979 | 0.898812970035 | 0.52375066947 | 0.473604236911 | 0.618605938564 | 0.0001 | true | true | true | true |
| `73` | 73 | 0.779448736265 | 0.899460694482 | 0.516163174954 | 0.467342690024 | 0.617806010906 | 0.0001 | true | true | true | true |
| `74-75` | 73 | 0.7789601819 | 0.90189143222 | 0.478333170063 | 0.440085314256 | 0.610495078472 | 0.0003 | true | true | true | true |
| `77` | 73 | 0.781584651921 | 0.903358458845 | 0.505087821496 | 0.435287674842 | 0.605783556904 | 0.0001 | true | true | true | true |
| `78` | 73 | 0.782228567634 | 0.901241620837 | 0.529644007496 | 0.484789307261 | 0.61109386397 | 0.0001 | true | true | true | true |
| `79` | 73 | 0.777946943459 | 0.898949753322 | 0.516503526487 | 0.473041385914 | 0.618695040653 | 0.0001 | true | true | true | true |
| `80-82` | 73 | 0.783164475733 | 0.900111616737 | 0.513551553064 | 0.465301680683 | 0.612923737144 | 0.0001 | true | true | true | true |
| `84` | 73 | 0.772458721567 | 0.897299253673 | 0.520063160328 | 0.477876275506 | 0.61725546419 | 0.0001 | true | true | true | true |
| `85` | 73 | 0.777165107967 | 0.897919060072 | 0.522206310568 | 0.481481748935 | 0.616657555103 | 0.0001 | true | true | true | true |
| `86` | 73 | 0.769529497857 | 0.897025501947 | 0.51660967586 | 0.469267380582 | 0.617898755536 | 0.0001 | true | true | true | true |
| `87-88` | 73 | 0.783988453371 | 0.900545753288 | 0.529286843108 | 0.485250217599 | 0.611672282443 | 0.0001 | true | true | true | true |
| `90` | 73 | 0.778141859173 | 0.899582460355 | 0.513512646542 | 0.455987507993 | 0.617228905332 | 0.0001 | true | true | true | true |
| `91` | 73 | 0.777287374517 | 0.898135124744 | 0.521618231971 | 0.479902653875 | 0.616548131618 | 0.0001 | true | true | true | true |
| `92` | 73 | 0.777204064536 | 0.896778538053 | 0.520333700771 | 0.471170266176 | 0.61880072316 | 0.0001 | true | true | true | true |
| `93` | 73 | 0.778199692233 | 0.899613017778 | 0.514279418208 | 0.463732324144 | 0.61724446776 | 0.0001 | true | true | true | true |
| `94` | 73 | 0.779214418445 | 0.900338181843 | 0.526157226872 | 0.487316653059 | 0.615436551778 | 0.0001 | true | true | true | true |
| `95` | 73 | 0.777485256335 | 0.898644547663 | 0.513061040245 | 0.460033886258 | 0.617208561009 | 0.0001 | true | true | true | true |
| `96` | 73 | 0.780562073374 | 0.902157694307 | 0.47830781034 | 0.440282460482 | 0.609389025978 | 0.0002 | true | true | true | true |
| `97` | 73 | 0.777025362058 | 0.902828429761 | 0.579652726282 | 0.509552773015 | 0.596138743647 | 0.0001 | true | true | true | true |

##### Cost convention C_imp

| omitted | n | raw_level | raw_log | adj_level | adj_log | D | p_A | surv_level | surv_log | raw_survives_A | p_A<=0.05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01` | 73 | 0.799684349517 | 0.906115461818 | 0.059323834579 | 0.093243607947 | 0.593198546542 | 0.2222 | true | true | true | false |
| `02` | 73 | 0.779254464811 | 0.903337901953 | -0.0140552128949 | 0.038798463759 | 0.60590230598 | 0.3778 | true | true | true | false |
| `03` | 73 | 0.776822691314 | 0.88633559445 | -0.0546930045926 | 0.00496281662142 | 0.618774522256 | 0.4852 | true | true | true | false |
| `05-07` | 73 | 0.776933449571 | 0.895299007905 | -0.0435803127989 | 0.0180186627927 | 0.608176507409 | 0.4395 | true | true | true | false |
| `08-09` | 73 | 0.777375900158 | 0.897744950794 | -0.0541412295927 | 0.00419214264096 | 0.618213420578 | 0.4819 | true | true | true | false |
| `10` | 73 | 0.781763105656 | 0.898741503903 | -0.0494303492887 | 0.00779038480309 | 0.614707677478 | 0.4785 | true | true | true | false |
| `11-12` | 73 | 0.779234134254 | 0.899598697622 | -0.0518128643573 | 0.00588263987362 | 0.617806865008 | 0.4758 | true | true | true | false |
| `13` | 73 | 0.777429424262 | 0.897954721204 | -0.0539648919516 | 0.00431159310163 | 0.618161244935 | 0.4813 | true | true | true | false |
| `14` | 73 | 0.777078828006 | 0.895753031239 | -0.0575141100179 | 0.00386185941638 | 0.618773110748 | 0.4877 | true | true | true | false |
| `15` | 73 | 0.777077932747 | 0.895777765045 | -0.0562112404308 | 0.00252862015092 | 0.617833677166 | 0.4923 | true | true | true | false |
| `16` | 73 | 0.779426287686 | 0.899103780648 | -0.0519829315775 | 0.00470467222475 | 0.618824167951 | 0.4814 | true | true | true | false |
| `17` | 73 | 0.779133605323 | 0.899834809439 | -0.0490181992899 | 0.00831210557177 | 0.617035623806 | 0.4712 | true | true | true | false |
| `18` | 73 | 0.777559690264 | 0.898251582263 | -0.0581109826516 | 0.00280988631877 | 0.618824437555 | 0.4911 | true | true | true | false |
| `19` | 73 | 0.778979606752 | 0.913769589216 | -0.0447755737063 | 0.0280360700837 | 0.56582890355 | 0.4075 | true | true | true | false |
| `20` | 73 | 0.785619384753 | 0.906188329763 | -0.0563146298348 | 0.00170247141594 | 0.59673425517 | 0.4985 | true | true | true | false |
| `21` | 73 | 0.77808705463 | 0.900365917327 | -0.0512685301588 | 0.00761144444045 | 0.613275713568 | 0.4785 | true | true | true | false |
| `22` | 73 | 0.779018060209 | 0.899645702312 | -0.0552694011979 | 0.00326283593649 | 0.617636755976 | 0.4823 | true | true | true | false |
| `23` | 73 | 0.779040670133 | 0.899368868915 | -0.0551455116262 | 0.00362439450095 | 0.618529863192 | 0.4831 | true | true | true | false |
| `24` | 73 | 0.783805935588 | 0.900498727534 | -0.0576332616329 | 0.000458308965187 | 0.613945219133 | 0.5047 | true | true | true | false |
| `25` | 73 | 0.779400281756 | 0.898607366069 | -0.0540649595279 | 0.00449019358743 | 0.618794762129 | 0.4876 | true | true | true | false |
| `26` | 73 | 0.780329898457 | 0.902765630443 | -0.0503578348151 | 0.00984862925008 | 0.607491619207 | 0.4634 | true | true | true | false |
| `27` | 73 | 0.780879881268 | 0.900634642985 | -0.058483068138 | -0.000452075954384 | 0.614427986213 | 0.5028 | true | true | true | false |
| `28` | 73 | 0.783766942209 | 0.899154361842 | -0.0547408663059 | 0.00367209159818 | 0.616255411319 | 0.4913 | true | true | true | false |
| `29` | 73 | 0.787895703438 | 0.903983523806 | -0.0617180513735 | -0.00669952113381 | 0.603667289583 | 0.5227 | true | true | true | false |
| `30` | 73 | 0.778756808972 | 0.900325923918 | -0.0568878635031 | 0.00141301619046 | 0.615021250617 | 0.4879 | true | true | true | false |
| `31` | 73 | 0.778386107676 | 0.899459718739 | -0.0519448606681 | 0.00679408050081 | 0.618018539986 | 0.472 | true | true | true | false |
| `32` | 73 | 0.778039178251 | 0.899126101066 | -0.0547170156269 | 0.00375975044636 | 0.618057747573 | 0.4848 | true | true | true | false |
| `33` | 73 | 0.77952788098 | 0.899136826146 | -0.0509399260005 | 0.00526373839427 | 0.618739020969 | 0.4786 | true | true | true | false |
| `35` | 73 | 0.794365752918 | 0.899979024534 | -0.0579394269304 | -1.79320780495e-05 | 0.612959170379 | 0.5036 | true | true | true | false |
| `36` | 73 | 0.777235247477 | 0.897271206101 | -0.0386562585559 | 0.0116899275224 | 0.617084513083 | 0.4651 | true | true | true | false |
| `37-39` | 73 | 0.779331558674 | 0.899319980037 | -0.0505776082754 | 0.00588709796546 | 0.618553628778 | 0.4683 | true | true | true | false |
| `41` | 73 | 0.77588057271 | 0.897654320913 | -0.0520096615756 | 0.000824215589265 | 0.618808568006 | 0.4943 | true | true | true | false |
| `42` | 73 | 0.779518485474 | 0.899044942141 | -0.0549721963242 | 0.00630716526742 | 0.618487401402 | 0.4756 | true | true | true | false |
| `43` | 73 | 0.767916384008 | 0.896894508863 | -0.0521319748256 | 0.00532007230469 | 0.617796443818 | 0.4802 | true | true | true | false |
| `45` | 73 | 0.779796190982 | 0.899092688158 | -0.0514483422185 | 0.0068656827804 | 0.617650377023 | 0.4743 | true | true | true | false |
| `46` | 73 | 0.764510924402 | 0.896571765835 | -0.0512035979423 | 0.00183882150247 | 0.61879457142 | 0.4972 | true | true | true | false |
| `47` | 73 | 0.781361902092 | 0.897844223759 | -0.0532592579093 | 0.00377712430491 | 0.614224786283 | 0.4821 | true | true | true | false |
| `49` | 73 | 0.777978780753 | 0.89816979135 | -0.0544574897571 | 0.00171401763506 | 0.61760025703 | 0.4861 | true | true | true | false |
| `50` | 73 | 0.776839558505 | 0.888207465237 | -0.0514488970122 | 0.00398577125527 | 0.618824484536 | 0.4778 | true | true | true | false |
| `51` | 73 | 0.778357082149 | 0.900409278223 | -0.0633905698062 | -0.00650021624632 | 0.613975200401 | 0.5184 | true | true | true | false |
| `52` | 73 | 0.779817174338 | 0.899009940647 | -0.0503759882799 | 0.00585371582559 | 0.618587851069 | 0.4782 | true | true | true | false |
| `53` | 73 | 0.778495637508 | 0.899692560251 | -0.0526133752007 | 0.00435665625676 | 0.617375530598 | 0.4826 | true | true | true | false |
| `55-56` | 73 | 0.769126497536 | 0.896824881105 | -0.0792079797234 | -0.0177898487373 | 0.615943778609 | 0.5588 | true | true | true | false |
| `58` | 73 | 0.778293137416 | 0.899168821391 | -0.0522916669267 | 0.00460091809527 | 0.618789167393 | 0.4822 | true | true | true | false |
| `59` | 73 | 0.777499844428 | 0.898106110146 | -0.0538297172564 | 0.00486669090824 | 0.618815605649 | 0.4826 | true | true | true | false |
| `60` | 73 | 0.777381230574 | 0.897716345483 | -0.0569269915773 | 0.00237619733003 | 0.618497281964 | 0.4903 | true | true | true | false |
| `61` | 73 | 0.779171853546 | 0.900324933183 | -0.0547755719999 | 0.00365354610693 | 0.615379091499 | 0.4882 | true | true | true | false |
| `62-63` | 73 | 0.775868118416 | 0.89768896566 | -0.0536563356868 | 0.00499719932776 | 0.618798224961 | 0.4874 | true | true | true | false |
| `64` | 73 | 0.779637073461 | 0.898633649488 | -0.051625261179 | 0.00541924537656 | 0.618635276685 | 0.4809 | true | true | true | false |
| `65` | 73 | 0.779254922045 | 0.899212610444 | -0.0510213673242 | 0.00365356400248 | 0.618817994359 | 0.4915 | true | true | true | false |
| `66` | 73 | 0.779034935443 | 0.900131677976 | -0.0471787157622 | 0.0148111348276 | 0.616118005993 | 0.4475 | true | true | true | false |
| `68` | 73 | 0.830017237244 | 0.8988154061 | -0.0214790436975 | 0.0321165835657 | 0.6127082768 | 0.3902 | true | true | true | false |
| `69` | 73 | 0.779717186746 | 0.899565776858 | -0.0822007414607 | -0.0211768965231 | 0.617203437198 | 0.5741 | true | true | true | false |
| `70` | 73 | 0.78019988465 | 0.898873809771 | -0.0639616636297 | 0.0100605881664 | 0.616416475826 | 0.4652 | true | true | true | false |
| `71` | 73 | 0.779413338504 | 0.898752764014 | -0.0538041624865 | 0.00205875121414 | 0.61821779051 | 0.497 | true | true | true | false |
| `72` | 73 | 0.779808435979 | 0.898812970035 | -0.0487363135658 | 0.00379106315746 | 0.618605938564 | 0.4846 | true | true | true | false |
| `73` | 73 | 0.779448736265 | 0.899460694482 | -0.0541856935649 | 0.0019275603147 | 0.617806010906 | 0.4975 | true | true | true | false |
| `74-75` | 73 | 0.7789601819 | 0.90189143222 | -0.0644358398853 | -0.00398450864451 | 0.610495078472 | 0.5142 | true | true | true | false |
| `77` | 73 | 0.781584651921 | 0.903358458845 | -0.0923516322002 | -0.0625493884098 | 0.605783556904 | 0.6918 | true | true | true | false |
| `78` | 73 | 0.782228567634 | 0.901241620837 | -0.0538429429936 | 0.00362123860949 | 0.61109386397 | 0.484 | true | true | true | false |
| `79` | 73 | 0.777946943459 | 0.898949753322 | -0.0558947524272 | 0.00506656715938 | 0.618695040653 | 0.4845 | true | true | true | false |
| `80-82` | 73 | 0.783164475733 | 0.900111616737 | -0.0716213043313 | -0.010185606724 | 0.612923737144 | 0.533 | true | true | true | false |
| `84` | 73 | 0.772458721567 | 0.897299253673 | -0.0507078136782 | 0.00785093477083 | 0.61725546419 | 0.4733 | true | true | true | false |
| `85` | 73 | 0.777165107967 | 0.897919060072 | -0.0487853457121 | 0.0114339698699 | 0.616657555103 | 0.4575 | true | true | true | false |
| `86` | 73 | 0.769529497857 | 0.897025501947 | -0.053005503003 | 0.00364958699523 | 0.617898755536 | 0.4847 | true | true | true | false |
| `87-88` | 73 | 0.783988453371 | 0.900545753288 | -0.037468922397 | 0.01969845692 | 0.611672282443 | 0.4335 | true | true | true | false |
| `90` | 73 | 0.778141859173 | 0.899582460355 | -0.0571481208172 | -0.0011143894858 | 0.617228905332 | 0.495 | true | true | true | false |
| `91` | 73 | 0.777287374517 | 0.898135124744 | -0.0488304743338 | 0.010544612655 | 0.616548131618 | 0.4613 | true | true | true | false |
| `92` | 73 | 0.777204064536 | 0.896778538053 | -0.0519369609435 | 0.000756211376032 | 0.61880072316 | 0.5002 | true | true | true | false |
| `93` | 73 | 0.778199692233 | 0.899613017778 | -0.0667907203368 | -0.00993796888111 | 0.61724446776 | 0.5387 | true | true | true | false |
| `94` | 73 | 0.779214418445 | 0.900338181843 | -0.0460474710125 | 0.0134073640347 | 0.615436551778 | 0.4548 | true | true | true | false |
| `95` | 73 | 0.777485256335 | 0.898644547663 | -0.0728051228881 | -0.0145773230785 | 0.617208561009 | 0.5489 | true | true | true | false |
| `96` | 73 | 0.780562073374 | 0.902157694307 | -0.0689654271445 | -0.00646718425921 | 0.609389025978 | 0.5215 | true | true | true | false |
| `97` | 73 | 0.777025362058 | 0.902828429761 | -0.023511340196 | 0.0221476721582 | 0.596138743647 | 0.4286 | true | true | true | false |

#### Per-omission control B summary

| omitted | D_obs_G | p_wsp_G | p_unres_G | p_wsp_I | p_unres_I | p_wsp_IplusAT | p_unres_IplusAT | p_B<=0.05 | trigger |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01` | 0.593198546542 | 0.6445 | 0.7865 | 0.0947 | 0.0816 | 0.8174 | 0.9127 | false | false |
| `02` | 0.60590230598 | 0.7837 | 0.8854 | 0.1467 | 0.1675 | 0.8994 | 0.9612 | false | false |
| `03` | 0.618774522256 | 0.8525 | 0.9266 | 0.9721 | 0.9265 | 0.9251 | 0.9726 | false | false |
| `05-07` | 0.608176507409 | 0.783 | 0.8832 | 0.0412 | 0.0644 | 0.8907 | 0.9528 | false | false |
| `08-09` | 0.618213420578 | 0.85 | 0.9263 | 0.3759 | 0.5969 | 0.923 | 0.9715 | false | false |
| `10` | 0.614707677478 | 0.8332 | 0.9149 | 0.8193 | 0.7838 | 0.9221 | 0.9715 | false | false |
| `11-12` | 0.617806865008 | 0.8442 | 0.9231 | 0.5187 | 0.568 | 0.9226 | 0.972 | false | false |
| `13` | 0.618161244935 | 0.8653 | 0.9273 | 0.9755 | 0.9766 | 0.9294 | 0.9742 | false | false |
| `14` | 0.618773110748 | 0.8545 | 0.9274 | 0.6735 | 0.6707 | 0.9264 | 0.9732 | false | false |
| `15` | 0.617833677166 | 0.8686 | 0.9272 | 0.8812 | 0.9432 | 0.9294 | 0.973 | false | false |
| `16` | 0.618824167951 | 0.8535 | 0.9273 | 0.5807 | 0.6535 | 0.9266 | 0.9729 | false | false |
| `17` | 0.617035623806 | 0.8392 | 0.9205 | 0.2631 | 0.3496 | 0.9205 | 0.9704 | false | false |
| `18` | 0.618824437555 | 0.8508 | 0.9268 | 0.9454 | 0.9198 | 0.925 | 0.9729 | false | false |
| `19` | 0.56582890355 | 0.3774 | 0.5057 | 0.0361 | 0.0097 | 0.4799 | 0.6138 | false | false |
| `20` | 0.59673425517 | 0.7143 | 0.8161 | 0.1374 | 0.05 | 0.8434 | 0.9157 | false | false |
| `21` | 0.613275713568 | 0.8406 | 0.9087 | 0.6398 | 0.3772 | 0.9229 | 0.9674 | false | false |
| `22` | 0.617636755976 | 0.8485 | 0.9232 | 0.8081 | 0.8328 | 0.926 | 0.9716 | false | false |
| `23` | 0.618529863192 | 0.847 | 0.9252 | 0.785 | 0.7539 | 0.9241 | 0.9725 | false | false |
| `24` | 0.613945219133 | 0.8218 | 0.9115 | 0.1075 | 0.2319 | 0.9111 | 0.9657 | false | false |
| `25` | 0.618794762129 | 0.851 | 0.9266 | 0.9746 | 0.9502 | 0.9256 | 0.9728 | false | false |
| `26` | 0.607491619207 | 0.8295 | 0.8996 | 0.521 | 0.2622 | 0.9204 | 0.9645 | false | false |
| `27` | 0.614427986213 | 0.8499 | 0.9152 | 0.784 | 0.5516 | 0.9249 | 0.9702 | false | false |
| `28` | 0.616255411319 | 0.8418 | 0.9188 | 0.606 | 0.5401 | 0.9226 | 0.9715 | false | false |
| `29` | 0.603667289583 | 0.7968 | 0.8678 | 0.3879 | 0.1524 | 0.9029 | 0.955 | false | false |
| `30` | 0.615021250617 | 0.833 | 0.915 | 0.5294 | 0.4623 | 0.9197 | 0.9692 | false | false |
| `31` | 0.618018539986 | 0.8462 | 0.9235 | 0.5765 | 0.5748 | 0.9238 | 0.9719 | false | false |
| `32` | 0.618057747573 | 0.864 | 0.9247 | 0.9414 | 0.9697 | 0.9302 | 0.9731 | false | false |
| `33` | 0.618739020969 | 0.8547 | 0.9265 | 0.9988 | 0.9996 | 0.9269 | 0.9729 | false | false |
| `35` | 0.612959170379 | 0.8419 | 0.9256 | 0.0298 | 0.0179 | 0.8451 | 0.9311 | false | false |
| `36` | 0.617084513083 | 0.8384 | 0.9195 | 0.2963 | 0.3776 | 0.9203 | 0.9706 | false | false |
| `37-39` | 0.618553628778 | 0.8574 | 0.9317 | 0.2678 | 0.5161 | 0.9262 | 0.9739 | false | false |
| `41` | 0.618808568006 | 0.8544 | 0.9283 | 0.1955 | 0.4594 | 0.9254 | 0.973 | false | false |
| `42` | 0.618487401402 | 0.8586 | 0.9304 | 0.7593 | 0.7175 | 0.9278 | 0.9741 | false | false |
| `43` | 0.617796443818 | 0.8451 | 0.9217 | 0.427 | 0.6019 | 0.9228 | 0.9714 | false | false |
| `45` | 0.617650377023 | 0.8459 | 0.9226 | 0.402 | 0.4895 | 0.9221 | 0.9717 | false | false |
| `46` | 0.61879457142 | 0.8555 | 0.9251 | 0.8811 | 0.8744 | 0.9275 | 0.9733 | false | false |
| `47` | 0.614224786283 | 0.8259 | 0.9087 | 0.215 | 0.2105 | 0.9145 | 0.9655 | false | false |
| `49` | 0.61760025703 | 0.8411 | 0.9207 | 0.4288 | 0.4905 | 0.9214 | 0.971 | false | false |
| `50` | 0.618824484536 | 0.8531 | 0.9258 | 0.8726 | 0.7932 | 0.926 | 0.9736 | false | false |
| `51` | 0.613975200401 | 0.8221 | 0.9085 | 0.1381 | 0.2891 | 0.9153 | 0.9672 | false | false |
| `52` | 0.618587851069 | 0.8525 | 0.9262 | 0.8889 | 0.886 | 0.9252 | 0.9735 | false | false |
| `53` | 0.617375530598 | 0.8544 | 0.9267 | 0.4993 | 0.6318 | 0.9271 | 0.9729 | false | false |
| `55-56` | 0.615943778609 | 0.8385 | 0.9161 | 0.329 | 0.2803 | 0.9192 | 0.969 | false | false |
| `58` | 0.618789167393 | 0.8516 | 0.9263 | 0.9255 | 0.8631 | 0.9255 | 0.9733 | false | false |
| `59` | 0.618815605649 | 0.8603 | 0.9283 | 0.7223 | 0.8132 | 0.9288 | 0.9741 | false | false |
| `60` | 0.618497281964 | 0.8482 | 0.9247 | 0.7239 | 0.732 | 0.9246 | 0.973 | false | false |
| `61` | 0.615379091499 | 0.8325 | 0.9159 | 0.1811 | 0.313 | 0.9182 | 0.97 | false | false |
| `62-63` | 0.618798224961 | 0.8605 | 0.9314 | 0.7574 | 0.8225 | 0.9281 | 0.9738 | false | false |
| `64` | 0.618635276685 | 0.8506 | 0.9241 | 0.6503 | 0.7227 | 0.9247 | 0.973 | false | false |
| `65` | 0.618817994359 | 0.8531 | 0.9262 | 0.6567 | 0.6833 | 0.9255 | 0.9726 | false | false |
| `66` | 0.616118005993 | 0.8478 | 0.9257 | 0.5504 | 0.6352 | 0.9265 | 0.9726 | false | false |
| `68` | 0.6127082768 | 0.8177 | 0.9012 | 0.0998 | 0.1042 | 0.9081 | 0.9623 | false | false |
| `69` | 0.617203437198 | 0.8471 | 0.9229 | 0.4873 | 0.4328 | 0.9235 | 0.9702 | false | false |
| `70` | 0.616416475826 | 0.8393 | 0.9176 | 0.2927 | 0.5143 | 0.9197 | 0.9699 | false | false |
| `71` | 0.61821779051 | 0.8505 | 0.9274 | 0.6186 | 0.6473 | 0.9245 | 0.9731 | false | false |
| `72` | 0.618605938564 | 0.873 | 0.9323 | 0.8256 | 0.8482 | 0.9302 | 0.9754 | false | false |
| `73` | 0.617806010906 | 0.8457 | 0.923 | 0.7205 | 0.7069 | 0.9237 | 0.9713 | false | false |
| `74-75` | 0.610495078472 | 0.7978 | 0.8951 | 0.0514 | 0.189 | 0.9021 | 0.9607 | false | false |
| `77` | 0.605783556904 | 0.8093 | 0.8829 | 0.3073 | 0.1319 | 0.9075 | 0.9573 | false | false |
| `78` | 0.61109386397 | 0.8719 | 0.924 | 0.2569 | 0.1211 | 0.93 | 0.9674 | false | false |
| `79` | 0.618695040653 | 0.8503 | 0.924 | 0.8391 | 0.7726 | 0.9243 | 0.9723 | false | false |
| `80-82` | 0.612923737144 | 0.8228 | 0.909 | 0.1504 | 0.208 | 0.9131 | 0.9645 | false | false |
| `84` | 0.61725546419 | 0.8465 | 0.9229 | 0.3874 | 0.3676 | 0.9224 | 0.9707 | false | false |
| `85` | 0.616657555103 | 0.8661 | 0.9277 | 0.4719 | 0.2421 | 0.9269 | 0.9723 | false | false |
| `86` | 0.617898755536 | 0.8642 | 0.9269 | 0.7296 | 0.4125 | 0.9282 | 0.972 | false | false |
| `87-88` | 0.611672282443 | 0.8267 | 0.901 | 0.35 | 0.1405 | 0.9134 | 0.9612 | false | false |
| `90` | 0.617228905332 | 0.8666 | 0.9292 | 0.5568 | 0.3087 | 0.9306 | 0.9718 | false | false |
| `91` | 0.616548131618 | 0.8363 | 0.9184 | 0.3445 | 0.4478 | 0.9189 | 0.9703 | false | false |
| `92` | 0.61880072316 | 0.8539 | 0.9262 | 0.9201 | 0.897 | 0.926 | 0.9728 | false | false |
| `93` | 0.61724446776 | 0.8447 | 0.9211 | 0.3991 | 0.3909 | 0.9226 | 0.97 | false | false |
| `94` | 0.615436551778 | 0.8361 | 0.9137 | 0.2754 | 0.2594 | 0.9179 | 0.9672 | false | false |
| `95` | 0.617208561009 | 0.8648 | 0.9255 | 0.5918 | 0.3279 | 0.9268 | 0.9707 | false | false |
| `96` | 0.609389025978 | 0.8175 | 0.8915 | 0.2053 | 0.0912 | 0.9052 | 0.9566 | false | false |
| `97` | 0.596138743647 | 0.8564 | 0.8927 | 0.079 | 0.0354 | 0.9313 | 0.9533 | false | false |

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

