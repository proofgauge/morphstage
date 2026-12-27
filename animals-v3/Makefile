CXX ?= g++
EMBREE ?= -l:libembree4.so.4
raster.so: raster.cpp
	$(CXX) -O3 -std=c++17 -fPIC -shared -fopenmp $(CPPFLAGS) $< $(EMBREE) -o $@
