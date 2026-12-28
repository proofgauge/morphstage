#pragma once
#include "walker.hpp"

// Two consecutive guide poses per distant walker. Upper shapes are built only at knots.
// For the intervals, interpolate wrt the live pelvis and preserve the stance transform exactly.
struct KeyPair {
  int prev = -1, next = -1, count = 0;
  Mesh a, b;
  void update(Mesh &m, const Person &cast, const Pose &key) {
    m.v.clear();
    m.f.clear();
    V pts[19];
    Walker(cast, key, m, pts, true).build();
    count++;
  }
  void sample(Mesh &out, const Person &cast, const Pose *keys, int stride, int length, int t) {
    const auto &key = keys[t * stride];
    if (cast.interval == 1) {
      update(out, cast, key);
      return;
    }
    int l = t / 8 * 8, r = min(length - 1, l + 8);
    if (l != prev) {
      if (l == next)
        swap(a, b);
      else
        update(a, cast, keys[l * stride]);
      update(b, cast, keys[r * stride]);
      prev = l;
      next = r;
    }
    float u = l == r ? 0.f : float(t - l) / (r - l);
    auto &first = keys[l * stride], &last = keys[r * stride];
    out.f = a.f;
    out.v.resize(a.v.size());
    V center = key.hip - mix(first.hip, last.hip, u);
    for (size_t i = 0; i < a.v.size(); i++) {
      const auto &v = a.v[i], &w = b.v[i];
      auto &q = out.v[i];
      q = v;
      q.n = unit(mix(v.n, w.n, u));
      q.c = mix(v.c, w.c, u);
      if (q.part == 2 || q.part == 3) {
        int j = q.part - 2;
        const auto &ref = first.sole[j], &cur = key.sole[j];
        V local = v.p - ref.p;
        // box corners use the plane gradient. The upper leather wears it too.
        local.z -= local.y * ref.rise;
        local = rotate(local, cur.yaw - ref.yaw);
        local.z += local.y * cur.rise;
        q.p = cur.p + local;
      } else if (q.part == 7 || q.part == 8) {
        int j = q.part - 7;
        float band = (v.p.z - first.sole[j].p.z) / max(.01f, first.knee[j].z - first.sole[j].p.z);
        V ankle = key.sole[j].p - mix(first.sole[j].p, last.sole[j].p, u);
        V knee = key.knee[j] - mix(first.knee[j], last.knee[j], u);
        q.p = mix(v.p, w.p, u) + mix(ankle, knee, sat(band));
      } else
        q.p = mix(v.p, w.p, u) + center;
    }
  }
};
using Cache = vector<KeyPair>;
extern "C" Cache *new_cache(int n) { return new Cache(n); }
extern "C" void release_cache(Cache *c) { delete c; }
extern "C" void fills(Cache *c, int *out) {
  for (auto &k : *c)
    *out++ = k.count;
}
