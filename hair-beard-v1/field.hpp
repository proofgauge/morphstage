#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <embree4/rtcore.h>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  V operator*(float b) const { return {x * b, y * b, z * b}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
  float len() const { return sqrtf(dot(*this)); }
  V unit() const { return *this * (1 / max(.00001f, len())); }
};
struct P {
  V p;
  float r;
};
struct Tri {
  unsigned a, b, c;
};
constexpr V X{1, 0, 0}, Y{0, 1, 0}, Z{0, 0, 1}, O{0, 1616, 40};
constexpr float pi = 3.14159265f;
inline float sat(float x) { return clamp(x, 0.f, 1.f); }
inline float ramp(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
template <class A> A mix(A a, A b, float k) { return a * (1 - k) + b * k; }
inline float sq(float x) { return x * x; }
inline uint32_t hash32(uint32_t x) {
  x ^= x >> 16;
  x *= 0x7feb352du;
  x ^= x >> 15;
  x *= 0x846ca68bu;
  return x ^ (x >> 16);
}
inline float value(uint32_t x) { return (hash32(x) >> 8) * 5.96046447754e-8f; }
struct Random {
  unsigned seed;
  float operator()() { return value(++seed); }
  float bell() { return ((*this)() + (*this)() + (*this)() - 1.5f); }
};
inline RTCRayHit ray(RTCScene scene, V p, V dir, float far = 3000, float near = .008f) {
  RTCRayHit h{};
  h.ray.org_x = p.x;
  h.ray.org_y = p.y;
  h.ray.org_z = p.z;
  h.ray.dir_x = dir.x;
  h.ray.dir_y = dir.y;
  h.ray.dir_z = dir.z;
  h.ray.tfar = far;
  h.ray.tnear = near;
  h.ray.mask = ~0u;
  h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
  rtcIntersect1(scene, &h);
  return h;
}
inline RTCScene triangles(RTCDevice device, const V *p, int n, const Tri *f, int nf) {
  auto scene = rtcNewScene(device);
  auto g = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, p, 0, sizeof(V),
                             n);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, f, 0, sizeof(Tri),
                             nf);
  rtcCommitGeometry(g);
  rtcAttachGeometry(scene, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(scene);
  return scene;
}

// A sagittal ray pair per (x,y) closes the mouth and eyelid gaps.
// Store distance to the outside of that conservative envelope. Units are mm.
struct Field {
  static constexpr int W = 233, H = 257, D = 241;
  static constexpr float dx = 1.25f;
  static constexpr V start{-145, 1410, -110};
  vector<float> u = vector<float>(W * H * D);
  // Lower envelope of parabolas along one row, squared distance in voxel units.
  void line(int i, int stride, int n) {
    int v[H + 2], m = 0;
    float z[H + 2], d[H + 2];
    v[0] = 0;
    z[0] = -1e12f;
    z[1] = 1e12f;
    for (int j = 0; j < n; j++)
      d[j] = u[i + j * stride];
    for (int j = 1; j < n; j++) {
      float a;
      for (;;) {
        int k = v[m];
        a = (d[j] - d[k] + float(j * j - k * k)) / (2 * (j - k));
        if (!m || a > z[m])
          break;
        m--;
      }
      m++;
      v[m] = j;
      z[m] = a;
      z[m + 1] = 1e12f;
    }
    m = 0;
    for (int j = 0; j < n; j++) {
      while (z[m + 1] < j)
        m++;
      u[i + j * stride] = sq(j - v[m]) + d[v[m]];
    }
  }
  void init(RTCScene scene) {
#pragma omp parallel for schedule(static)
    for (int i = 0; i < W * H; i++) {
      V p = start + V{(i % W) * dx, (i / W) * dx, 0};
      float back = ray(scene, p, Z, D * dx).ray.tfar / dx;
      float front = D - ray(scene, p + Z * (D * dx), Z * (-1), D * dx).ray.tfar / dx;
      for (int k = 0; k < D; k++)
        u[i * D + k] = k > back && k < front ? 1e6f : 0;
      line(i * D, 1, D);
    }
    auto finish = [&]() {
#pragma omp parallel for
      for (int i = 0; i < H * D; i++)
        line((i / D) * D * W + i % D, D, W);
#pragma omp parallel for
      for (int i = 0; i < W * D; i++)
        line(i, W * D, H);
#pragma omp parallel for
      for (int i = 0; i < W * D * H; i++)
        u[i] = max(0.f, sqrtf(u[i]) - .5f) * dx;
    };
    finish();
    vector<float> inside = u;
#pragma omp parallel for
    for (int j = 0; j < W * H; j++) {
      for (int k = 0; k < D; k++) {
        int i = j * D + k;
        u[i] = u[i] > 0 ? 0 : 1e6f;
      }
      line(j * D, 1, D);
    }
    finish();
#pragma omp parallel for
    for (int i = 0; i < W * D * H; i++)
      u[i] = inside[i] - u[i];
  }
  float depth(V p, V *grad = nullptr) const {
    V q = (p - start) * (1 / dx);
    if (q.x <= 0 || q.y <= 0 || q.z <= 0 || q.x >= W - 1 || q.y >= H - 1 || q.z >= D - 1)
      return -max({0.f, p.y - 1708.4f, -99.f - p.z, p.z - 162.f,
                   abs(p.x) - 112.f - 1.5f * max(0.f, 1480 - p.y)});
    int x = int(q.x), y = int(q.y), z = int(q.z);
    float ix = q.x - x, iy = q.y - y, iz = q.z - z;
    auto a = &u[(x + y * W) * D + z];
    const int b = D * W;
    float f = mix(a[0], a[1], iz), g = mix(a[D], a[D + 1], iz);
    float h = mix(a[b], a[b + 1], iz), j = mix(a[b + D], a[b + D + 1], iz);
    if (grad)
      *grad = V{mix(f - g, h - j, iy), mix(f - h, g - j, ix),
                mix(mix(a[0] - a[1], a[D] - a[D + 1], ix),
                    mix(a[b] - a[b + 1], a[b + D] - a[b + D + 1], ix), iy)}
                  .unit();
    return mix(mix(f, g, ix), mix(h, j, ix), iy);
  }
};
struct Bind {
  RTCDevice dev;
  RTCScene skin;
  Field field;
  Bind(V *v, int n, Tri *f, int nf) {
    dev = rtcNewDevice("threads=4");
    skin = triangles(dev, v, n, f, nf);
    field.init(skin);
  }
  ~Bind() {
    rtcReleaseScene(skin);
    rtcReleaseDevice(dev);
  }
  V push(V p) const {
    for (int i = 0; i < 4; i++) {
      V g{};
      float d = field.depth(p, &g);
      if (d < .16f)
        break;
      if (g.dot(g) < .5f)
        g = (p - O).unit();
      p = p + g * (d + .45f);
    }
    return p;
  }
};
extern "C" Bind *create(V *v, int n, Tri *f, int nf) { return new Bind(v, n, f, nf); }
extern "C" void close_bind(Bind *b) { delete b; }
