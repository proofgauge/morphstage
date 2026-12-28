#!/bin/sh
set -eu
mkdir -p work
g++ -std=c++17 -O3 -fPIC -shared -fopenmp -fno-math-errno src/street.cpp -o work/next.so
mv work/next.so work/libstreet.so
