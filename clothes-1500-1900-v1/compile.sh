#!/bin/sh
set -eu
mkdir -p work
c++ -std=c++17 -O3 -fopenmp -fPIC -shared src/light.cpp -l:libembree4.so.4 -o work/light.so
c++ -std=c++17 -O3 -fPIC -shared src/contact.cpp -o work/contact.so
