*! disclose_check 2.1 -- the implicit-sample and volume checks of an analysis, from its support workbooks alone
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/disclose_check.ado
*
* Typed once, at the end of the analysis -- code/analysis/disclose_check.do, which metafile.py runs after the
* last module:
*
*     disclose_check
*
* reg_disclose, sum_disclose, staggered_disclose, distribution_graph_disclose and disclose_map write the release
* and support workbooks, a tab per table, graph or map;
* none of them checks anything or saves any rows, and only sum_record keeps anything in memory, until the
* sum_disclose on the next line. This reads the support folder
* (and the release folder beside it) and nothing else -- no data, no microdata -- and writes there:
*
*     implicit_support.csv   every implicit sample a reader gets by subtracting released counts within one
*                            tab, beside the counts it is the difference of: passes, or check
*     implicit_memo.md       the same rows as sentences, for the clearance request memo
*
* Resolving a check row. Write why it reveals nothing (two groups of one variable, side by side) in its
* resolution column of implicit_support.csv, by hand. Each run rewrites the file but keeps every resolution,
* matched to its row by kind and implicit_description, and the memo lists the row under Resolved with it.
* A resolution whose row is gone (a spec renumbered or dropped) is kept as a row of its own, verdict "no
* longer found", until it is moved to its row or deleted: a changed release is read again, never resolved
* by an old argument.
*     volume_support.csv     a line per released estimate; volume_summary.csv the estimates, the entities
*                            and their ratio, from the *_volume.csv files each call writes beside its
*                            support workbook. No limits: compare them with the handbook's (IV.B) by hand
*
* It judges nothing on screen. It lists the files to open, and the request is ready only once someone has
* read them: every release workbook, and in the support folder every check row and the volume of output.
*
* WHAT IT ASSUMES -- AND WHAT IT CANNOT CHECK
*
* The support workbooks hold counts, not rows, so they cannot say which samples sit inside which. This check
* subtracts counts and nothing more, so it is only right for releases built the way it assumes:
*
*     1. No overlapping union sets. Where B and C are taken together from A -- A - (B + C) -- B and C share
*        no rows: two groups of one variable, two bars, x == 1 and x == 0. Two samples that overlap (the
*        employers and the large firms among all firms) are NOT handled: their leftover is A - B - C + (B
*        and C), which no subtraction of two or three counts gives.
*     2. No counts added after the fact. Nothing released later, or in another file or request, gives the
*        size of an overlap between samples released here (the large employers, beside the employers and
*        the large firms). That count turns overlapping samples into implicit samples (handbook Appendix A,
*        Example 5), and this check never sees it: it compares counts within one tab only.
*
* A release that breaks either is NOT compatible with this check: it can hold an implicit sample under the
* minimum and pass here. Check such a release by hand, with the rows, before it goes out.
*
* What it does. A released count is a row of a support tab whose statistic is N, N ..., or ... N (N, N if
* x == 1, N of income, bar 2 N, N unique pik) and that the release tab of the same name also has: in the
* release workbook named for the support workbook (tables_support.xlsx -> tables.xlsx) in the release
* folder. Each tab is named tables/commute. Within each tab, each row is a pair, A - B for each two counts that differ, or a union, A - (B + C) for
* each count less two others when something is left (0 is two samples that make up a third). The
* difference of the unrounded values is the implicit sample's size, if A holds B (and C); under the
* assumptions above that is the only thing the counts leave open. Above 0 and under 15 (or the level's
* minimum) it is marked check: an implicit sample under the minimum if A holds the others -- suppress or
* collapse, or show that A does not hold them (two groups of one variable, two bars, are not inside each
* other). 15 or more passes whatever the overlap: no arrangement of the rows leaves fewer. Beside each, the
* same difference of the released, rounded values: what a reader would get. A tab's lines grow as the
* cube of its counts: up to about 7,500 with 25.
*
* Options
*     supportdir()   the support folder (default $support)
*     releasedir()   the release folder (default $release, else the support folder): the counts its
*                    workbooks release are the ones subtracted
*     level()        national (default), state, substate or zip: the minimum
*     check()        definitions to work out besides, each of specs' Ns in the tab named before them
*                    with a colon (workbook/tab, or the tab alone when no other workbook has one of its
*                    name). A tab named holds until another is, so one definition can take a count in one
*                    tab from a count in another -- the only way two tabs are ever compared:
*                        check("tables/samples: 1 - 2" "samples: 1 - (3 + 4)" "tables/reg: 1 - tables/sub: 2")
*                    A tab's name here holds none of ( ) + -. A number is that spec's released N: its N
*                    row, which a regression's spec and a recorded count have. - takes the right from the
*                    left (rows of the left not in the right, if the left holds them), + adds (two that
*                    share no rows) and parentheses group. It is the same subtraction, on specs you name, so
*                    it rests on the same assumptions: + on samples that overlap, or a count added after
*                    the fact, is not compatible with it. & (rows in both) is not offered: an overlap's size
*                    is in no support tab -- it needs the rows. Each is a row of implicit_support.csv,
*                    kind named: passes with none or at least the minimum, check under it, and "not a
*                    sample" below 0, where what is taken away is more than what it is taken from

program define disclose_check
    version 17
    syntax [, SUPPORTdir(string) RELEASEdir(string) LEVel(string) CHECK(string asis)]
    local defs
    foreach d of local check {                   // each definition, apart: char(31) between them
        local defs `"`defs'`=char(31)'`d'"'
    }
    if `"`supportdir'"' == "" local supportdir "$support"
    if `"`releasedir'"' == "" local releasedir "$release"
    if `"`supportdir'"' == "" {
        di as err "disclose_check: no support folder: give supportdir(), or do code/analysis/programs/filepaths.do first, which sets $support"
        exit 198
    }
    capture mata: _dl_loaded()
    if _rc {
        quietly findfile _disclose_lib.ado
        quietly run `"`r(fn)'"'
    }
    mata: _dc_implicit(_dl_unquote(st_local("supportdir")), _dl_unquote(st_local("releasedir")), st_local("level"), ///
                       st_local("defs"))
    mata: _dl_vo_report(_dl_unquote(st_local("supportdir")))

    di as txt _n "{hline 100}"
    di as txt "disclose_check: the checks are written to the files below, and judged in none of this output."
    di as txt "They assume no overlapping union sets and no counts added after the fact (see disclose_check.ado):"
    di as txt "a release that breaks either is not compatible with them. Open and read each one before anything"
    di as txt "is requested for release:"
    if `"`releasedir'"' != "" {
        di as txt _n "  what would be released, in " as res `"`releasedir'"'
        local files : dir `"`releasedir'"' files "*", respectcase
        foreach f of local files {
            if substr(`"`f'"', 1, 2) != "~$" di as res `"    `f'"'
        }
    }
    di as txt _n "  the checks, in " as res `"`supportdir'"'
    di as res "    implicit_support.csv" as txt "   every implicit sample by subtraction: resolve each check row, or say why in its resolution column"
    di as res "    implicit_memo.md" as txt "       the same, as sentences for the clearance request memo"
    di as res "    volume_summary.csv" as txt "     the volume of output: estimates, entities, and entities per estimate"
    di as txt _n "  and each release workbook's *_support.xlsx beside them, the same tabs unrounded"
    di as txt "{hline 100}"
end


capture mata: mata drop _dc_*()
version 17
mata:
mata set matastrict on

// the support workbooks in folder, sorted, without the lock files Excel leaves beside one it has open
string colvector _dc_books(string scalar folder)
{
    string colvector files
    files = dir(folder, "files", "*_support.xlsx")
    if (rows(files)) files = select(files, substr(files, 1, 2) :!= "~$")
    return(rows(files) ? sort(files, 1) : J(0, 1, ""))
}

// implicit_support.csv and implicit_memo.md in folder: within each tab of each support workbook there,
// every two released counts subtracted, and every count less two others
void _dc_implicit(string scalar folder, string scalar relfolder, string scalar level, string scalar names)
{
    string colvector files, lines, name, rel, desc, code, sheets
    string rowvector head, f, rhead, defs
    string matrix out, named
    string scalar base, rpath, spath, lab, spec, key, id
    real colvector n, src
    real scalar i, j, k, l, a, b, need, table, cs, cd, cc, cl, cv, rl, rv, flagged, pairs, t, tab
    transmorphic released

    need = max((15, _dl_minimum(level)))
    if (relfolder == "") relfolder = folder        // no release folder: the release workbooks beside the support ones
    files = _dc_books(folder)
    name = rel = desc = code = J(0, 1, "")
    n = src = J(0, 1, .)                         // each count's value, and the tab it is in
    tab = 0
    for (i = 1; i <= rows(files); i++) {
        base = substr(files[i], 1, strlen(files[i]) - strlen("_support.xlsx"))
        rpath = pathjoin(relfolder, base + ".xlsx")
        spath = pathjoin(folder, files[i])
        if (!fileexists(rpath)) {
            printf("{txt}disclose_check: %s has no release workbook %s: none of its counts is released, so none is subtracted\n",
                   files[i], rpath)
            continue
        }
        sheets = _dl_sheets(spath)
        for (t = 1; t <= rows(sheets); t++) {
        id = base + "/" + sheets[t]
        tab++
        // the release tab's values, by spec and statistic: a reg_disclose/sum_disclose table, or a graph's
        // or map's two columns (statistic, value) under a title line
        released = asarray_create()
        lines = _dl_xl_lines(rpath, sheets[t])
        if (!rows(lines)) {
            printf("{txt}disclose_check: %s has no tab %s: none of its counts is released, so none is subtracted\n",
                   rpath, sheets[t])
            continue
        }
        rhead = (rows(lines) ? _dl_fields(lines[1]) : J(1, 0, ""))
        table = (cols(rhead) & rhead[1] == "spec")
        rl = (table ? selectindex(rhead :== "statistic") : 1)
        rv = (table ? selectindex(rhead :== "estimate") : 2)
        for (k = 2; k <= rows(lines); k++) {
            f = _dl_fields(lines[k])
            if (cols(f) < max((rl, rv))) continue
            asarray(released, (table ? f[1] : "") + char(31) + f[rl], f[rv])
        }
        // the support tab's counts, kept when the release tab has them too
        lines = _dl_xl_lines(spath, sheets[t])
        head = (rows(lines) ? _dl_fields(lines[1]) : J(1, 0, ""))
        table = (cols(head) & head[1] == "spec")
        cs = 1
        cd = (table ? selectindex(head :== "description") : 0)
        cc = (table ? selectindex(head :== "code") : 0)
        cl = (table ? selectindex(head :== "statistic") : 1)
        cv = (table ? selectindex(head :== "estimate") : 2)
        for (k = 2; k <= rows(lines); k++) {
            f = _dl_fields(lines[k])
            if (cols(f) < max((cl, cv))) continue
            lab = f[cl]
            if (!(lab == "N" | substr(lab, 1, 2) == "N " | substr(lab, -2, .) == " N")) continue
            if (strtoreal(f[cv]) >= .) continue
            spec = (table ? f[cs] : "")
            key = spec + char(31) + lab
            if (!asarray_contains(released, key)) continue
            name = name \ (id + (spec != "" ? " spec " + spec : "") + ": " + lab)
            n = n \ strtoreal(f[cv])
            src = src \ tab
            rel = rel \ asarray(released, key)
            desc = desc \ (cd ? f[cd] : "")
            code = code \ (cc ? f[cc] : "")
        }
        }
    }

    // within each tab: every two counts, the larger first; then every count less two others, when
    // something is left. Each kind counted first, so its rows are written into room made once
    k = 0
    for (i = 1; i <= rows(n); i++) {
        for (j = i + 1; j <= rows(n); j++) k = k + (src[i] == src[j] & n[i] != n[j])
    }
    pairs = k
    for (a = 1; a <= rows(n); a++) {
        for (j = 1; j <= rows(n); j++) {
            for (l = j + 1; l <= rows(n); l++) {
                k = k + (src[a] == src[j] & src[a] == src[l] & a != j & a != l & n[a] - n[j] - n[l] > 0)
            }
        }
    }
    out = J(k, 17, "")
    k = flagged = 0
    for (i = 1; i <= rows(n); i++) {
        for (j = i + 1; j <= rows(n); j++) {
            if (src[i] != src[j] | n[i] == n[j]) continue
            a = (n[i] > n[j] ? i : j)
            b = (a == i ? j : i)
            out[++k, .] = _dc_row("implicit sample", (name[a], desc[a], code[a]), n[a], rel[a],
                                  (name[b], desc[b], code[b]), n[b], rel[b], need, flagged)
        }
    }
    for (a = 1; a <= rows(n); a++) {
        for (j = 1; j <= rows(n); j++) {
            for (l = j + 1; l <= rows(n); l++) {
                if (src[a] != src[j] | src[a] != src[l] | a == j | a == l | n[a] - n[j] - n[l] <= 0) continue
                out[++k, .] = _dc_row("implicit sample of a union", (name[a], desc[a], code[a]), n[a], rel[a],
                                      (name[j] + " + " + name[l], (desc[j] == desc[l] ? desc[j] : desc[j] + " + " + desc[l]),
                                       (code[j] == code[l] ? code[j] : code[j] + " + " + code[l])),
                                      n[j] + n[l], _dc_plus(rel[j], rel[l]), need, flagged)
            }
        }
    }
    // ---- the definitions check() names, first
    named = J(0, 17, "")
    defs = tokens(names, char(31))
    defs = (cols(defs) ? select(defs, defs :!= char(31)) : defs)
    for (i = 1; i <= cols(defs); i++) named = named \ _dc_named(strtrim(defs[i]), folder, relfolder, need, flagged)
    out = named \ out
    k = rows(out)                                 // the rows found, before any kept for a resolution alone
    out = _dc_resolve(pathjoin(folder, "implicit_support.csv"), out)

    _dl_write(pathjoin(folder, "implicit_support.csv"), _dl_row(_dc_head()) \ _dl_lines(out))
    _dl_write(pathjoin(folder, "implicit_memo.md"), _dc_memo(out, need))
    printf("{txt}disclose_check: %f released counts, %f pairs and %f unions, %f named, %f under the minimum of %f (%f resolved by hand) -> {res}%s\n",
           rows(n), pairs, k - pairs - rows(named), rows(named), flagged, need,
           sum((out[., 13] :== "check") :& (out[., 18] :!= "")), pathjoin(folder, "implicit_support.csv"))
    if (rows(out) > k) {
        printf("{err}disclose_check: %f %s written by hand %s no row of this release: kept in implicit_support.csv as no longer found, to move or delete\n",
               rows(out) - k, (rows(out) - k == 1 ? "resolution" : "resolutions"), (rows(out) - k == 1 ? "matches" : "match"))
    }
}

// the resolutions written by hand in the resolution column of the last implicit_support.csv, each copied onto
// the row of out with the same kind and implicit_description; one that matches no row is kept as a row of
// its own, "no longer found", so a rerun never drops it. out gains the column
string matrix _dc_resolve(string scalar path, string matrix out)
{
    string colvector lines, keys
    string rowvector head, f, gone
    string matrix kept
    string scalar key
    real scalar k, ck, cd, cr
    transmorphic R, used
    kept = out, J(rows(out), 1, "")
    if (!fileexists(path)) return(kept)
    lines = cat(path)
    if (!rows(lines)) return(kept)
    head = _dl_fields(lines[1])
    head[1] = subinstr(head[1], uchar(65279), "")      // the byte-order mark a spreadsheet may write
    ck = selectindex(head :== "kind")
    cd = selectindex(head :== "implicit_description")
    cr = selectindex(head :== "resolution")
    if (cols(ck) != 1 | cols(cd) != 1 | cols(cr) != 1) return(kept)
    R = asarray_create()                              // kind, description -> (kind, description, resolution)
    for (k = 2; k <= rows(lines); k++) {
        f = _dl_fields(lines[k])
        if (cols(f) < max((ck, cd, cr))) continue
        if (strtrim(f[cr]) == "") continue
        asarray(R, f[ck] + char(31) + f[cd], (f[ck], f[cd], strtrim(f[cr])))
    }
    used = asarray_create()
    for (k = 1; k <= rows(kept); k++) {
        key = kept[k, 1] + char(31) + kept[k, 10]
        if (!asarray_contains(R, key)) continue
        f = asarray(R, key)
        kept[k, 18] = f[3]
        asarray(used, key, 1)
    }
    keys = asarray_keys(R)
    if (!rows(keys)) return(kept)
    keys = sort(keys, 1)
    for (k = 1; k <= rows(keys); k++) {
        if (asarray_contains(used, keys[k])) continue
        f = asarray(R, keys[k])
        gone = J(1, 18, "")
        gone[1] = f[1]
        gone[10] = f[2]
        gone[13] = "no longer found"
        gone[14] = "no row of this release has this kind and description: move the resolution to its row, or delete this one"
        gone[18] = f[3]
        kept = kept \ gone
    }
    return(kept)
}

// one definition check() names, worked out on its specs' released Ns: a row of implicit_support.csv, its
// first term the larger and the rest what is taken from it. A spec is a number in the tab named before it
// with a colon, which holds until another is named: "tables/samples: 1 - (3 + 4)" is all one tab, and
// "tables/reg: 1 - tables/sum: 2" takes a count in one tab from a count in another
string rowvector _dc_named(string scalar def, string scalar folder, string scalar relfolder, real scalar need,
                           real scalar flagged)
{
    string scalar first, rest, big1, rest1
    string rowvector t, row, tabs
    transmorphic A
    real rowvector big, all
    real scalar p, d, one
    if (ustrregexm(def, "&")) _dc_bad(def, "& (rows in both) needs the rows, and disclose_check reads the support workbooks alone")
    t = _dc_tokens(def, folder, relfolder, A, tabs)
    one = (cols(tabs) == 1)                                  // one tab: named once, as "tab: 1 - 2"
    p = 1
    big = _dc_term(t, p, A, def)
    first = _dc_text(t[|1 \ p - 1|], one)
    if (p > cols(t)) _dc_bad(def, "nothing is taken from " + first)
    rest = _dc_text(t[|p \ cols(t)|], one)
    if (ustrregexm(rest, "^- ") & !ustrregexm(ustrregexra(substr(rest, 3, .), "[(][^()]*[)]", ""), "[+-]")) {
        rest = substr(rest, 3, .)                             // one thing taken away: it alone
    }
    p = 1
    all = _dc_expr(t, p, A, def)
    if (p <= cols(t)) _dc_bad(def, _dc_text(t[p], 0) + " is out of place")
    d = big[1] - all[1]                                       // what is taken away, unrounded
    big1 = (one ? tabs[1] + ": " + first : first)
    rest1 = (one ? tabs[1] + ": " + rest : rest)
    row = _dc_row("named", (big1, "", ""), big[1], (big[2] < . ? strofreal(big[2]) : ""),
                  (rest1, "", ""), d, (big[2] < . & all[2] < . ? strofreal(big[2] - all[2]) : ""),
                  need, flagged)
    row[10] = def
    if (all[1] <= 0) {                                        // not flagged after all: no rows, or no sample
        flagged--
        row[13] = (all[1] == 0 ? "passes" : "not a sample")
        row[14] = (all[1] == 0 ? "no rows: zero is no risk (V.A)" :
                   "below 0: what is taken away is more than what it is taken from, so they overlap or do not nest")
    }
    return(row)
}

// a definition as tokens: ( ) + - and each spec as tab<char(31)>number, every tab's specs' Ns in A
// (tab<char(31)>spec -> (N, released N)) and the tabs it names, in order, in tabs. A tab is named
// before its first spec with a colon; a tab's name in a definition holds none of ( ) + -
string rowvector _dc_tokens(string scalar def, string scalar folder, string scalar relfolder,
                            transmorphic A, string rowvector tabs)
{
    string rowvector t, chunks, keys
    string scalar ch, name, num, tab, base, sheet
    transmorphic S
    real scalar i, k
    A = asarray_create()
    tabs = J(1, 0, "")
    t = J(1, 0, "")
    tab = ""
    chunks = tokens(ustrregexra(def, "([()+-])", char(30) + "$1" + char(30)), char(30))
    for (i = 1; i <= cols(chunks); i++) {
        ch = strtrim(chunks[i])
        if (ch == "" | ch == char(30)) continue
        if (anyof(("(", ")", "+", "-"), ch)) {
            t = t, ch
            continue
        }
        num = ch
        if (ustrregexm(ch, "^(.*):[ ]*([^:]*)$")) {          // a tab named before its spec
            name = strtrim(ustrregexs(1))
            num = strtrim(ustrregexs(2))
            tab = _dc_where(name, folder, def, base, sheet)  // as the rows name it: tables/samples
            if (!anyof(tabs, tab)) {
                tabs = tabs, tab
                S = _dc_specs(tab, folder, relfolder, def)
                keys = asarray_keys(S)'
                for (k = 1; k <= cols(keys); k++) asarray(A, tab + char(31) + keys[k], asarray(S, keys[k]))
            }
        }
        if (num == "") continue                              // "tab:" before a parenthesis
        if (!ustrregexm(num, "^[0-9]+$")) _dc_bad(def, "a definition is tabs, spec numbers, - and +, and parentheses, not " + ch)
        if (tab == "") _dc_bad(def, "name the tab before a colon: " + char(34) + "tables/reg: 1 - 2" + char(34))
        t = t, tab + char(31) + num
    }
    if (!cols(t)) _dc_bad(def, "it names no spec")
    return(t)
}

// the workbook and tab a definition names, "tables/samples" or "samples": base and sheet, and the tab's
// name as both find it, stem/tab
string scalar _dc_where(string scalar file, string scalar folder, string scalar def, string scalar base,
                        string scalar sheet)
{
    string colvector files, found
    string scalar have
    real scalar i
    files = _dc_books(folder)
    found = J(0, 1, "")
    for (i = 1; i <= rows(files); i++) {
        base = substr(files[i], 1, strlen(files[i]) - strlen("_support.xlsx"))
        if (strpos(file, "/") & base != substr(file, 1, strpos(file, "/") - 1)) continue
        have = _dl_sheet_in(_dl_sheets(pathjoin(folder, files[i])), (strpos(file, "/") ? substr(file, strpos(file, "/") + 1, .) : file))
        if (have != "") found = found \ (base + "/" + have)
    }
    if (!rows(found)) _dc_bad(def, file + " is no tab of a support workbook in " + folder)
    if (rows(found) > 1) _dc_bad(def, file + " is a tab of more than one workbook: name it as " + invtokens(found', " or "))
    base = substr(found[1], 1, strpos(found[1], "/") - 1)
    sheet = substr(found[1], strpos(found[1], "/") + 1, .)
    return(found[1])
}

// a release tab's specs' Ns, unrounded and as released: spec -> (N, released N)
transmorphic _dc_specs(string scalar file, string scalar folder, string scalar relfolder, string scalar def)
{
    transmorphic A, R
    string colvector lines
    string rowvector f, head
    string scalar path, base, sheet
    real scalar k, cl, cv
    (void) _dc_where(file, folder, def, base, sheet)
    path = pathjoin(relfolder, base + ".xlsx")
    lines = _dl_xl_lines(path, sheet)
    if (!rows(lines)) _dc_bad(def, file + " is not a tab of a release workbook with its support beside it (" + path + ")")
    R = asarray_create()
    head = _dl_fields(lines[1])
    if (head[1] != "spec") _dc_bad(def, file + " has no specs to name: a regression's or summary's tab has")
    cl = selectindex(head :== "statistic")
    cv = selectindex(head :== "estimate")
    for (k = 2; k <= rows(lines); k++) {
        f = _dl_fields(lines[k])
        if (f[cl] == "N") asarray(R, f[1], _dc_num(f[cv]))
    }
    A = asarray_create()
    lines = _dl_xl_lines(pathjoin(folder, base + "_support.xlsx"), sheet)
    head = _dl_fields(lines[1])
    cl = selectindex(head :== "statistic")
    cv = selectindex(head :== "estimate")
    for (k = 2; k <= rows(lines); k++) {
        f = _dl_fields(lines[k])
        if (f[cl] == "N" & asarray_contains(R, f[1])) asarray(A, f[1], (strtoreal(f[cv]), asarray(R, f[1])))
    }
    return(A)
}

// a sum and difference of terms: (N, released N)
real rowvector _dc_expr(string rowvector t, real scalar p, transmorphic A, string scalar def)
{
    real rowvector v, w
    string scalar op
    v = _dc_term(t, p, A, def)
    while (p <= cols(t)) {
        if (t[p] != "+" & t[p] != "-") break
        op = t[p++]
        w = _dc_term(t, p, A, def)
        v = (op == "+" ? v + w : v - w)
    }
    return(v)
}

// a spec number, or a definition in parentheses
real rowvector _dc_term(string rowvector t, real scalar p, transmorphic A, string scalar def)
{
    real rowvector v
    if (p > cols(t)) _dc_bad(def, "it ends where a spec is wanted")
    if (t[p] == "(") {
        p++
        v = _dc_expr(t, p, A, def)
        if (p > cols(t)) _dc_bad(def, "a ( with no )")
        if (t[p] != ")") _dc_bad(def, "a ( with no )")
        p++
        return(v)
    }
    if (anyof(("(", ")", "+", "-"), t[p])) _dc_bad(def, t[p] + " where a spec is wanted")
    if (!asarray_contains(A, t[p])) {
        _dc_bad(def, "spec " + substr(t[p], strpos(t[p], char(31)) + 1, .) + " has no released N in tab " +
                substr(t[p], 1, strpos(t[p], char(31)) - 1))
    }
    return(asarray(A, t[p++]))
}

// tokens back into a definition's words: (3 + 4), not ( 3 + 4 ); each spec its number alone when the
// definition names one tab (one), else tab: number
string scalar _dc_text(string rowvector t, real scalar one)
{
    string rowvector w
    real scalar i, c
    w = t
    for (i = 1; i <= cols(w); i++) {
        c = strpos(w[i], char(31))
        if (c) w[i] = (one ? substr(w[i], c + 1, .) : substr(w[i], 1, c - 1) + ": " + substr(w[i], c + 1, .))
    }
    return(subinstr(subinstr(invtokens(w), "( ", "("), " )", ")"))
}

void _dc_bad(string scalar def, string scalar why)
{
    errprintf("disclose_check: check(%s): %s\n", def, why)
    exit(198)
}

// implicit_support.csv's columns: the larger count, the count (or two) taken from it, the difference
string rowvector _dc_head()
{
    return(("kind", "larger_spec", "larger_description", "larger_code", "larger_N", "subset_spec",
            "subset_description", "subset_code", "subset_N", "implicit_description", "implicit_N",
            "implicit_entities", "verdict", "why", "larger_released", "subset_released", "released_difference",
            "resolution"))
}

// one row of implicit_support.csv: the larger less the smaller (one count, or two summed), unrounded and
// as released, and its verdict; flagged counts the rows marked check
string rowvector _dc_row(string scalar kind, string rowvector big, real scalar nbig, string scalar rbig,
                         string rowvector small, real scalar nsmall, string scalar rsmall, real scalar need,
                         real scalar flagged)
{
    real scalar d
    string scalar why, verdict
    d = nbig - nsmall
    if (d < need) {
        verdict = "check"
        why = "an implicit sample of " + strofreal(d) + ", under the minimum of " + strofreal(need) + ", if " +
              big[1] + " holds " + small[1] + (kind == "implicit sample of a union" ? ", which share no rows" : "") +
              ": suppress or collapse, or show it does not hold them"
        flagged++
    }
    else {
        verdict = "passes"
        why = "at least " + strofreal(need) + " however the rows lie"
    }
    return((kind, big, strofreal(nbig), small, strofreal(nsmall), big[1] + " minus " + small[1], strofreal(d), "",
            verdict, why, rbig, rsmall, _dc_less(rbig, rsmall)))
}

// implicit_memo.md: the same rows as sentences, for the clearance request memo, which must identify every
// implicit sample (handbook II.B): those to check first, then those that pass
string colvector _dc_memo(string matrix out, real scalar need)
{
    string colvector md, check, done, pass, gone
    string scalar line, res
    real scalar i
    check = done = pass = gone = J(0, 1, "")
    for (i = 1; i <= rows(out); i++) {
        res = (out[i, 18] != "" ? " Resolved: " + out[i, 18] + (ustrregexm(out[i, 18], "[.!?]$") ? "" : ".") : "")
        if (out[i, 13] == "no longer found") {
            gone = gone \ (strofreal(rows(gone) + 1) + ". **" + out[i, 10] + "** (" + out[i, 1] + ")." + res)
            continue
        }
        line = "**" + out[i, 10] + "** -- " + out[i, 11] + (out[i, 11] == "1" ? " row" : " rows") + ": " +
               out[i, 2] + " (" + out[i, 5] + ") less " + out[i, 6] + " (" + out[i, 9] + "). Released: " +
               out[i, 15] + " less " + out[i, 16] + (out[i, 17] != "" ? " = " + out[i, 17] : "") + "."
        if (out[i, 13] == "check" & res == "") check = check \ (strofreal(rows(check) + 1) + ". " + line + " " + out[i, 14] + ".")
        else if (out[i, 13] == "check") done = done \ (strofreal(rows(done) + 1) + ". " + line + res)
        else pass = pass \ (strofreal(rows(pass) + 1) + ". " + line + res)
    }
    md = "# Implicit samples" \ "" \
         ("For the clearance request memo (FSRDC handbook II.B): every implicit sample a reader gets by " +
          "subtracting released counts within one tab, from the support workbooks alone. Their counts are in " +
          "implicit_support.csv, beside this file; disclose_check rewrites both, keeping each resolution " +
          "written by hand in that file's resolution column.") \ "" \
         ("These checks assume no overlapping union sets and no counts added after the fact -- in a later " +
          "request, or another tab -- that give the size of an overlap between samples released here. A " +
          "release that breaks either is not compatible with them, and must be checked by hand.") \ "" \
         (strofreal(rows(check) + rows(done)) + " under the minimum of " + strofreal(need) + " if nested, " +
          strofreal(rows(done)) + " of them resolved; " + strofreal(rows(pass)) + " pass.") \ ""
    if (!rows(out)) return(md \ "None found.")
    if (rows(check)) md = md \ "## To check: under the minimum if the larger sample holds the others" \ "" \ check \ ""
    if (rows(done)) md = md \ "## Resolved: under the minimum if nested, and why that does not reveal it" \ "" \ done \ ""
    if (rows(pass)) md = md \ "## Pass: at least the minimum however the rows lie" \ "" \ pass \ ""
    if (rows(gone)) {
        md = md \ "## Resolutions that match no row of this release" \ "" \
             ("Written by hand for a row disclose_check no longer finds: move each to its row in " +
              "implicit_support.csv, or delete it.") \ "" \ gone \ ""
    }
    return(md)
}

// a released count as a number (as written: 1,000 too), or missing when it is not one (<15)
real scalar _dc_num(string scalar s)
{
    return(strtoreal(subinstr(s, ",", "")))
}

// the sum of two released counts, blank when either is not a number
string scalar _dc_plus(string scalar a, string scalar b)
{
    return(_dc_num(a) < . & _dc_num(b) < . ? strofreal(_dc_num(a) + _dc_num(b)) : "")
}

// what a reader gets from two released counts: their difference, blank when either is not a number
string scalar _dc_less(string scalar a, string scalar b)
{
    return(_dc_num(a) < . & _dc_num(b) < . ? strofreal(_dc_num(a) - _dc_num(b)) : "")
}

end
