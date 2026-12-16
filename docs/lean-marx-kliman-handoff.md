# Kliman’s objection to price–labour correlations

**Research handoff for [GavinMendelGleason/lean-marx](https://github.com/GavinMendelGleason/lean-marx) · 16 December 2026**

## Start here

**First deliverable.** Prove in Lean that a fully connected, productive economy with an invertible input matrix can have arbitrarily small relative price–labour deviations, equal aggregate prices and values, positive profits in every industry, and exactly zero correlation after division by costs. Pair that construction with a sharp bound on when zero correlation is impossible.

**Second deliverable.** Measure how much apparent agreement survives two separate tests on the Austrian data. The first breaks the pairing of sectors after controlling for cost. The second keeps the production network fixed and changes the direct resource vector. They answer different questions.

**Research boundary.** Kliman already recognises that small deviations can coexist with weak adjusted correlations. The counterexample isolates the limits of an inference from correlation to proximity. It leaves his central empirical challenge intact. Why should labour do any better than an alternative with comparable dispersion? A proof of compatibility cannot establish causal determination, predictive power or the empirical validity of a particular valuation convention.

**Status.** The arguments below are mathematical proposals for formalisation. Nine rational instances of the productive family were checked independently during preparation. At the time of writing the Lean proofs and Austrian tests proposed here remained to be implemented; they are now in `LeanMarx/Production/Kliman/` and `experiments/kliman/`, where the tests run as standalone scripts rather than through `unittest discover`. No claim of priority is made.

## 1. Repository and interfaces

Reviewed [main at eff858a](https://github.com/GavinMendelGleason/lean-marx/tree/eff858a317b9e2d7e5cfc5ad364e0cff0fc24ddd). The Austrian implementation was on [PR 22 at 454984c](https://github.com/GavinMendelGleason/lean-marx/tree/454984ce37381ad1b5e5f32c6abf74fa51e134c0) at review time. Check its merge status before importing its data loader. The proofs can proceed on main independently.

- Read [AGENTS.md](https://github.com/GavinMendelGleason/lean-marx/blob/eff858a/AGENTS.md), [Basic.lean](https://github.com/GavinMendelGleason/lean-marx/blob/eff858a/LeanMarx/Basic.lean) and [Production/Leontief.lean](https://github.com/GavinMendelGleason/lean-marx/blob/eff858a/LeanMarx/Production/Leontief.lean). Reuse `LeanMarx.Leontief.IsNonnegativeInverse` with the **transposed** net operator. A `ProductionTable` with make matrix $I$ is the bridge to general production.
- [Observable.lean](https://github.com/GavinMendelGleason/lean-marx/blob/eff858a/LeanMarx/Production/Observable.lean) identifies the downward closure recovered from all nonnegative demand support observations under explicit hypotheses. This work asks what less informative summary statistics preserve. Keep the two observation schemes separate.
- Suggested additions under `LeanMarx/Production/Kliman/` and `experiments/kliman/`. Use the existing pins, root imports and audit conventions. All declaration names below are proposed.

### Notation and units

All vectors are columns over a finite nonempty index type. For proofs involving arbitrary empirical correlations use at least two observations and explicit positive centred sums of squares.

| Object | Type | Meaning |
|---|---|---|
| $A$ | $n\times n$ nonnegative matrix | Row $i$ supplies column $j$. Inputs per unit of gross output |
| $L,\ G$ | $n\times n$ matrices | $L=(I-A)^{-1}$ and $G=L^\top$. Quantities propagate through $L$, unit requirements through $G$ |
| $\ell,\ v$ | $n$-vectors | Direct and embodied hours per unit, $v=G\ell$ |
| $q,p,c$ | Positive $n$-vectors | Gross quantities, unit selling prices and unit money costs |
| $\alpha,w$ | Positive scalars | Monetary units per embodied hour and the money wage per direct hour |
| $P,V,C$ | Positive $n$-vectors | Sector totals $q\odot p,\ \alpha q\odot v,\ q\odot c$ in the same currency |
| $\pi,s$ | $n$-vectors | $P-C$ and $V-C$. Call the latter a value residual unless the economic definition of surplus value has been established |

Fix $\alpha$ in advance or document how it was fitted. A change of global scale shifts log ratios by a constant and leaves their dispersion unchanged. Aggregate equality and pointwise relative error do depend on scale. In the example $q=\mathbf1$ and $\alpha=1$.

## 2. First proof package — what the statistic measures

### K1. A common multiplier can create correlation

Let $Q,X,Y$ be mutually independent, strictly positive variables with finite second moments. Interpret $Q$ as scale and $X,Y$ as per-scale quantities. For the Lean core use a finite product sample space or assume the exact moment factorisations and derive them separately for the product example.

$$
\operatorname{Cov}(QX,QY)=\operatorname{Var}(Q)\,\mathbb E[X]\,\mathbb E[Y].
$$

Expand $\mathbb E[Q^2XY]-\mathbb E[QX]\mathbb E[QY]$. With $a=\mathrm{CV}(Q)^2$, $b=\mathrm{CV}(X)^2$, $c=\mathrm{CV}(Y)^2$, the two normalised variances are $a+b+ab$ and $a+c+ac$. Where both are positive,

$$
\rho(QX,QY)=\frac{a}{\sqrt{(a+b+ab)(a+c+ac)}}
\le \frac{1}{\sqrt{(1+b)(1+c)}}.
$$

The upper bound is approached as $a$ increases without bound. Example checks with $a=1$ and $b=c=0.01$ give $1/1.02$. If $Q$ is constant and $X,Y$ have positive variance the induced correlation vanishes. Pairwise independence alone does not supply all the required moments.

**Separate additive lemma.** For $P=C+\pi$ and $V=C+s$,

$$
\operatorname{Cov}(P,V)=\operatorname{Var}(C)
+\operatorname{Cov}(C,s)+\operatorname{Cov}(C,\pi)+\operatorname{Cov}(\pi,s).
$$

Record all four terms. The common component is an accounting observation. Treating the last three terms as zero is an additional assumption. Neither lemma establishes that observed Austrian industry size is independent of intensities. Physical units across unlike goods are arbitrary, so an empirical estimate of the multiplier bound requires a defensible scale convention.

### K2. Cost division, closeness and correlation

For positive totals define componentwise

$$
x=\log(V/C),\qquad y=\log(P/C),\qquad e=\log(P/V).
$$

Then $y=x+e$. The same $e$ survives multiplication or division of $P,V$ by **any common positive sector-specific vector**. In particular $q$ cancels. Define $D(P,V)=\operatorname{sd}(e)$ and separately report $\max_i|P_i/V_i-1|$. Zero $D$ means proportionality. Equality needs a scale convention.

Use $z^\circ=z-\bar z\mathbf1$, $S(z)=\sum_i(z_i^\circ)^2$ and $B(x,y)=\sum_i x_i^\circ y_i^\circ$. Define correlation only for $S(x)S(y)>0$. Lean's total division must never turn constant data into a reported zero correlation.

**Sharp theorem.** When $S(e)<S(x)$, $S(y)>0$ and

$$
\rho(x,y)\ge\sqrt{1-S(e)/S(x)}>0.
$$

The proof needs no stochastic hypothesis. Use the following polynomial identities before introducing square roots.

$$
2B(x,y)=S(x)+S(y)-S(e),
$$

$$
B(x,y)^2-S(y)\big(S(x)-S(e)\big)=\big(S(y)-B(x,y)\big)^2.
$$

The first gives the sign and rules out constant $y$. The second proves the squared bound. Equality holds when $B(y,e)=0$. To attain every ratio $0<t<1$, take orthogonal centred unit vectors $u,z$ in dimension at least three. Set $y=\sqrt{1-t^2}\,u$, $e=t z$ and $x=y-e$. Exponentiation gives positive data. At $S(e)=S(x)>0$ and nonconstant $y$, correlation is still positive but its infimum is zero. **Exactly zero** correlation with both series varying requires $S(e)=S(x)+S(y)>S(x)$.

The same algebra applies to the levels $V/C,P/C$ with error $(P-V)/C$. Never mix the level and log errors. Dividing by costs and partialling out log costs by regression are distinct operations. A partial-correlation theorem would apply the linear residual projection to both log vectors first, with new nondegeneracy checks.

## 3. First concrete milestone — an exact four-industry family

### K3. Construct the observations

Use $a=6/5$, $0<t<1/10$, $C=(100,100,1000,1000)^\top$ and

$$
V=C\odot(a+t,a-t,a+t,a-t)^\top,\qquad
P=C\odot(a+t,a-t,a-t,a+t)^\top.
$$

At $t=1/100$ the exact regression fixture is

| Industry | $C$ | $V$ | $P$ | $V/C$ | $P/C$ |
|---|---:|---:|---:|---:|---:|
| A | 100 | 121 | 121 | 1.21 | 1.21 |
| B | 100 | 119 | 119 | 1.19 | 1.19 |
| C | 1,000 | 1,210 | 1,190 | 1.21 | 1.19 |
| D | 1,000 | 1,190 | 1,210 | 1.19 | 1.21 |

Each of $P,V$ sums to 2,640. Both exceed cost componentwise. The centred sign patterns $(+,-,+,-)$ and $(+,-,-,+)$ are orthogonal. Their entries have magnitude $t$ in levels and $\tfrac12\log((a+t)/(a-t))$ in logs, so adjusted correlation is exactly zero in both representations. Yet

$$
\max_i |P_i/V_i-1|=\frac{2t}{a-t}.
$$

For any $\delta>0$ take $t=\min(1/20,\delta/4)$. This gives a strict bound below $\delta$. At $t=0$ the two adjusted series are constant and their correlation is undefined.

**Also prove the raw result.** Put $m=\tfrac12\log 10$ and $h=\tfrac12\log((a+t)/(a-t))$. Centred log cost is orthogonal to both sign patterns. Hence

$$
\rho(\log P,\log V)=\frac{m^2}{m^2+h^2}\longrightarrow 1
\quad\text{as }t\downarrow0.
$$

This one family gives near-perfect raw correlation, uniformly small discrepancies and zero adjusted correlation together. It does not impose a causal direction.

### K4. Realise the observations with productive technology

The original rank-one example extends to **full rank**. Keep the observations above fixed. Let $0\le\eta\le1/4$, $w=1/2$, and define

$$
b=C-\tfrac12 V,\qquad d=P-\tfrac12 V,\qquad
U=\frac{\mathbf1(b-\eta d)^\top}{1320},\qquad A=\eta I+U,
$$

$$
\ell=2\big[(1-\eta)(V-C)+\eta(P-C)\big].
$$

Prove the following in order.

1. $\sum b_i=880$, $\sum d_i=1320$, $b_i>0.35 C_i$ and $0<d_i<0.75 C_i$. Thus $U$ is strictly positive and $\ell>0$.
2. $A\mathbf1=(2/3)\mathbf1$. Gross output $\mathbf1$ leaves net final demand $\mathbf1/3$. Every product is used by every activity.
3. $U^2=(2/3-\eta)U$. Multiply out both inverse identities using this equality. Supply $G$ directly to the existing Lean interface.

$$
L=\frac{I+3U}{1-\eta},\qquad G=L^\top,\qquad
A^{-1}=\frac{I-\tfrac32U}{\eta}\quad(\eta>0).
$$

4. $U^\top V=2(b-\eta d)$ and $A^\top d=b$. Substitute these identities to obtain

$$
(I-A^\top)V=\ell,\qquad G\ell=V,\qquad A^\top P+w\ell=C.
$$

5. $P-C>0$ and $V-C>0$. At $\eta=0$ we also have $A^\top P=A^\top V$ and $V-C=(1-w)\ell$. For $\eta>0$ the difference is $A^\top(P-V)=\eta(P-V)$, so do **not** assume equality of input valuations or interpret the residual as unpaid labour without another argument.

At $t=1/100$ the two endpoint cases give these useful checks. Every row of $1320U$ is the displayed row.

| $\eta$ | Row of $1320U$ | $\ell$ |
|---|---|---|
| $0$ | $(39.5,40.5,395,405)$ | $(42,38,420,380)$ |
| $1/4$ | $(195/8,205/8,995/4,1005/4)$ | $(42,38,410,390)$ |

The full-rank case uses an invertible **use matrix** as well as an invertible net operator. The two requirements are different. The construction permits $A$ to change with $t$. It does not establish a fixed-technology result, competitive equilibrium, equal returns on independently observed capital or Kliman’s temporal accounting system.

**Boundary worth formalising.** If one requires $A^\top P=A^\top V$ and $A$ invertible, then $P=V$. Under this extra requirement a nonconstant adjusted series has correlation one. This explains exactly why the stronger rank assumption and equality of input valuations cannot both be imposed on a nontrivial example.

## 4. Does the network make different resources look alike?

### K5. A computable contraction bound

A positive result in K4 establishes logical compatibility. To examine labour’s distinctiveness, hold a technology fixed and compare two **direct** resource vectors $b,c>0$ in common numerical units or after declared conversions. Here these are fresh symbols, unrelated to the witness. Let $G\ge0$ with no zero rows. Set

$$
r_j=b_j/c_j,\qquad
W_{ij}=\frac{G_{ij}c_j}{(Gc)_i},\qquad
\frac{(Gb)_i}{(Gc)_i}=\sum_j W_{ij}r_j .
$$

Each row of $W$ sums to one. The output ratio is a weighted average of input ratios. Define $\operatorname{osc}(r)=\max r-\min r$ and

$$
\tau(W)=1-\min_{i,k}\sum_j\min(W_{ij},W_{kj}).
$$

For each pair of rows, subtract their common mass componentwise. The remaining two nonnegative rows have equal mass at most $\tau$. Bound their difference against $\min r,\max r$ to prove

$$
\operatorname{osc}(Gb/Gc)\le\tau(W)\operatorname{osc}(b/c).
$$

This is a finite Dobrushin bound. For sharpness choose a pair attaining the maximum row difference and take $r_j=1+\mathbf1[W_{ij}>W_{kj}]$ when $\tau>0$. If all rows coincide the output oscillation is already zero. Test the identity operator, identical rows, disjoint rows and the K4 family. Treat zero direct hours explicitly. A strictly positive comparison vector can serve as denominator if the numerator has zero entries.

A useful log corollary for $H(b,c)=\log(\max r/\min r)$ is

$$
H(Gb,Gc)\le\log\big(1+\tau(W)(\exp H(b,c)-1)\big).
$$

This follows from the oscillation bound and $\min(Wr)\ge\min r$. The coefficient depends on the reference $c$. Strict contraction in this bound requires $\tau<1$ and a nonconstant ratio. A strictly positive $G$ is sufficient, while productivity alone permits $G=I$. A range bound need not imply a fall in the cross-sectional standard deviation of log ratios. Measure both. A near-one worst-case coefficient can coexist with strong averaging on typical inputs.

**Connection to the previous work.** Choosing $c=\ell$ gives precisely the shares of each upstream industry's direct labour in a unit of final output. Two rows with extensive overlap will tend to transmit the same resource pattern. This gives a concrete test of the production-geometry explanation before undertaking general Perron–Frobenius or Hilbert-metric formalisation.

## 5. Austrian experiment — a diagnostic with two controls

### E1. Fix the sample and accounting boundary

Write `experiments/kliman/DESIGN.md` before scoring and store the exact source hashes. This is a retrospective extension of a previously examined dataset. Reserve later vintages or countries for independent confirmation.

1. Reuse the [Austrian loader](https://github.com/GavinMendelGleason/lean-marx/tree/454984ce37381ad1b5e5f32c6abf74fa51e134c0/experiments/austria_stress/common) where available. Retrieve the [2019 archive](https://www.statistik.at/fileadmin/user_upload/Online_Input-Output-Tabelle.zip) from [Statistics Austria](https://www.statistik.at/en/services/tools/services/publications/detail/1499.html). The previously used archive SHA-256 was `cdcd9469d0275e3d81d6193f26ce89b8f54de1d895dd5954df4b47758c71e4fe`. Document any change of vintage.
2. Use English table 27 for total hours including the self-employed, 29 for output and costs, 32 for domestic product coefficients and 34 for an independent inverse check. Match both axes by trimmed CPA strings, preserve leading zeroes, verify all 74 codes and report the maximum inverse error. Aim below $10^{-7}$ for this vintage. Check that hours and money use the same thousands scaling.
3. Compute with all 74 products. Score the same 21 product groups as the earlier pilot, CPA 10, 13–18 and 20–33. Predeclare a second panel of all eligible products. Record every exclusion. Keep combined 11–12 and refining 19 in upstream calculations. Treat observations as products, not individual firms.
4. Let $P$ be basic-price gross output in euros, $h$ direct hours, $\ell=h/P$ and $v=G\ell$. The embodied domestic hours associated with the gross outputs are $H=P\odot v$. For comparison set $V=\alpha H$ with $\alpha=\sum P_i/\sum H_i$ on the primary sample. Freeze this convention. The gross sum counts intermediate activity repeatedly. It is not a national income estimate.
5. Predeclare a cost proxy $C$ from table 29 as intermediate consumption at purchasers’ prices plus employee compensation plus consumption of fixed capital. Report net production taxes and mixed-income treatment separately. Recompute with net production taxes added and with an imputation for self-employed hours, using compensation per employee hour in each product. Report all nonpositive or unavailable denominators. Do not select the proxy that minimises the correlation.

**Identification warning.** In monetary tables, labour intensity already divides by observed output. Here $P/V=1/(\alpha v)$ identically. Its dispersion measures variation in domestic hours per euro. Foreign labour and the history of fixed capital are missing. No independent physical unit prices have been predicted. The cost proxy and simultaneous domestic Leontief measure differ from Kliman’s US definitions. Call this an Austrian diagnostic. A direct replication needs his exact definitions, data period, exclusions and specifications.

### E2. Can size and narrow margins reproduce the result?

For each sample and cost convention publish raw level and log correlations, adjusted level and log correlations, $D$, the maximum relative deviation, $S(x),S(y),S(e)$ and the K2 bound where applicable. Flag constants and numerical near-degeneracy. Also report the regression of log price on log value and log cost with an intercept, using a rank check and naming any collinearity. Keep the ratio regression separate.

**Control A.** Hold $P,C$ fixed. Permute $x=\log(V/C)$ across the scored sectors, form $V_i^*=C_i\exp(x_{\sigma(i)})$ and recompute the raw and adjusted scores. This preserves the distribution of value per cost and the observed cost scale. It destroys the pairing of the two adjusted margins. It need not preserve production feasibility.

There is an exact check on the shuffle. For the unweighted population variance across the fixed sample,

$$
\mathbb E_\sigma D(P,V^*)^2=\operatorname{Var}(x)+\operatorname{Var}(y),
\qquad
\mathbb E_\sigma D(P,V^*)^2-D(P,V)^2=2\operatorname{Cov}(x,y).
$$

Prove it by centring and taking the permutation average of each coordinate. **Under this control a lower squared log dispersion and a higher adjusted correlation rank the permutations identically** when both variances are positive. Report them as one test. This prevents double counting the same evidence.

### E3. Is the labour vector special after network propagation?

**Control B.** Hold $G,P$ fixed. Permute the observed direct hours per euro across the 74 supplier positions, then propagate each draw $b$ through $G$. On the fixed scoring set compute $D_b=\operatorname{sd}(\log(Gb))$. The observed statistic is $D_\ell$. Also record direct dispersion where defined and $H(Gb,Gc)$ for a declared positive reference such as $c=\mathbf1$ in the monetary basis. The latter measures convergence towards the propagated reference, a different object from $D_b$.

- **Primary comparison.** Shuffle within strata formed by fixed quartiles of domestic intermediate input share. Break ties by CPA string. Publish stratum assignments before scoring. Include unrestricted 74-way permutations as a sensitivity check. Supply-chain position, imports and labour intensity can remain confounded within strata.
- **Network diagnostic.** Repeat with $G=I$ and $G=I+A^\top$ on the same draws. Compare the observed change in dispersion against the shuffled changes. Also publish $\tau(W)$, the pair of least-overlapping rows and the distribution of pairwise overlap. If evaluating just manufacturing, restrict the rows of $W$ to the scored outputs and retain all supplier columns.
- **Real alternatives.** Add energy and freight only when independent physical measures can be mapped to the same products and period. An industry’s euro purchases of energy are a monetary input proxy. Mark them accordingly. Record zero entries, missing imports and coverage. Never add an arbitrary small constant to make logs work.
- **Reproduction.** Use 9,999 draws for each control with NumPy PCG64, seed 3519 for A and 3520 for B. Freeze supplier ordering and save the draw indices or their hash. For smaller-is-closer $D$, report $(1+\#\{D^*\le D_{\rm obs}\})/10000$, the median gap, quantiles and leave-one-output-out sensitivity. Keep the upstream network intact when omitting an output. If a null draw has an undefined primary score, stop and diagnose the support before inference.
- **Interpretation.** Treat percentile ranks as conditional diagnostics unless exchangeability is defended. Record all specifications, including adverse results. Use the lower 5% tail under the primary control B as a predeclared trigger for independent replication. Require the same direction against the unrestricted median. The 5% rule is a project decision and does not establish a causal mechanism.

| Finding | Defensible interpretation |
|---|---|
| Raw correlation survives A while the adjusted pairing is ordinary | Size and the observed distribution of margins can reproduce the headline result. |
| Labour is ordinary under B and many draws become close after propagation | The network is a plausible contributor to low dispersion. Quantify the extent. |
| Labour is unusual under B but ordinary under A | Its network position is informative even though matching cost-adjusted margins adds little. |
| Labour is unusual under both | Replicate with physical quantities, imported inputs and independent resource alternatives before inferring special status. |
| Conclusions switch with cost convention or one omitted product | Report the conditioning variable or influential sector and limit the claim. |

## 6. Implementation order and acceptance

| ID | Proposed deliverable | Depends on | Acceptance criterion |
|---|---|---|---|
| K0 | `Moments.lean` | — | Centring, bilinearity, constant cases, explicit correlation domain |
| K1 | `CommonScale.lean` | K0 | Finite moment theorem, coefficient bound and additive identity |
| K2 | `Stability.lean` | K0 | Deflator invariance, polynomial bound, equality and sharpness witness |
| K3 | `FourIndustries.lean` | K0 | Parametric level and log witnesses, strict tolerance, raw log limit |
| K4 | `ProductiveWitness.lean` | K3 | Generic $\delta$ theorem, explicit inverses, positive net output, full-rank and common-valuation boundary |
| K5 | `ResourceMixing.lean` | Existing Leontief interface | Row weights, oscillation bound, sharpness and log corollary |
| K6 | `Permutation.lean` | K0 | Finite permutation expectation and score equivalence |
| E1 | `DESIGN.md` and source extracts | Austrian loader or standalone extraction | Accounting reconciliation, fixed sample, immutable inputs |
| E2–E3 | `driver.py`, tests, machine-readable scorecard and report | E1 | K2 and K6 arithmetic checks, both controls, every ablation and exclusion |

**First review point.** Deliver K0, K2, K3 and K4 together with an offline rational verifier. State one public theorem quantifying over every positive tolerance. Use $\eta=1/4$ for the existential full-rank witness if that simplifies the first proof. Do not block this milestone on Austrian data, spectral theory or probability infrastructure.

For exact tests cross $t\in\{1/100,1/10^6,99/1000\}$ with $\eta\in\{0,1/10,1/4\}$. Check both products for the Leontief inverse, row sums, labour and cost equations, positivity, vanishing centred cross-product, and the use-matrix inverse where $\eta>0$. These nine cases passed rational arithmetic during handoff preparation. Add failures for a constant adjusted series, an incorrect transpose, a changed price coordinate and a zero cost. For K6 enumerate all 24 permutations of four labelled observations and compare exactly.

Use `Mathlib` directly in new production modules. Add each module to `LeanMarx.lean`. Inspect `#print axioms` for every delivered theorem through `LeanMarxAudit.lean` or an exhaustive audit driver. Only `propext`, `Classical.choice` and `Quot.sound` are allowed. No proof placeholders, new axioms or pin changes.

Proposed commands from the repository root after implementation follow.

```bash
nix develop -c lake build
nix develop -c lake env lean LeanMarxAudit.lean
nix develop -i -k HOME -c python -m unittest discover -s experiments/kliman/tests
nix develop -i -k HOME -c python experiments/kliman/driver.py --check
```

Make `--check` read stored inputs offline, regenerate the scorecard in a temporary directory, compare deterministic outputs and fail on discrepancies. Record commit, tool versions, data vintage, seeds, sample membership, assumptions and unresolved issues. Audit any drift in the Austrian branch before reusing its tests. Its earlier supplier-timing verdict addresses another hypothesis.

## 7. Reading order and claims to check

1. [Kliman (2002), The law of value and laws of statistics](https://doi.org/10.1093/cje/26.3.299). Reconstruct the claim and distinguish the US evidence from the deductive inference. [Reclaiming Marx’s Capital, chapter 11](https://files.libcom.org/files/Kliman_Reclaiming-Marxs-Capital.pdf) describes the shared cost component and two controls in detail.
2. [Cockshott and Cottrell (2005)](https://academic.oup.com/cje/article-abstract/29/2/309/1704978) and [Kliman’s reply](https://doi.org/10.1093/cje/bei016). Write down exactly which price-generation hypothesis each simulation assumes before treating it as a counterexample.
3. [Freeman on indeterminacy](https://mpra.ub.uni-muenchen.de/2040/1/MPRA_paper_2040.pdf), [Steedman and Tomkins on deviation measures](https://academic.oup.com/cje/article-abstract/22/3/379/1700664), [Díaz and Osuna on correlation and dispersion](https://doi.org/10.1007/s00181-008-0203-4) and [Fröhlich on dimensional analysis](https://www.tu-chemnitz.de/wirtschaft/vwl2/downloads/paper/froehlich/da-value.pdf). Compare their invariance assumptions and weighting conventions with K2 and E2.
4. [Gaubert and Qu on Dobrushin’s coefficient](https://arxiv.org/abs/1307.4649). Establish attribution for K5 before expanding to general projective contraction.

**Publication decision.** Search for prior productive witnesses and equivalent sharp bounds before claiming novelty. The candidate contribution is the combination of explicit economic feasibility, the boundary under equal input valuation, and reproducible matched comparisons. If a prior proof exists, credit it and present the Lean development as a formalisation. Keep the theorem, statistical null and economic interpretation separate in the abstract.
