all: src/studio.so
	$(MAKE) -C base
src/studio.so: src/studio.cpp
	$(CXX) -std=c++17 -O3 -fPIC -shared $< -o $@
