all: src/light.so src/contact.so
CXX ?= g++
EMBREE ?= -l:libembree4.so.4
src/light.so: src/light.cpp
	$(CXX) -std=c++17 -fopenmp -O3 -fPIC -shared $(CPPFLAGS) $< $(EMBREE) -o $@
src/contact.so: src/contact.cpp
	$(CXX) -std=c++17 -O3 -fPIC -shared $< -o $@
