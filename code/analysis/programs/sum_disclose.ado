*! sum_disclose 1.3 -- summary statistics of variables, rounded and written for an FSRDC output request
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/sum_disclose.ado
*
* Typed in the analysis where the summary table would be made:
*
*     sum_disclose income_rank commute_minutes short_commute using "$release/tables", newsheet sheet("sum") supportdir("$support")
*     sum_disclose black employed hh_income using "$release/tables", append sheet("sum") by(hope6) entity(pik project_id)
*
* or, as reg_disclose follows a regression, on the line after a summarize or count that sum_record ran:
*
*     sum_record: summarize black employed hh_income if hope6 == 1
*     sum_disclose using "$release/tables", append sheet("sum") entity(pik project_id)
*
* Each call adds one spec to a tab of two workbooks, in the same layout as reg_disclose's (they may even
* share a tab):
*
*     tables.xlsx           the release request: in each tab, spec, statistic, estimate, se, p, rounded
*     tables_support.xlsx   the same tabs, the same rows unrounded, with the count behind each, and a 0/1
*                           variable's counts at 1 and 0. Submitted as support; never released
*
*     spec,statistic,estimate,se,p
*     1,mean of income_rank,0.4304,0.01260,
*     1,SD of income_rank,0.06902,,
*     1,N of income_rank,30,,
*     1,mean of short_commute,0.4667,,
*     1,N of short_commute == 1,70,,
*     1,N of short_commute,150,,
*     2,mean of black if hope6 == 1,0.6213,,
*     ...
*     2,N unique pik if hope6 == 1,"4,800",,
*
* For each variable -- and with by(), in each group too -- over the observations where it is not missing,
* inside if/in:
*
*     a variable that is not 0/1   its mean (with the mean's standard error, SD / sqrt(N)), its SD and its N
*     a 0/1 variable               its share of 1s, the count of 1s and its N. The share is the quotient of
*                                  the two counts, each rounded by the count rule (handbook V.B.2), so a
*                                  reader can rebuild it from the counts released beside it. No SD or SE:
*                                  either would give the share unrounded
*
* then, with entity(), the group's count of unique values of each entity variable: the unique people,
* households or projects in each column of a Table 1, its last panel.
*
* The support tab has reg_disclose's columns: support_N is the variable's N, and for a 0/1 variable N_x1
* and N_x0 are its counts at 1 and at 0. The rest are blank.
*
* Options
*     varlist        the numeric variables to summarize
*     using          the release workbook's path, without .xlsx
*     append         add this spec to the tab, starting it (and the workbooks) when it is not there
*     newsheet       start the tab with this spec: a new tab, or one of the same name started over
*     newbook        delete both workbooks and start them with this tab. One of the three is required
*     sheet()        the tab's name, at most 31 characters, none of [ ] : * ? / \. By default append
*                    adds to the workbook's last tab, and newsheet and newbook start the next free SheetN
*     by(var)        also each value of var: a column per group in a summary table. var may be numeric or
*                    text; the group's statistics are labelled "if var == value"
*     entity(vars)   count each one's unique values in each group, as an N unique row: the people, households,
*                    firms or projects behind the rows. The first is the unit the level's minimum applies to
*                    (below); with person-year rows, name the person first. May be text
*     spec(#)        the spec's number; by default one more than the highest in the tab
*     nocount        leave out the N rows of the variables (not entity()'s)
*     description()  text for the spec, in a description column
*     code           the sum_disclose command line, in a code column. The support tab always carries it
*     level()        national (default), state, substate or zip: the minimum count
*     supportdir()   the folder for the support workbook, if not beside the release workbook
*     implicit       write the spec to the support tab only, never released: for a sample the analysis
*                    implies but the checks below cannot see, as a difference with an earlier request
*     median         a pseudo-median of each variable that is not 0/1, after its SD: "pseudo-median of x".
*                    The same as quantiles(50)
*     quantiles()    pseudo-quantiles of each variable that is not 0/1, after its SD: percentiles from 0 to
*                    100, as 25 or p25, and min, median and max -- quantiles(min 25 median 75 max) or
*                    quantiles(1 2 5 95 98 99). Named "pseudo-p25 of x", "pseudo-median of x", and
*                    "pseudo-minimum of x" and "pseudo-maximum of x" for the lowest and highest eleven,
*                    released only where all eleven are one value (below)
*     zeromedian     a pseudo-median over every row of the group, a missing value counted as 0: "pseudo-median of
*                    x with zeros" -- a median with zeros, as for an income or a score where none is a zero.
*                    Its N is the group's rows, and it is D where they are under the minimum
*
* What is done to each number: means, their standard errors and SDs to four significant digits; counts by
* the count rule (<15, then the nearest 10 / 50 / 100 / 500 / 1,000); a share as above. A variable is
* released as D in a group where
*     it has fewer than 15 observations, or the level's minimum   a count under 15 is released as <15, and
*                                                                 what rests on it suppressed (V.B.2)
*     entity()'s first variable has fewer unique values than      the cell size in entities: 3 national,
*     the level's minimum                                         10 state, 20 substate, 100 zip (V.A)
*     for a 0/1 variable, its count of 1s is under 15, or the     the share's numerator is then <15, and
*     level's minimum                                             the share suppressed with it (V.B.2)
* No minimum, maximum or true percentile is released: a minimum or maximum is one observation's value
* (handbook III.A.4), and so is a true median or percentile. A quantile is released only as a
* pseudo-quantile (III.A.3): the mean of the observation at the quantile's place in the sorted values and
* five on either side, eleven in all -- at the ends, the lowest or highest eleven -- as
* distribution_graph_disclose takes its pseudo-percentile ends; rounded to four significant digits and
* suppressed as the mean is. Where eleven or more share the value -- whole-number scores -- it is that value,
* which is no single observation's. A pseudo-minimum or pseudo-maximum is released only so: where the
* lowest (highest) eleven are one value, eleven or more share the minimum (maximum), and it is that value
* (protocol 4); otherwise it is D. Two pseudo-quantiles of one variable in one group share no observation
* (protocol 3): where a quantile's eleven reach into those of the one below it -- p1 and p2 of a few
* hundred -- it is released as D, unless either window is one value all eleven share. The handbook asks of
* pseudo-quantiles made other than with pseudop, the vetted program on the IRE, for "evidence that all
* rules were followed": beside the support workbook, tables_support_pseudo.csv has a line for each -- its tab, its N, the
* window's first and last places in the sorted values, the eleven values and their mean. On the IRE, where
* pseudop is installed, median, quantiles() and zeromedian stop (499) before anything is written, and point
* to the oi-pseudop skill, which switches them to pseudop.
* Rounding and suppression are the only methods: no noise is added (the handbook's noisy proportion is not
* an option here).
*
* Columns that overlap -- a matched control group inside everyone not treated -- are not by() groups: write
* each with its own if, as its own spec. What lies between them -- the unmatched -- can be had by
* subtraction, so it is an implicit sample (handbook II.B), held to the same rules as a released cell.
* disclose_check, at the end of the analysis, finds it from the support workbooks alone: everyone not treated
* less the matched, two released counts in this file subtracted (see disclose_check.ado, and the
* assumptions it rests on there). Each call also writes its lines of the volume of output beside the
* support workbook, tables_support_volume.csv, each on its variable's rows in its group, with their N and unique
* entities (entity()'s first variable, else $disclose_entity): counts, never the rows.
*
* AFTER SUM_RECORD
*
* With no variables, sum_disclose discloses what the line before it recorded (sum_record.ado): the
* summarize's variables over its if and in, or a count's rows. It stops when there is no record; when r()
* is no longer the one the recorded command left -- an r-class command ran in between, so the line before
* was not the recorded one; and when its own N, mean and SD of the last variable are not the command's --
* the data changed in between. Every row carries the record's if ("mean of black if hope6 == 1"), so each
* column of a loop is a spec of its own, told apart in the files; with by(), each group's is added to it
* ("if hope6 == 1 & female == 0"). A count releases its rows' N ("N if hope6 == 1") -- each group's, with
* by() -- and entity()'s unique counts: a Table 1's counts panel. if and in come from the record; every
* other option is taken here. A record is used once.
*
* NUMBERS THE ANALYSIS COMPUTED
*
* Above, sum_disclose computes each group's numbers from the data. Two ways leave that to the analysis, and
* sum_disclose only rounds and suppresses what it computed (and, like reg_disclose, never estimates):
*
*     sum_record: by county, sort: summarize credit_score if race == "Black"
*     sum_disclose using "$release/tables", append sheet("counties") entity(pik)
*
* A recorded by: line: each group's N, mean and SD are what summarize gave it (see sum_record.ado), labelled
* "if <the record's if> & county == value". There is no everyone row: record a plain summarize for that.
* by() beside it stops. A 0/1 variable's count of 1s is its N times its mean. What summarize does not give
* is still counted here, from the data the record's rows are in: entity()'s unique entities, and median's
* pseudo-medians. And it stops when the last group's numbers, recomputed, are not what summarize gave: the
* data changed in between.
*
*     collapse (mean) m=credit_score (sd) s=credit_score (count) n=credit_score (sum) u=first, by(county)
*     sum_disclose using "$release/tables", append sheet("counties") table(credit_score) by(county) mean(m) sd(s) obs(n) ///
*         units(u) entity(pik) sample(race == "Black")
*
* table(x): the data in memory is a table the analysis made, one row per group -- collapse's output, or
* statsby's, or anything with the columns. table() names the variable the rows are labelled with; by()
* the group column; mean(), obs() and sd() its mean, N and SD; with entity(), units() each group's count
* of unique entities, which the analysis counts too (u above: the sum of a first-row tag). sample() is the
* if the table was made over, for the labels ("if race == "Black" & county == ..."). binary: the variable is
* 0/1, so its mean is a share, released from its rounded count of 1s (obs x mean) over its rounded N. Each
* row is suppressed as a by() group is. No pseudo-median: a table holds no observations. Nothing in it can
* be checked against the data, so the support tab's numbers are the table's: make it with the same if
* the release says.
*
* The data are as they were. Weights are not handled yet.

program define sum_disclose, rclass
    version 17
    syntax [varlist(numeric default=none)] [if] [in] using/ [, APPend NEWSheet NEWBook REPlace SHEET(string) ///
        BY(varname) ENTity(string) ///
        SPEC(integer 0) noCOUNT DESCription(string) CODE LEVel(string) SUPPORTdir(string) IMPLicit ///
        MEDian ZEROmedian QUANTiles(string) TABle(name) MEAN(varname numeric) SD(varname numeric) OBS(varname numeric) ///
        UNITS(varname numeric) SAMPle(string) BINary]

    local call = strtrim(`"sum_disclose `0'"')
    if "`table'" != "" {                         // a table the analysis made: one row per group, computed
        if "`varlist'`if'`in'" != "" | "`by'" == "" | "`mean'" == "" | "`obs'" == "" {
            di as err "sum_disclose: table(x) releases the data in memory as made by collapse, one row per group:"
            di as err "    by(group) mean(var) obs(var), and sd(var) units(var); no variables, if or in"
            exit 198
        }
        if `"`median'`zeromedian'`quantiles'"' != "" {
            di as err "sum_disclose: a table holds no observations to take a pseudo-quantile of"
            exit 198
        }
        if `: word count `entity'' > 1 | ("`entity'" != "" & "`units'" == "") {
            di as err "sum_disclose: with table(), entity() names one entity, and units() its count in each group"
            exit 198
        }
        capture mata: _dl_loaded()
        if _rc {
            quietly findfile _disclose_lib.ado
            quietly run `"`r(fn)'"'
        }
        mata: st_local("mode", _dl_mode("sum_disclose"))
        mata: _dsd_table()
        return scalar spec = `spec'
        return local release `"`release'"'
        return local support `"`support'"'
        return local sheet `"`sheet'"'
        exit
    }
    if "`entity'" != "" unab entity : `entity'   // variables here; with table() only a name for the counts
    local which                                  // after sum_record: summarize or count
    local recby                                  // after sum_record: by var: -- the groups are the record's
    if "`varlist'" == "" {                       // the record's variables, if and in, read before r() moves
        if `"`if'`in'"' != "" {
            di as err "sum_disclose: after sum_record the rows are the recorded command's: put if and in on that line"
            exit 198
        }
        mata: _dsd_recorded()
        if "`varlist'" != "" {
            capture confirm numeric variable `varlist'
            if _rc {
                di as err "sum_disclose: the variables sum_record summarized are no longer there: `varlist'"
                exit 111
            }
        }
        local call `"`reccall'; `call'"'
        if "`recby'" != "" {
            if "`by'" != "" {
                di as err "sum_disclose: the groups are the recorded line's (by `recby':): leave out by()"
                exit 198
            }
            local by `recby'
        }
    }
    if "`which'" == "count" & `"`median'`zeromedian'`quantiles'"' != "" {
        di as err "sum_disclose: median, zeromedian and quantiles() are of variables; a count has none"
        exit 198
    }
    local qlist                                  // the pseudo-quantiles, as percentiles 0-100: median is 50
    if "`median'" != "" local qlist 50
    foreach w of local quantiles {
        local q = lower("`w'")
        if inlist("`q'", "min", "minimum") local q 0
        else if inlist("`q'", "med", "median") local q 50
        else if inlist("`q'", "max", "maximum") local q 100
        else if ustrregexm("`q'", "^p[0-9.]+$") local q = substr("`q'", 2, .)
        capture confirm number `q'
        if _rc local q -1
        if !inrange(`q', 0, 100) {
            di as err "sum_disclose: quantiles() takes percentiles from 0 to 100 (25 or p25), min, median and max, not `w'"
            exit 198
        }
        local qlist `qlist' `q'
    }
    if `"`qlist'`zeromedian'"' != "" {          // on the IRE, a quantile comes from pseudop, the vetted program
        capture which pseudop
        if !_rc {
            di as err "sum_disclose: pseudop is installed, so this is the IRE, where a quantile must come from pseudop,"
            di as err "    the program disclosure reviewers have vetted -- not sum_disclose's own pseudo-quantiles."
            di as err "    Nothing was written. Run the oi-pseudop skill (/oi-pseudop in Claude Code) to switch to it."
            exit 499
        }
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: st_local("mode", _dl_mode("sum_disclose"))
    if `spec' < 0 {
        di as err "sum_disclose: spec() is a positive number"
        exit 198
    }
    if "`by'" != "" & `: list by in varlist' {
        di as err "sum_disclose: by(`by') is one of the variables summarized"
        exit 198
    }

    * ---- the rows inside if/in; each variable then has its own observations, where it is not missing
    marksample touse, novarlist
    if "`which'" != "" mata: _dsd_guard()
    if "`by'" != "" markout `touse' `by', strok
    local groups                                 // by()'s values, each after a char(31): text may hold spaces
    if "`recby'" != "" mata: _dsd_recgroups()    // the record's groups, in its order
    else if "`by'" != "" {
        quietly levelsof `by' if `touse', local(values)
        foreach v of local values {
            local groups `"`groups'`=char(31)'`v'"'
        }
    }
    capture confirm string variable `by'
    local bytext = "`by'" != "" & _rc == 0

    mata: _dsd_run()
    return scalar spec = `spec'
    return local release `"`release'"'
    return local support `"`support'"'
    return local sheet `"`sheet'"'
end


capture mata: mata drop _dsd_*()
capture mata: mata drop _sum_vo()
version 17
mata:
mata set matastrict on

// A spec is made in two steps: _dsd_cells makes each group's rows -- each released row beside its support
// row, and its volume lines -- and _dsd_write numbers them and adds them to the tab. The rows (R):
// statistic, the release's estimate, se and p, the support's, support_N and the support's eight counts.
// The volume lines (V): statistic, count, why, dedupe class, the group's if, sample N and sample entities

void _dsd_run()
{
    string scalar release, support, sheet, touse, by, desc, cmd, suffix, recif, recin, which, part
    string rowvector vars, relhead, ents
    string colvector groups
    string matrix R, V, P, RB, S
    real colvector inside, g
    real rowvector binary
    real scalar minimum, spec, hasdesc, hascode, k, bytext, implicit, recorded, start

    vars = tokens(st_local("varlist"))
    ents = tokens(st_local("entity"))
    touse = st_local("touse")
    by = st_local("by")
    bytext = strtoreal(st_local("bytext"))
    implicit = (st_local("implicit") != "")
    minimum = _dl_minimum(st_local("level"))
    desc = ustrregexra(st_local("description"), "[\t\r\n]+", " ")
    cmd = stritrim(ustrregexra(st_local("call"), "[\t\r\n]+", " "))   // one line, single spaces
    hasdesc = (desc != "")
    hascode = (st_local("code") != "")
    _dl_books(st_local("using"), st_local("supportdir"), release, support)
    st_local("release", release)
    st_local("support", support)

    spec = strtoreal(st_local("spec"))
    sheet = st_local("sheet")
    relhead = _dl_open("sum_disclose", release, support, sheet, st_local("mode"), hasdesc, hascode, spec, start)
    st_local("spec", strofreal(spec))
    st_local("sheet", sheet)

    // a 0/1 variable is one over the whole sample, so every group gets the same rows for it
    binary = _dsd_binary(vars, touse)

    // after sum_record, every row carries the record's if and in, each group's added to them; a count's
    // rows are its N. Else rows are labelled with by()'s groups alone
    which = st_local("which")
    recif = (which != "" ? stritrim(strtrim(ustrregexra(st_local("if"), "[\t\r\n]+", " "))) : "")
    recin = (which != "" ? strtrim(st_local("in")) : "")
    recif = (recif != "" ? " " + recif : "")
    recin = (recin != "" ? " " + recin : "")

    // ---- the groups: everyone, then each value of by()
    groups = tokens(st_local("groups"), char(31))
    groups = "" \ (cols(groups) ? select(groups, groups :!= char(31))' : J(0, 1, ""))
    R = J(0, 16, "")
    V = J(0, 7, "")
    P = J(0, 6, "")
    RB = _dsd_recorded_by()                      // after a by: record, each group's results: no everyone
    recorded = (st_local("recby") != "")
    for (k = (recorded ? 2 : 1); k <= rows(groups); k++) {
        if (k == 1) {
            inside = J(sum(st_data(., touse)), 1, 1)
            part = ""
        }
        else if (bytext) {
            inside = st_sdata(., by, touse) :== groups[k]
            part = by + " == " + char(34) + groups[k] + char(34)
        }
        else {
            g = st_data(., by, touse)
            inside = g :== strtoreal(groups[k])
            part = by + " == " + groups[k]
        }
        suffix = recif + (part == "" ? "" : (recif != "" ? " & " : " if ") + part) + recin
        S = (recorded ? select(RB[., 2..5], RB[., 1] :== groups[k]) : J(0, 4, ""))
        _dsd_cells(vars, ents, touse, inside, suffix, binary, minimum, which == "count", implicit, R, V, P, S)
    }
    if (recorded) rmexternal("_sum_record_by")   // used once, with its record
    _dsd_write(release, support, sheet, relhead, spec, desc, cmd, R, V, P, implicit, start)
    printf("{txt}sum_disclose: spec %f, %s%s -> tab {res}%s{txt} of {res}%s{txt}%s{res}%s\n", spec,
           (which == "count" ? "the count" : invtokens(vars)) + recif + recin,
           (by != "" ? " by " + by : ""), sheet, (implicit ? "" : release), (implicit ? "implicit, support only: " : ", "), support)
}

// table(x): the data in memory is a table the analysis made -- collapse (mean) m=x (sd) s=x (count) n=x,
// by(g) -- one row per group, every number computed by the analysis. Each row is released as a group of
// x, labelled "if [sample &] g == value": its mean (with SE, SD / sqrt(N), when sd() is given), SD and N,
// and with entity() its units() count of unique entities. binary: x is 0/1, its mean a share, released
// as its rounded count of 1s (mean x N) over its rounded N. Suppressed as a by() group is
void _dsd_table()
{
    string scalar release, support, sheet, desc, cmd, by, x, sample, label, sfx, e, why
    string rowvector relhead
    string colvector g
    string matrix R, V, P
    real colvector M, N, SD, U
    real scalar minimum, need, spec, hasdesc, hascode, implicit, bin, k, n, m, sd, u, small, hide, ones, se, start
    real rowvector counts

    x = st_local("table")
    by = st_local("by")
    sample = stritrim(strtrim(st_local("sample")))
    e = st_local("entity")
    bin = (st_local("binary") != "")
    implicit = (st_local("implicit") != "")
    minimum = _dl_minimum(st_local("level"))
    need = max((15, minimum))
    desc = ustrregexra(st_local("description"), "[\t\r\n]+", " ")
    cmd = stritrim(ustrregexra(st_local("call"), "[\t\r\n]+", " "))
    hasdesc = (desc != "")
    hascode = (st_local("code") != "")
    _dl_books(st_local("using"), st_local("supportdir"), release, support)
    st_local("release", release)
    st_local("support", support)

    g = (st_isstrvar(by) ? st_sdata(., by) : strofreal(st_data(., by), "%21.0g"))
    if (rows(uniqrows(g)) != rows(g)) {
        errprintf("sum_disclose: table(): %s has a value on more than one row; a table has one row per group\n", by)
        exit(459)
    }
    M = st_data(., st_local("mean"))
    N = editmissing(st_data(., st_local("obs")), 0)
    SD = (st_local("sd") != "" ? st_data(., st_local("sd")) : J(rows(g), 1, .))
    U = (e != "" ? editmissing(st_data(., st_local("units")), 0) : J(rows(g), 1, .))

    spec = strtoreal(st_local("spec"))
    sheet = st_local("sheet")
    relhead = _dl_open("sum_disclose", release, support, sheet, st_local("mode"), hasdesc, hascode, spec, start)
    st_local("spec", strofreal(spec))
    st_local("sheet", sheet)
    R = J(0, 16, "")
    V = J(0, 7, "")
    P = J(0, 6, "")
    for (k = 1; k <= rows(g); k++) {
        sfx = " if " + (sample != "" ? sample + " & " : "") + by + " == " +
              (st_isstrvar(by) ? char(34) + g[k] + char(34) : g[k])
        n = N[k]
        m = M[k]
        sd = SD[k]
        u = U[k]
        small = (n < need) | (e != "" ? u < minimum : 0)
        if (bin) {
            ones = round(m * n)
            hide = small | ones < need
            counts = (ones, n - ones), J(1, 6, .)
            label = "mean of " + x + sfx
            R = R \ _dsd_row(label, ((hide ? "D" : _dl_share(ones, n)), "", ""), (_dl_num(m), "", ""), n, counts)
            if (!implicit) V = V \ _dsd_vol(label, (hide | st_local("count") == "" ? 0 : 1),
                (hide ? "D: nothing released" : "a share, the quotient of its two released counts: no estimate of its own"),
                "", sfx, n, u)
            if (st_local("count") == "") {
                label = "N of " + x + " == 1" + sfx
                R = R \ _dsd_row(label, (_dl_count(ones), "", ""), (_dl_num(ones), "", ""), n, counts)
                if (!implicit) V = V \ _dsd_vol(label, 1, "a count: the share's numerator", "", sfx, n, u)
            }
        }
        else {
            hide = small
            counts = J(1, 8, .)
            se = (sd < . & n > 0 ? sd / sqrt(n) : .)
            label = "mean of " + x + sfx
            R = R \ _dsd_row(label, ((hide ? "D" : _dl_sig(m)), (se < . ? (hide ? "D" : _dl_sig(se)) : ""), ""),
                             (_dl_num(m), _dl_num(se), ""), n, counts)
            if (!implicit) V = V \ _dsd_vol(label, (hide ? 0 : 1),
                (hide ? "D: nothing released" : "a mean with its SE and SD: one estimate (C3a)"), "mean of " + x, sfx, n, u)
            if (st_local("sd") != "") {
                label = "SD of " + x + sfx
                R = R \ _dsd_row(label, ((hide | sd >= . ? "D" : _dl_sig(sd)), "", ""), (_dl_num(sd), "", ""), n, counts)
                if (!implicit) V = V \ _dsd_vol(label, 0, "with its mean, one estimate (C3a)", "", sfx, n, u)
            }
        }
        if (st_local("count") == "") {
            label = "N of " + x + sfx
            R = R \ _dsd_row(label, (_dl_count(n), "", ""), (_dl_num(n), "", ""), n, counts)
            if (!implicit) V = V \ _dsd_vol(label, 1, "the N of a sample (IV.A)", "N", sfx, n, u)
        }
        if (e != "") {
            label = "N unique " + e + sfx
            R = R \ _dsd_row(label, (_dl_count(u), "", ""), (_dl_num(u), "", ""), u, J(1, 8, .))
            if (!implicit) V = V \ _dsd_vol(label, 1, "an entity count of a sample (IV.A)", "unique " + e, sfx, n, u)
        }
        if (hide) {
            why = (n < need ? strofreal(need) + " observations" : (small ? strofreal(minimum) + " units of " + e :
                   strofreal(need) + " observations at 1"))
            printf("{txt}sum_disclose: %s%s rests on fewer than %s: released as D\n", x, sfx, why)
        }
    }
    _dsd_write(release, support, sheet, relhead, spec, desc, cmd, R, V, P, implicit, start)
    printf("{txt}sum_disclose: spec %f, the table of %s by %s -> tab {res}%s{txt} of {res}%s{txt}%s{res}%s\n", spec, x, by,
           sheet, (implicit ? "" : release), (implicit ? "implicit, support only: " : ", "), support)
}

// which variables are 0/1 over the rows touse marks
real rowvector _dsd_binary(string rowvector vars, string scalar touse)
{
    real rowvector binary
    real colvector v
    real scalar i
    binary = J(1, cols(vars), 0)
    for (i = 1; i <= cols(vars); i++) {
        v = st_data(., vars[i], touse)
        v = select(v, v :< .)
        binary[i] = (rows(v) ? _dl_binary(v) : 0)
    }
    return(binary)
}

// one group's rows, added to R and V: with rows, the group's N first (a count's); each variable's
// statistics; then entity()'s unique counts. Volume lines only for a spec that is released. Each
// pseudo-quantile's evidence -- its window and the values in it -- added to P. After a by: record, S holds the
// group's own results, as summarize (or count) gave them -- variable, N, mean, SD -- and the N, mean and SD
// released are those: computed by the analysis, not here
void _dsd_cells(string rowvector vars, string rowvector ents, string scalar touse, real colvector inside,
                string scalar suffix, real rowvector binary, real scalar minimum, real scalar rows,
                real scalar implicit, string matrix R, string matrix V, string matrix P, string matrix S)
{
    string scalar x, label, why
    real colvector v, tu, full, xv, rowsin, v0, Q, qhide
    real rowvector counts, units
    real scalar need, i, j, q, n, small, hide, m, sd, ones, zeros, reg, ent, zeromedian, pm, n0, hide0, r

    need = max((15, minimum))
    reg = !implicit
    Q = (st_local("qlist") != "" ? uniqrows(strtoreal(tokens(st_local("qlist")))') : J(0, 1, .))
    zeromedian = (st_local("zeromedian") != "")
    qhide = J(rows(Q), 1, 0)
    hide0 = 0
    tu = st_data(., touse)
    units = J(1, cols(ents), .)                  // the group's unique entities, of each entity() variable
    for (j = 1; j <= cols(ents); j++) units[j] = _dsd_unique(ents[j], touse, inside)
    if (rows) {                                  // a count: the group's rows
        n = (rows(S) ? strtoreal(S[1, 2]) : sum(inside))
        label = "N" + suffix
        R = R \ _dsd_row(label, (_dl_count(n), "", ""), (_dl_num(n), "", ""), n, J(1, 8, .))
        if (reg) {
            full = J(st_nobs(), 1, 0)
            full[selectindex(tu)] = inside
            ent = (cols(ents) ? units[1] : _dl_units(st_global("disclose_entity"), full))
            V = V \ _dsd_vol(label, 1, "the N of a sample (IV.A)", "N", suffix, n, ent)
        }
    }
    for (i = 1; i <= cols(vars); i++) {
        x = vars[i]
        v = select(st_data(., x, touse), inside)
        v = select(v, v :< .)                  // its own observations: where it is not missing
        r = (rows(S) ? selectindex(S[., 1] :== x) : J(0, 1, .))
        r = (rows(r) ? r[1] : 0)                 // its line in the record, after a by: one
        n = (r ? strtoreal(S[r, 2]) : rows(v))
        small = (n < need) | (cols(ents) ? units[1] < minimum : 0)
        if (binary[i]) {
            // a share is a count over a count (handbook V.B.2): the count of 1s and the N, each rounded
            // by the count rule, and the share their quotient; suppressed with a count under 15. No SD
            // or SE: either would give the share unrounded
            ones = (r ? round(strtoreal(S[r, 3]) * n) : sum(v))
            zeros = n - ones
            hide = small | ones < need
            counts = (ones, zeros), J(1, 6, .)
            label = "mean of " + x + suffix
            R = R \ _dsd_row(label, ((hide ? "D" : _dl_share(ones, n)), "", ""),
                             (_dl_num(n ? ones / n : .), "", ""), n, counts)
            if (st_local("count") == "") {
                label = "N of " + x + " == 1" + suffix
                R = R \ _dsd_row(label, (_dl_count(ones), "", ""), (_dl_num(ones), "", ""), n, counts)
            }
        }
        else {
            hide = small
            m = (r ? strtoreal(S[r, 3]) : (n ? mean(v) : .))
            sd = (r ? strtoreal(S[r, 4]) : (n > 1 ? sqrt(variance(v)) : .))
            counts = J(1, 8, .)
            label = "mean of " + x + suffix
            R = R \ _dsd_row(label, ((hide ? "D" : _dl_sig(m)), (hide ? "D" : _dl_sig(n ? sd / sqrt(n) : .)), ""),
                             (_dl_num(m), _dl_num(n ? sd / sqrt(n) : .), ""), n, counts)
            label = "SD of " + x + suffix
            R = R \ _dsd_row(label, ((hide ? "D" : _dl_sig(sd)), "", ""), (_dl_num(sd), "", ""), n, counts)
            qhide = _dsd_withheld(v, Q)          // an end eleven do not share; two that share an observation
            for (q = 1; q <= rows(Q); q++) {
                pm = _dsd_pquantile(v, Q[q])
                label = _dsd_qname(Q[q]) + " of " + x + suffix
                R = R \ _dsd_row(label, ((hide | qhide[q] ? "D" : _dl_sig(pm)), "", ""), (_dl_num(pm), "", ""), n, counts)
                P = P \ _dsd_evidence(label, v, Q[q])
                if (!hide & qhide[q] == 1) printf("{txt}sum_disclose: %s of %s%s shares observations with a lower one: released as D\n",
                                                  _dsd_qname(Q[q]), x, suffix)
                if (!hide & qhide[q] == 2) printf("{txt}sum_disclose: %s of %s%s: fewer than eleven share the %s: released as D\n",
                                                  _dsd_qname(Q[q]), x, suffix, (Q[q] ? "maximum" : "minimum"))
            }
            if (zeromedian) {                    // every row of the group, a missing value as 0
                v0 = editmissing(select(st_data(., x, touse), inside), 0)
                n0 = rows(v0)
                hide0 = (n0 < need) | (cols(ents) ? units[1] < minimum : 0)
                pm = _dsd_pquantile(v0, 50)
                label = "pseudo-median of " + x + " with zeros" + suffix
                R = R \ _dsd_row(label, ((hide0 ? "D" : _dl_sig(pm)), "", ""), (_dl_num(pm), "", ""), n0, counts)
                P = P \ _dsd_evidence(label, v0, 50)
            }
        }
        if (st_local("count") == "") {
            label = "N of " + x + suffix
            R = R \ _dsd_row(label, (_dl_count(n), "", ""), (_dl_num(n), "", ""), n, counts)
        }
        if (reg) {                               // the volume ledger: each released row, on this variable's rows
            xv = st_data(., x, touse)
            rowsin = inside :& (xv :< .)
            full = J(st_nobs(), 1, 0)
            full[selectindex(tu)] = rowsin
            ent = (cols(ents) ? units[1] : _dl_units(st_global("disclose_entity"), full))
            if (binary[i]) V = V \ _dsd_vol("mean of " + x + suffix,
                (hide | st_local("count") == "" ? 0 : 1),
                (hide ? "D: nothing released" : (st_local("count") == "" ?
                 "a share, the quotient of its two released counts: no estimate of its own" : "a share, released without its counts")),
                "", suffix, n, ent)
            else V = V \ _dsd_vol("mean of " + x + suffix, (hide ? 0 : 1),
                (hide ? "D: nothing released" : "a mean with its SE and SD: one estimate (C3a)"), "mean of " + x, suffix, n, ent) \
                _dsd_vol("SD of " + x + suffix, 0, "with its mean, one estimate (C3a)", "", suffix, n, ent)
            if (!binary[i]) for (q = 1; q <= rows(Q); q++) V = V \ _dsd_vol(_dsd_qname(Q[q]) + " of " + x + suffix,
                (hide | qhide[q] ? 0 : 1),
                (hide | qhide[q] ? "D: nothing released" : "a pseudo-quantile, the mean of eleven observations (III.A.3): one estimate"),
                "", suffix, n, ent)
            if (!binary[i] & zeromedian) {       // on all the group's rows, missing or not
                full = J(st_nobs(), 1, 0)
                full[selectindex(tu)] = inside
                V = V \ _dsd_vol("pseudo-median of " + x + " with zeros" + suffix, (hide0 ? 0 : 1),
                    (hide0 ? "D: nothing released" : "a pseudo-median, the mean of eleven observations (III.A.3): one estimate"),
                    "", suffix, n0, (cols(ents) ? units[1] : _dl_units(st_global("disclose_entity"), full)))
            }
            if (st_local("count") == "") {
                if (binary[i]) V = V \ _dsd_vol("N of " + x + " == 1" + suffix, 1,
                                                "a count: the share's numerator", "", suffix, n, ent)
                V = V \ _dsd_vol("N of " + x + suffix, 1, "the N of a sample (IV.A)", "N", suffix, n, ent)
            }
        }
        if (hide) {
            if (n < need) why = strofreal(need) + " observations"
            else if (small) why = strofreal(minimum) + " units of " + ents[1]
            else why = strofreal(need) + " observations at 1"
            if (implicit) printf("{err}sum_disclose: %s%s in this implicit sample rests on fewer than %s: suppress more in the columns it is the difference of\n", x, suffix, why)
            else printf("{txt}sum_disclose: %s%s rests on fewer than %s: released as D\n", x, suffix, why)
        }
        else if (!binary[i] & zeromedian & hide0) {
            printf("{txt}sum_disclose: %s with zeros%s rests on fewer than %s: released as D\n", x, suffix,
                   (n0 < need ? strofreal(need) + " rows" : strofreal(minimum) + " units of " + ents[1]))
        }
    }
    for (j = 1; j <= cols(ents); j++) {          // a count of entities is released whatever nocount says
        label = "N unique " + ents[j] + suffix
        R = R \ _dsd_row(label, (_dl_count(units[j]), "", ""), (_dl_num(units[j]), "", ""), units[j], J(1, 8, .))
        if (reg) V = V \ _dsd_vol(label, 1, "an entity count of a sample (IV.A)", "unique " + ents[j], suffix,
                                  sum(inside), units[1])
    }
}

// where the window of a pseudo-quantile at percentile q starts in n sorted values: the quantile's place less
// five, kept inside the values -- so the median's is its middle and five on either side, the minimum's the
// lowest eleven
real scalar _dsd_qstart(real scalar n, real scalar q)
{
    return(min((max((1, max((1, ceil((q * n) / 100))) - 5)), n - 10)))
}

// a pseudo-quantile (handbook III.A.3): the mean of the eleven sorted values in its window, as
// distribution_graph_disclose takes its pseudo-percentile ends. Missing with fewer than eleven
real scalar _dsd_pquantile(real colvector v, real scalar q)
{
    real colvector s
    real scalar a
    if (rows(v) < 11) return(.)
    s = sort(v, 1)
    a = _dsd_qstart(rows(v), q)
    return(mean(s[|a \ a + 10|]))
}

// a pseudo-quantile's name: pseudo-median, -minimum and -maximum at 50, 0 and 100, else pseudo-p#
string scalar _dsd_qname(real scalar q)
{
    if (q == 50) return("pseudo-median")
    if (q == 0) return("pseudo-minimum")
    if (q == 100) return("pseudo-maximum")
    return("pseudo-p" + strofreal(q))
}

// which pseudo-quantiles in Q (ascending) are released as D. 2 for a minimum or maximum whose eleven are not
// one value: an extreme is released only where eleven or more share it (protocol 4), and it is then that
// value. 1 for one whose window reaches into the last one released, by place or by a value both hold
// (protocol 3: two of one distribution share no observation) -- unless either window is one value all
// eleven share. 0 for the rest
real colvector _dsd_withheld(real colvector v, real colvector Q)
{
    real colvector s, out
    real scalar q, a, last
    out = J(rows(Q), 1, 0)
    if (rows(v) < 11) return(out)
    s = sort(v, 1)
    last = 0                                     // where the last window released, of more than one value, starts
    for (q = 1; q <= rows(Q); q++) {
        a = _dsd_qstart(rows(s), Q[q])
        if (s[a] == s[a + 10]) continue          // one value all eleven share: released, and no bar to the next
        if (Q[q] == 0 | Q[q] == 100) {           // an extreme fewer than eleven share: D, and no bar either
            out[q] = 2
            continue
        }
        if (last) {
            if (a <= last + 10 | s[a] <= s[last + 10]) {
                out[q] = 1
                continue
            }
        }
        last = a
    }
    return(out)
}

// the evidence for a pseudo-quantile, for the reviewers (handbook: "include evidence that all rules were
// followed"): its statistic, N, the window's first and last places in the sorted values, the eleven values
// and their mean -- what _dsd_pquantile took. Blank past the N with fewer than eleven
string rowvector _dsd_evidence(string scalar label, real colvector v, real scalar q)
{
    real colvector s
    real scalar n, a, j
    string scalar values
    n = rows(v)
    if (n < 11) return((label, strofreal(n), "", "", "", ""))
    s = sort(v, 1)
    a = _dsd_qstart(n, q)
    values = _dl_num(s[a])
    for (j = a + 1; j <= a + 10; j++) values = values + " " + _dl_num(s[j])
    return((label, strofreal(n), strofreal(a), strofreal(a + 10), values, _dl_num(_dsd_pquantile(v, q))))
}

// a row of R: its statistic, release values, support values, support_N and counts
string rowvector _dsd_row(string scalar label, string rowvector rel, string rowvector sup, real scalar n,
                          real rowvector counts)
{
    real scalar j
    string rowvector c
    c = J(1, 8, "")
    for (j = 1; j <= 8; j++) c[j] = _dl_num(counts[j])
    return((label, rel, sup, _dl_num(n), c))
}

// a line of V
string rowvector _dsd_vol(string scalar stat, real scalar n, string scalar why, string scalar dedupe,
                          string scalar suffix, real scalar N, real scalar ent)
{
    return((stat, strofreal(n), why, dedupe, suffix, _dl_num(N), _dl_num(ent)))
}

// one spec's R and V, numbered spec, added to its tab: the release tab left without them for an implicit
// spec, and its volume lines too, as it is released nowhere. The pseudo-quantiles' evidence, P, goes beside
// the support workbook as <stem>_support_pseudo.csv, a line each naming its tab, whose lines there are
// taken out first when the tab starts (start)
void _dsd_write(string scalar release, string scalar support, string scalar sheet, string rowvector relhead,
                real scalar spec, string scalar desc, string scalar cmd, string matrix R, string matrix V,
                string matrix P, real scalar implicit, real scalar start)
{
    string colvector rel, sup, ev
    string matrix vol
    string scalar base, suffix, evpath, id
    real scalar i
    id = _dl_id(release, sheet)
    rel = J(rows(R), 1, "")
    sup = J(rows(R), 1, "")
    for (i = 1; i <= rows(R); i++) {
        rel[i] = _dl_rel(relhead, spec, desc, cmd, R[i, 1], R[i, 2..4])
        sup[i] = _dl_row((strofreal(spec), desc, cmd, R[i, 1], R[i, 5..16]))
    }
    _dl_close(release, support, sheet, relhead, (implicit ? J(0, 1, "") : rel), sup, start)   // implicit: support only
    evpath = pathrmsuffix(support) + "_pseudo.csv"
    if (start) _dl_side_drop(evpath, id)
    if (rows(P)) {
        ev = J(rows(P), 1, "")
        for (i = 1; i <= rows(P); i++) ev[i] = _dl_row((id, strofreal(spec), P[i, .]))
        if (!fileexists(evpath)) _dl_write(evpath, _dl_row(("tab", "spec", "statistic", "N", "first", "last",
                                                         "values", "pseudo_quantile")) \ ev)
        else _dl_append(evpath, ev)
    }
    if (implicit) return
    base = id + " spec " + strofreal(spec)
    vol = J(rows(V), 9, "")
    for (i = 1; i <= rows(V); i++) {
        suffix = V[i, 5]
        vol[i, .] = _sum_vo(release, spec, V[i, 1], strtoreal(V[i, 2]), V[i, 3], V[i, 4],
                            base + (suffix != "" ? ":" + suffix : ""), strtoreal(V[i, 6]), strtoreal(V[i, 7]))
    }
    _dl_vo_save(support, id, vol, start)
}

// ======== after sum_record: its record, in the Mata global _sum_record (see sum_record.ado)

// the record of the line before, into the caller's locals -- which, varlist, if, in, reccall and the r()
// it left -- and then forgotten: used once. Stops without one, or when r() has moved since
void _dsd_recorded()
{
    pointer(transmorphic matrix) scalar p
    string rowvector rec
    p = findexternal("_sum_record")
    if (p != NULL) {
        if (!cols(*p)) p = NULL
    }
    if (p == NULL) {
        errprintf("sum_disclose: no variables, and no sum_record on the line before: give the variables, or put sum_record: in front of the summarize or count\n")
        exit(198)
    }
    rec = *p
    rmexternal("_sum_record")
    if (!_dsd_same(_dsd_r("r(N)"), strtoreal(rec[6])) | !_dsd_same(_dsd_r("r(mean)"), strtoreal(rec[7])) |
        !_dsd_same(_dsd_r("r(sd)"), strtoreal(rec[8]))) {
        errprintf("sum_disclose: r() is not what %s left: a command ran between it and this line, so the line before is not the recorded one\n", "sum_record: " + rec[5])
        exit(9)
    }
    st_local("which", rec[1])
    st_local("varlist", rec[2])
    st_local("if", rec[3])
    st_local("in", rec[4])
    st_local("reccall", "sum_record: " + rec[5])
    st_local("rN", rec[6])
    st_local("rmean", rec[7])
    st_local("rsd", rec[8])
    st_local("recby", (cols(rec) >= 9 ? rec[9] : ""))
}

// the groups' results sum_record kept for a by: line: group, variable, N, mean, SD. Empty without one
string matrix _dsd_recorded_by()
{
    pointer(transmorphic matrix) scalar p
    if ((p = findexternal("_sum_record_by")) == NULL) return(J(0, 5, ""))
    return(*p)
}

// the record's groups, into the caller's groups local as by() lays them out: each after a char(31)
void _dsd_recgroups()
{
    string matrix RB
    string colvector g
    RB = _dsd_recorded_by()
    g = (rows(RB) ? RB[., 1] : J(0, 1, ""))
    g = select(g, _dsd_first(g))
    st_local("groups", (rows(g) ? char(31) + invtokens(g', char(31)) : ""))
}

// 1 where a value appears for the first time: the groups in the record's order
real colvector _dsd_first(string colvector g)
{
    real colvector keep
    real scalar i
    keep = J(rows(g), 1, 1)
    for (i = 2; i <= rows(g); i++) keep[i] = !anyof(g[|1 \ i - 1|], g[i])
    return(keep)
}

// an r() scalar, missing where there is none
real scalar _dsd_r(string scalar name)
{
    real matrix x
    x = st_numscalar(name)
    return(rows(x) ? x : .)
}

// the record's rows, here and now, against what its command reported: its last variable's N, mean and SD,
// or its count. A difference means the data changed between the two lines
void _dsd_guard()
{
    string rowvector vars
    string scalar touse
    real colvector v
    real scalar n, m, sd
    vars = tokens(st_local("varlist"))
    touse = st_local("touse")
    if (st_local("recby") != "") {               // by: r() is the last group's: its last line, recomputed
        _dsd_guard_by(touse)
        return
    }
    if (st_local("which") == "summarize") {
        v = st_data(., vars[cols(vars)], touse)
        v = select(v, v :< .)
        n = rows(v)
        m = (n ? mean(v) : .)
        sd = (n > 1 ? sqrt(variance(v)) : .)
    }
    else {
        n = sum(st_data(., touse))
        m = .
        sd = .
    }
    if (!_dsd_same(n, strtoreal(st_local("rN"))) | !_dsd_same(m, strtoreal(st_local("rmean"))) |
        !_dsd_same(sd, strtoreal(st_local("rsd")))) {
        errprintf("sum_disclose: %s reported N %s, mean %s, SD %s; its rows now give %s, %s, %s: the data changed in between\n",
                  st_local("reccall"), st_local("rN"), st_local("rmean"), st_local("rsd"), strofreal(n), strofreal(m), strofreal(sd))
        exit(9)
    }
}

// after a by: record, the last group's last line, recomputed from the data here and now against what
// summarize (or count) left for it. A difference means the data changed between the two lines
void _dsd_guard_by(string scalar touse)
{
    string matrix RB
    string rowvector last
    string scalar by
    real colvector v, inside
    real scalar n, m, sd
    RB = _dsd_recorded_by()
    if (!rows(RB)) return                        // no group at all: nothing to release
    last = RB[rows(RB), .]
    by = st_local("recby")
    inside = (st_isstrvar(by) ? st_sdata(., by, touse) :== last[1] : st_data(., by, touse) :== strtoreal(last[1]))
    if (last[2] == "_N") {
        n = sum(inside)
        m = sd = .
    }
    else {
        v = select(st_data(., last[2], touse), inside)
        v = select(v, v :< .)
        n = rows(v)
        m = (n ? mean(v) : .)
        sd = (n > 1 ? sqrt(variance(v)) : .)
    }
    if (!_dsd_same(n, strtoreal(last[3])) | !_dsd_same(m, strtoreal(last[4])) | !_dsd_same(sd, strtoreal(last[5]))) {
        errprintf("sum_disclose: %s reported N %s, mean %s, SD %s for %s == %s; its rows now give %s, %s, %s: the data changed in between\n",
                  st_local("reccall"), last[3], last[4], last[5], by, last[1], strofreal(n), strofreal(m), strofreal(sd))
        exit(9)
    }
}

// two of the same number, but for the last digits of the arithmetic
real scalar _dsd_same(real scalar a, real scalar b)
{
    if (a >= . | b >= .) return(a >= . & b >= .)
    return(abs(a - b) <= 1e-8 * max((1, abs(a), abs(b))))
}

// a volume-ledger line on a sample: its name, rows and unique entities (missing: none counted)
string rowvector _sum_vo(string scalar release, real scalar spec, string scalar stat, real scalar n,
                         string scalar why, string scalar dedupe, string scalar sample, real scalar N,
                         real scalar ent)
{
    string rowvector v
    v = _dl_vo_line(release, strofreal(spec), stat, n, why, dedupe, N, sample)
    v[9] = _dl_num(ent)
    return(v)
}

// how many different values the entity variable takes among the group's observations, missing left out
real scalar _dsd_unique(string scalar e, string scalar touse, real colvector inside)
{
    string colvector s
    real colvector v
    if (st_isstrvar(e)) {
        s = select(st_sdata(., e, touse), inside)
        s = select(s, s :!= "")
        return(rows(s) ? rows(uniqrows(s)) : 0)
    }
    v = select(st_data(., e, touse), inside)
    v = select(v, v :< .)
    return(rows(v) ? rows(uniqrows(v)) : 0)
}

end
