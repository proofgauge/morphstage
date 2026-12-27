#!/bin/sh
set -eu
mkdir -p work
g++ -std=c++17 -fPIC -shared -O3 -fno-math-errno -fopenmp src/stage.cpp -o work/build-$$.so
mv "work/build-$$.so" work/meal.so
