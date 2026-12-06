"""Statistics independent of Streamlit. Contrasts are always comparison − reference."""
from itertools import combinations
import warnings
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests


def prepare(frame, metric, condition, unit, *, nested=None, x=None, independent=False):
    columns = list(dict.fromkeys([metric, condition, unit] + ([nested] if nested else []) + ([x] if x else [])))
    if len(columns) != 3 + bool(nested) + bool(x):
        raise ValueError('La mesure, la condition, les identifiants et le facteur répété doivent être des colonnes distinctes.')
    d = frame[columns].copy()
    d[metric] = pd.to_numeric(d[metric], errors='coerce').replace([np.inf, -np.inf], np.nan)
    if x:
        d[x] = pd.to_numeric(d[x], errors='coerce').replace([np.inf, -np.inf], np.nan)
    for c in [condition, unit] + ([nested] if nested else []):
        d[c] = d[c].replace(r'^\s*$', np.nan, regex=True)
    d = d.dropna()
    if d.empty:
        raise ValueError('Aucune observation complète pour cette mesure et ces identifiants.')
    for c in [condition, unit] + ([nested] if nested else []):
        d[c] = d[c].astype(str).str.strip()
    if d[condition].nunique() < 2:
        raise ValueError('Au moins deux conditions sont nécessaires.')
    if independent and d.groupby(unit)[condition].nunique().max() > 1:
        raise ValueError('Un même identifiant apparaît dans plusieurs conditions : choisissez une analyse appariée ou mixte, ou corrigez les identifiants.')
    return d


def unit_means(d, metric, condition, unit):
    """Each independent unit contributes once per condition, regardless of row count."""
    return d.groupby([condition, unit], observed=True, as_index=False)[metric].mean()


def descriptives(d, metric, condition, unit):
    u = unit_means(d, metric, condition, unit)
    out = u.groupby(condition, observed=True)[metric].agg(n='count', mean='mean', sd='std', sem='sem', median='median')
    half = stats.t.ppf(.975, out['n'] - 1) * out['sem']
    out['ci_low'] = out['mean'] - half
    out['ci_high'] = out['mean'] + half
    return out.reset_index()


def pairwise(d, metric, condition, unit, method='welch'):
    u = unit_means(d, metric, condition, unit)
    levels = list(pd.unique(u[condition]))
    rows = []
    for a, b in combinations(levels, 2):
        va = u.loc[u[condition] == a].set_index(unit)[metric]
        vb = u.loc[u[condition] == b].set_index(unit)[metric]
        paired = method in ('paired_t', 'wilcoxon')
        n_unpaired = 0
        if paired:
            both = pd.concat([va.rename('a'), vb.rename('b')], axis=1)
            n_unpaired = int(both.isna().any(axis=1).sum())
            both = both.dropna()
            va, vb = both.a, both.b
        aa, bb = va.to_numpy(), vb.to_numpy()
        row = dict(metric=metric, reference=a, comparison=b, method=method,
                   n_reference=len(aa), n_comparison=len(bb), unmatched_units=n_unpaired,
                   estimate=np.nan, ci_low=np.nan, ci_high=np.nan, effect=np.nan,
                   effect_name='', statistic=np.nan, p_raw=np.nan, status='ok')
        if min(len(aa), len(bb)) < 2:
            row['status'] = 'insufficient_units'
            rows.append(row)
            continue
        if method in ('welch', 'paired_t'):
            diff = bb.mean() - aa.mean()
            if method == 'welch':
                v1, v2 = aa.var(ddof=1) / len(aa), bb.var(ddof=1) / len(bb)
                if v1 + v2 <= 0:
                    row['status'] = 'zero_variance'
                    rows.append(row)
                    continue
                result = stats.ttest_ind(bb, aa, equal_var=False)
                df = (v1+v2)**2 / (v1*v1/(len(aa)-1)+v2*v2/(len(bb)-1))
                half = stats.t.ppf(.975, df) * np.sqrt(v1+v2)
                pooled = np.sqrt(((len(aa)-1)*aa.var(ddof=1)+(len(bb)-1)*bb.var(ddof=1))/(len(aa)+len(bb)-2))
                effect = diff / pooled * (1 - 3/(4*(len(aa)+len(bb))-9)) if pooled > 0 else np.nan
                effect_name = 'Hedges g (pooled SD)'
            else:
                differences = bb-aa
                if differences.std(ddof=1) <= 0:
                    row['status'] = 'zero_variance_of_differences'
                    rows.append(row)
                    continue
                result = stats.ttest_rel(bb, aa)
                half = stats.t.ppf(.975, len(aa)-1)*stats.sem(differences)
                effect, effect_name = diff/differences.std(ddof=1), 'Cohen dz (paired)'
            row.update(estimate=diff, ci_low=diff-half, ci_high=diff+half,
                       effect=effect, effect_name=effect_name, statistic=float(result.statistic), p_raw=float(result.pvalue))
        elif method == 'mannwhitney':
            result = stats.mannwhitneyu(bb, aa, alternative='two-sided', method='auto')
            row.update(statistic=float(result.statistic), p_raw=float(result.pvalue),
                       effect=2*result.statistic/(len(aa)*len(bb))-1, effect_name='rank-biserial (comparison > reference)')
        elif method == 'wilcoxon':
            diff = bb-aa
            if np.all(diff == 0):
                row.update(statistic=0., p_raw=1., effect=0., effect_name='paired rank-biserial')
            else:
                result = stats.wilcoxon(diff, zero_method='wilcox', alternative='two-sided', method='auto')
                nonzero = diff[diff != 0]
                ranks = stats.rankdata(np.abs(nonzero))
                effect = (ranks[nonzero > 0].sum()-ranks[nonzero < 0].sum())/ranks.sum()
                row.update(statistic=float(result.statistic), p_raw=float(result.pvalue), effect=effect, effect_name='paired rank-biserial')
        else:
            raise ValueError('Méthode inconnue.')
        rows.append(row)
    return pd.DataFrame(rows)


def adjust_family(results, method='holm'):
    """One family across every selected metric and every displayed contrast."""
    out = results.copy()
    out['p_adjusted'] = np.nan
    ok = np.isfinite(out.p_raw) & out.status.eq('ok')
    if ok.any():
        out.loc[ok, 'p_adjusted'] = multipletests(out.loc[ok, 'p_raw'], method=method)[1]
    out['correction'] = method
    out['family_size'] = int(ok.sum())
    return out


def _fit_lmm(m, formula, random_slope, vc):
    """Fit the Gaussian LMM by REML; return the fit and the warnings it raised."""
    model = smf.mixedlm(formula, m, groups=m['unit'], re_formula='1 + x' if random_slope else '1', vc_formula=vc)
    last = None
    # L-BFGS can hit a singular matrix when a variance component collapses to zero
    # (boundary fit, frequent with few animals); derivative-free optimisers then take over.
    for methods in (['lbfgs', 'powell'], ['powell'], ['nm']):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            try:
                fit = model.fit(reml=True, method=methods, maxiter=2000, disp=False)
            except np.linalg.LinAlgError as exc:
                last = exc
                continue
        if fit.converged:
            return fit, caught
    if last is not None and 'fit' not in locals():
        raise last
    return fit, caught


def _fixed_effects(fit):
    """Fixed effects and their covariance, or None when not identifiable."""
    beta = fit.fe_params
    cov = fit.cov_params().loc[beta.index, beta.index].to_numpy()
    if not fit.converged or not np.isfinite(cov).all() or np.linalg.eigvalsh(cov).min() <= 0:
        return None
    return beta.to_numpy(), cov


def _contrast_vectors(names, levels):
    """Pairwise condition contrasts (comparison − reference) at the centred factor value.

    Built from treatment-coded term names rather than from formula internals, which
    differ between statsmodels 0.14 (patsy) and 0.15 (formulaic). With x centred at
    zero, interaction terms do not enter the contrast.
    """
    names = list(names)
    def indicator(level):
        v = np.zeros(len(names))
        if level != levels[0]:
            key = f'C(condition)[T.{level}]'
            if key not in names:
                raise ValueError(f'Terme du modèle introuvable pour la condition « {level} ».')
            v[names.index(key)] = 1.
        return v
    return [(ia, ib, indicator(levels[ib]) - indicator(levels[ia]))
            for ia, ib in combinations(range(len(levels)), 2)]


def _simulate_lmm(fit, m, rng, random_slope, nested):
    """One response vector drawn from the fitted model (parametric bootstrap)."""
    y = np.asarray(fit.model.exog) @ fit.fe_params.to_numpy()
    _, group = np.unique(m['unit'].to_numpy(), return_inverse=True)
    cov_re = np.atleast_2d(np.asarray(fit.cov_re, dtype=float))
    b = rng.multivariate_normal(np.zeros(cov_re.shape[0]), cov_re, size=group.max()+1,
                                method='eigh', check_valid='ignore')
    y = y + b[group, 0]
    if random_slope:
        y = y + b[group, 1] * m['x'].to_numpy()
    if nested:
        keys = m['unit'].astype(str) + '\x1f' + m['nested'].astype(str)
        _, cell = np.unique(keys.to_numpy(), return_inverse=True)
        sd_cell = np.sqrt(max(float(np.asarray(fit.vcomp)[0]), 0.))
        y = y + rng.normal(0., sd_cell, cell.max()+1)[cell]
    return y + rng.normal(0., np.sqrt(max(float(fit.scale), 0.)), len(y))


def mixed_model(d, metric, condition, unit, *, nested=None, x=None, random_slope=False,
                bootstrap=0, seed=20261206, progress=None):
    """Gaussian LMM, explicit unit intercept + optional nested intercept and slope.

    Categorical conditions are coded through safe internal column names. For a
    numeric repeated factor, each pairwise contrast is evaluated at mean(x).

    ``bootstrap`` > 0 replaces the asymptotic Wald inference by a parametric
    bootstrap-t: ``bootstrap`` response vectors are simulated from the fitted model
    (fixed effects, estimated random-effect and residual variances), the model is
    refitted on each, and the distribution of (estimate* − estimate)/SE* calibrates
    the p-values and 95 % intervals of every contrast and fixed coefficient. Wald
    results stay in the ``*_wald`` columns. The seed is fixed for reproducibility.
    """
    cols = {metric:'y', condition:'condition', unit:'unit'}
    if nested: cols[nested] = 'nested'
    if x: cols[x] = 'x'
    m = d.rename(columns=cols)[list(cols.values())].copy().reset_index(drop=True)
    levels = list(pd.unique(m.condition))
    m['condition'] = pd.Categorical(m.condition, categories=levels)
    if m.unit.nunique() < 3:
        raise ValueError('Le modèle mixte nécessite ici au moins trois unités indépendantes.')
    if m.groupby('unit').size().max() < 2:
        raise ValueError('Une seule observation par unité : utilisez Welch ou ajoutez les mesures répétées.')
    if m.groupby('condition', observed=True).unit.nunique().min() < 2:
        raise ValueError('Chaque condition doit inclure au moins deux unités indépendantes.')
    vc = None
    if nested:
        if m.groupby(['unit','nested'], observed=True).size().max() < 2:
            raise ValueError('Un intercept cellule imbriqué nécessite des mesures répétées au sein des cellules ; sinon utilisez uniquement l’intercept animal.')
        vc = {'nested': '0 + C(nested)'}
    formula = 'y ~ C(condition)'
    x_center = None
    if x:
        if m.x.nunique() < 2:
            raise ValueError('Le facteur répété doit varier.')
        x_center = float(m.x.mean())
        m['x'] = m.x - x_center
        formula += ' * x'
    if random_slope and not x:
        raise ValueError('La pente aléatoire nécessite un facteur répété numérique.')
    if random_slope and (m.groupby('unit').x.nunique() < 2).any():
        raise ValueError('Chaque unité doit avoir au moins deux valeurs du facteur répété pour une pente aléatoire.')
    fit, caught = _fit_lmm(m, formula, random_slope, vc)
    if not fit.converged:
        raise ValueError('Modèle non convergé : résultats inférentiels non affichés.')
    fixed = _fixed_effects(fit)
    if fixed is None:
        raise ValueError('Covariance des effets fixes non identifiable ; simplifiez le modèle.')
    beta, cov = fixed
    names = list(fit.fe_params.index)
    contrasts = _contrast_vectors(names, levels)
    c_est = np.array([c @ beta for *_, c in contrasts])
    c_se = np.sqrt(np.array([c @ cov @ c for *_, c in contrasts]))
    if not np.isfinite(c_se).all() or (c_se <= 0).any():
        raise ValueError('Erreur standard du contraste invalide.')
    b_se = np.sqrt(np.diag(cov))
    c_z, b_z = c_est/c_se, beta/b_se

    rows = []
    for (ia, ib, _), estimate, se, z in zip(contrasts, c_est, c_se, c_z):
        rows.append(dict(metric=metric, reference=levels[ia], comparison=levels[ib], method='mixed_LMM',
                         n_reference=m.loc[m.condition==levels[ia],'unit'].nunique(),
                         n_comparison=m.loc[m.condition==levels[ib],'unit'].nunique(),
                         estimate=estimate, se=se, ci_low=estimate-1.96*se, ci_high=estimate+1.96*se,
                         effect=np.nan, effect_name='difference (original units)', statistic=z,
                         p_raw=float(2*stats.norm.sf(abs(z))), status='ok', x_reference=x_center,
                         inference='Wald (asymptotic normal)'))
    rows = pd.DataFrame(rows)
    coefficients = pd.DataFrame({'term': names, 'estimate': beta, 'se': b_se,
                                 'p_raw': fit.pvalues.loc[names].to_numpy()})
    coefficients['metric'] = metric
    coefficients['status'] = 'ok'
    coefficients['ci_low'] = coefficients.estimate-1.96*coefficients.se
    coefficients['ci_high'] = coefficients.estimate+1.96*coefficients.se
    coefficients['inference'] = 'Wald (asymptotic normal)'
    diagnostics = pd.DataFrame({'fitted':fit.fittedvalues, 'residual':fit.resid, 'unit':m.unit})
    notes = list(dict.fromkeys(str(w.message) for w in caught))
    random_variances = np.r_[np.diag(np.atleast_2d(fit.cov_re)), np.asarray(fit.vcomp)]
    if (random_variances < 1e-6 * max(float(fit.scale), 1e-12)).any():
        notes.append('Variance aléatoire proche de zéro : modèle à la frontière, envisager une structure plus simple.')

    if bootstrap and bootstrap > 0:
        rng = np.random.default_rng(seed)
        c_star, b_star, failed = [], [], 0
        for i in range(int(bootstrap)):
            boot = m.assign(y=_simulate_lmm(fit, m, rng, random_slope, nested))
            try:
                refit, _ = _fit_lmm(boot, formula, random_slope, vc)
                fixed_b = _fixed_effects(refit)
            except (ValueError, np.linalg.LinAlgError):
                fixed_b = None
            if fixed_b is None or list(refit.fe_params.index) != names:
                failed += 1
            else:
                beta_b, cov_b = fixed_b
                cse = np.sqrt(np.array([c @ cov_b @ c for *_, c in contrasts]))
                c_star.append((np.array([c @ beta_b for *_, c in contrasts]) - c_est) / cse)
                b_star.append((beta_b - beta) / np.sqrt(np.diag(cov_b)))
            if progress is not None:
                progress((i+1)/bootstrap)
        n_ok = len(c_star)
        if n_ok < max(20, 0.5*bootstrap):
            notes.append(f'Bootstrap paramétrique : seulement {n_ok}/{bootstrap} réajustements valides ; '
                         'inférence de Wald conservée.')
        else:
            if failed:
                notes.append(f'Bootstrap paramétrique : {failed}/{bootstrap} réajustements non convergés écartés.')
            label = f'parametric bootstrap-t (B={n_ok}, seed={seed})'
            def calibrate(table, est, se, z, star):
                star = np.asarray(star)
                lo_q, hi_q = np.quantile(star, [.025, .975], axis=0)
                table['ci_low_wald'], table['ci_high_wald'] = table.ci_low, table.ci_high
                table['p_wald'] = table.p_raw
                table['ci_low'] = est - hi_q*se
                table['ci_high'] = est - lo_q*se
                table['p_raw'] = (1 + (np.abs(star) >= np.abs(z)).sum(axis=0)) / (n_ok + 1)
                table['inference'] = label
                table['bootstrap_valid'] = n_ok
            calibrate(rows, c_est, c_se, c_z, c_star)
            calibrate(coefficients, beta, b_se, b_z, b_star)
            notes.append(f'Inférence par bootstrap paramétrique ({n_ok} réajustements) : '
                         f'la plus petite p-valeur atteignable est {1/(n_ok+1):.4f}.')
    elif m.unit.nunique() < 10:
        notes.append('Moins de dix unités : p-valeurs et IC de Wald reposent sur une approximation asymptotique fragile ; '
                     'préférez le bootstrap paramétrique.')
    return rows, coefficients, diagnostics, notes
