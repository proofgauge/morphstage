all: libsurface.so libdraw.so
CXXFLAGS = -std=c++17 -O3 -Wall -fPIC
libsurface.so: surface.cpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@
libdraw.so: draw.cpp
	$(CXX) $(CXXFLAGS) -shared $< -o $@
