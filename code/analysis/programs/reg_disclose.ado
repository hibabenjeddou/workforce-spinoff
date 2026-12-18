*! reg_disclose 1.0 -- the regression just run, rounded and written for an FSRDC output request
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/reg_disclose.ado
*
* Typed in the analysis right after the regression it discloses:
*
*     regress income_rank short_commute median_income i.state, vce(robust)
*     reg_disclose short_commute using "$release/tables", append sheet("commute") supportdir("$support")
*
* Each call adds one spec -- the regression's rows -- to a tab of two workbooks, which hold every table in
* the analysis, a tab each:
*
*     tables.xlsx           the release request: in each tab, spec, statistic, estimate, se, p, rounded
*     tables_support.xlsx   the same tabs, the same rows unrounded, with the sample and 0/1 counts behind
*                           each one. Submitted as support; never released
*
*     spec,statistic,estimate,se,p
*     1,coef on short_commute,0.05230,0.01410,0.0002000
*     1,N,500,,
*     1,mean of income_rank,0.4500,,
*     1,SD of income_rank,0.2100,,
*
* The counts behind a 0/1 regressor or outcome -- at 1 and at 0, and the four cells of the two together --
* are always in the support file's columns, for the reviewer. They are released only when asked for, with
* release_splits: then a 0/1 outcome, and each released 0/1 regressor or factor level, gets an N row for each of its
* values (N if short_commute == 1, N if short_commute == 0) and, when both are 0/1, for each cell (N if x ==
* 1 & y == 0, ...). The outcome's mean and SD are over the whole sample; ymean(exp) adds them on a subset.
* A 0/1 outcome's mean is a share: released as its rounded count of 1s over its rounded N, D with 1s under
* the minimum, and with no SD (handbook V.B.2) -- to four digits, or with its SD, it would give both counts.
*
* The support tab always has the same columns, blank where one does not apply, so files from any
* analysis stack and are checked the same way:
*
*     spec,description,code,statistic,estimate,se,p,support_N,N_x1,N_x0,N_y1,N_y0,N_x1_y1,N_x1_y0,N_x0_y1,N_x0_y0
*
*     support_N      the observations behind the row: e(N), or the subset's count for an N if row
*     N_x1, N_x0     a 0/1 regressor's (or factor level's) count at 1 and 0
*     N_y1, N_y0     the outcome's, when it is 0/1, on every row of the spec
*     N_x1_y1 ...    the four cells of a 0/1 regressor crossed with a 0/1 outcome
*
* Options
*     varlist        the regressors to release: plain variables, factor levels as e(b) names them
*                    (2.region, 1.rep78#1.foreign), or a factor term (i.region, i.rep78#i.foreign) for every
*                    level of it. Left empty, every plain regressor is released, controls included: name
*                    the ones you mean to release. Never the constant
*     using          the release workbook's path, without .xlsx
*     append         add this spec to the tab, starting it (and the workbooks) when it is not there
*     newsheet       start the tab with this spec: a new tab, or one of the same name started over
*     newbook        delete both workbooks and start them with this tab. One of append, newsheet and
*                    newbook is required, so a call never adds to, or wipes, a tab by default
*     sheet()        the tab's name, at most 31 characters, none of [ ] : * ? / \. By default append
*                    adds to the workbook's last tab, and newsheet and newbook start the next free SheetN
*     spec(#)        the spec's number; by default one more than the highest in the tab. A number already
*                    in the tab stops with an error
*     release_splits also release the 0/1 counts as N if rows (above); without it they are in the support
*                    file's columns only
*     nocount        leave out the N rows: the sample's, and with release_splits each 0/1 subset's
*     nodepvar       leave out the outcome's mean and SD
*     ymean(exp)     also the outcome's mean, SD and N on the rows of the sample where exp is true -- a
*                    control mean, ymean(treat == 0) -- as mean of y if exp, SD of y if exp and N if exp.
*                    exp is taken inside the regression's own sample, e(sample), never the data at large;
*                    under the minimum, the mean and SD are D. Its N is a released count, which disclose_check subtracts
*     description()  text for the spec, in a description column
*     code           the regression's command line, e(cmdline), in a code column. The support file
*                    always carries it
*     level()        national (default), state, substate or zip: the minimum count
*     supportdir()   the folder for the support workbook, if not beside the release workbook
*
* A tab's columns are set by the call that starts it: description and code are there when that call asked
* for them. A later spec without one leaves it blank; a later spec that asks for a column the tab does not
* have stops with an error.
*
* What is done to each number
*     Rounding (FSRDC Disclosure Avoidance Methods handbook, section V.B). Estimates, standard errors,
*         p-values, means and SDs to four significant digits; counts by the count rule (<15, then the
*         nearest 10 / 50 / 100 / 500 / 1,000, then four significant digits from 1,000,000).
*     p-values from the command's own t and e(df_r) (normal when it has no e(df_r)), so they match what
*         it printed. Stata's own standard errors are used, so vce(robust) and vce(cluster) carry through.
*     Suppression. A sample under 15, or under the level's minimum, has every estimate and p released as
*         D and its N by the count rule. Every N if row is a count, released by the count rule.
*     A 0/1 count under the minimum is reported on screen: the support file holds it for review.
*     A regressor the command dropped as collinear is released blank; a factor's base level, the excluded
*         group, gets a row with its counts and no estimate (handbook III.B).
*
* Missing values: reg_disclose sees only the regression's sample, so a comparison that counted a missing
* value as a number (generate hi = x > c) is already in it. Write such lines as nomiss: generate ...
*
* Implicit samples (handbook II.B). reg_disclose checks nothing itself, keeps nothing in memory and saves
* no rows: disclose_check, once at the end of the analysis, reads the support workbooks and subtracts
* their released counts, tab by tab (see disclose_check.ado, and the assumptions it rests on there). Each
* call also writes its lines of the volume of output beside the support workbook,
* tables_support_volume.csv, each naming its tab (tables/commute), with its sample's N
* and, with global disclose_entity set to the person's id, its unique entities: counts, never the rows.
*
* Weights. A weighted regression -- regress y x [pw=w], or aweight, fweight on any command that takes them
* -- is disclosed as it is run: its coefficients and SEs are the command's, weights and all. Every count
* (N, the 0/1 counts, ymean()'s N) is of people, never of weight: the rows, or with fweight the people
* they stand for (e(N) is then the weights' sum). Suppression is on those counts: weighting never makes a
* cell larger. With aweight or pweight that vary, the outcome's mean and SD are weighted, and labelled so
* ("weighted mean of y", "weighted SD of y"); a 0/1 outcome's share is then the weighted share, Sum(wy) /
* Sum(w), to four digits, since without the weights no count can be had from it (a reading of V.B.2 to
* confirm with the reviewers: docs/to_confirm.md). It is still D with 1s under the minimum. Weights that do
* not vary weight nothing: the spec is released as an unweighted one. iweight is refused.
*
* The estimation results, e(sample) and the data are as they were. Commands run under a prefix (by:, svy:,
* bootstrap:) are not handled yet, nor a command whose reported estimates are not e(b), or that has more
* than one equation.

program define reg_disclose, rclass
    version 17
    syntax [anything(name=terms)] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) SPEC(integer 0) ///
        release_splits noCOUNT noDEPvar YMEAN(string) DESCription(string) CODE LEVel(string) SUPPORTdir(string)]

    if `spec' < 0 {
        di as err "reg_disclose: spec() is a positive number"
        exit 198
    }
    if "`e(cmd)'" == "" {
        di as err "reg_disclose: no estimation results; run the regression first"
        exit 301
    }
    if "`e(prefix)'" != "" {
        di as err "reg_disclose: `e(cmd)' ran under `e(prefix)', which reg_disclose does not handle yet"
        exit 198
    }
    local wtype `e(wtype)'
    if "`wtype'" == "iweight" {
        di as err "reg_disclose: the regression has importance weights (iweight), whose sum is a count of nothing:"
        di as err "    reg_disclose takes aweight, pweight and fweight"
        exit 198
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: st_local("mode", _dl_mode("reg_disclose"))

    * ---- the estimates: e(b) and e(V), one equation, one outcome
    capture confirm matrix e(b_iw)
    if !_rc {
        di as err "reg_disclose: `e(cmd)' reports estimates that are not its e(b), which reg_disclose does not handle:"
        di as err "    a staggered event study or difference-in-differences takes staggered_disclose"
        exit 198
    }
    local y `e(depvar)'
    if `: word count `y'' != 1 {
        di as err "reg_disclose: `e(cmd)' has no single outcome in e(depvar)"
        exit 198
    }
    tempname b V om
    matrix `b' = e(b)
    matrix `V' = e(V)
    local eqs : coleq `b'
    if `: word count `: list uniq eqs'' > 1 {
        di as err "reg_disclose: `e(cmd)' has more than one equation, which reg_disclose does not handle yet"
        di as err "    (csdid's ATT(g,t)s take staggered_disclose, with estat(event) for the event study)"
        exit 198
    }
    local names : colnames `b'

    * ---- the regression's sample
    tempvar touse
    quietly generate byte `touse' = e(sample)
    tempvar wt                                   // the weight, on the sample's rows
    if "`wtype'" != "" quietly generate double `wt' `e(wexp)' if `touse'
    quietly count if `touse'
    local en = r(N)
    if "`wtype'" == "fweight" {                  // e(N) is then the people the rows stand for
        quietly summarize `wt' if `touse', meanonly
        local en = r(sum)
    }
    if `en' != e(N) {
        di as err "reg_disclose: e(sample) does not hold e(N) observations"
        exit 459
    }
    _ms_omit_info `b'
    matrix `om' = r(omit)
    tempvar ysub                                 // ymean(): its rows, inside the sample only
    if `"`ymean'"' != "" {
        capture quietly generate byte `ysub' = (`ymean') if `touse'
        if _rc {
            di as err `"reg_disclose: ymean(`ymean') is not an expression Stata can evaluate on the data"'
            exit 198
        }
    }

    mata: _drd_run()
    return scalar spec = `spec'
    return scalar N = e(N)
    return local release `"`release'"'
    return local support `"`support'"'
    return local sheet `"`sheet'"'
end


capture mata: mata drop _drd_*()
version 17
mata:
mata set matastrict on

// the columns of e(b) the call releases, in e(b)'s order: every plain regressor, or what terms names
real rowvector _drd_columns(string rowvector names, string rowvector terms)
{
    real rowvector pick
    real scalar i, j, found
    string scalar t, plain
    pick = J(1, 0, .)
    if (!cols(terms)) {
        for (i = 1; i <= cols(names); i++) {
            if (names[i] != "_cons" & ustrregexm(names[i], "^(o[.])?[A-Za-z_][A-Za-z0-9_]*$")) pick = pick, i
        }
        return(pick)
    }
    for (j = 1; j <= cols(terms); j++) {
        t = terms[j]
        found = 0
        for (i = 1; i <= cols(names); i++) {
            plain = ustrregexra(ustrregexra(names[i], "^o[.]", ""), "([0-9]+)[a-z]*[.]", "$1.")
            if (names[i] == t | plain == ustrregexra(t, "([0-9]+)[a-z]*[.]", "$1.") |
                (ustrregexm(t, "^i[a-z0-9]*[.]|#") & _dl_level_of(names[i], t))) {
                if (names[i] == "_cons") continue
                if (!anyof(pick, i)) pick = pick, i
                found = 1
            }
        }
        if (!found) {
            errprintf("reg_disclose: %s is not a term of the regression (its terms: %s)\n", t, invtokens(names))
            exit(198)
        }
    }
    return(sort(pick', 1)')
}

void _drd_run()
{
    string scalar release, support, y, touse, desc, cmd, x, nm, label, sheet, id
    string rowvector names, terms, relhead, row, released
    string colvector rel, sup, notes, splits
    real rowvector pick, omitted, counts, B
    real colvector Y, v, sizes, W, C
    real scalar minimum, n, small, ybin, i, k, j, df, b, se, p, spec, df_given, hasdesc, hascode, nr, weighted, start
    real matrix V, dfm
    string matrix vol

    y = st_local("y")
    touse = st_local("touse")
    names = tokens(st_local("names"))
    terms = tokens(st_local("terms"))
    omitted = st_matrix(st_local("om"))
    minimum = _dl_minimum(st_local("level"))
    desc = ustrregexra(st_local("description"), "[\t\r\n]+", " ")
    cmd = ustrregexra(st_global("e(cmdline)"), "[\t\r\n]+", " ")
    hasdesc = (desc != "")
    hascode = (st_local("code") != "")
    _dl_books(st_local("using"), st_local("supportdir"), release, support)
    st_local("release", release)
    st_local("support", support)

    // ---- the tab: started, or checked before anything is added to it
    spec = strtoreal(st_local("spec"))
    sheet = st_local("sheet")
    relhead = _dl_open("reg_disclose", release, support, sheet, st_local("mode"), hasdesc, hascode, spec, start)
    st_local("spec", strofreal(spec))
    st_local("sheet", sheet)
    id = _dl_id(release, sheet)

    // ---- the sample, and what is computed on it
    Y = st_data(., y, touse)
    nr = rows(Y)
    _drd_weights(nr, W, C, weighted)
    n = sum(C)                                   // people: the rows, or with fweight what they stand for
    small = (n < max((15, minimum)))
    ybin = _dl_binary(Y)
    dfm = st_numscalar("e(df_r)")             // none for a model whose test statistic is z
    df = (rows(dfm) ? dfm : .)
    df_given = (df < .)
    B = st_matrix(st_local("b"))
    V = st_matrix(st_local("V"))
    pick = _drd_columns(names, terms)
    vol = J(0, 9, "")                            // the volume ledger's lines: one per released row
    rel = J(0, 1, "")
    sup = J(0, 1, "")
    notes = J(0, 1, "")
    released = J(1, 0, "")
    splits = J(0, 1, "")                         // the 0/1 subsets' N rows, and their counts
    sizes = J(0, 1, .)
    if (ybin) {
        splits = (y + " == 1") \ (y + " == 0")
        sizes = sum(C :* Y) \ (n - sum(C :* Y))
    }

    for (k = 1; k <= cols(pick); k++) {
        i = pick[k]
        nm = names[i]
        if (ustrregexm(nm, "^(o[.])?([A-Za-z_][A-Za-z0-9_]*)$")) {
            x = ustrregexs(2)
            v = st_data(., x, touse)
        }
        else {
            x = ustrregexra(nm, "([0-9]+)([a-z]*)o[.]", "$1$2.")   // 3o.region -> 3.region; 3b.region stays
            v = _dl_indicator(nm, touse, nr)
        }
        counts = _drd_counts(v, Y, ybin, C)
        if (counts[1] < .) {                     // a 0/1 term: its values, and its cells with a 0/1 outcome
            splits = splits \ (x + " == 1") \ (x + " == 0")
            sizes = sizes \ counts[1] \ counts[2]
            if (ybin) {
                splits = splits \ (x + " == 1 & " + y + " == 1") \ (x + " == 1 & " + y + " == 0") \
                                  (x + " == 0 & " + y + " == 1") \ (x + " == 0 & " + y + " == 0")
                sizes = sizes \ counts[5..8]'
            }
        }
        if (omitted[i] & ustrregexm(nm, "(^|#)[0-9]+b[.]") & !ustrregexm(nm, "o[.]")) {
            label = "base level " + x                    // the excluded group: its counts, no estimate
            row = ("", "", "")
            vol = vol \ _dl_vo_line(release, strofreal(spec), label, 0, "a base level: no estimate released", "", ., "")
        }
        else if (omitted[i]) {
            label = "coef on " + x                       // dropped as collinear: released blank
            row = ("", "", "")
            vol = vol \ _dl_vo_line(release, strofreal(spec), label, 0, "dropped as collinear: released blank", "", ., "")
            notes = notes \ (x + " was dropped as collinear, so it is released blank")
        }
        else {
            label = "coef on " + x
            b = B[i]
            se = sqrt(V[i, i])
            p = (se > 0 ? (df_given ? 2 * ttail(df, abs(b / se)) : 2 * normal(-abs(b / se))) : .)
            row = (_dl_num(b), _dl_num(se), _dl_num(p))
            rel = rel \ _dl_rel(relhead, spec, desc, cmd, label,
                                 (small ? ("D", "D", "D") : (_dl_sig(b), _dl_sig(se), _dl_sig(p))))
            sup = sup \ _dl_sup(spec, desc, cmd, label, row, n, counts)
            released = released, x
            notes = notes \ _drd_small(x, y, counts, minimum)
            vol = vol \ _dl_vo_line(release, strofreal(spec), label, (small ? 0 : 1),
                                    (small ? "D: nothing released" :
                                     "a coefficient with its SE and p: one estimate (IV.A; the p is its own t-test's)"), "", ., "")
            continue
        }
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, label, ("", "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, label, row, n, counts)
        notes = notes \ _drd_small(x, y, counts, minimum)
    }

    // ---- the sample count and each 0/1 subset's, and the outcome's mean and SD on the whole sample
    counts = J(1, 2, .), _drd_ycounts(Y, ybin, C), J(1, 4, .)
    if (st_local("count") == "") {
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, "N", (_dl_count(n), "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, "N", (_dl_num(n), "", ""), n, counts)
        vol = vol \ _dl_vo_line(release, strofreal(spec), "N", 1, "the N of a sample: once per sample (IV.A)", "N", ., "")
        for (j = 1; j <= (st_local("release_splits") != "" ? rows(splits) : 0); j++) {   // only when asked for
            rel = rel \ _dl_rel(relhead, spec, desc, cmd, "N if " + splits[j], (_dl_count(sizes[j]), "", ""))
            sup = sup \ _dl_sup(spec, desc, cmd, "N if " + splits[j], (_dl_num(sizes[j]), "", ""), sizes[j], J(1, 8, .))
            vol = vol \ _dl_vo_line(release, strofreal(spec), "N if " + splits[j], 1, "a 0/1 subset's count (IV.A)", "", ., "")
        }
    }
    if (st_local("depvar") == "") _drd_mean(relhead, spec, desc, cmd, y, "", Y, W, C, weighted, ybin, small,
                                            max((15, minimum)), counts, release, rel, sup, vol)
    if (st_local("ymean") != "") _drd_ymean(relhead, spec, desc, cmd, y, Y, W, C, weighted, ybin, minimum, small,
                                            release, rel, sup, vol, splits)

    _dl_close(release, support, sheet, relhead, rel, sup, start)
    printf("{txt}reg_disclose: spec %f, %s on %s -> tab {res}%s{txt} of {res}%s{txt}, {res}%s\n", spec, y,
           (cols(released) ? invtokens(released) : "no coefficients"), sheet, release, support)
    if (rows(vol)) {                             // the volume lines, every one on the spec's sample
        vol[., 7] = J(rows(vol), 1, id + " spec " + strofreal(spec))
        vol[., 8] = J(rows(vol), 1, strofreal(n))
        vol[., 9] = J(rows(vol), 1, _dl_num(_dl_units(st_global("disclose_entity"), st_data(., touse))))
    }
    _dl_vo_save(support, id, vol, start)
    if (st_local("wtype") != "") printf("{txt}reg_disclose: %s: %s; every count is of people%s\n", st_local("wtype"),
        (weighted ? "the outcome's mean and SD are weighted" : (st_local("wtype") == "fweight" ?
         "each row counted as the people it stands for" : "the weights do not vary, so nothing is weighted")),
        (st_local("wtype") == "fweight" ? "" : ", never weighted"))
    if (small) printf("{txt}reg_disclose: {err}%f observations, under the minimum of %f: every estimate is D\n",
                      n, max((15, minimum)))
    for (j = 1; j <= rows(notes); j++) printf("{txt}reg_disclose: %s\n", notes[j])
}

// ymean(exp): the outcome's mean, SD and N on the rows of the sample where exp is true -- release and
// support rows, and the volume lines. Under the minimum, or when the whole sample is, the mean and SD are
// D and the N <15 by the count rule
void _drd_ymean(string rowvector relhead, real scalar spec, string scalar desc, string scalar cmd,
                string scalar y, real colvector Y, real colvector W, real colvector C, real scalar weighted,
                real scalar ybin, real scalar minimum, real scalar small, string scalar release,
                string colvector rel, string colvector sup, string matrix vol, string colvector splits)
{
    string scalar ex, sfx
    real colvector M, Ym, Wm, Cm
    real rowvector counts
    real scalar n, hide
    ex = stritrim(strtrim(st_local("ymean")))
    sfx = " if " + ex
    M = st_data(., st_local("ysub"), st_local("touse"))
    M = (M :!= 0) :& (M :< .)                    // true as Stata's if is: nonzero and not missing
    Ym = select(Y, M)
    Wm = select(W, M)
    Cm = select(C, M)
    n = sum(Cm)
    hide = small | n < max((15, minimum))
    counts = J(1, 2, .), _drd_ycounts(Ym, ybin, Cm), J(1, 4, .)
    _drd_mean(relhead, spec, desc, cmd, y, sfx, Ym, Wm, Cm, weighted, ybin, hide, max((15, minimum)), counts,
              release, rel, sup, vol)
    // its N, unless release_splits has already written the same row (ymean(treat == 0) beside a 0/1 treat)
    if (st_local("count") == "" & !(st_local("release_splits") != "" & anyof(splits, ex))) {
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, "N" + sfx, (_dl_count(n), "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, "N" + sfx, (_dl_num(n), "", ""), n, J(1, 8, .))
        vol = vol \ _dl_vo_line(release, strofreal(spec), "N" + sfx, 1, "a subset's count (IV.A)", "", ., "")
    }
}

// the outcome's mean and SD on the rows Yv -- the sample, or ymean()'s subset (sfx " if exp") -- as release and
// support rows and volume lines; D when hide. A 0/1 outcome's mean is a share, released as the handbook
// releases one (V.B.2): its rounded count of 1s over its rounded N, D with 1s under the minimum, and no SD.
// Its mean to four digits, or its SD, would give both counts unrounded: 0.3134 beside an N of 70 is 21/67.
// Weighted (aweight or pweight that vary, Wv): "weighted mean of y" and "weighted SD of y", and a 0/1
// outcome's share is the weighted one, Sum(wy) / Sum(w), to four digits -- no count can be had from it
// without the weights, which are never released (docs/to_confirm.md). Still D with 1s, as people, under
// the minimum. With fweight, Cv, the rows count as the people they stand for and nothing else changes
void _drd_mean(string rowvector relhead, real scalar spec, string scalar desc, string scalar cmd, string scalar y,
               string scalar sfx, real colvector Yv, real colvector Wv, real colvector Cv, real scalar weighted,
               real scalar ybin, real scalar hide, real scalar need, real rowvector counts, string scalar release,
               string colvector rel, string colvector sup, string matrix vol)
{
    real scalar n, ones, h, est, mu, sd
    string scalar m, s, key, w
    n = sum(Cv)
    w = (weighted ? "weighted " : "")
    m = w + "mean of " + y + sfx
    s = w + "SD of " + y + sfx
    key = (sfx == "" ? "mean of " + y : "")      // the whole sample's mean, counted once however often released
    mu = (rows(Yv) ? quadsum(Wv :* Yv) / quadsum(Wv) : .)
    if (ybin) {
        ones = sum(Cv :* Yv)
        h = hide | ones < need
        // its counts released beside it (release_splits, with the N): the share adds nothing of its own
        est = (h | (!weighted & sfx == "" & st_local("release_splits") != "" & st_local("count") == "") ? 0 : 1)
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, m, ((h ? "D" : (weighted ? _dl_sig(mu) : _dl_share(ones, n))), "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, m, (_dl_num(weighted ? mu : (n ? ones / n : .)), "", ""), n, counts)
        vol = vol \ _dl_vo_line(release, strofreal(spec), m, est,
                                (h ? "D: nothing released" : (weighted ? "a weighted share: one estimate" :
                                 "a share, the quotient of its rounded counts (V.B.2)")), key, ., "")
        return
    }
    sd = _drd_sd(Yv, Wv, mu)
    rel = rel \ _dl_rel(relhead, spec, desc, cmd, m, ((hide ? "D" : _dl_sig(mu)), "", "")) \
                _dl_rel(relhead, spec, desc, cmd, s, ((hide | n < 2 ? "D" : _dl_sig(sd)), "", ""))
    sup = sup \ _dl_sup(spec, desc, cmd, m, (_dl_num(mu), "", ""), n, counts) \
                _dl_sup(spec, desc, cmd, s, (_dl_num(sd), "", ""), n, counts)
    vol = vol \ _dl_vo_line(release, strofreal(spec), m, (hide ? 0 : 1),
                            (hide ? "D: nothing released" : "a mean with its SD: one estimate (C3a)"), key, ., "") \
                _dl_vo_line(release, strofreal(spec), s, 0, "with its mean, one estimate (C3a)", "", ., "")
}

// the SD of Yv as summarize gives it under the same weights: fweight, Sum(w) - 1 below; aweight and pweight
// scaled to add to the rows, so rows - 1. Unweighted, w is 1 and it is the plain SD
real scalar _drd_sd(real colvector Yv, real colvector Wv, real scalar mu)
{
    real scalar ss, nr
    nr = rows(Yv)
    if (nr < 2) return(.)
    ss = quadsum(Wv :* (Yv :- mu) :^ 2)
    if (st_local("wtype") == "fweight") return(sqrt(ss / (quadsum(Wv) - 1)))
    return(sqrt(ss / quadsum(Wv) * nr / (nr - 1)))
}

// the weights on the sample's nr rows: W the regression's, for the outcome's mean and SD, and C what each
// row counts as -- the people it stands for with fweight, else 1. weighted: aweight or pweight that vary.
// Weights that do not vary weight nothing, and the spec is released as an unweighted one
void _drd_weights(real scalar nr, real colvector W, real colvector C, real scalar weighted)
{
    string scalar t
    t = st_local("wtype")
    W = (t != "" ? st_data(., st_local("wt"), st_local("touse")) : J(nr, 1, 1))
    C = (t == "fweight" ? W : J(nr, 1, 1))
    weighted = ((t == "aweight" | t == "pweight") & (nr ? max(W) > min(W) : 0))
    if (!weighted & t != "fweight") W = J(nr, 1, 1)
}

// a 0/1 regressor's counts (N_x1, N_x0), the outcome's (N_y1, N_y0) and the four crossed cells, blank
// where the regressor or the outcome is not 0/1. Each row counts as C people
real rowvector _drd_counts(real colvector v, real colvector Y, real scalar ybin, real colvector C)
{
    real scalar n, ones, ysum, both
    n = sum(C)
    ysum = sum(C :* Y)
    if (!_dl_binary(v)) return((., .), _drd_ycounts(Y, ybin, C), J(1, 4, .))
    ones = sum(C :* v)
    if (!ybin) return((ones, n - ones), (., .), J(1, 4, .))
    both = sum(C :* v :* Y)
    return((ones, n - ones), (ysum, n - ysum), (both, ones - both, ysum - both, n - ones - (ysum - both)))
}

real rowvector _drd_ycounts(real colvector Y, real scalar ybin, real colvector C)
{
    return(ybin ? (sum(C :* Y), sum(C) - sum(C :* Y)) : (., .))
}

// the 0/1 counts under the minimum, as one note for the screen
string colvector _drd_small(string scalar x, string scalar y, real rowvector c, real scalar minimum)
{
    string rowvector cells, under
    real scalar j
    cells = (x + "=1", x + "=0", y + "=1", y + "=0", x + "=1 & " + y + "=1", x + "=1 & " + y + "=0",
             x + "=0 & " + y + "=1", x + "=0 & " + y + "=0")
    under = J(1, 0, "")
    for (j = 1; j <= 8; j++) {
        if (c[j] < minimum) under = under, (cells[j] + " (" + strofreal(c[j]) + ")")
    }
    if (!cols(under)) return(J(0, 1, ""))
    return(x + ": under the minimum of " + strofreal(minimum) + ", in the support file: " + invtokens(under, ", "))
}

end
