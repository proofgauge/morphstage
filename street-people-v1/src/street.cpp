#include "cache.hpp"
#include "screen.hpp"
#include <omp.h>

struct Section {
  float x, y, z, w;
};
struct Street {
  int n;
  const Section *rows;
  Section at(float y) const {
    int i = 1;
    while (i < n - 1 && rows[i].y <= y)
      i++;
    Section a = rows[i - 1], b = rows[i];
    if (a.y == b.y)
      return b;
    float u = sat((y - a.y) / (b.y - a.y));
    return {mix(a.x, b.x, u), y, mix(a.z, b.z, u), mix(a.w, b.w, u)};
  }
  // Entire bounding box must fit inside every crossed half-plane of the street.
  float margin(Bound b) const {
    float d = 1e5f;
    auto visit = [&](Section q) { d = min(d, q.w * .5f - max(q.x - b.lo.x, b.hi.x - q.x)); };
    visit(at(b.lo.y));
    visit(at(b.hi.y));
    for (int j = 0; j < n; j++)
      if (rows[j].y > b.lo.y && rows[j].y < b.hi.y)
        visit(rows[j]);
    return d;
  }
};
extern "C" void skeleton(int n, int nf, Person *a, Pose *keys, V *dst) {
#pragma omp parallel for num_threads(4)
  for (int j = 0; j < n * nf; j++) {
    Mesh l;
    Walker(a[j % n], keys[j], l, dst + j * 19, false).build();
  }
}
bool separate(const Mesh &p, const Mesh &q, V axis) {
  float left = -1e5f, right = 1e5f;
  for (const auto &v : p.v)
    left = max(left, dot(v.p, axis));
  for (const auto &v : q.v)
    right = min(right, dot(v.p, axis));
  return left <= right;
}
struct Reading {
  V lo, hi;
  float side, triangles;
  V sole[2][4];
  float floor[2][4];
  float depth[2];
};
static_assert(sizeof(Reading) == 42 * sizeof(float));
extern "C" int profile_size() { return sizeof(Person) / sizeof(float); }
extern "C" void check(int n, int nf, Person *a, Pose *keys, int nr, Section *rows, Reading *out,
                      unsigned char *flags) {
  Street road{nr, rows};
#pragma omp parallel num_threads(4)
  {
    Cache cache(n);
#pragma omp for schedule(static)
    for (int frame = 0; frame < nf; frame++) {
      vector<Mesh> people(n);
      vector<Bound> bounds(n);
      const Pose *p = keys + frame * n;
      for (int i = 0; i < n; i++) {
        auto &v = people[i];
        int reserve = a[i].level > 1 ? 5000 : 2200;
        v.v.reserve(reserve);
        v.f.reserve(reserve * 2);
        cache[i].sample(v, a[i], keys + i, n, nf, frame);
        auto &d = out[frame * n + i];
        int foot[2] = {0, 0};
        for (auto &vert : v.v) {
          bounds[i].include(vert.p);
          if (vert.part != 2 && vert.part != 3)
            continue;
          int l = vert.part - 2;
          float dz = vert.p.z - road.at(vert.p.y).z;
          d.depth[l] = min(d.depth[l], dz);
          // box() writes its four lower corners at offsets 4..7.
          int offset = foot[l]++ - 4;
          if (offset >= 0 && offset < 4) {
            d.sole[l][offset] = vert.p;
            d.floor[l][offset] = dz;
          }
        }
        d.lo = bounds[i].lo;
        d.hi = bounds[i].hi;
        d.side = road.margin(bounds[i]);
        d.triangles = v.f.size();
        for (int k = 0; k < i; k++) {
          if (!bounds[k].overlap(bounds[i]))
            continue;
          V axis = unit(p[i].hip - p[k].hip);
          if (separate(people[k], v, axis) || separate(people[k], v, unit(V{axis.x, axis.y, 0})))
            continue;
          bool ok = false;
          for (int t = -8; t <= 8 && !ok; t++)
            ok = separate(people[k], v, rotate(unit(V{axis.x, axis.y, 0}), t * .084f));
          if (!ok)
            flags[(frame * n + i) * n + k] = 1;
        }
      }
    }
  }
}
#include "square.hpp"
