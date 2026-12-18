*! distribution_graph_disclose 1.1 -- a variable's distribution, a kernel density or a histogram, redrawn so it
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/distribution_graph_disclose.ado
*  can be released in an FSRDC output request
*
* Typed in the analysis where the graph would be drawn:
*
*     distribution_graph_disclose kdensity price using "$release/figures", newbook sheet("price") over(foreign) supportdir("$support")
*     distribution_graph_disclose histogram mpg using "$release/figures", newsheet over(foreign) supportdir("$support")
*
* Each call writes one graph, a tab of two workbooks of its own (sheet(), else graph1, graph2, ...):
*
*     figures_price.png      drawn from rounded values only, beside the release workbook
*     figures.xlsx           the release: in the graph's tab, every number drawn, rounded, with its counts by
*                            the count rule
*     figures_support.xlsx   the same tab unrounded, with the true counts and the command: never released
*
* The rules (FSRDC Disclosure Avoidance Methods handbook, section III.C, Graphical Output)
*     Graphical output meets the same standards as any other: nothing based on a small sample or cell.
*     A scatterplot of individual observations is generally not permitted (III.C.1): every point is one
*     person's values. A graph requested for release is drawn from rounded estimates -- four significant
*     digits, counts by the count rules -- and its underlying estimates go with it. Minima and maxima are
*     not released (III.A.4), and axis scales use broad rounded numbers. Files are .png, 300 DPI at five
*     inches.
*
* kdensity x [if] [in] [aweight fweight], over(var)
*     A kernel density, by the handbook's rules (III.C.1): 5% of the observations cut from each tail
*     before the density is estimated; the values rounded to four significant digits first; an
*     Epanechnikov kernel, Stata's default, with Stata's default bandwidth, on 50 points between two
*     pseudo-percentile ends: each the mean of the observation at the cut and five on either side, eleven in
*     all (III.A.3), so no point drawn, and neither end of a curve, is an observation's value. A point rests only on the observations within sqrt(5) bandwidths of it, and
*     every point must rest on at least the level's minimum: if one does not, the bandwidth is widened
*     (by a quarter, up to 20 times) until all do. The bandwidth is never released. over() draws one
*     curve for each value of var. Counts are unweighted, though a weighted density is drawn weighted.
*
* histogram x [if] [in], over(var) bins(#)
*     Counts of records in bars, each bar a cell held to the count rules (V.A, V.B.2): every bar of every
*     series holds none (zero is no risk) or at least max(15, the level's minimum) records, released by
*     the count rule and drawn from the rounded counts. The bars are of one round width -- 1, 2, 2.5 or 5
*     times a power of ten -- on edges that are multiples of it, between two pseudo-percentile ends of
*     every series' values together, each the mean of the observation at the 5% cut and five on either
*     side (III.A.3); the two outer bars are open, the first holding every value below its upper edge and
*     the last every value from its lower edge up, so no minimum or maximum is shown (III.A.4) and no edge
*     is an observation's value. The width starts at the round width giving about bins() bars (default 20)
*     and is widened a step at a time until every bar passes; whole numbers are never cut finer than 1.
*     over() draws one series per value of var on the same bars. No weights: a bar is a count of records. The handbook's text on histograms was not to
*     hand when this was written: these are its count rules applied to bars -- check them against the
*     current handbook.
*
* Options
*     using          the release workbook's path, without .xlsx
*     newsheet       the graph as a tab of the workbooks: a new tab, or one of the same name started over
*     newbook        delete both workbooks, and the graphs drawn from them, and start them with this one.
*                    One of the two is required: a graph is a tab of its own, never added to another's
*     sheet()        the tab's name, at most 31 characters, none of [ ] : * ? / \; by default the next
*                    free graphN
*     level()        national (default), state, substate or zip: the minimum count
*     supportdir()   the folder for the support workbook, if not beside the release workbook
*
* Implicit samples (handbook II.B, III.C.1). distribution_graph_disclose checks nothing itself and keeps
* nothing in memory: disclose_check, at the end of the analysis, reads the support workbooks and subtracts their
* released counts -- a graph's N and its bars' or curves' -- within each graph's tab (see disclose_check.ado,
* and the assumptions it rests on there). Each graph also writes its lines of the volume of output beside
* its support workbook, figures_support_volume.csv, each on its sample with that sample's N and, with global
* disclose_entity set, its unique entities: counts, never the rows.
*
* A graph that cannot meet the rules (too few observations for its two ends, a curve that cannot rest on
* the minimum, no width whose bars all pass) stops with an error saying why, and writes nothing.
*
* On the IRE, where pseudop -- the pseudo-quantile program disclosure reviewers have vetted -- is
* installed, both kinds stop (499) before anything is written: their pseudo-percentile ends
* must come from pseudop there. The oi-pseudop skill switches them to it.
*
* r(), e() and the data are as they were. It draws in a frame of its own.

program define distribution_graph_disclose, rclass
    version 17
    gettoken kind 0 : 0
    if inlist("`kind'", "hist", "histo", "histog", "histogr", "histogra") local kind histogram
    if !inlist("`kind'", "kdensity", "histogram") {
        di as err "distribution_graph_disclose: kdensity or histogram, not `kind'"
        exit 198
    }
    if "`kind'" == "kdensity" {
        syntax varname(numeric) [if] [in] [aweight fweight] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) ///
            OVER(varname) LEVel(string) SUPPORTdir(string)]
    }
    else {
        syntax varname(numeric) [if] [in] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) ///
            OVER(varname) BINs(integer 20) LEVel(string) SUPPORTdir(string)]
        if `bins' < 2 {
            di as err "distribution_graph_disclose: bins() is at least 2"
            exit 198
        }
    }
    if "`append'" != "" {
        di as err "distribution_graph_disclose: a graph is a tab of its own: newsheet (a tab of the workbooks) or newbook (start them over)"
        exit 198
    }
    capture which pseudop                        // its ends are pseudo-percentiles: on the IRE, pseudop's
    if !_rc {
        di as err "distribution_graph_disclose: pseudop is installed, so this is the IRE, where a `kind''s pseudo-percentile"
        di as err "    ends must come from pseudop, the program disclosure reviewers have vetted -- not this program's own."
        di as err "    Nothing was written. Run the oi-pseudop skill (/oi-pseudop in Claude Code) to switch to it."
        exit 499
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: st_local("mode", _dl_mode("distribution_graph_disclose"))
    tempname hold
    _return hold `hold'                          // r() as it came, put back below
    capture noisily _dgd_series `kind' `0'
    local rc = _rc
    _return restore `hold'
    if `rc' exit `rc'
    return local sheet `"`sheet'"'
    return local image `"`image'"'
    return local release `"`release'"'
    return local support `"`support'"'
end


* a kernel density's curves or a histogram's series, one for each value of over(): the same samples, then
* each kind's own rules and drawing
program define _dgd_series
    version 17
    gettoken kind 0 : 0
    if "`kind'" == "kdensity" {
        syntax varname(numeric) [if] [in] [aweight fweight] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) ///
            OVER(varname) LEVel(string) SUPPORTdir(string)]
    }
    else {
        syntax varname(numeric) [if] [in] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) ///
            OVER(varname) BINs(integer 20) LEVel(string) SUPPORTdir(string)]
    }
    local x `varlist'
    local w
    if "`weight'" != "" local w = strtrim(subinstr("`exp'", "=", "", 1))
    mata: st_local("minimum", strofreal(_dl_minimum(st_local("level"))))

    * ---- each curve's sample: the rows with a value (and a weight) inside if/in, for each value of over()
    tempvar touse
    mark `touse' `if' `in'
    markout `touse' `x' `w'
    local layers 0
    local ifin = strtrim(`"`if' `in'"')
    if "`over'" == "" {
        local layers 1
        tempvar t1
        quietly generate byte `t1' = `touse'
        local klabel1 = strtrim(`"`x' `ifin'"')
    }
    else {
        markout `touse' `over', strok
        quietly levelsof `over' if `touse', local(values)
        local vl : value label `over'
        foreach v of local values {
            local ++layers
            tempvar t`layers'
            capture confirm string variable `over'
            if _rc {
                quietly generate byte `t`layers'' = `touse' & `over' == `v'
                local text
                if "`vl'" != "" local text : label `vl' `v'
                local klabel`layers' = cond(`"`text'"' != "", `"`text'"', "`over' = `v'")
            }
            else {
                quietly generate byte `t`layers'' = `touse' & `over' == `"`v'"'
                local klabel`layers' `"`over' = `v'"'
            }
        }
    }
    local ktouse
    forvalues j = 1/`layers' {
        local ktouse `ktouse' `t`j''
    }
    local xlab : variable label `x'
    if `"`xlab'"' == "" local xlab `x'
    mata: st_local("xlab", _dl_words(st_local("xlab")))

    mata: _gd_tab()                             // locals sheet, id, release, support, image
    tempname P
    local why
    local call distribution_graph_disclose `kind' `0'
    if "`kind'" == "kdensity" mata: _gd_kd()     // matrix P (series, x, density), local legend, local why
    else mata: _gd_hist()                        // matrix P (series, from, to, count), locals legend width why
    if `"`why'"' != "" {
        di as err `"distribution_graph_disclose: `why': nothing is drawn"'
        exit 459
    }
    tempname fr
    frame create `fr'
    if "`kind'" == "kdensity" {
        capture noisily frame `fr': _gd_kd_draw `P' `"`xlab'"' `"`legend'"' `"`image'"'
    }
    else {
        capture noisily frame `fr': _gd_hist_draw `P' `"`xlab'"' `"`legend'"' `width' `"`image'"'
    }
    local rc = _rc
    frame drop `fr'
    if `rc' exit `rc'
    local what = cond("`kind'" == "kdensity", "kernel density", "histogram")
    di as txt `"distribution_graph_disclose: `what' of `x' -> "' as res `"`image'"' as txt ", tab " as res ///
        `"`sheet'"' as txt " of " as res `"`release'"' as txt ", " as res `"`support'"'
    c_local sheet `"`sheet'"'
    c_local image `"`image'"'
    c_local release `"`release'"'
    c_local support `"`support'"'
end


* the rounded curves in matrix P (series, x, density), drawn into the (empty) current frame and exported:
* each series a line in the paper's colors, no bandwidth shown, broad axis labels
program define _gd_kd_draw
    version 17
    args P xlab legend file
    quietly set obs `= rowsof(`P')'
    quietly generate double s = `P'[_n, 1]
    quietly generate double g = `P'[_n, 2]
    quietly generate double d = `P'[_n, 3]
    local colors `""26 166 154" "247 161 33" "11 59 92" "128 128 128""'
    quietly levelsof s, local(series)
    local plots
    foreach j of local series {
        local c : word `= mod(`j' - 1, 4) + 1' of `colors'
        local plots `plots' (line d g if s == `j', lcolor("`c'") lwidth(medthick))
    }
    twoway `plots', ytitle("Kernel Density", size(small)) xtitle(`"`xlab'"', size(small)) xlabel(#5, nogrid) ///
        ylabel(#5, angle(0) nogrid) plotregion(style(none)) ///
        legend(`legend' ring(0) position(1) cols(1) region(lstyle(none) fcolor(none)) size(small)) ///
        note("5% of observations cut from each tail; the bandwidth is not shown.", size(vsmall)) ///
        graphregion(color(white)) name(__dgr, replace)
    quietly graph export `"`file'"', as(png) width(1500) replace name(__dgr)
    graph drop __dgr
end


* the rounded bars in matrix P (series, from, to, count), drawn into the (empty) current frame and
* exported: each series' bars in the paper's colors, see-through where they overlap, broad axis labels
program define _gd_hist_draw
    version 17
    args P xlab legend width file
    quietly set obs `= rowsof(`P')'
    quietly generate double s = `P'[_n, 1]
    quietly generate double mid = (`P'[_n, 2] + `P'[_n, 3]) / 2
    quietly generate double c = `P'[_n, 4]
    local colors `""26 166 154" "247 161 33" "11 59 92" "128 128 128""'
    quietly levelsof s, local(series)
    local plots
    foreach j of local series {
        local col : word `= mod(`j' - 1, 4) + 1' of `colors'
        local plots `plots' (bar c mid if s == `j', barwidth(`width') fcolor("`col'%45") lcolor("`col'") lwidth(medthin))
    }
    local leg off
    if `: word count `series'' > 1 local leg `legend' ring(0) position(1) cols(1) region(lstyle(none) fcolor(none)) size(small)
    twoway `plots', ytitle("Count", size(small)) xtitle(`"`xlab'"', size(small)) xlabel(#5, nogrid) ///
        ylabel(#5, angle(0) nogrid) plotregion(style(none)) legend(`leg') ///
        note("Counts rounded; the first and last bars hold every value below and above them.", size(vsmall)) ///
        graphregion(color(white)) name(__dgr, replace)
    quietly graph export `"`file'"', as(png) width(1500) replace name(__dgr)
    graph drop __dgr
end


capture mata: mata drop _gd_*()
version 17
mata:
mata set matastrict on

// the graph's tab and where its files go: locals sheet, id, release, support and image (_dl_tab:
// newbook deletes the workbooks and their graphs first; newsheet starts the tab over when it is there)
void _gd_tab()
{
    string scalar release, support, sheet
    _dl_books(st_local("using"), st_local("supportdir"), release, support)
    sheet = st_local("sheet")
    (void) _dl_tab("distribution_graph_disclose", release, support, sheet, st_local("mode"), "graph")
    st_local("sheet", sheet)
    st_local("id", _dl_id(release, sheet))
    st_local("release", release)
    st_local("support", support)
    st_local("image", _dl_beside(release, sheet, ".png"))
}

// the sample the volume lines that follow rest on (a curve, or the whole graph when part is ""): its name,
// rows and unique entities, in locals _gd_sname, _gd_sn and _gd_sent
void _gd_sample(string scalar part, real colvector sample)
{
    st_local("_gd_sname", st_local("id") + (part != "" ? ": " + part : ""))
    st_local("_gd_sn", strofreal(sum(sample)))
    st_local("_gd_sent", _dl_num(_dl_units(st_global("disclose_entity"), sample)))
}

// a volume-ledger line of this graph (a curve's, when part is given), on the sample _gd_sample last named
string rowvector _gd_vo(string scalar part, string scalar stat, real scalar n, string scalar why, string scalar dedupe)
{
    string rowvector v
    v = _dl_vo_line(st_local("id"), part, stat, n, why, dedupe,
                    strtoreal(st_local("_gd_sn")), st_local("_gd_sname"))
    v[9] = st_local("_gd_sent")
    return(v)
}

// the kernel densities, by the handbook's rules (III.C.1; see the top of this file): each curve's tails
// cut, values rounded, an Epanechnikov density on 50 points between pseudo-percentile ends, every point resting
// on at least the level's minimum of observations, widening the bandwidth until each does. Writes the
// two files; the rounded curves go to matrix P, the legend to local legend; local why says why nothing
// can be drawn
void _gd_kd()
{
    string rowvector tus
    string colvector rel, sup
    string scalar xv, wv, label, legend, j
    real scalar L, s, i, n, nt, cut, need, h, tries, lo, hi, m, q1, q3, a, b
    real colvector x, w, o, grid, f, cnt, u, xs, kept, keptall, keptseries, one
    real matrix P
    string matrix curves, vol
    string scalar part
    xv = st_local("x")
    wv = st_local("w")
    tus = tokens(st_local("ktouse"))
    need = strtoreal(st_local("minimum"))
    L = cols(tus)
    if (!L) {
        st_local("why", "no observations")
        return
    }
    P = J(0, 3, .)
    curves = J(0, 3, "")
    keptall = keptseries = J(0, 1, .)
    legend = "order("
    rel = _dl_row(("", "kernel density of " + xv))
    sup = rel
    for (s = 1; s <= L; s++) {
        j = strofreal(s)
        x = st_data(., xv, tus[s])
        w = (wv == "" ? J(rows(x), 1, 1) : st_data(., wv, tus[s]))
        n = rows(x)
        // ---- 5% of the observations off each tail, by rank, before the density
        o = order((x, (1::n)), (1, 2))          // ties in row order: the same rows cut every run
        cut = floor(0.05 * n)
        xs = _dl_round_v(x[o])                   // every value in order, rounded: the ends' neighbours
        if (n - 2 * cut < 2 * need) {
            st_local("why", "series " + j + ": " + strofreal(n) + " observations, too few to cut 5% from each " +
                     "tail and keep a density of at least " + strofreal(need) + " at every point")
            return
        }
        o = o[|cut + 1 \ n - cut|]
        kept = selectindex(st_data(., tus[s]))[o]   // the curve's rows, for the implicit-sample checks
        x = _dl_round_v(x[o])                    // four significant digits before the density
        w = w[o]
        nt = rows(x)
        // ---- 50 points between pseudo-percentile ends (handbook III.A.3): each the mean of the observation
        //      at the cut and five on either side, eleven in all, the two sets apart, so neither end is one
        //      observation's value
        a = max((1, cut + 1 - 5))
        b = min((n, n - cut + 5))
        if (a + 10 >= b - 10) {
            st_local("why", "series " + j + ": " + strofreal(n) + " observations, too few for two ends of eleven each")
            return
        }
        lo = mean(xs[|a \ a + 10|])
        hi = mean(xs[|b - 10 \ b|])
        if (lo >= hi) {
            st_local("why", "series " + j + ": its values are too close together for a curve")
            return
        }
        grid = rangen(lo, hi, 50)
        // ---- Stata's default bandwidth, widened until every point rests on the minimum
        u = sort(x, 1)
        q1 = u[max((1, ceil(0.25 * nt)))]
        q3 = u[max((1, ceil(0.75 * nt)))]
        m = min((sqrt(variance(x)), (q3 - q1) / 1.349))
        if (m <= 0) m = sqrt(variance(x))
        if (m <= 0) {
            st_local("why", "series " + j + ": every value is the same, so there is no density to draw")
            return
        }
        h = 0.9 * m * nt^(-0.2)
        cnt = J(50, 1, .)
        for (tries = 0; tries <= 20; tries++) {
            for (i = 1; i <= 50; i++) cnt[i] = sum(abs(grid[i] :- x) :< sqrt(5) * h)
            if (min(cnt) >= need) break
            h = h * 1.25
        }
        if (min(cnt) < need) {
            st_local("why", "series " + j + ": some point rests on fewer than " + strofreal(need) +
                     " observations at any bandwidth tried")
            return
        }
        f = J(50, 1, .)
        for (i = 1; i <= 50; i++) {
            u = (grid[i] :- x) / h
            f[i] = sum(w :* (abs(u) :< sqrt(5)) :* (0.75 :* (1 :- u:^2 / 5) / sqrt(5))) / (sum(w) * h)
        }
        // ---- the files' rows, and what is drawn
        label = stritrim(_dl_words(subinstr(st_local("klabel" + j), char(34), "")))   // numbers in it rounded
        legend = legend + j + " " + char(34) + label + char(34) + " "
        rel = rel \ _dl_row(("series " + j + " label", label)) \ _dl_row(("series " + j + " N", _dl_count(nt)))
        sup = sup \ _dl_row(("series " + j + " label", label)) \ _dl_row(("series " + j + " N", _dl_num(nt))) \
              _dl_row(("series " + j + " observations before the tails were cut", _dl_num(n))) \
              _dl_row(("series " + j + " bandwidth", _dl_num(h))) \
              _dl_row(("series " + j + " lower end, the mean of observations", strofreal(a) + " to " + strofreal(a + 10))) \
              _dl_row(("series " + j + " upper end, the mean of observations", strofreal(b - 10) + " to " + strofreal(b)))
        for (i = 1; i <= 50; i++) {
            rel = rel \ _dl_row(("series " + j + " point " + strofreal(i) + " x", _dl_sig(grid[i]))) \
                        _dl_row(("series " + j + " point " + strofreal(i) + " density", _dl_sig(f[i])))
            sup = sup \ _dl_row(("series " + j + " point " + strofreal(i) + " x", _dl_num(grid[i]))) \
                        _dl_row(("series " + j + " point " + strofreal(i) + " density", _dl_num(f[i]))) \
                        _dl_row(("series " + j + " point " + strofreal(i) + " N", _dl_num(cnt[i])))
        }
        P = P \ (J(50, 1, s), _dl_round_v(grid), _dl_round_v(f))
        curves = curves \ (j, label, "density of " + xv + (wv != "" ? " [" + wv + "]" : "") + " on " +
                            strofreal(lo, "%21.0g") + " to " + strofreal(hi, "%21.0g") + " at " + strofreal(h, "%21.0g"))
        keptall = keptall \ kept
        keptseries = keptseries \ J(rows(kept), 1, s)
    }
    sup = sup \ _dl_row(("point minimum", strofreal(need))) \ _dl_row(("command", st_local("call")))
    st_local("legend", legend + ")")
    st_matrix(st_local("P"), P)
    _dl_xl_put(st_local("release"), st_local("sheet"), _dl_cells(rel), 1)
    _dl_xl_put(st_local("support"), st_local("sheet"), _dl_cells(sup), 1)

    // ---- the volume of output: each curve's lines on its sample after the cut
    for (s = 1; s <= L; s++) {
        one = J(st_nobs(), 1, 0)
        one[select(keptall, keptseries :== s)] = J(sum(keptseries :== s), 1, 1)
        part = "series " + curves[s, 1] + " (" + curves[s, 2] + ")"
        _gd_sample(part, one)
        vol = _gd_vo(part, "series " + curves[s, 1] + " label", 0, "a name: not an estimate", "") \
              _gd_vo(part, "series " + curves[s, 1] + " N", 1, "the N of a sample: once per sample (IV.A)", "N")
        for (i = 1; i <= 50; i++) {
            vol = vol \ _gd_vo(part, "series " + curves[s, 1] + " point " + strofreal(i) + " x", 1,
                               "a point of the curve: one estimate (IV.A, every grid point)", "") \
                        _gd_vo(part, "series " + curves[s, 1] + " point " + strofreal(i) + " density", 0, "with its x, one point", "")
        }
        _dl_vo_save(st_local("support"), st_local("id"), vol, s == 1)
    }
}

// a round width, as its digits and power of ten (m, k): the smallest of 1, 2, 2.5 and 5 times a power of
// ten that is at least r
real rowvector _gd_nice(real scalar r)
{
    real scalar k, m
    real rowvector ladder
    ladder = (1, 2, 2.5, 5, 10)
    k = floor(log10(r))
    m = ladder[min(selectindex(ladder :>= r / 10^k - 1e-9))]
    return(m == 10 ? (1, k + 1) : (m, k))
}

// the next round width up: 1 -> 2 -> 2.5 -> 5 -> 10
real rowvector _gd_wider(real rowvector mk)
{
    return(mk[1] == 1 ? (2, mk[2]) : (mk[1] == 2 ? (2.5, mk[2]) : (mk[1] == 2.5 ? (5, mk[2]) : (1, mk[2] + 1))))
}

// i widths of (m, k), as the double nearest the decimal: 0.3, never 0.30000000000000004, so every edge is
// the round number it is written as
real scalar _gd_times(real scalar i, real rowvector mk)
{
    return(strtoreal(strofreal(i * mk[1], "%21.0g") + "e" + strofreal(mk[2])))
}

// each bar's count of x: the first bar every value below e[1], the last every value from e[K-1] up
real colvector _gd_bars(real colvector x, real colvector e)
{
    real colvector below
    real scalar j, K
    K = rows(e) + 1
    below = J(K - 1, 1, .)
    for (j = 1; j < K; j++) below[j] = sum(x :< e[j])
    return(below[1] \ (K > 2 ? below[|2 \ K - 1|] - below[|1 \ K - 2|] : J(0, 1, .)) \ rows(x) - below[K - 1])
}

// a width or an edge as the round number it is: .2, never .2000000000000000111 (%21.0g writes every digit
// of the double)
string scalar _gd_round_text(real scalar x)
{
    return(strtrim(strofreal(x, "%21.15g")))
}

// a bar's count by the count rule; an empty bar is released as 0, which is no risk (handbook V.A)
string scalar _gd_barcount(real scalar c)
{
    return(c == 0 ? "0" : _dl_count(c))
}

// the histogram, by the handbook's rules (see the top of this file): bars of one round width, on edges that
// are multiples of it, between pseudo-percentile ends of every series' values together, the two outer bars
// open; every bar of every series empty or at least the minimum, the width widened until each is. Writes
// the two files; the bars, their rounded counts, go to matrix P (series, from, to, count); local why says
// why nothing can be drawn
void _gd_hist()
{
    string rowvector tus
    string colvector rel, sup
    string matrix vol, curves
    string scalar xv, label, legend, j, part, bar
    real scalar L, s, i, n, cut, need, lo, hi, a, b, w, s0, K, tries, bad
    real rowvector mk
    real colvector x, xs, e, from, to
    real matrix C, P
    xv = st_local("x")
    need = max((15, strtoreal(st_local("minimum"))))
    L = strtoreal(st_local("layers"))
    tus = tokens(st_local("ktouse"))

    // ---- the ends: pseudo-percentiles at 5% and 95% of every series' values together (handbook III.A.3),
    //      each the mean of the observation at the cut and five on either side, rounded first
    xs = _dl_round_v(sort(st_data(., xv, st_local("touse")), 1))
    n = rows(xs)
    cut = floor(0.05 * n)
    a = max((1, cut + 1 - 5))
    b = min((n, n - cut + 5))
    if (a + 10 >= b - 10) {
        st_local("why", strofreal(n) + " observations, too few for two ends of eleven each")
        return
    }
    lo = mean(xs[|a \ a + 10|])
    hi = mean(xs[|b - 10 \ b|])
    if (lo >= hi) {
        st_local("why", "the values are too close together for bars")
        return
    }

    // ---- the width: round, and widened until no bar of any series holds fewer than the minimum (but none)
    mk = _gd_nice((hi - lo) / strtoreal(st_local("bins")))
    // whole numbers (a size, a count of years) are never cut finer than 1: the bars between them would be empty
    x = st_data(., xv, st_local("touse"))
    if (all(x :== floor(x)) & _gd_times(1, mk) < 1) mk = (1, 0)
    for (tries = 0; tries <= 40; tries++) {
        w = _gd_times(1, mk)
        s0 = floor(lo / w)
        K = ceil(hi / w) - s0
        if (K < 2) break
        e = J(K - 1, 1, .)
        for (i = 1; i < K; i++) e[i] = _gd_times(s0 + i, mk)
        C = J(K, L, .)
        for (s = 1; s <= L; s++) C[., s] = _gd_bars(st_data(., xv, tus[s]), e)
        bad = sum((C :> 0) :& (C :< need))
        if (!bad) break
        mk = _gd_wider(mk)
    }
    if (K < 2 | bad) {
        st_local("why", "no width gives two bars or more with every bar of every series empty or at least " +
                 strofreal(need) + " observations")
        return
    }
    from = _gd_times(s0, mk) \ e
    to = e \ _gd_times(s0 + K, mk)

    // ---- the files' rows, and what is drawn
    rel = _dl_row(("", "histogram of " + xv)) \ _dl_row(("bin width", _gd_round_text(w))) \
          _dl_row(("outer bars", "open: bar 1 holds every value below its upper edge, bar " + strofreal(K) +
                   " every value from its lower edge up"))
    for (i = 1; i <= K; i++) {
        rel = rel \ _dl_row(("bar " + strofreal(i) + " from", _gd_round_text(from[i]))) \
                    _dl_row(("bar " + strofreal(i) + " to", _gd_round_text(to[i])))
    }
    sup = rel \ _dl_row(("lower end, the mean of observations", strofreal(a) + " to " + strofreal(a + 10) +
                         ": " + _dl_num(lo))) \
                _dl_row(("upper end, the mean of observations", strofreal(b - 10) + " to " + strofreal(b) +
                         ": " + _dl_num(hi)))
    P = J(0, 4, .)
    curves = J(0, 2, "")
    legend = "order("
    for (s = 1; s <= L; s++) {
        j = strofreal(s)
        label = stritrim(_dl_words(subinstr(st_local("klabel" + j), char(34), "")))
        legend = legend + j + " " + char(34) + label + char(34) + " "
        n = sum(C[., s])
        rel = rel \ _dl_row(("series " + j + " label", label)) \ _dl_row(("series " + j + " N", _dl_count(n)))
        sup = sup \ _dl_row(("series " + j + " label", label)) \ _dl_row(("series " + j + " N", _dl_num(n)))
        for (i = 1; i <= K; i++) {
            bar = "series " + j + " bar " + strofreal(i) + " N"
            rel = rel \ _dl_row((bar, _gd_barcount(C[i, s])))
            sup = sup \ _dl_row((bar, _dl_num(C[i, s])))
            P = P \ (s, from[i], to[i], strtoreal(subinstr(_gd_barcount(C[i, s]), ",", "")))
        }
        curves = curves \ (j, label)
    }
    sup = sup \ _dl_row(("bar minimum", strofreal(need))) \ _dl_row(("command", st_local("call")))
    st_local("legend", legend + ")")
    st_local("width", _gd_round_text(w))
    st_matrix(st_local("P"), P)
    _dl_xl_put(st_local("release"), st_local("sheet"), _dl_cells(rel), 1)
    _dl_xl_put(st_local("support"), st_local("sheet"), _dl_cells(sup), 1)

    // ---- the volume of output: each series' lines on its sample
    for (s = 1; s <= L; s++) {
        part = "series " + curves[s, 1] + " (" + curves[s, 2] + ")"
        _gd_sample(part, st_data(., tus[s]))
        vol = _gd_vo(part, "series " + curves[s, 1] + " label", 0, "a name: not an estimate", "") \
              _gd_vo(part, "series " + curves[s, 1] + " N", 1, "the N of a sample: once per sample (IV.A)", "N")
        for (i = 1; i <= K; i++) {
            vol = vol \ _gd_vo(part, "series " + curves[s, 1] + " bar " + strofreal(i) + " N", 1,
                               "a bar's count (IV.A)", "")
        }
        _dl_vo_save(st_local("support"), st_local("id"), vol, s == 1)
    }
}

end
