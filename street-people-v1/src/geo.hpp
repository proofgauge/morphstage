#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr float pi = 3.14159265f, tau = 2 * pi, golden = 2.39996323f;
float sat(float x) { return clamp(x, 0.f, 1.f); }
float smooth(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
struct V {
  float x = 0, y = 0, z = 0;
  V operator+(V q) const { return {x + q.x, y + q.y, z + q.z}; }
  V operator-(V q) const { return {x - q.x, y - q.y, z - q.z}; }
  V operator-() const { return {-x, -y, -z}; }
  V operator*(float a) const { return {x * a, y * a, z * a}; }
  V operator*(V q) const { return {x * q.x, y * q.y, z * q.z}; }
  V operator/(float a) const { return *this * (1 / a); }
  void operator+=(V p) { *this = *this + p; }
};
V operator*(float a, V v) { return v * a; }
float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
float len(V v) { return sqrtf(dot(v, v)); }
constexpr V Z = {0, 0, 1}, X = {1, 0, 0}, Y = {0, 1, 0};
V unit(V a) {
  float m = len(a);
  return m > 1e-9f ? a / m : Z;
}
V ray(float a) { return {cosf(a), sinf(a), 0}; }
V rgb(int c) {
  V v = V{float(c >> 16), float((c >> 8) & 255), float(c & 255)} / 255;
  return v * v;
}
template <class T> T mix(T a, T b, float s) { return a + (b - a) * s; }
uint32_t hash32(uint32_t x) {
  x ^= x >> 16;
  x *= 0x7feb352dU;
  x ^= x >> 15;
  x *= 0x846ca68bU;
  return x ^ (x >> 16);
}
struct RNG {
  unsigned seed;
  float get() { return float(hash32(seed++) >> 8) / 16777216.f; }
  float operator()(float a = 0, float b = 1) { return mix(a, b, get()); }
  int pick(int n) { return int(get() * n); }
  float angle() { return get() * tau; }
  V disk(float r = 1) {
    float a = angle();
    return ray(a) * (sqrtf(get()) * r);
  }
  V jitter(float r = 1) {
    V d = disk(r);
    return d + Z * (*this)(-r, r);
  }
};
enum Surface { BARK, LEAF, OLIVE, FRUIT, SCALE, DRY, PETAL, MATTE, STONE };
struct Vertex {
  V p, n, c;
  float flex, u = -1, v = -1;
  int part = 0;
};
struct Face {
  int a, b, c, mat;
};
struct Mesh {
  int part = 0;
  vector<Vertex> v;
  vector<Face> f;
  int put(V p, V n, V c, float flex = 0) {
    v.push_back({p, n, c, flex, -1, -1, part});
    return int(v.size()) - 1;
  }
  void tri(int a, int b, int c, int mat) { f.push_back({a, b, c, mat}); }
  void quad(int a, int b, int c, int d, int mat) {
    tri(a, b, c, mat);
    tri(c, d, a, mat);
  }
  // Tapered generalized cylinder with a parallel-transported cross section.
  // Each longitudinal fibre follows a persistent phase through bends.
  void tube(const vector<V> &p, float r0, float r1, V c, int ns = 6, float rib = 0, float phase = 0,
            int mat = BARK, float twist = 0, float pinch = 1) {
    int last = int(p.size()) - 1, start = v.size();
    V axis = unit(p[1] - p[0]), u = unit(cross(axis, part == 5 ? Y : X));
    for (int i = 0; i <= last; i++) {
      float t = float(i) / last;
      axis = unit(p[min(last, i + 1)] - p[max(0, i - 1)]);
      u = unit(u - axis * dot(axis, u));
      V w = cross(axis, u);
      float r = mix(r0, r1, powf(t, pinch));
      for (int j = 0; j < ns; j++) {
        float a = tau * j / ns, q = a + phase + twist * t + .06f * sinf(6 * t + phase + 3 * a);
        float lobes = .48f * sinf(q * 5 + 2 * t) + .31f * sinf(q * 9 - 3 * t) + .22f * cosf(q * 13 + .4f);
        float slit = .5f + .5f * sinf(q * 27 + sinf(5 * q + 6 * t) + 3 * sinf(3 * q));
        float groove = .15f * powf(slit, 5);
        float gain = 1 + rib * (lobes - groove);
        V e = u * cosf(a) + w * sinf(a);
        float light = 1 + min(rib * 3, 1.f) * (.49f * lobes - 3.9f * groove + .16f * sinf(79 * q));
        int k = put(p[i] + e * (r * gain), e, c * max(.16f, light));
        if (i) {
          int h = j == 0 ? k + ns - 1 : k - 1;
          quad(h - ns, k - ns, k, h, mat);
        }
      }
    }
    if (rib > .04f) {
      for (int i = 0; i <= last; i++)
        for (int j = 0; j < ns; j++) {
          int k = start + i * ns + j;
          V du = v[start + i * ns + (j + 1) % ns].p - v[start + i * ns + (j + ns - 1) % ns].p;
          V dv = v[i == last ? k : k + ns].p - v[i ? k - ns : k].p;
          v[k].n = unit(mix(v[k].n, unit(cross(du, dv)), .72f));
        }
    }
    for (int j = 1; j < ns - 1; j++) {
      tri(start, start + j + 1, start + j, mat);
      int k = start + ns * last;
      tri(k, k + j, k + j + 1, mat);
    }
  }
  void stick(V a, V b, float ra, float rb, V col, int ns = 5, int mat = BARK) {
    tube({a, b}, ra, rb, col, ns, 0, 0, mat);
  }
  void oval(V p, V axis, float r, V col, int N = 7, int K = 4, int mat = FRUIT, float flex = 0) {
    V d = unit(axis), u = unit(cross(d, X)), w = cross(d, u);
    int s = put(p - axis, -d, col * .74f, flex);
    for (int i = 1; i < K; i++) {
      float a = pi * i / K;
      for (int j = 0; j < N; j++) {
        float b = tau * j / N;
        V e = (u * cosf(b) + w * sinf(b)) * sinf(a);
        int k = put(p - axis * cosf(a) + e * r, unit(e * len(axis) - d * (r * cosf(a))),
                    col * (1 - .19f * cosf(a)), flex);
        int h = j ? k - 1 : k + N - 1;
        if (i == 1)
          tri(s, k, h, mat);
        else
          quad(h - N, k - N, k, h, mat);
      }
    }
    int k = put(p + axis, d, col * 1.08f, flex);
    for (int j = 0; j < N; j++)
      tri(k - N + j, k - N + (j + 1) % N, k, mat);
  }
};
constexpr V white = {1, 1, 1};
float sq(float x) { return x * x; }
float wave(float x) { return .5f + .5f * sinf(x); }
float fract(float x) { return x - floorf(x); }
float noise(float x, float y) {
  int i = int(floorf(x)), j = int(floorf(y));
  float a = smooth(x - i), b = smooth(y - j);
  auto h = [](int i, int j) {
    return float(hash32(unsigned(i) * 712393U + unsigned(j) * 9137U) >> 8) / 16777216.f;
  };
  return mix(mix(h(i, j), h(i + 1, j), a), mix(h(i, j + 1), h(i + 1, j + 1), a), b);
}
enum Kind { Flesh = 14, Hair, Garment, Leather, Page, Frame, Flag, StoneTile, Soil, Trim, Gaze, Flame };
V forward(float a) { return {sinf(a), cosf(a), 0}; }
V rotate(V p, float a) {
  return X * (p.x * cosf(a) + p.y * sinf(a)) + Y * (p.y * cosf(a) - p.x * sinf(a)) + Z * p.z;
}
template <typename F> void skin(Mesh &m, int nx, int ny, int type, F sample, bool cycle = true) {
  int base = m.v.size();
  for (int j = 0; j <= ny; j++)
    for (int i = 0; i <= nx; i++) {
      auto v = sample(i, j);
      int k = m.put(v.p, v.n, v.c, v.flex);
      m.v[k].u = v.u;
      m.v[k].v = v.v;
      if (j && i)
        m.quad(k - nx - 2, k - nx - 1, k, k - 1, type);
    }
  for (int j = 0; j <= ny; j++)
    for (int i = 0; i <= nx; i++) {
      int k = base + j * (nx + 1) + i;
      auto &v = m.v[k];
      V d = m.v[k + (i < nx ? 1 : cycle ? 1 - nx : 0)].p - m.v[k - (i ? 1 : cycle ? 1 - nx : 0)].p;
      V e = m.v[k + (j < ny) * (nx + 1)].p - m.v[k - (j > 0) * (nx + 1)].p;
      v.n = unit(cross(e, d));
    }
}
void box(Mesh &m, V o, V a, V b, V c, V color, int mat) {
  auto face = [&](V u, V v, V r) {
    int s = m.v.size();
    for (int j : {-1, 1})
      for (int i : {-1, 1})
        m.put(o + (r + u * i + v * j) * .5f, unit(r), color);
    m.quad(s, s + 1, s + 3, s + 2, mat);
  };
  face(a, b, c);
  face(-a, b, -c);
  face(c, a, b);
  face(-c, a, -b);
  face(b, c, a);
  face(-b, c, -a);
}
void plank(Mesh &m, V o, V extent, V c, int k = Frame) {
  box(m, o, X * extent.x, Y * extent.y, Z * extent.z, c, k);
}
void ellipsoid(Mesh &m, V p, V size, V c, int mat, int n) {
  skin(m, n, n / 2, mat, [&](int i, int j) {
    float a = tau * i / n, b = pi * (float(j) / (n / 2) - .5f) * .999f;
    return Vertex{p + (forward(a) * cosf(b) + Z * sinf(b)) * size, {}, c * (.85f + .145f * sinf(b)), 0};
  });
}
struct Bound {
  V lo = {1e4, 1e4, 1e4}, hi = {-1e4, -1e4, -1e4};
  void include(V p) {
    lo = {min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)};
    hi = {max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)};
  }
  bool overlap(const Bound &b) const {
    return hi.x > b.lo.x && lo.x < b.hi.x && hi.y > b.lo.y && lo.y < b.hi.y && hi.z > b.lo.z &&
           lo.z < b.hi.z;
  }
};
