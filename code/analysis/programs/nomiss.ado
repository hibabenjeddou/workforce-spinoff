*! nomiss 0.1 -- a prefix for generate and replace: a missing input gives a missing value
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/nomiss.ado
*
* Stata counts a missing value as larger than any number, so a comparison does not carry it through:
*
*     generate byte high = income > r(p50)       high is 1 where income is missing
*     generate byte low = income < r(p50)        low is 0 there
*     replace top = 1 if income > r(p75)         top is 1 there
*
* Each gives a missing input a real 0 or 1, which regress then keeps. Put nomiss: in front:
*
*     nomiss: generate byte high = income > r(p50)
*
* runs the statement as it is, then marks the variable it made as missing -- excluding that row from the
* analysis -- wherever a variable the statement read, in the expression or the if condition, is missing,
* and says how many rows that was. Use it on every generate or replace that compares or combines
* (> < == != & | !) in an analysis script. Writing if !missing(income) by hand does the same; nomiss: is
* that, without having to list the inputs. r() is left as it was, so a line after it can still read
* r(p50).
*
* The inputs are the variables named exactly (not abbreviated); function names, r(), e() and quoted
* text are not inputs. A statement that means a missing input to give a value, on purpose -- cond(),
* missing(), inlist() handling it -- should not be prefixed.
*
* reg_disclose sees only a regression's sample, so it cannot do this for a statement left unprefixed: a
* missing input counted as a number is already in the sample it releases. Prefixing is the only guard.

program define nomiss
    version 17
    if substr(`"`0'"', 1, 1) != ":" {
        di as err "nomiss: write it as a prefix, nomiss: generate ... or nomiss: replace ..."
        exit 198
    }
    local statement = strtrim(substr(`"`0'"', 2, .))
    mata: _nms_parse()
    if "`target'" == "" {
        di as err `"nomiss: needs a generate or replace, not: `statement'"'
        exit 198
    }
    `statement'
    _nomiss_reset `target' `"`text'"'
    if `nomiss_n' {
        di as txt "(nomiss: `target' marked missing, so excluded from analysis, on `nomiss_n' row" ///
            cond(`nomiss_n' == 1, "", "s") " where `: subinstr local nomiss_sources " " " or ", all' is missing)"
    }
end


capture mata: mata drop _nms_*()
version 17
mata:
mata set matastrict on

// the statement's command, the variable it makes and the rest of it (expression, if, in): target and
// text, or an empty target when it is not a generate or replace
void _nms_parse()
{
    string scalar s, w
    s = strtrim(st_local("statement"))
    st_local("target", "")
    w = (ustrregexm(s, "^([^ ,:]+)") ? ustrregexs(1) : "")
    if (!((strlen(w) <= 8 & substr("generate", 1, strlen(w)) == w) | w == "replace")) return
    if (!ustrregexm(strtrim(substr(s, strlen(w) + 1)),
                    "^((byte|int|long|float|double|str[0-9]+|strL)[ ]+)?([A-Za-z_][A-Za-z0-9_]*)[ ]*=(.*)$"))
        return
    st_local("target", ustrregexs(3))
    st_local("text", ustrregexs(4))
}

end
