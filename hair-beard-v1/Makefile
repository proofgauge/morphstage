CXXFLAGS ?= -O3 -std=c++17 -fPIC -fopenmp -Wall -Wextra
EMBREE ?= -lembree4
liblocks.so: locks.cpp field.hpp light.hpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared locks.cpp -o $@ $(EMBREE)
