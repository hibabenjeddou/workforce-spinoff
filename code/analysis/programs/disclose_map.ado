*! disclose_map 0.1 -- a map of one variable's mean by area, readied for an FSRDC output request
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/disclose_map.ado
*
* A map shows one estimate per area, and an area below a state is a part-state geography: the handbook
* (section VI) releases its estimates only when its population is at least that of the least populous
* state at the time -- summed over the years the data cover -- and, like any cell, when enough people
* are in it (V.A). A map cannot be checked once its data have been collapsed to one row per area, so
* disclose_map takes the place of collapse and grmap in an analysis script, on the person-level data:
*
*     disclose_map earnings if age >= 25 using "$release/maps", newsheet sheet("earnings") ///
*         geography(county) entity(pik) yearvar(year) shapes(data/shapes/county) supportdir("$support")
*
* For each area (state, state + county, or state + county + tract, from variables of those names):
*     count       the people in it (entity(), else rows), at least minimum() -- by default 20 below a
*                 state (substate), 10 for states
*     population  for a county or tract map: the area's total population (ACS B01003_001, from the build)
*                 summed over the years its rows cover, at least the least populous state's summed over
*                 the same years. States are not part-state geographies, so a state map skips this
*     estimate    the mean, rounded to four significant digits; its count by the count rules
* An area that fails either is released as D, and the support file says which rule it failed. Nothing
* else is done to it. If a total for the areas' parent (a state, or the nation) is released elsewhere, a
* single D area could be worked out from it and the others: the record says so, and the requester has to
* suppress another area, or the total, too (handbook VIII).
*
* The map is drawn from the released values only: the rounded means, in five quantile classes, with D
* areas grey. Without shapes() only the files are written.
*
* Files, each map a tab of two workbooks (maps.xlsx above), and beside the release workbook:
*     maps.xlsx               the release, in the map's tab: each area's mean and count, rounded, or D
*     maps_support.xlsx       the same tab unrounded, with each area's true count, population, the threshold
*                             and what it failed. Never released
*     maps_earnings_code.do   a "* key: value" record
*     maps_earnings.png       the map, when shapes() is given
*
* Options
*     geography(level)   state, county or tract
*     using              the release workbook's path, without .xlsx
*     newsheet           the map as a tab of the workbooks: a new tab, or one of the same name started over
*     newbook            delete both workbooks, and the maps drawn from them, and start them with this one.
*                        One of the two is required: a map is a tab of its own
*     sheet()            the tab's name, at most 31 characters, none of [ ] : * ? / \; by default the
*                        next free mapN
*     supportdir()       the folder for the support workbook, if not beside the release workbook
*     entity(var)        the variable naming a person, so counts are of people, not rows
*     yearvar(var)       the year of each row: the years whose populations an area's is summed over.
*                        Without it, years(numlist) says which years the data cover
*     minimum(#)         the fewest people an area may hold (default 20 below a state, 10 for states)
*     population(dir)    the folder holding acs5_<level>_population.csv and acs5_state_population.csv
*                        (default data/neighborhoods). utilities.acs_population writes them from the build's
*                        ACS files, which Stata cannot read
*     shapes(stem)       stem.dta and stem_shp.dta from spshape2dta, keyed by shapekey()
*     shapekey(var)      the variable in stem.dta holding the area's code -- the geography fields run
*                        together, 06037 for a county (default GEOID)
*     title(string)      the map's legend title (default the variable's label)
*
* It changes nothing: the data, r() and e() are as they were when it returns.

program define disclose_map, rclass
    version 17
    syntax varname(numeric) [if] [in] using/, GEOgraphy(string) [APPend NEWSheet NEWBook REPlace SHEET(string) ///
        SUPPORTdir(string) ENTity(varname) YEARvar(varname) YEARs(numlist integer) MINimum(integer -1) ///
        POPulation(string) SHAPes(string) SHAPEKey(string) TITle(string)]

    if "`append'" != "" {
        di as err "disclose_map: a map is a tab of its own: newsheet (a tab of the workbooks) or newbook (start them over)"
        exit 198
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: st_local("mode", _dl_mode("disclose_map"))

    if !inlist("`geography'", "state", "county", "tract") {
        di as err "disclose_map: geography() is state, county or tract, not `geography'"
        exit 198
    }
    local fields state
    if "`geography'" != "state" local fields `fields' county
    if "`geography'" == "tract" local fields `fields' tract
    foreach f of local fields {
        capture confirm string variable `f'
        if _rc {
            di as err "disclose_map: a `geography' map needs the string variable `f' (its code, with leading zeros)"
            exit 111
        }
    }
    if "`geography'" != "state" & "`yearvar'" == "" & "`years'" == "" {
        di as err "disclose_map: give yearvar() or years(), the years whose populations an area is tested on"
        exit 198
    }
    if `"`shapes'"' != "" {
        capture findfile grmap__activated.ado    // grmap, Stata's map command, asks once to be activated
        if _rc {
            di as err "disclose_map: drawing a map needs grmap, which Stata asks you to activate once: type"
            di as err "    grmap, activate"
            exit 199
        }
    }
    if `minimum' < 0 local minimum = cond("`geography'" == "state", 10, 20)
    if `"`population'"' == "" local population data/neighborhoods
    if "`shapekey'" == "" local shapekey GEOID
    if `"`title'"' == "" {
        local title : variable label `varlist'
        if `"`title'"' == "" local title `varlist'
    }
    mata: st_local("title", _dmap_words(st_local("title")))
    mata: _dmap_tab()                            // locals release, support, sheet, image, record

    tempname hold
    _return hold `hold'                          // the caller's r(), put back below
    preserve
    capture noisily _disclose_map_run `varlist' `if' `in', geography(`geography') fields(`fields') ///
        release(`"`release'"') support(`"`support'"') sheet(`"`sheet'"') image(`"`image'"') ///
        record(`"`record'"') entity(`entity') yearvar(`yearvar') years(`years') minimum(`minimum') ///
        population(`"`population'"') shapes(`"`shapes'"') shapekey(`shapekey') title(`"`title'"')
    local rc = _rc
    restore
    _return restore `hold'
    if `rc' exit `rc'
    return local sheet `"`sheet'"'
    return local release `"`release'"'
    return local support `"`support'"'
    if `"`shapes'"' != "" return local image `"`image'"'
end


program define _disclose_map_run
    version 17
    syntax varname [if] [in], geography(string) fields(string) release(string) support(string) ///
        sheet(string) image(string) record(string) [entity(string) ///
        yearvar(string) years(string) minimum(integer 20) population(string) shapes(string) ///
        shapekey(string) title(string)]
    local y `varlist'

    * ---- the sample: rows with the variable, the area and the year, inside if/in
    marksample touse
    markout `touse' `entity' `yearvar'
    markout `touse' `fields', strok
    quietly keep if `touse'
    if _N == 0 {
        di as err "disclose_map: no rows to map"
        exit 2000
    }
    tempvar area person
    quietly egen `area' = concat(`fields')
    if "`entity'" != "" quietly egen long `person' = group(`entity')   // a person as a number, pik or not

    * ---- the populations, when areas are part-state: each area-year's, and the least populous state's
    tempfile pops
    local gasp = "`geography'" != "state"
    if `gasp' {
        foreach lv in `geography' state {
            capture confirm file `"`population'/acs5_`lv'_population.csv"'
            if _rc {
                di as err `"disclose_map: no `population'/acs5_`lv'_population.csv. Write it from the build's ACS files:"'
                di as err `"    python -c "import sys; sys.path.insert(0, 'code'); from utilities import acs_population; acs_population('`lv'')""'
                exit 601
            }
        }
        if "`yearvar'" == "" {                   // every row in every year the data cover
            tempvar yr
            quietly generate `yr' = .
            local yearvar `yr'
        }
    }
    mata: _dmap_compute()                        // the files; matrix-free: locals k drawn, suppressed

    * ---- the map, from the released values only
    if `"`shapes'"' != "" {
        quietly import excel using `"`release'"', sheet(`"`sheet'"') allstring clear
        rename (A B) (v1 v2)
        quietly drop in 1                        // the header
        * the release's rows are "<area> mean" and "<area> N": the means, as numbers, D as missing
        quietly keep if ustrregexm(v1, " mean$")
        quietly generate str `shapekey' = ustrregexrf(v1, " mean$", "")
        quietly generate double value = real(subinstr(v2, ",", "", .))
        quietly generate byte suppressed = v2 == "D"
        keep `shapekey' value suppressed
        tempfile released
        quietly save `released'
        quietly use `"`shapes'"', clear
        quietly merge 1:1 `shapekey' using `released', keep(master match) nogenerate
        grmap value, clmethod(quantile) clnumber(5) fcolor(BuGn) ocolor(white ..) osize(vthin ..) ///
            ndfcolor(gs13) ndocolor(white) ndlabel("No data or D") ///
            legend(position(3) ring(1) size(small)) legtitle(`"`title'"') graphregion(color(white)) ///
            name(__dmap, replace)
        quietly graph export `"`image'"', as(png) width(1500) replace name(__dmap)
        graph drop __dmap
    }
end


capture mata: mata drop _dmap_*()
version 17
mata:
mata set matastrict on

// the map's tab and where its files go: locals release, support, sheet, image and record (_dl_tab: newbook
// deletes the workbooks and their maps first; newsheet starts the tab over when it is there)
void _dmap_tab()
{
    string scalar release, support, sheet
    _dl_books(st_local("using"), st_local("supportdir"), release, support)
    sheet = st_local("sheet")
    (void) _dl_tab("disclose_map", release, support, sheet, st_local("mode"), "map")
    st_local("sheet", sheet)
    st_local("release", release)
    st_local("support", support)
    st_local("image", _dl_beside(release, sheet, ".png"))
    st_local("record", _dl_beside(release, sheet, "_code.do"))
}

// ---- rounding, the same as _disclose_lib.ado's (Mata in an ado-file is not shared between files)
string scalar _dmap_sig(real scalar x)
{
    real scalar d, r, dec
    if (x >= .) return("")
    if (x == 0) return("0")
    d = floor(log10(abs(x)))
    r = round(x, 10^(d - 3))
    d = floor(log10(abs(r)))
    dec = max((0, 3 - d))
    if (dec == 0) return(strtrim(strofreal(r, "%32.0fc")))
    return(strtrim(strofreal(r, "%32." + strofreal(dec) + "f")))
}

string scalar _dmap_count(real scalar n0)
{
    real scalar n, step
    n = round(n0)
    if (n < 15) return("<15")
    if (n < 100) step = 10
    else if (n < 1000) step = 50
    else if (n < 10000) step = 100
    else if (n < 100000) step = 500
    else if (n < 1000000) step = 1000
    else return(_dmap_sig(n))
    return(strtrim(strofreal(floor(n / step + 0.5) * step, "%32.0fc")))
}

string scalar _dmap_num(real scalar x)
{
    return(x >= . ? "" : strtrim(strofreal(x, "%21.0g")))
}

string scalar _dmap_q(string scalar s)
{
    return(char(34) + subinstr(s, char(34), char(34) + char(34)) + char(34))
}

void _dmap_write(string scalar path, string colvector lines)
{
    real scalar fh, i
    if (fileexists(path)) unlink(path)
    fh = fopen(path, "w")
    for (i = 1; i <= rows(lines); i++) fput(fh, lines[i])
    fclose(fh)
}

// text with every number of more than four significant digits rounded where it stands
string scalar _dmap_words(string scalar s)
{
    string scalar out, rest, num, marked, digits
    real scalar p
    out = ""
    rest = s
    while (ustrregexm(rest, "(?<![A-Za-z0-9_.])-?[0-9][0-9,]*(\.[0-9]+)?")) {
        num = ustrregexs(0)
        marked = ustrregexrf(rest, "(?<![A-Za-z0-9_.])-?[0-9][0-9,]*(\.[0-9]+)?", char(1))
        p = ustrpos(marked, char(1))
        digits = ustrregexra(ustrregexra(num, "[^0-9]", ""), "^0+", "")
        out = out + usubstr(rest, 1, p - 1) + (strlen(digits) <= 4 ? num : _dmap_sig(strtoreal(subinstr(num, ",", ""))))
        rest = usubstr(marked, p + 1, .)
    }
    return(out + rest)
}

// the population file: (area code, year, population), and the least populous state per year
void _dmap_pops(string scalar folder, string scalar level, string rowvector fields,
                transmorphic scalar POP, transmorphic scalar SMALLEST, transmorphic scalar WHICH)
{
    string matrix S
    string colvector head
    real scalar i, j, y, v
    string scalar code, st
    S = _dmap_csv(folder + "/acs5_" + level + "_population.csv")
    head = S[1, .]'
    for (i = 2; i <= rows(S); i++) {
        code = ""
        for (j = 1; j <= cols(fields); j++) code = code + S[i, selectindex(head :== fields[j])]
        y = strtoreal(S[i, selectindex(head :== "year")])
        asarray(POP, code + char(9) + strofreal(y), strtoreal(S[i, selectindex(head :== "population")]))
    }
    S = _dmap_csv(folder + "/acs5_state_population.csv")
    head = S[1, .]'
    for (i = 2; i <= rows(S); i++) {
        st = S[i, selectindex(head :== "state")]
        if (strtoreal(st) == 11 | strtoreal(st) > 56) continue   // DC and the territories are not states
        y = strtoreal(S[i, selectindex(head :== "year")])
        v = strtoreal(S[i, selectindex(head :== "population")])
        if (asarray_contains(SMALLEST, y)) {     // (Mata evaluates both sides of ||)
            if (v >= asarray(SMALLEST, y)) continue
        }
        asarray(SMALLEST, y, v)
        asarray(WHICH, y, st)
    }
}

// a small CSV, every cell a string, quotes taken off
string matrix _dmap_csv(string scalar path)
{
    string colvector lines
    string rowvector one
    string matrix out
    real scalar i
    lines = cat(path)
    lines = select(lines, strtrim(lines) :!= "")   // a final empty line
    one = tokens(lines[1], ",")
    one = select(one, one :!= ",")
    out = J(rows(lines), cols(one), "")
    for (i = 1; i <= rows(lines); i++) {
        one = tokens(lines[i], ",")
        one = select(one, one :!= ",")
        out[i, .] = subinstr(one, char(34), "")
    }
    return(out)
}

// every area's count, mean, and population test; the three files
void _dmap_compute()
{
    string scalar y, level, release, support, sheet, area, entity, yearvar, why, cmd
    string rowvector fields
    string colvector A, codes, rel, sup, rec
    real colvector v, Y, sel, ys, yrs, given, E
    real scalar i, j, n, people, mean, gasp, minimum, pop, thr, missing, suppressed, released
    transmorphic scalar POP, SMALLEST, WHICH
    string colvector failed

    y = st_local("y")
    level = st_local("geography")
    fields = tokens(st_local("fields"))
    release = st_local("release")
    support = st_local("support")
    sheet = st_local("sheet")
    entity = st_local("entity")
    yearvar = st_local("yearvar")
    gasp = strtoreal(st_local("gasp"))
    minimum = strtoreal(st_local("minimum"))
    given = strtoreal(tokens(st_local("years")))'

    A = st_sdata(., st_local("area"))
    v = st_data(., y)
    Y = (yearvar != "" ? st_data(., yearvar) : J(rows(v), 1, .))
    E = (entity != "" ? st_data(., st_local("person")) : (1::rows(v)))
    codes = uniqrows(A)

    POP = asarray_create()
    SMALLEST = asarray_create("real")
    WHICH = asarray_create("real")
    if (gasp) _dmap_pops(st_local("population"), level, fields, POP, SMALLEST, WHICH)

    rel = _dmap_q("") + "," + _dmap_q(y + " mean by " + level)
    sup = _dmap_q("") + "," + _dmap_q(y + " mean by " + level)
    suppressed = 0
    released = 0
    failed = J(0, 1, "")
    for (i = 1; i <= rows(codes); i++) {
        area = codes[i]
        sel = selectindex(A :== area)
        n = rows(sel)
        people = rows(uniqrows(E[sel]))
        mean = mean(v[sel])
        why = ""
        if (people < minimum) why = strofreal(people) + " people, under the minimum of " + strofreal(minimum)
        pop = .
        thr = .
        if (gasp) {
            ys = Y[sel]
            yrs = (ys[1] < . ? uniqrows(ys) : given)
            pop = 0
            thr = 0
            missing = 0
            for (j = 1; j <= rows(yrs); j++) {
                if (!asarray_contains(POP, area + char(9) + strofreal(yrs[j])) | !asarray_contains(SMALLEST, yrs[j])) {
                    missing = yrs[j]
                    break
                }
                pop = pop + asarray(POP, area + char(9) + strofreal(yrs[j]))
                thr = thr + asarray(SMALLEST, yrs[j])
            }
            if (missing) {
                why = (why != "" ? why + "; " : "") + "no ACS population for " + strofreal(missing)
                pop = .
                thr = .
            }
            else if (pop < thr) {
                why = (why != "" ? why + "; " : "") + "population " + _dmap_num(pop) +
                      " (summed over its years) is under the least populous state's " + _dmap_num(thr)
            }
        }
        if (why != "") {
            suppressed++
            failed = failed \ area
        }
        else released++
        rel = rel \ (_dmap_q(area + " mean") + "," + _dmap_q(why != "" ? "D" : _dmap_sig(mean))) \
                    (_dmap_q(area + " N") + "," + _dmap_q(why != "" ? "D" : _dmap_count(people)))
        sup = sup \ (_dmap_q(area + " mean") + "," + _dmap_q(_dmap_num(mean))) \
                    (_dmap_q(area + " N") + "," + _dmap_q(_dmap_num(people))) \
                    (_dmap_q(area + " rows") + "," + _dmap_q(_dmap_num(n))) \
                    (_dmap_q(area + " population") + "," + _dmap_q(_dmap_num(pop))) \
                    (_dmap_q(area + " threshold") + "," + _dmap_q(_dmap_num(thr))) \
                    (_dmap_q(area + " suppressed") + "," + _dmap_q(why))
    }
    _dl_xl_put(release, sheet, _dl_cells(rel), 1)
    _dl_xl_put(support, sheet, _dl_cells(sup), 1)

    rec = ("* disclose_map record: " + _dl_id(release, sheet)) \
          ("* Written by disclose_map.ado on " + c("current_date") + " " + c("current_time") +
           ". Each comment line of the form key: value is a field.") \
          "*" \
          ("* variable: " + y) \
          ("* variable_label: " + st_varlabel(y)) \
          ("* geography: " + level) \
          ("* release_file: " + release + ", tab " + sheet) \
          ("* support_file: " + support + ", tab " + sheet) \
          ("* image_file: " + (st_local("shapes") != "" ? st_local("image") : "none: no shapes() given")) \
          ("* sample: " + strofreal(rows(v)) + " rows" + (entity != "" ? ", " + strofreal(rows(uniqrows(E))) + " people (" + entity + ")" : "")) \
          ("* areas: " + strofreal(rows(codes)) + ", " + strofreal(released) + " released, " + strofreal(suppressed) + " D") \
          ("* suppressed_areas: " + (rows(failed) ? invtokens(failed') : "")) \
          ("* minimum: " + strofreal(minimum) + " people per area") \
          ("* population_test: " + (gasp ? "each area's population summed over its years, against the least populous state's (handbook VI)" :
                                           "none: states are not part-state geographies"))
    if (gasp) {
        yrs = asarray_keys(SMALLEST)
        yrs = sort(yrs, 1)
        for (j = 1; j <= rows(yrs); j++) {
            rec = rec \ ("* least_populous_state_" + strofreal(yrs[j]) + ": " + asarray(WHICH, yrs[j]) + ", " +
                         _dmap_num(asarray(SMALLEST, yrs[j])) + " (among the states in the population file)")
        }
    }
    rec = rec \
          "* note: a D area fails the count minimum or the population test; nothing else is done to it" \
          "* note: if a total for the areas' parent (a state, or the nation) is released elsewhere, one D area among released ones could be worked out from it: suppress another area or the total too (handbook VIII)" \
          "* note: the map is drawn from the released means only, rounded to four significant digits, in five quantile classes" \
          "* note: the image is 1500 pixels wide, 300 DPI at five inches (III.C)"
    _dmap_write(st_local("record"), rec)
    st_local("suppressed", strofreal(suppressed))
    printf("{txt}disclose_map: %s by %s: %f areas, %f released, %f D -> tab {res}%s{txt} of {res}%s{txt}, {res}%s\n", y, level,
           rows(codes), released, suppressed, sheet, release, support)
}

end
