*! sum_record 1.0 -- the summarize or count on its line, remembered for the sum_disclose on the next
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/sum_record.ado
*
* Typed in front of the analysis's own summarize or count, with sum_disclose on the line after it:
*
*     sum_record: summarize black employed hh_income if hope6 == 1
*     sum_disclose using "$release/tables", append sheet("sum") entity(pik project_id)
*
* reg_disclose can follow a regression because the regression leaves its rows in e(sample). summarize
* leaves neither its rows nor its if, and r() holds its last variable only, so nothing on the line after it
* can say what it summarized. As a prefix, sum_record sees the command before it runs. It runs it as typed
* -- its output, and r() after, are the command's -- and remembers its variables, its if and in, and the
* r() it left. sum_disclose with no variables discloses those rows, and stops unless r() is still the one
* the recorded command left: an r-class command in between (another summarize, unprefixed) means the line
* before it was not the recorded one. A record is used once.
*
*     sum_record: summarize varlist [if] [in] [, options]
*     sum_record: count [if] [in]
*     sum_record: by var[, sort]: summarize varlist [if] [in]      (or bysort var:)
*
* With by, each group's N, mean and SD are the analysis's own: sum_record runs the summarize (or count)
* for each value of var, quietly, keeps what each left in r(), and then runs the line as typed, so its
* output and r() are the command's. sum_disclose then releases those groups -- rounded, suppressed --
* and computes none of them itself. Rows with var missing are no group.
*
* A count's spec is its rows' N ("N if ...") and entity()'s unique counts: a Table 1's counts panel.
* sum_record takes no options and writes nothing; the options are sum_disclose's.

program define sum_record, rclass
    version 17
    _on_colon_parse `0'
    if `"`s(before)'"' != "" {
        di as err "sum_record takes no options: sum_record: summarize x if ..., then sum_disclose using ... on the next line"
        exit 198
    }
    local after `"`s(after)'"'
    gettoken which rest : after
    local byvar                                  // by var[, sort]: or bysort var: -- each group's own results
    if inlist("`which'", "by", "bys", "byso", "bysor", "bysort") {
        _on_colon_parse `rest'
        local bypart `"`s(before)'"'
        local rest `"`s(after)'"'
        local 0 `"`bypart'"'
        capture syntax varname [, SORT]
        if _rc {
            di as err "sum_record: by takes one variable: sum_record: by county, sort: summarize x if ..."
            exit 198
        }
        local byvar `varlist'
        gettoken which rest : rest
    }
    if strlen("`which'") >= 2 & strpos("summarize", "`which'") == 1 local which summarize
    else if strlen("`which'") >= 3 & strpos("count", "`which'") == 1 local which count
    else {
        di as err `"sum_record: takes a summarize or a count, not `which'"'
        exit 198
    }
    local 0 `"`rest'"'
    if "`which'" == "summarize" syntax varlist(numeric) [if] [in] [, *]
    else syntax [if] [in]
    mata: _sr_clear()
    if "`byvar'" != "" {                         // each group's results, from summarize (or count) itself
        marksample touse, novarlist
        markout `touse' `byvar', strok
        capture confirm string variable `byvar'
        local bytext = _rc == 0
        quietly levelsof `byvar' if `touse', local(levels)
        foreach g of local levels {
            if `bytext' local in_g `"`byvar' == `"`g'"'"'
            else local in_g `"`byvar' == `g'"'
            if "`which'" == "count" {
                quietly count if `touse' & `in_g'
                mata: _sr_add(`"`g'"', "_N")
            }
            else foreach v of local varlist {
                quietly summarize `v' if `touse' & `in_g'
                mata: _sr_add(`"`g'"', "`v'")
            }
        }
    }
    `after'
    mata: _sr_save()
    return add                                   // the command's r(), as it left them
end


capture mata: mata drop _sr_*()
version 17
mata:
mata set matastrict on

// the record, in the Mata global _sum_record: the command, its variables, if, in and line, its r(), and
// with by: the by variable. Each group's results are in _sum_record_by
void _sr_save()
{
    pointer(transmorphic matrix) scalar p
    if ((p = findexternal("_sum_record")) == NULL) p = crexternal("_sum_record")
    *p = (st_local("which"), st_local("varlist"), st_local("if"), st_local("in"),
          stritrim(strtrim(ustrregexra(st_local("after"), "[\t\r\n]+", " "))),
          _sr_r("r(N)"), _sr_r("r(mean)"), _sr_r("r(sd)"), st_local("byvar"))
}

// a new record starts with no groups
void _sr_clear()
{
    if (findexternal("_sum_record_by") != NULL) rmexternal("_sum_record_by")
}

// one group's results for one variable, as summarize (or count) left them in r(): group, variable, N,
// mean, SD
void _sr_add(string scalar group, string scalar v)
{
    pointer(transmorphic matrix) scalar p
    if ((p = findexternal("_sum_record_by")) == NULL) {
        p = crexternal("_sum_record_by")
        *p = J(0, 5, "")
    }
    *p = *p \ (group, v, _sr_r("r(N)"), _sr_r("r(mean)"), _sr_r("r(sd)"))
}

// an r() scalar as text: "." where the command left none
string scalar _sr_r(string scalar name)
{
    real matrix x
    x = st_numscalar(name)
    return(rows(x) ? strofreal(x, "%21.0g") : ".")
}

end
