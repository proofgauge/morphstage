#pragma once
#include "geo.hpp"
struct Projection {
  V eye, at, look, right, up;
  bool ortho;
  int w, h;
  float scale;
  Projection(V o, V a, float span, int w, int h, bool ortho)
      : eye(o), at(a), ortho(ortho), w(w), h(h), scale(w / span) {
    look = unit(a - o);
    right = unit(cross(look, Z));
    up = cross(right, look);
  }
  V project(V p) const {
    V d = p - eye;
    float t = dot(d, look);
    float s = ortho ? scale : scale / max(t, .01f);
    return {dot(d, right) * s + .5f * w, .5f * h - dot(d, up) * s, t};
  }
  V reconstruct(int i, int j, float z) const {
    return eye + look * z +
           (right * (i + .5f - w * .5f) + up * (h * .5f - j - .5f)) * ((ortho ? 1 : z) / scale);
  }
};
struct Buffer {
  Projection c;
  vector<float> depth;
  vector<int> face;
  vector<float> wa, wb;
  bool shadows;
  Buffer(Projection c, bool shadow) : c(c), shadows(shadow) {
    depth.resize(c.w * c.h, 1e5f);
    if (!shadow) {
      face.resize(depth.size(), -1);
      wa.resize(depth.size());
      wb.resize(depth.size());
    }
  }
  void draw(const Mesh &m) {
    vector<V> pts(m.v.size());
    for (size_t i = 0; i < pts.size(); i++)
      pts[i] = c.project(m.v[i].p);
    for (size_t j = 0; j < m.f.size(); j++) {
      Face f = m.f[j];
      V a = pts[f.a], b = pts[f.b], d = pts[f.c];
      if (min({a.z, b.z, d.z}) < .012f)
        continue;
      int L = max(0, int(ceilf(min({a.x, b.x, d.x}) - .5f))),
          R = min(c.w - 1, int(floorf(max({a.x, b.x, d.x}) - .5f)));
      int T = max(0, int(ceilf(min({a.y, b.y, d.y}) - .5f))),
          B = min(c.h - 1, int(floorf(max({a.y, b.y, d.y}) - .5f)));
      if (R < L || B < T)
        continue;
      V u = b - a, v = d - a;
      float det = u.x * v.y - u.y * v.x;
      if (abs(det) < 1e-8f)
        continue;
      float ux = v.y / det, uy = -v.x / det, vx = -u.y / det, vy = u.x / det;
      for (int y = T; y <= B; y++) {
        float p = ux * (L + .5f - a.x) + uy * (y + .5f - a.y),
              q = vx * (L + .5f - a.x) + vy * (y + .5f - a.y);
        for (int x = L; x <= R; x++, p += ux, q += vx) {
          if (p < 0 || q < 0 || p + q > 1)
            continue;
          int k = x + y * c.w;
          float h = c.ortho ? a.z + p * u.z + q * v.z : 1 / ((1 - p - q) / a.z + p / b.z + q / d.z);
          if (h >= depth[k])
            continue;
          depth[k] = h;
          if (shadows)
            continue;
          face[k] = j;
          wa[k] = c.ortho ? p : p * h / b.z;
          wb[k] = c.ortho ? q : q * h / d.z;
        }
      }
    }
  }
  float light(V p) const {
    V v = c.project(p);
    float u = v.x - .5f, t = v.y - .5f;
    if (u < 0 || u >= c.w - 1 || t < 0 || t >= c.h - 1)
      return 1;
    int x = int(u), y = int(t), i = x + y * c.w;
    float a = v.z - 1.38f / c.scale;
    return mix(mix(float(depth[i] > a), float(depth[i + 1] > a), fract(u)),
               mix(float(depth[i + c.w] > a), float(depth[i + c.w + 1] > a), fract(u)), fract(t));
  }
};
