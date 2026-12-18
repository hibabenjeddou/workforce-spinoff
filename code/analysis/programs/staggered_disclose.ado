*! staggered_disclose 1.0 -- a staggered event study's or difference-in-differences' estimates, rounded and
*! written for an FSRDC output request, each with the rows it rests on
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/staggered_disclose.ado
*
* Typed right after the estimator it discloses, in place of reg_disclose:
*
*     eventstudyinteract y rel_m3 rel_m2 rel_0 rel_1 rel_2, cohort(g) control_cohort(never) absorb(i.id i.year)
*     staggered_disclose rel_m3 rel_m2 rel_0 rel_1 rel_2 using "$release/tables", newsheet sheet("event study") cohort(g) time(year)
*
*     csdid y, ivar(id) time(year) gvar(g) notyet
*     staggered_disclose using "$release/tables", newsheet sheet("did")
*     staggered_disclose using "$release/tables", append sheet("event study") estat(event)
*
*     did_imputation y id year g, horizons(0/3) pretrends(2)
*     staggered_disclose using "$release/tables", append sheet("event study") cohort(g) time(year)
*
* What each releases, as the command prints it:
*     eventstudyinteract   each relative-period estimate, e(b_iw) (not e(b), the interacted regression's), on
*                          the treated that many periods from treatment. It keeps no record of its cohort:
*                          without cohort() and time(), only the dummies' own cells are counted, and a note
*                          says so
*     csdid                each ATT(g,t), g2003:t_2002_2003: cohort 2003 in 2003; its base period and its
*                          controls (never, or not yet, treated) in both periods as cell rows. The wgt
*                          equation, weights, is never released
*     csdid, estat(event)  Tm3 ... Tp3, the treated that many periods before or after treatment, and Pre_avg
*                          and Post_avg, every period they average. estat(event, window(-2 2)) for a window;
*                          staggered_disclose runs estat itself
*     did_imputation       tau0, tau1 ... on the treated h periods after treatment, pre1 ... h before; or a
*                          single tau, on every treated row after treatment
*     regress, reghdfe     an event study of relative-period dummies, with cohort() and time(): the dummies,
*                          and the never treated and the periods with no dummy as cell rows
*
* A two-by-two difference-in-differences run by regress (y on treat, post and their product), or any other
* regression without cohort(): reg_disclose.
*
* Options: reg_disclose's (using, append|newsheet|newbook, sheet(), spec(), release_splits, nocount, nodepvar, ymean(),
* description(), code, level(), supportdir()), and
*     cohort() time()  the period each unit is first treated (0 or missing for never) and each row's
*                      period. With them, every cell no released estimate is of gets a row with its counts
*                      and no estimate: the never treated, and the treated in each period from treatment with
*                      no estimate, the excluded one too (handbook III.B, "regardless of estimator used").
*                      Required after did_imputation, which keeps no record of its variables; csdid's are
*                      read from its own results
*     estat()          after csdid: the aggregation to release, estat(event) or estat(event, window(-3 3))
*
* The release and support tabs are reg_disclose's, spec by spec, and stack with its; each estimate counts
* one toward the volume of output, each cell row none, written beside the support workbook. The
* implicit-sample checks run in disclose_check, at the end of the analysis, from the support workbooks. Weights, prefixes (by:,
* svy:) and estat's posted results (estat event, post, which keep no sample) are not handled. Its Mata
* functions are _sd_*, apart from reg_disclose's _drd_*.

program define staggered_disclose, rclass
    version 17
    local who staggered_disclose
    syntax [anything(name=terms)] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) SPEC(integer 0) ///
        release_splits noCOUNT noDEPvar YMEAN(string) DESCription(string) CODE LEVel(string) SUPPORTdir(string) ///
        COHort(varname numeric) TIme(varname numeric) ESTat(string)]

    if `spec' < 0 {
        di as err "`who': spec() is a positive number"
        exit 198
    }
    if "`e(cmd)'" == "" {
        di as err "`who': no estimation results; run the regression first"
        exit 301
    }
    if "`e(prefix)'" != "" {
        di as err "`who': `e(cmd)' ran under `e(prefix)', which `who' does not handle yet"
        exit 198
    }
    if "`e(wtype)'" != "" {
        di as err "`who': the regression is weighted, which `who' does not handle yet"
        exit 198
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: st_local("mode", _dl_mode(st_local("who")))

    * ---- the estimates: e(b) and e(V), or for a staggered event study its own (kind; see _sd_cell)
    local kind
    capture confirm matrix e(b_iw)
    if !_rc local kind iw                        // eventstudyinteract: its estimates are e(b_iw), e(b) the interacted regression's
    if "`e(cmd)'" == "csdid" local kind csdid
    if "`e(cmd)'" == "did_imputation" local kind imputation
    if "`e(cmd)'" == "estat" {
        di as err "`who': these are estat's posted results, without the sample: run `who' on csdid's own,"
        di as err "with estat(event) for the event-time estimates"
        exit 198
    }
    if `"`estat'"' != "" & "`kind'" != "csdid" {
        di as err "`who': estat() is for csdid's results"
        exit 198
    }
    local notyet 0
    if "`kind'" == "csdid" {
        mata: st_local("y", tokens(ustrregexra(st_global("e(cmdline)"), "[,\[].*$", ""))[2])
        if "`cohort'" == "" local cohort `e(ggroup)'
        if "`time'" == "" {
            mata: st_local("time", ustrregexm(st_global("e(cmdline)"), "[ ,]t(i(me?)?)?[(] *([A-Za-z_][A-Za-z0-9_]*) *[)]") ? ustrregexs(3) : "")
        }
        local notyet = "`e(control_group)'" == "Not yet Treated"
    }
    else local y `e(depvar)'
    if `: word count `y'' != 1 {
        di as err "`who': `e(cmd)' has no single outcome in e(depvar)"
        exit 198
    }
    if inlist("`kind'", "csdid", "imputation") & ("`cohort'" == "" | "`time'" == "") {
        di as err "`who': `e(cmd)' keeps no record of its cohort and time variables: name them with cohort() and time()"
        exit 198
    }
    if "`kind'" == "iw" & "`cohort'" == "" {
        di as txt "`who': eventstudyinteract keeps no record of its cohort: name it with cohort() and time() to"
        di as txt "    check the never-treated group and the periods with no estimate (handbook III.B)"
    }
    if ("`cohort'" == "") != ("`time'" == "") {
        di as err "`who': cohort() and time() go together"
        exit 198
    }
    tempname b V om
    if "`kind'" == "iw" {
        matrix `b' = e(b_iw)
        matrix `V' = e(V_iw)
    }
    else if `"`estat'"' != "" {
        gettoken agg : estat, parse(" ,")
        if "`agg'" != "event" {
            di as err "`who': estat(`estat'): only csdid's event aggregation is handled yet"
            exit 198
        }
        quietly estat `estat'
        matrix `b' = r(b)
        matrix `V' = r(V)
    }
    else {
        matrix `b' = e(b)
        matrix `V' = e(V)
    }
    if "`kind'" == "csdid" & `"`estat'"' == "" {
        mata: _sd_attgt()                      // the ATT(g,t)s, without the wgt equation: weights, not estimates
    }
    else {
        local eqs : coleq `b'
        if `: word count `: list uniq eqs'' > 1 {
            di as err "`who': `e(cmd)' has more than one equation, which `who' does not handle yet"
            exit 198
        }
        local names : colnames `b'
    }

    * ---- a staggered estimator's results, or an event study run by regress or reghdfe that names its cohort
    if "`kind'" == "" & "`cohort'" == "" {
        di as err "`who': `e(cmd)' is not a staggered estimator: use reg_disclose (an event study run by regress or reghdfe names its cohort() and time())"
        exit 198
    }

    * ---- the regression's sample
    tempvar touse
    quietly generate byte `touse' = e(sample)
    quietly count if `touse'
    if r(N) != e(N) {
        di as err "`who': e(sample) does not hold e(N) observations"
        exit 459
    }
    _ms_omit_info `b'
    matrix `om' = r(omit)
    tempvar ysub                                 // ymean(): its rows, inside the sample only
    if `"`ymean'"' != "" {
        capture quietly generate byte `ysub' = (`ymean') if `touse'
        if _rc {
            di as err `"`who': ymean(`ymean') is not an expression Stata can evaluate on the data"'
            exit 198
        }
    }

    mata: _sd_run()
    return scalar spec = `spec'
    return scalar N = e(N)
    return local release `"`release'"'
    return local support `"`support'"'
    return local sheet `"`sheet'"'
end


capture mata: mata drop _sd_*()
version 17
mata:
mata set matastrict on

// the columns of e(b) the call releases, in e(b)'s order: every plain regressor (every estimate, for an
// event study's own), or what terms names
real rowvector _sd_columns(string rowvector names, string rowvector terms, real scalar all)
{
    real rowvector pick
    real scalar i, j, found
    string scalar t, plain
    pick = J(1, 0, .)
    if (!cols(terms)) {
        for (i = 1; i <= cols(names); i++) {
            if (names[i] != "_cons" & (all | ustrregexm(names[i], "^(o[.])?[A-Za-z_][A-Za-z0-9_]*$"))) pick = pick, i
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
            errprintf(st_local("who") + ": %s is not a term of the regression (its terms: %s)\n", t, invtokens(names))
            exit(198)
        }
    }
    return(sort(pick', 1)')
}

void _sd_run()
{
    string scalar release, support, y, touse, desc, cmd, x, nm, label, kind, sheet, id
    string rowvector names, terms, relhead, row, released, instd
    string colvector rel, sup, notes, splits
    string matrix extra
    real rowvector pick, omitted, counts, B
    real colvector Y, v, sizes, two, G, T
    real scalar minimum, n, small, ybin, i, k, j, df, b, se, p, spec, df_given, hasdesc, hascode, event, start
    real matrix V, dfm, sets, cells
    string matrix vol

    y = st_local("y")
    touse = st_local("touse")
    kind = st_local("kind") + (st_local("estat") != "" ? " event" : "")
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
    relhead = _dl_open(st_local("who"), release, support, sheet, st_local("mode"), hasdesc, hascode, spec, start)
    st_local("spec", strofreal(spec))
    st_local("sheet", sheet)
    id = _dl_id(release, sheet)

    // ---- the sample, and what is computed on it
    Y = st_data(., y, touse)
    n = rows(Y)
    small = (n < max((15, minimum)))
    ybin = _dl_binary(Y)
    dfm = st_numscalar("e(df_r)")             // none for a model whose test statistic is z
    df = (rows(dfm) ? dfm : .)
    df_given = (df < .)
    B = st_matrix(st_local("b"))
    V = st_matrix(st_local("V"))
    event = (st_local("cohort") != "")
    if (event) {                                 // never treated: a cohort of 0 or missing
        G = st_data(., st_local("cohort"), touse)
        G = editmissing(G, 0)
        T = st_data(., st_local("time"), touse)
    }
    pick = _sd_columns(names, terms, anyof(("csdid", "csdid event", "imputation"), kind))
    vol = J(0, 9, "")                            // the volume ledger's lines: one per released row
    rel = J(0, 1, "")
    sup = J(0, 1, "")
    notes = J(0, 1, "")
    released = J(1, 0, "")
    splits = J(0, 1, "")                         // the 0/1 subsets' N rows, and their counts
    sizes = J(0, 1, .)
    if (ybin) {
        splits = (y + " == 1") \ (y + " == 0")
        sizes = sum(Y) \ (n - sum(Y))
    }
    // the sets a reader sees inside the sample, which a cell row would only repeat (_sd_extra): a 0/1 outcome at
    // 1, and each released 0/1 term at 1 (an outcome or regressor of two other values counts as 0/1,
    // handbook III.B). Not an instrumented variable: only the second stage is released
    instd = tokens(st_global("e(instd)"))
    sets = J(n, 0, .)
    two = _sd_two(Y)
    if (rows(two)) {
        sets = sets, (Y :== two[2])
    }

    for (k = 1; k <= cols(pick); k++) {
        i = pick[k]
        nm = names[i]
        if (anyof(("csdid", "csdid event", "imputation"), kind)) {
            x = nm                                // the rows the estimate rests on, from cohort and time
            v = _sd_cell(kind, nm, names[pick], G, T)
        }
        else if (ustrregexm(nm, "^(o[.])?([A-Za-z_][A-Za-z0-9_]*)$")) {
            x = ustrregexs(2)
            v = st_data(., x, touse)
        }
        else {
            x = ustrregexra(nm, "([0-9]+)([a-z]*)o[.]", "$1$2.")   // 3o.event -> 3.event; 3b.event stays
            v = _dl_indicator(nm, touse, n)
        }
        counts = _sd_counts(v, Y, ybin)
        two = _sd_two(v)
        if (rows(two) & !anyof(instd, x) & !(omitted[i] & !ustrregexm(nm, "(^|#)[0-9]+b[.]"))) {
            sets = sets, (v :== two[2])
        }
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
            notes = notes \ _sd_small(x, y, counts, minimum)
            vol = vol \ _dl_vo_line(release, strofreal(spec), label, (small ? 0 : 1),
                                    (small ? "D: nothing released" :
                                     "a coefficient with its SE and p: one estimate (IV.A; the p is its own t-test's)"), "", ., "")
            continue
        }
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, label, ("", "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, label, row, n, counts)
        notes = notes \ _sd_small(x, y, counts, minimum)
    }

    // ---- an event study's cells with no estimate of their own: the never treated, the treated in each
    //      period no estimate is released for (the excluded one), and for an ATT(g,t) its base period and its
    //      controls. Each gets a row with its counts and no estimate, as a base level does (handbook III.B)
    if (event) {
        cells = _sd_extra(kind, names[pick], G, T, strtoreal(st_local("notyet")), st_local("cohort"),
                           st_local("time"), sets, extra)
        for (j = 1; j <= cols(cells); j++) {
            v = cells[., j]
            counts = _sd_counts(v, Y, ybin)
            sets = sets, v
            label = "cell " + extra[j, 1]
            rel = rel \ _dl_rel(relhead, spec, desc, cmd, label, ("", "", ""))
            sup = sup \ _dl_sup(spec, desc, cmd, label, ("", "", ""), n, counts)
            vol = vol \ _dl_vo_line(release, strofreal(spec), label, 0, "a cell's counts, for review: no estimate released", "", ., "")
            notes = notes \ _sd_small(extra[j, 1], y, counts, minimum)
        }
    }

    // ---- the sample count and each 0/1 subset's, and the outcome's mean and SD on the whole sample
    counts = J(1, 2, .), _sd_ycounts(Y, ybin), J(1, 4, .)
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
    if (st_local("depvar") == "") _sd_mean(relhead, spec, desc, cmd, y, "", Y, ybin, small, max((15, minimum)),
                                            counts, release, rel, sup, vol)
    if (st_local("ymean") != "") _sd_ymean(relhead, spec, desc, cmd, y, Y, ybin, minimum, small, release,
                                            rel, sup, vol, splits)

    _dl_close(release, support, sheet, relhead, rel, sup, start)
    printf("{txt}" + st_local("who") + ": spec %f, %s on %s -> tab {res}%s{txt} of {res}%s{txt}, {res}%s\n", spec, y,
           (cols(released) ? invtokens(released) : "no coefficients"), sheet, release, support)
    if (rows(vol)) {                             // the volume lines, every one on the spec's sample
        vol[., 7] = J(rows(vol), 1, id + " spec " + strofreal(spec))
        vol[., 8] = J(rows(vol), 1, strofreal(n))
        vol[., 9] = J(rows(vol), 1, _dl_num(_dl_units(st_global("disclose_entity"), st_data(., touse))))
    }
    _dl_vo_save(support, id, vol, start)
    if (small) printf("{txt}" + st_local("who") + ": {err}%f observations, under the minimum of %f: every estimate is D\n",
                      n, max((15, minimum)))
    for (j = 1; j <= rows(notes); j++) printf("{txt}" + st_local("who") + ": %s\n", notes[j])
}

// csdid's ATT(g,t)s: b and V without the wgt equation, which holds the weights estat aggregates with, and
// the names as eq:name (g2003:t_2002_2003)
void _sd_attgt()
{
    string matrix stripe
    real colvector keep
    real matrix V
    stripe = st_matrixcolstripe(st_local("b"))
    keep = selectindex(stripe[., 1] :!= "wgt")
    st_matrix(st_local("b"), st_matrix(st_local("b"))[keep'])
    st_matrixcolstripe(st_local("b"), stripe[keep, .])
    V = st_matrix(st_local("V"))[keep, keep]
    st_matrix(st_local("V"), V)
    st_matrixcolstripe(st_local("V"), stripe[keep, .])
    st_matrixrowstripe(st_local("V"), stripe[keep, .])
    st_local("names", invtokens((stripe[keep, 1] :+ ":" :+ stripe[keep, 2])'))
}

// the relative period an event-time estimate is of: csdid's estat event Tm2, Tp0; did_imputation's
// tau0 (h periods after) and pre1 (before); else missing
real scalar _sd_rel(string scalar kind, string scalar nm)
{
    if (kind == "csdid event" & ustrregexm(nm, "^T([mp])([0-9]+)$")) {
        return((ustrregexs(1) == "m" ? -1 : 1) * strtoreal(ustrregexs(2)))
    }
    if (kind == "imputation" & ustrregexm(nm, "^tau([0-9]+)$")) return(strtoreal(ustrregexs(1)))
    if (kind == "imputation" & ustrregexm(nm, "^pre([0-9]+)$")) return(-strtoreal(ustrregexs(1)))
    return(.)
}

// the rows an event study's estimate rests on, its cell: for csdid's ATT(g,t), cohort g in period t; for an
// event-time estimate, the treated that many periods from treatment; for an average (Pre_avg, Post_avg, or
// did_imputation's single tau), the treated in every period it averages
real colvector _sd_cell(string scalar kind, string scalar nm, string rowvector released, real colvector G,
                         real colvector T)
{
    real colvector tr, R, v
    real scalar j, k
    tr = (G :!= 0)
    R = T :- G
    if (kind == "csdid" & ustrregexm(nm, "^g([0-9]+):t_([0-9]+)_([0-9]+)$")) {
        return((G :== strtoreal(ustrregexs(1))) :& (T :== strtoreal(ustrregexs(3))))
    }
    if (kind == "imputation" & nm == "tau") return(tr :& (R :>= 0))
    if (kind == "csdid event" & (nm == "Pre_avg" | nm == "Post_avg")) {
        v = J(rows(G), 1, 0)
        for (j = 1; j <= cols(released); j++) {
            k = _sd_rel(kind, released[j])
            if (k < . & (nm == "Pre_avg" ? k < 0 : k >= 0)) v = v :| (tr :& (R :== k))
        }
        return(v)
    }
    k = _sd_rel(kind, nm)
    if (k < .) return(tr :& (R :== k))
    errprintf(st_local("who") + ": which rows %s rests on is not known: release the estimates %s names\n", nm, kind)
    exit(198)
}

// an event study's cells no released estimate is of (_sd_run): the never treated, as a whole; then for
// csdid's ATT(g,t)s each one's base period and its controls in both periods, else the treated in each
// period from treatment. Not a cell that is empty, the whole sample, or one of sets or its complement.
// Their labels go to extra, a row each: in it, out of it
real matrix _sd_extra(string scalar kind, string rowvector released, real colvector G, real colvector T,
                       real scalar notyet, string scalar cname, string scalar tname, real matrix sets,
                       string matrix extra)
{
    real colvector tr, R, rels, ctrl, v
    real matrix cand, out
    string matrix lab
    string scalar who, here
    real scalar j, k, g, a, b, seen
    real rowvector at
    tr = (G :!= 0)
    R = T :- G
    cand = !tr
    lab = (cname + " never treated", cname + " treated")
    if (kind == "csdid") {

        for (j = 1; j <= cols(released); j++) {
            if (!ustrregexm(released[j], "^g([0-9]+):t_([0-9]+)_([0-9]+)$")) continue
            g = strtoreal(ustrregexs(1))
            a = strtoreal(ustrregexs(2))
            b = strtoreal(ustrregexs(3))
            here = cname + " == " + strofreal(g) + " & " + tname + " == " + strofreal(a)
            cand = cand, ((G :== g) :& (T :== a))
            lab = lab \ (here, "not " + here)
            ctrl = (!tr :| (notyet :& (G :> max((a, b))))) :& (G :!= g)
            who = (notyet ? "(" + cname + " == 0 | " + cname + " > " + strofreal(max((a, b))) + ") & " + cname +
                            " != " + strofreal(g) : cname + " == 0")
            at = (a, b)
            for (k = 1; k <= 2; k++) {
                here = "controls " + who + " & " + tname + " == " + strofreal(at[k])
                cand = cand, (ctrl :& (T :== at[k]))
                lab = lab \ (here, "not " + here)
            }
        }
    }
    else {
        rels = uniqrows(select(R, tr))
        for (j = 1; j <= rows(rels); j++) {
            here = cname + " treated & " + tname + " - " + cname + " == " + strofreal(rels[j])
            cand = cand, (tr :& (R :== rels[j]))
            lab = lab \ (here, "not " + here)
        }
    }
    out = J(rows(G), 0, .)
    extra = J(0, 2, "")
    for (j = 1; j <= cols(cand); j++) {
        v = cand[., j]
        if (!sum(v) | sum(v) == rows(v)) continue
        seen = 0
        for (k = 1; k <= cols(sets) & !seen; k++) seen = all(v :== sets[., k]) | all(v :== (1 :- sets[., k]))
        for (k = 1; k <= cols(out) & !seen; k++) seen = all(v :== out[., k])
        if (seen) continue
        out = out, v
        extra = extra \ lab[j, .]
    }
    return(out)
}

// a variable's two values, low then high, when it takes exactly two in the sample; else nothing. In one
// pass, not a sort: most regressors are continuous
real colvector _sd_two(real colvector v)
{
    real scalar lo, hi
    lo = min(v)
    hi = max(v)
    if (lo == hi | !all((v :== lo) :| (v :== hi))) return(J(0, 1, .))
    return(lo \ hi)
}

// ymean(exp): the outcome's mean, SD and N on the rows of the sample where exp is true -- release and
// support rows, and the volume lines. Under the minimum, or when the whole sample is, the mean and SD are
// D and the N <15 by the count rule
void _sd_ymean(string rowvector relhead, real scalar spec, string scalar desc, string scalar cmd,
                string scalar y, real colvector Y, real scalar ybin, real scalar minimum, real scalar small,
                string scalar release, string colvector rel, string colvector sup, string matrix vol,
                string colvector splits)
{
    string scalar ex, sfx
    real colvector M, Ym
    real rowvector counts
    real scalar n, hide
    ex = stritrim(strtrim(st_local("ymean")))
    sfx = " if " + ex
    M = st_data(., st_local("ysub"), st_local("touse"))
    M = (M :!= 0) :& (M :< .)                    // true as Stata's if is: nonzero and not missing
    Ym = select(Y, M)
    n = rows(Ym)
    hide = small | n < max((15, minimum))
    counts = J(1, 2, .), _sd_ycounts(Ym, ybin), J(1, 4, .)
    _sd_mean(relhead, spec, desc, cmd, y, sfx, Ym, ybin, hide, max((15, minimum)), counts, release, rel, sup, vol)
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
// Its mean to four digits, or its SD, would give both counts unrounded: 0.3134 beside an N of 70 is 21/67
void _sd_mean(string rowvector relhead, real scalar spec, string scalar desc, string scalar cmd, string scalar y,
               string scalar sfx, real colvector Yv, real scalar ybin, real scalar hide, real scalar need,
               real rowvector counts, string scalar release, string colvector rel, string colvector sup,
               string matrix vol)
{
    real scalar n, ones, h, est
    string scalar m, s, key
    n = rows(Yv)
    m = "mean of " + y + sfx
    s = "SD of " + y + sfx
    key = (sfx == "" ? "mean of " + y : "")      // the whole sample's mean, counted once however often released
    if (ybin) {
        ones = sum(Yv)
        h = hide | ones < need
        // its counts released beside it (release_splits, with the N): the share adds nothing of its own
        est = (h | (sfx == "" & st_local("release_splits") != "" & st_local("count") == "") ? 0 : 1)
        rel = rel \ _dl_rel(relhead, spec, desc, cmd, m, ((h ? "D" : _dl_share(ones, n)), "", ""))
        sup = sup \ _dl_sup(spec, desc, cmd, m, (_dl_num(n ? ones / n : .), "", ""), n, counts)
        vol = vol \ _dl_vo_line(release, strofreal(spec), m, est,
                                (h ? "D: nothing released" : "a share, the quotient of its rounded counts (V.B.2)"), key, ., "")
        return
    }
    rel = rel \ _dl_rel(relhead, spec, desc, cmd, m, ((hide ? "D" : _dl_sig(n ? mean(Yv) : .)), "", "")) \
                _dl_rel(relhead, spec, desc, cmd, s, ((hide | n < 2 ? "D" : _dl_sig(sqrt(variance(Yv)))), "", ""))
    sup = sup \ _dl_sup(spec, desc, cmd, m, (_dl_num(n ? mean(Yv) : .), "", ""), n, counts) \
                _dl_sup(spec, desc, cmd, s, (_dl_num(n > 1 ? sqrt(variance(Yv)) : .), "", ""), n, counts)
    vol = vol \ _dl_vo_line(release, strofreal(spec), m, (hide ? 0 : 1),
                            (hide ? "D: nothing released" : "a mean with its SD: one estimate (C3a)"), key, ., "") \
                _dl_vo_line(release, strofreal(spec), s, 0, "with its mean, one estimate (C3a)", "", ., "")
}

// a 0/1 regressor's counts (N_x1, N_x0), the outcome's (N_y1, N_y0) and the four crossed cells, blank
// where the regressor or the outcome is not 0/1
real rowvector _sd_counts(real colvector v, real colvector Y, real scalar ybin)
{
    real scalar n, ones, ysum, both
    n = rows(v)
    ysum = sum(Y)
    if (!_dl_binary(v)) return((., .), _sd_ycounts(Y, ybin), J(1, 4, .))
    ones = sum(v)
    if (!ybin) return((ones, n - ones), (., .), J(1, 4, .))
    both = sum(v :* Y)
    return((ones, n - ones), (ysum, n - ysum), (both, ones - both, ysum - both, n - ones - (ysum - both)))
}

real rowvector _sd_ycounts(real colvector Y, real scalar ybin)
{
    return(ybin ? (sum(Y), rows(Y) - sum(Y)) : (., .))
}

// the 0/1 counts under the minimum, as one note for the screen
string colvector _sd_small(string scalar x, string scalar y, real rowvector c, real scalar minimum)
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
