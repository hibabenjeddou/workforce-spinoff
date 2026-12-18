*! _disclose_lib 1.3 -- the rounding, counting and workbook rules the disclosure helpers share, and the
* copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/_disclose_lib.ado
*  volume of output they write to the support folder. Nothing is held in memory between calls -- but
*  sum_record's record, until the sum_disclose on the next line: disclose_check reads the support folder's
*  workbooks
*
* Mata functions defined in one ado-file are not found from another until that file has been loaded, so
* each helper loads this one first, the way it loads itself:
*
*     capture mata: _dl_loaded()
*     if _rc {
*         quietly findfile _disclose_lib.ado
*         quietly run `"`r(fn)'"'
*     }
*
* The rules (FSRDC Disclosure Avoidance Methods handbook, section V.B): estimates to four significant
* digits; counts to <15, then the nearest 10 / 50 / 100 / 500 / 1,000, then four significant digits
* from 1,000,000. The minimum count for a level: 3 national, 10 state, 20 substate, 100 zip.

capture program drop _disclose_lib
program define _disclose_lib
    version 17
end


capture mata: mata drop _dl_*()
version 17
mata:
mata set matastrict on

void _dl_loaded()
{
}

// ======== numbers

// x to four significant digits, written out in full: 12,340 and 0.001234, never 1.234e+04
string scalar _dl_sig(real scalar x)
{
    real scalar d, r, dec
    if (x >= .) return("")
    if (x == 0) return("0")
    d = floor(log10(abs(x)))
    // by a whole power of ten, which is exact where 0.0001 is not, so a tie (0.28125, 589.25) goes away from zero
    r = (d >= 3 ? round(x / 10^(d - 3)) * 10^(d - 3) : round(x * 10^(3 - d)) / 10^(3 - d))
    d = floor(log10(abs(r)))                     // 9,999.6 rounds up into the next power of ten
    dec = max((0, 3 - d))
    if (dec == 0) return(strtrim(strofreal(r, "%32.0fc")))
    if (d <= -5) {                               // under 0.0001: 3.416e-150, not a hundred and fifty zeros
        return((r < 0 ? "-" : "") + strofreal(round(abs(r) / 10^(d - 3)) / 1000, "%5.3f") + "e-" +
               strofreal(-d, "%02.0f"))
    }
    return(strtrim(strofreal(r, "%32." + strofreal(dec) + "f")))
}

// an unweighted count, rounded by the FSRDC rules
string scalar _dl_count(real scalar n0)
{
    real scalar n, step
    n = round(n0)
    if (n < 15) return("<15")
    if (n < 100) step = 10
    else if (n < 1000) step = 50
    else if (n < 10000) step = 100
    else if (n < 100000) step = 500
    else if (n < 1000000) step = 1000
    else return(_dl_sig(n))
    return(strtrim(strofreal(floor(n / step + 0.5) * step, "%32.0fc")))
}

// a share as the handbook releases one (V.B.2): its count of 1s and its N, each rounded by the count rule,
// and the share their quotient -- so neither count is given unrounded. The caller suppresses a share whose
// 1s are under the minimum
string scalar _dl_share(real scalar ones, real scalar n)
{
    return(_dl_sig(strtoreal(subinstr(_dl_count(ones), ",", "")) / strtoreal(subinstr(_dl_count(n), ",", ""))))
}

// x unrounded, for a support file
string scalar _dl_num(real scalar x)
{
    return(x >= . ? "" : strtrim(strofreal(x, "%21.0g")))
}

// x to four significant digits, as a number: what a graph draws
real scalar _dl_round(real scalar x)
{
    return(x >= . ? . : strtoreal(subinstr(_dl_sig(x), ",", "")))
}

real colvector _dl_round_v(real colvector v)
{
    real colvector out
    real scalar i
    out = v
    for (i = 1; i <= rows(v); i++) out[i] = _dl_round(v[i])
    return(out)
}

// text with every number of more than four significant digits rounded where it stands, so a label drawn on
// a graph shows nothing more precise than the graph: "above 0.43152" -> "above 0.4315"
string scalar _dl_words(string scalar s)
{
    string scalar out, rest, num, marked
    real scalar p
    out = ""
    rest = s
    while (ustrregexm(rest, "(?<![A-Za-z0-9_.])-?[0-9][0-9,]*(\.[0-9]+)?")) {
        num = ustrregexs(0)
        marked = ustrregexrf(rest, "(?<![A-Za-z0-9_.])-?[0-9][0-9,]*(\.[0-9]+)?", char(1))
        p = ustrpos(marked, char(1))             // where the match stood
        out = out + usubstr(rest, 1, p - 1) + _dl_word(num)
        rest = usubstr(marked, p + 1, .)
    }
    return(out + rest)
}

// one number from text: as written when it has four significant digits or fewer, else rounded
string scalar _dl_word(string scalar num)
{
    string scalar digits
    digits = ustrregexra(ustrregexra(num, "[^0-9]", ""), "^0+", "")
    if (strlen(digits) <= 4) return(num)
    return(_dl_sig(strtoreal(subinstr(num, ",", ""))))
}

// the minimum count for a level, or an error naming the levels
real scalar _dl_minimum(string scalar level)
{
    if (level == "" | level == "national") return(3)
    if (level == "state") return(10)
    if (level == "substate") return(20)
    if (level == "zip") return(100)
    errprintf("level() is national, state, substate or zip, not %s\n", level)
    exit(198)
}

// ======== files

// one CSV field, quoted only when it has to be
string scalar _dl_field(string scalar s)
{
    if (!ustrregexm(s, "[,\x22\r\n]") & strtrim(s) == s) return(s)
    return(char(34) + subinstr(s, char(34), char(34) + char(34)) + char(34))
}

string scalar _dl_row(string rowvector fields)
{
    real scalar i
    string scalar out
    out = _dl_field(fields[1])
    for (i = 2; i <= cols(fields); i++) out = out + "," + _dl_field(fields[i])
    return(out)
}

// one CSV line, split into its fields
string rowvector _dl_fields(string scalar line)
{
    string rowvector out
    string scalar f, c
    real scalar i, quoted
    out = J(1, 0, "")
    f = ""
    quoted = 0
    for (i = 1; i <= strlen(line); i++) {
        c = substr(line, i, 1)
        if (quoted) {
            if (c == char(34) & substr(line, i + 1, 1) == char(34)) {
                f = f + c
                i++
            }
            else if (c == char(34)) quoted = 0
            else f = f + c
        }
        else if (c == char(34)) quoted = 1
        else if (c == ",") {
            out = out, f
            f = ""
        }
        else f = f + c
    }
    return(out, f)
}

void _dl_write(string scalar path, string colvector lines)
{
    real scalar fh, i
    if (fileexists(path)) unlink(path)
    fh = fopen(path, "w")
    for (i = 1; i <= rows(lines); i++) fput(fh, lines[i])
    fclose(fh)
}

void _dl_append(string scalar path, string colvector lines)
{
    real scalar fh, i
    fh = fopen(path, "a")
    for (i = 1; i <= rows(lines); i++) fput(fh, lines[i])
    fclose(fh)
}

// a path without the quotes it may have come in
string scalar _dl_unquote(string scalar path)
{
    return(subinstr(path, char(34), ""))
}

// where a support file goes: beside the release file, or in folder when one is given
string scalar _dl_support(string scalar stem, string scalar folder)
{
    if (folder == "") return(stem + "_support")
    return(pathjoin(_dl_unquote(folder), pathbasename(stem) + "_support"))
}

// ======== workbooks
//
// A release is two workbooks: stem.xlsx, the release request, and stem_support.xlsx in the support folder
// (beside it without supportdir()). Each table, graph or map is a tab of both, of the same name, every cell
// text as written ("1,000", "<15", "D"). Beside the support workbook are its volume ledger,
// stem_support_volume.csv, and sum_disclose's stem_support_pseudo.csv, each line naming its tab as
// stem/tab. A graph's or map's image is stem_tab.png beside the release workbook. A call writes one tab,
// in one of three ways, its option:
//     append     add to the tab: sheet(), else the workbook's last; started when it is not there
//     newsheet   start the tab: sheet(), else the next free name. A tab of that name is started over
//     newbook    delete both workbooks, their ledgers and images, and start them with the tab

// the two workbooks of a release path, into release and support
void _dl_books(string scalar path, string scalar folder, string scalar release, string scalar support)
{
    string scalar stem
    stem = pathrmsuffix(_dl_unquote(path))
    release = stem + ".xlsx"
    support = _dl_support(stem, folder) + ".xlsx"
}

// how a call writes, from its options: one of append, newsheet and newbook
string scalar _dl_mode(string scalar who)
{
    if (st_local("replace") != "") {
        errprintf("%s: replace is now newbook (start the workbooks over) or newsheet (start one tab over)\n", who)
        exit(198)
    }
    if ((st_local("append") != "") + (st_local("newsheet") != "") + (st_local("newbook") != "") != 1) {
        errprintf("%s: choose one of append (add to a tab), newsheet (start a tab) and newbook (start the workbooks over)\n", who)
        exit(198)
    }
    return(st_local("append") != "" ? "append" : (st_local("newsheet") != "" ? "newsheet" : "newbook"))
}

// a tab's name as Excel takes one: 1 to 31 characters, none of [ ] : * ? / \, no ' at either end
string scalar _dl_sheetname(string scalar who, string scalar s0)
{
    string scalar s
    string rowvector bad
    real scalar i
    s = strtrim(_dl_unquote(s0))
    bad = ("[", "]", ":", "*", "?", "/", char(92))
    for (i = 1; i <= cols(bad); i++) {
        if (strpos(s, bad[i])) {
            errprintf("%s: sheet(%s): a tab's name has none of [ ] : * ? / %s\n", who, s, char(92))
            exit(198)
        }
    }
    if (s == "" | ustrlen(s) > 31 | substr(s, 1, 1) == "'" | substr(s, -1, 1) == "'" | ustrlower(s) == "history") {
        errprintf("%s: sheet(%s): a tab's name is 1 to 31 characters, with no ' at either end, and not History\n", who, s)
        exit(198)
    }
    return(s)
}

// a tab as it names its lines and samples: stem/tab
string scalar _dl_id(string scalar release, string scalar sheet)
{
    return(pathbasename(pathrmsuffix(release)) + "/" + sheet)
}

// a file beside the release workbook for one of its tabs: stem_tab.png. The tab's name made safe for one
string scalar _dl_beside(string scalar release, string scalar sheet, string scalar ext)
{
    return(pathrmsuffix(release) + "_" + ustrregexra(sheet, "[^A-Za-z0-9_.-]", "_") + ext)
}

// a workbook's tabs, in order; none when it is not there
string colvector _dl_sheets(string scalar book)
{
    class xl scalar B
    if (!fileexists(book)) return(J(0, 1, ""))
    B.load_book(book)
    return(B.get_sheets())
}

// the name a list of tabs gives s, matched as Excel matches them, whatever the case; "" when none
string scalar _dl_sheet_in(string colvector sheets, string scalar s)
{
    real colvector i
    if (!rows(sheets)) return("")
    i = selectindex(ustrlower(sheets) :== ustrlower(s))
    return(length(i) ? sheets[i[1]] : "")
}

// a tab's cells, every one text, to its last row and column with anything in them; none when the
// workbook or the tab is not there. The rows end at the first empty one: the helpers write none
string matrix _dl_xl_get(string scalar book, string scalar sheet)
{
    class xl scalar B
    string matrix out, block
    string scalar name
    real colvector used
    real scalar nc, r
    if (!fileexists(book)) return(J(0, 0, ""))
    B.load_book(book)
    name = _dl_sheet_in(B.get_sheets(), sheet)
    if (name == "") return(J(0, 0, ""))
    B.set_sheet(name)
    used = selectindex(B.get_string((1, 1), (1, 256)) :!= "")'
    nc = (length(used) ? max(used) : 0)
    if (!nc) return(J(0, 0, ""))
    out = J(0, nc, "")
    r = 1
    while (1) {
        block = B.get_string((r, r + 999), (1, nc))
        used = selectindex(rowsum(block :!= "") :== 0)
        if (!length(used)) {
            out = out \ block
            r = r + 1000
            continue
        }
        if (used[1] > 1) out = out \ block[|1, 1 \ used[1] - 1, nc|]
        break
    }
    return(out)
}

// cells into a tab from row r: the tab started over when r is 1, and the workbook and tab made when not there
void _dl_xl_put(string scalar book, string scalar sheet, string matrix cells, real scalar r)
{
    class xl scalar B
    string scalar name
    if (!fileexists(book)) {
        B.create_book(book, sheet, "xlsx")
        name = sheet
    }
    else {
        B.load_book(book)
        name = _dl_sheet_in(B.get_sheets(), sheet)
        if (name == "") {
            B.add_sheet(sheet)
            name = sheet
        }
        else if (r == 1) B.clear_sheet(name)
    }
    B.set_mode("open")
    B.set_sheet(name)
    if (rows(cells) & cols(cells)) B.put_string(r, 1, cells)
    B.close_book()
}

// lines added below a tab's last row, or starting it (start, or no tab yet)
void _dl_xl_add(string scalar book, string scalar sheet, string colvector lines, real scalar start)
{
    if (start) _dl_xl_put(book, sheet, _dl_cells(lines), 1)
    else if (rows(lines)) _dl_xl_put(book, sheet, _dl_cells(lines), rows(_dl_xl_get(book, sheet)) + 1)
}

// a tab as CSV lines, a line a row
string colvector _dl_xl_lines(string scalar book, string scalar sheet)
{
    string matrix c
    string colvector out
    real scalar i
    c = _dl_xl_get(book, sheet)
    out = J(rows(c), 1, "")
    for (i = 1; i <= rows(c); i++) out[i] = _dl_row(c[i, .])
    return(out)
}

// CSV lines as cells, a row a line, as wide as the widest
string matrix _dl_cells(string colvector lines)
{
    string rowvector f
    string matrix out
    real scalar i
    out = J(rows(lines), 0, "")
    for (i = 1; i <= rows(lines); i++) {
        f = _dl_fields(lines[i])
        if (cols(f) > cols(out)) out = out, J(rows(out), cols(f) - cols(out), "")
        out[|i, 1 \ i, cols(f)|] = f
    }
    return(out)
}

// the workbooks of a release deleted, with their ledgers and their tabs' images and records
void _dl_drop_book(string scalar release, string scalar support)
{
    string colvector sheets, side
    real scalar i, j
    sheets = _dl_sheets(release)
    for (i = 1; i <= rows(sheets); i++) {
        side = _dl_beside(release, sheets[i], ".png") \ _dl_beside(release, sheets[i], "_code.do")
        for (j = 1; j <= rows(side); j++) if (fileexists(side[j])) unlink(side[j])
    }
    side = release \ support \ _dl_vo_path(support) \ (pathrmsuffix(support) + "_pseudo.csv")
    for (j = 1; j <= rows(side); j++) if (fileexists(side[j])) unlink(side[j])
}

// the tab a call writes, settled by its mode before anything is written: newbook deletes both workbooks
// first; newsheet starts sheet, else the next free <prefix>N, over; append adds to sheet, else the release
// workbook's last tab, and starts it when it is not there. Both workbooks there or neither, the tab in both
// or neither. Returns 1 when the tab starts empty; sheet comes back as the tab's name
real scalar _dl_tab(string scalar who, string scalar release, string scalar support, string scalar sheet,
                    string scalar mode, string scalar prefix)
{
    string colvector rs, ss
    string scalar have
    real scalar k, there
    if (sheet != "") sheet = _dl_sheetname(who, sheet)
    if (mode == "newbook") _dl_drop_book(release, support)
    if (fileexists(release) != fileexists(support)) {
        errprintf("%s: %s and %s go together, and only one is there: start both with newbook\n", who, release, support)
        exit(601)
    }
    rs = _dl_sheets(release)
    ss = _dl_sheets(support)
    if (sheet == "") {
        if (mode == "append" & rows(rs)) sheet = rs[rows(rs)]
        else {
            k = 1
            while (_dl_sheet_in(rs \ ss, prefix + strofreal(k)) != "") k++
            sheet = prefix + strofreal(k)
        }
    }
    have = _dl_sheet_in(rs, sheet)
    there = (have != "")
    if (there != (_dl_sheet_in(ss, sheet) != "")) {
        errprintf("%s: tab %s is in only one of %s and %s: start it again with newsheet\n", who, sheet, release, support)
        exit(601)
    }
    if (there) sheet = have                      // as the workbook spells it
    if (mode == "newsheet" & there) printf("{txt}%s: tab %s was in %s: started over\n", who, sheet, release)
    return(mode != "append" | !there)
}

// the lines of a tab, by their first field (stem/tab), taken out of a CSV beside the support workbook
void _dl_side_drop(string scalar path, string scalar id)
{
    string colvector lines
    real colvector keep
    real scalar i
    if (!fileexists(path)) return
    lines = cat(path)
    keep = J(rows(lines), 1, 1)
    for (i = 2; i <= rows(lines); i++) keep[i] = (_dl_fields(lines[i])[1] != id)
    _dl_write(path, select(lines, keep))
}

// ======== regressors

real scalar _dl_binary(real colvector v)
{
    return(all((v :== 0) :| (v :== 1)))
}

// the variables a term is made of: "3.event#1.treated" -> (event, treated); "i.event" and "event" -> event
string rowvector _dl_vars(string scalar term)
{
    string rowvector parts
    real scalar i
    parts = tokens(subinstr(term, "#", " "))
    for (i = 1; i <= cols(parts); i++) parts[i] = ustrregexra(parts[i], "^[^.]*[.]", "")
    return(parts)
}

// whether an e(b) column is a factor level (3.event, 3b.event#1.treated) of the term stem (i.event#i.treated)
real scalar _dl_level_of(string scalar nm, string scalar stem)
{
    string colvector have, want
    if (!ustrregexm(nm, "(^|#)[0-9]+[a-z]*[.]")) return(0)
    have = sort(_dl_vars(nm)', 1)
    want = sort(_dl_vars(stem)', 1)
    if (rows(want) != rows(have)) return(0)
    return(want == have)
}

// the 0/1 indicator a factor term is on the rows touse marks: the product of the levels it names. A
// continuous part (c.x) leaves its dummies' split, as the handbook asks of a dummy times something
// continuous
real colvector _dl_indicator(string scalar nm, string scalar touse, real scalar n)
{
    string rowvector parts
    real colvector v
    real scalar i, level
    parts = tokens(subinstr(nm, "#", " "))
    v = J(n, 1, 1)
    for (i = 1; i <= cols(parts); i++) {
        if (!ustrregexm(parts[i], "^([0-9]+)[a-z]*[.](.+)$")) continue
        level = strtoreal(ustrregexs(1))
        v = v :* (st_data(., ustrregexs(2), touse) :== level)
    }
    return(v)
}

// ======== the release and support files reg_disclose and sum_disclose write: spec by spec, rows of
//          spec, [description, code,] statistic, estimate, se, p; and the support file's fixed columns

string rowvector _dl_suphead()
{
    return(("spec", "description", "code", "statistic", "estimate", "se", "p", "support_N",
            "N_x1", "N_x0", "N_y1", "N_y0", "N_x1_y1", "N_x1_y0", "N_x0_y1", "N_x0_y0"))
}

// the rows of one spec already written: the tab's header and the specs in it
string rowvector _dl_header(string scalar book, string scalar sheet, real colvector specs)
{
    string colvector lines
    real scalar i
    lines = _dl_xl_lines(book, sheet)
    specs = J(0, 1, .)
    if (!rows(lines)) return(J(1, 0, ""))
    for (i = 2; i <= rows(lines); i++) specs = specs \ strtoreal(_dl_fields(lines[i])[1])
    return(_dl_fields(lines[1]))
}

// the tab of one call by who in the two workbooks, settled by mode (_dl_tab), and when it is added to,
// checked before anything is: the support tab's columns, and the release tab's (set by the call that
// started it). Returns the release tab's columns; sheet comes back as the tab's name, start as 1 when it
// starts empty, and spec, 0 for the next free number, as the spec's number
string rowvector _dl_open(string scalar who, string scalar release, string scalar support, string scalar sheet,
                          string scalar mode, real scalar hasdesc, real scalar hascode, real scalar spec,
                          real scalar start)
{
    string rowvector relhead, suphead, have
    real colvector specs, more
    string scalar where

    suphead = _dl_suphead()
    relhead = "spec", (hasdesc ? "description" : J(1, 0, "")), (hascode ? "code" : J(1, 0, "")),
              ("statistic", "estimate", "se", "p")
    specs = J(0, 1, .)
    start = _dl_tab(who, release, support, sheet, mode, "Sheet")
    if (!start) {
        where = "tab " + sheet + " of "
        if (_dl_header(support, sheet, more) != suphead) {
            errprintf("%s: %s%s is not a support tab reg_disclose or sum_disclose wrote\n", who, where, support)
            exit(198)
        }
        have = _dl_header(release, sheet, specs)
        if (cols(have) < 5 | have[1] != "spec" | have[|cols(have) - 3 \ cols(have)|] != ("statistic", "estimate", "se", "p")) {
            errprintf("%s: %s%s is not a release tab reg_disclose or sum_disclose wrote\n", who, where, release)
            exit(198)
        }
        if ((hasdesc & !anyof(have, "description")) | (hascode & !anyof(have, "code"))) {
            errprintf("%s: %s%s was started without the %s column; start it over with newsheet to add one\n",
                      who, where, release, (hasdesc & !anyof(have, "description") ? "description" : "code"))
            exit(198)
        }
        relhead = have
        specs = specs \ more
    }
    if (spec == 0) spec = (rows(specs) ? max(specs) : 0) + 1
    else if (anyof(specs, spec)) {
        errprintf("%s: spec %f is already in tab %s of %s: give another spec() or leave it out\n", who, spec, sheet, release)
        exit(110)
    }
    return(relhead)
}

// one spec's rows, added to the tab of both workbooks, or starting it
void _dl_close(string scalar release, string scalar support, string scalar sheet, string rowvector relhead,
               string colvector rel, string colvector sup, real scalar start)
{
    _dl_xl_add(release, sheet, (start ? _dl_row(relhead) \ rel : rel), start)
    _dl_xl_add(support, sheet, (start ? _dl_row(_dl_suphead()) \ sup : sup), start)
}

string scalar _dl_rel(string rowvector head, real scalar spec, string scalar desc, string scalar cmd,
                       string scalar label, string rowvector values)
{
    string rowvector row
    row = strofreal(spec)
    if (anyof(head, "description")) row = row, desc
    if (anyof(head, "code")) row = row, cmd
    return(_dl_row((row, label, values)))
}

string scalar _dl_sup(real scalar spec, string scalar desc, string scalar cmd, string scalar label,
                       string rowvector values, real scalar n, real rowvector counts)
{
    string rowvector row
    real scalar j
    row = strofreal(spec), desc, cmd, label, values, _dl_num(n)
    for (j = 1; j <= 8; j++) row = row, _dl_num(counts[j])
    return(_dl_row(row))
}


// ======== entities

// the unique entities among the rows of the data in memory that mask marks: e's distinct values, missing
// left out; missing when e is "" or not a variable
real scalar _dl_units(string scalar e, real colvector mask)
{
    string colvector s
    real colvector v
    if (e == "" | _st_varindex(e) >= .) return(.)
    if (st_isstrvar(e)) {
        s = select(st_sdata(., e), mask)
        s = select(s, s :!= "")
        return(rows(s) ? rows(uniqrows(s)) : 0)
    }
    v = select(st_data(., e), mask)
    v = select(v, v :< .)
    return(rows(v) ? rows(uniqrows(v)) : 0)
}

// ======== volume of output (handbook IV, Appendix C)
//
// Every released row is an estimate, half of one, or none, and every helper writes a line for each to its
// volume file in the support folder, beside its support workbook (tables_support.xlsx ->
// tables_support_volume.csv): its tab (tables/commute), spec, statistic, count, why, and the sample it rests on, with that sample's N and unique
// entities ($disclose_entity, or sum_disclose's entity(); blank without one). disclose_check reads every
// volume file there, so nothing is held in memory between calls. What counts (IV.A; Appendix C):
//     a coefficient with its SE and p                  1   the p is its own t-test's, from the two beside it
//     a mean with its SE and SD, of a variable         1   the SD "in relation to the row of means" (C3a)
//     N of a sample, or a count of its entities         1
//     a 0/1 variable's share                           0   the quotient of its two released counts; its count
//                                                          of 1s is 1
//     a 0/1 subset's N (release_splits)                1
//     a kernel density's point (its x and height)      1   "every grid point representing a data point" (IV.A)
//     a base level, a dropped term, a D                0   nothing is released
// A statistic repeated across specs or tables on the same rows -- an N, the mean of y beside each
// regression -- counts once (C2). The support files cannot say which samples are the same rows, so they
// stand in samples of the same size: the same class of statistic on samples with the same N and the same
// unique entities counts once. Two different samples of exactly that size are counted as one -- an
// assumption, like disclose_check's, that the release has to meet. The summary is the estimates, the
// unique entities (else rows) of the research sample -- taken as the largest sample, the fewest it can
// hold -- and the one ratio of the two, all entities over all estimates. It holds no limits and judges
// nothing: the analyst and the reviewer compare it with IV.B's (5,000 estimates, 30 entities per
// estimate) by hand, and add an earlier request's total, as the count is cumulative across requests.
//
// The ledger's columns: tab, spec, statistic, count, why, dedupe class (kept for the reader), sample,
// sample N, sample entities

// one ledger line; the sample is filled in by _dl_vo_save's caller, or here
string rowvector _dl_vo_line(string scalar release, string scalar spec, string scalar stat, real scalar n,
                             string scalar why, string scalar dedupe, real scalar N, string scalar sample)
{
    return((release, spec, stat, strofreal(n), why, dedupe, sample, strofreal(N), ""))
}

// the volume file beside a support workbook
string scalar _dl_vo_path(string scalar support)
{
    return(pathrmsuffix(support) + "_volume.csv")
}

string rowvector _dl_vo_head()
{
    return(("file", "spec", "statistic", "estimates", "why", "dedupe", "sample", "sample_N", "sample_entities"))
}

// write a call's lines to the volume file beside its support workbook, each naming its tab id (stem/tab):
// the tab's lines there taken out first when the call starts the tab (start)
void _dl_vo_save(string scalar support, string scalar id, string matrix vol, real scalar start)
{
    string scalar path
    string colvector lines
    real scalar i
    path = _dl_vo_path(support)
    if (start) _dl_side_drop(path, id)
    lines = J(rows(vol), 1, "")
    for (i = 1; i <= rows(vol); i++) lines[i] = _dl_row((id, vol[i, 2..9]))
    if (!fileexists(path)) _dl_write(path, _dl_row(_dl_vo_head()) \ lines)
    else _dl_append(path, lines)
}

// the volume of output of the support folder's releases, from its volume files: volume_support.csv (a
// line per released row) and volume_summary.csv (the estimates, the entities, and their ratio)
void _dl_vo_report(string scalar folder)
{
    string colvector files, raw, keys, where, spec, sample
    string matrix vo, summary
    string rowvector f
    real colvector counted, size, hit
    real scalar i, k, total, big
    string scalar key

    files = sort(dir(folder, "files", "*_volume.csv"), 1)
    vo = J(0, 9, "")
    for (k = 1; k <= rows(files); k++) {
        raw = cat(pathjoin(folder, files[k]))
        for (i = 2; i <= rows(raw); i++) {
            f = _dl_fields(raw[i])
            if (cols(f) == 9) vo = vo \ f
        }
    }
    if (!rows(vo)) return
    counted = strtoreal(vo[., 4])

    // ---- the same class (an N, the mean of y) on a sample of the same size counts once, at its first line:
    //      the support files' stand-in for the same rows. Not two samples of one spec, a table's by() groups,
    //      which are different rows whatever their size
    keys = spec = sample = J(0, 1, "")
    where = J(0, 1, "")
    for (i = 1; i <= rows(vo); i++) {
        if (vo[i, 6] == "" | counted[i] <= 0) continue
        key = vo[i, 6] + char(31) + vo[i, 8] + char(31) + vo[i, 9]
        hit = (rows(keys) ? selectindex((keys :== key) :& !((spec :== vo[i, 1] + char(31) + vo[i, 2]) :&
                                                            (sample :!= vo[i, 7]))) : J(0, 1, .))
        if (length(hit)) {
            counted[i] = 0
            vo[i, 5] = "counted once: the same " + vo[i, 6] + " of a sample of the same size as " + where[hit[1]]
        }
        else {
            keys = keys \ key
            spec = spec \ (vo[i, 1] + char(31) + vo[i, 2])
            sample = sample \ vo[i, 7]
            where = where \ (vo[i, 1] + " spec " + vo[i, 2] + ", " + vo[i, 3])
        }
    }
    vo[., 4] = strofreal(counted)
    total = sum(counted)

    // each sample's size: its unique entities when counted, else its rows. All of them are the largest's
    size = J(rows(vo), 1, .)
    for (i = 1; i <= rows(vo); i++) size[i] = (vo[i, 9] != "" ? strtoreal(vo[i, 9]) : strtoreal(vo[i, 8]))
    big = max(size \ 0)
    summary = ("estimates in this request", strofreal(total)) \
              ("unique entities (else rows) in the largest sample", strofreal(big)) \
              ("entities per estimate", (total ? strofreal(round(big / total, .01)) : ""))

    _dl_write(pathjoin(folder, "volume_support.csv"),
              _dl_row(("file", "spec", "statistic", "estimates", "why", "sample", "sample_N", "sample_entities")) \
              _dl_lines(vo[., (1..5, 7..9)]))
    _dl_write(pathjoin(folder, "volume_summary.csv"), _dl_row(("measure", "value")) \ _dl_lines(summary))
}

// each row of a matrix as a CSV line
string colvector _dl_lines(string matrix out)
{
    string colvector lines
    real scalar i
    lines = J(rows(out), 1, "")
    for (i = 1; i <= rows(out); i++) lines[i] = _dl_row(out[i, .])
    return(lines)
}

end
