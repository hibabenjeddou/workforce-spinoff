*! _nomiss_reset 0.1 -- marks a derived variable as missing, excluding the row from analysis, wherever
*! an input it was made from is missing; what nomiss runs
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/_nomiss_reset.ado
*
*     _nomiss_reset target `"expression and if condition"'
*
* The inputs are the variables the expression and condition name -- exact names, not abbreviations; not
* function names, r() or e(); not words inside quotes. Wherever any of them is missing, target is marked
* missing, whatever value the statement gave it, so a regression leaves that row out. Tells its caller,
* without touching r(), how many rows changed and what was read:
*     local nomiss_n          the rows marked missing
*     local nomiss_sources    the inputs it looked at

program define _nomiss_reset
    version 17
    args target text
    c_local nomiss_n 0
    c_local nomiss_sources
    // a string variable, or a statement that did not run: nothing to do (checked without capture, so the
    // caller's _rc is left as its statement set it)
    mata: _nmr_numeric()
    if !`numeric' exit
    local sources
    mata: _nmr_sources()
    if "`sources'" == "" exit

    local any missing(`: subinstr local sources " " ",", all')     // missing(a,b,...): any of them
    tempname hold
    _return hold `hold'                          // the caller's r(), e.g. the r(p50) its next line reads
    quietly count if !missing(`target') & (`any')
    local n = r(N)
    if `n' quietly replace `target' = . if !missing(`target') & (`any')
    _return restore `hold'
    c_local nomiss_n `n'
    c_local nomiss_sources `sources'
end


capture mata: mata drop _nmr_*()
version 17
mata:
mata set matastrict on

// whether target is a numeric variable, exactly that name: local numeric 1 or 0
void _nmr_numeric()
{
    string scalar target
    target = st_local("target")
    st_local("numeric", (_st_varindex(target, 0) < . ? (st_isstrvar(target) ? "0" : "1") : "0"))
}

// the variables a statement read: every word naming one, but the variable it made, function names
// (missing(x), r(p50)) and anything inside quotes
void _nmr_sources()
{
    string scalar text, target, w
    string rowvector words, out
    real scalar i
    text = st_local("text")
    target = st_local("target")
    text = ustrregexra(text, char(34) + "[^" + char(34) + "]*" + char(34), " ")
    text = ustrregexra(text, "[A-Za-z_][A-Za-z0-9_]*[ ]*\(", " (")
    words = tokens(ustrregexra(text, "[^A-Za-z0-9_]", " "))
    out = J(1, 0, "")
    for (i = 1; i <= cols(words); i++) {
        w = words[i]
        if (w == target | ustrregexm(w, "^[0-9]") | anyof(out, w)) continue
        if (_st_varindex(w, 0) < .) out = out, w
    }
    st_local("sources", (cols(out) ? invtokens(out) : ""))
}

end
