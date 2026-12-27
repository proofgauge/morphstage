CXXFLAGS ?= -std=c++17 -O3 -fPIC -fopenmp -Wall
EMBREE ?= -lembree4
all: liblight.so libsurface.so
liblight.so: light.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -shared $< -o $@ $(EMBREE)
libsurface.so: surface.cpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@
