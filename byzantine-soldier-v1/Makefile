CXXFLAGS ?= -O3 -std=c++17 -fPIC -fopenmp -Wall
EMBREE ?= -lembree4
libsun.so: sun.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
