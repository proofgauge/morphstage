#!/bin/sh
set -eu
mkdir -p work
g++ -std=c++17 -O3 -fPIC -shared -fopenmp -fno-math-errno src/render.cpp -o work/liblisten.so
