* filepaths.do -- the folders the analysis reads from and writes to, as globals, from the project's root.
* The same folders as build/modules/filepaths.py: change one, change both.
*
*     $output    everything the build and the analysis write
*     $build     the build's outputs, and the .dta files the analysis reads
*     $release   what the analysis releases: reg.csv, graph#.png, graph#.csv
*     $support   what goes with the request and is never released: reg_support.csv, graph#_support.csv

global output "output"
global build "$output/build"
global release "$output/release"
global support "$output/support"

foreach d in "$output" "$release" "$support" {
    capture mkdir "`d'"
}
