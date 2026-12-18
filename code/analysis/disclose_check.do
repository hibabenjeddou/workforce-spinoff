* disclose_check.do -- the checks, once, after every module: every implicit sample by subtraction, and the
* volume of output, across all the modules, read from the support workbook; written to $support for you to
* read, and the files to read listed. metafile.py runs it as its last job, from the project's root.
*
* Give disclose_check its options here: level(), check(), supportdir() (see disclose_check.ado).

adopath ++ "`c(pwd)'/code/analysis/programs"      // this project's own copies, ahead of any installed ones
do "code/analysis/programs/filepaths.do"           // $build, $release, $support

disclose_check
