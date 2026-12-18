* filepaths.do -- the folders the analysis reads from and writes to, as globals, from the project's root.
* The same folders as build/modules/filepaths.py: change one, change both.
*
*     $output    what the analysis writes
*     $build     data/derived: the build's outputs, and the .dta files the analysis reads
*     $release   output/results: the tables the analysis releases
*     $figures   output/figures: the figures the analysis releases
*     $support   what goes with the request and is never released: reg_support.csv, graph#_support.csv

global output "output"
global build "data/derived"
global release "$output/results"
global figures "$output/figures"
global support "$output/support"

foreach d in "$output" "$release" "$figures" "$support" {
    capture mkdir "`d'"
}
