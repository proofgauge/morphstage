// Refittable binary hierarchy for triangle crossings of a deforming surface.
// Vertices arrive as the exact float32 points that go into the cache.
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <vector>
using namespace std;
namespace {
struct V {
  double x, y, z;
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  double dot(V b) const { return x * b.x + y * b.y + z * b.z; }
};
struct F {
  int v[3];
};
struct Box {
  float l[3], h[3];
  void join(const Box& a, const Box& b) {
    for (int j = 0; j < 3; j++) {
      l[j] = min(a.l[j], b.l[j]);
      h[j] = max(a.h[j], b.h[j]);
    }
  }
  bool hits(const Box& b) const {
    return (h[0] >= b.l[0]) & (h[1] >= b.l[1]) & (h[2] >= b.l[2]) &
           (l[0] <= b.h[0]) & (l[1] <= b.h[1]) & (l[2] <= b.h[2]);
  }
};
struct Node {
  Box b;
  int l, r;
};
struct Tree {
  vector<F> tri;
  vector<Node> nodes;
  vector<int> perm;
  vector<Box> boxes;
  vector<V> points;
  int count, limit, *pairs;
  Tree(int n, int m, const F* f, const float* v)
      : tri(f, f + m), perm(m), boxes(m), points(n) {
    iota(perm.begin(), perm.end(), 0);
    nodes.reserve(m * 2);
    build(0, m, v);
  }
  int build(int p, int q, const float* v) {
    int i = nodes.size();
    nodes.push_back({});
    if (q - p <= 6) {
      nodes[i].l = -p - 1;
      nodes[i].r = q;
      return i;
    }
    auto center = [&](int a, int k) {
      auto t = tri[a].v;
      return v[3 * t[0] + k] + v[3 * t[1] + k] + v[3 * t[2] + k];
    };
    float size = -1;
    int k = 0;
    for (int j = 0; j < 3; j++) {
      float lo = 1e9, hi = -lo;
      for (int s = p; s < q; s++) {
        float c = center(perm[s], j);
        lo = min(lo, c);
        hi = max(hi, c);
      }
      if (hi - lo > size) {
        size = hi - lo;
        k = j;
      }
    }
    int mid = (p + q) / 2;
    nth_element(perm.begin() + p, perm.begin() + mid, perm.begin() + q,
                [&](int a, int b) { return center(a, k) < center(b, k); });
    nodes[i].l = build(p, mid, v);
    nodes[i].r = build(mid, q, v);
    return i;
  }
  void refit(const float* v) {
    for (int i = 0; i < (int)points.size(); i++)
      points[i] = {v[3 * i], v[3 * i + 1], v[3 * i + 2]};
    for (int i = nodes.size() - 1; i >= 0; --i) {
      auto& n = nodes[i];
      if (n.l >= 0) {
        n.b.join(nodes[n.l].b, nodes[n.r].b);
        continue;
      }
      for (int j = -1 - n.l; j < n.r; ++j) {
        auto& b = boxes[j];
        auto f = tri[perm[j]].v;
        for (int k = 0; k < 3; k++) {
          float a = v[3 * f[0] + k], c = v[3 * f[1] + k], d = v[3 * f[2] + k];
          b.l[k] = min(a, min(c, d));
          b.h[k] = max(a, max(c, d));
        }
        if (j == -1 - n.l)
          n.b = b;
        else
          n.b.join(n.b, b);
      }
    }
  }
  // Shared edges are mesh adjacency. For a single shared vertex, still
  // test the opposite edges (a folded fan can cross itself).
  bool cut(const int* a, const int* b) {
    V u = points[b[0]], e = points[b[1]] - u, f = points[b[2]] - u,
      n = e.cross(f);
    double d[3];
    for (int j = 0; j < 3; j++) d[j] = n.dot(points[a[j]] - u);
    for (int j = 0; j < 3; j++) {
      int k = (j + 1) % 3;
      if ((d[j] >= 0 && d[k] >= 0) || (d[j] <= 0 && d[k] <= 0)) continue;
      if (a[j] == b[0] || a[j] == b[1] || a[j] == b[2] || a[k] == b[0] ||
          a[k] == b[1] || a[k] == b[2])
        continue;
      V s = points[a[j]] - u, t = points[a[k]] - u;
      V w = s.cross(t);
      double x = w.dot(e), y = -w.dot(f), z = d[k] - d[j] - x - y;
      if ((x >= 0 && y >= 0 && z >= 0) || (x <= 0 && y <= 0 && z <= 0))
        return true;
    }
    return false;
  }
  void test(int i, int j) {
    if (!boxes[i].hits(boxes[j])) return;
    auto a = tri[perm[i]].v, b = tri[perm[j]].v;
    int shared = 0;
    for (int k = 0; k < 3; k++)
      shared += (a[k] == b[0]) | (a[k] == b[1]) | (a[k] == b[2]);
    if (shared > 1) return;
    if (cut(a, b) || cut(b, a)) {
      if (count < limit) {
        pairs[count * 2] = perm[i];
        pairs[count * 2 + 1] = perm[j];
      }
      count++;
    }
  }
  // Compare a triangle soup (stage geometry or another hand) against
  // this refitted BVH. Reuse its exact orientation tests on disjoint IDs.
  void walk(int i, int j, const Box& b, const int* tri2) {
    auto& a = nodes[i];
    if (!a.b.hits(b)) return;
    if (a.l >= 0) {
      walk(a.l, j, b, tri2);
      walk(a.r, j, b, tri2);
      return;
    }
    for (int k = -1 - a.l; k < a.r; k++) {
      if (!boxes[k].hits(b)) continue;
      int* f = tri[perm[k]].v;
      if (cut(f, tri2) || cut(tri2, f)) {
        if (count < limit) {
          pairs[count * 2] = perm[k];
          pairs[count * 2 + 1] = j;
        }
        ++count;
      }
    }
  }
  void visit(int i, int j) {
    auto &a = nodes[i], &b = nodes[j];
    if (i != j && !a.b.hits(b.b)) return;
    if (a.l < 0 && b.l < 0) {
      for (int p = -1 - a.l; p < a.r; p++)
        for (int q = i == j ? p + 1 : -1 - b.l; q < b.r; q++) test(p, q);
    } else if (i == j) {
      visit(a.l, a.l);
      visit(a.r, a.r);
      visit(a.l, a.r);
    } else if (a.l < 0) {
      visit(i, b.l);
      visit(i, b.r);
    } else if (b.l < 0) {
      visit(a.l, j);
      visit(a.r, j);
    } else {
      visit(a.l, b.l);
      visit(a.l, b.r);
      visit(a.r, b.l);
      visit(a.r, b.r);
    }
  }
};
}  // namespace
extern "C" {
Tree* make_tree(int n, int m, const F* f, const float* v) {
  return new Tree(n, m, f, v);
}
void release(Tree* t) { delete t; }
int check(Tree* t, const float* v, int* pairs, int limit) {
  t->count = 0;
  t->pairs = pairs;
  t->limit = limit;
  t->refit(v);
  t->visit(0, 0);
  return t->count;
}
int against(Tree* t, const float* v, int n, const float* v2, int m,
            const int* f, int* pairs, int limit) {
  t->count = 0;
  t->pairs = pairs;
  t->limit = limit;
  t->refit(v);
  int start = t->points.size();
  t->points.resize(start + n);
  for (int i = 0; i < n; i++)
    t->points[start + i] = {v2[3 * i], v2[3 * i + 1], v2[3 * i + 2]};
  for (int i = 0; i < m; ++i, f += 3) {
    Box box;
    for (int k = 0; k < 3; k++) {
      float a = v2[3 * f[0] + k], b = v2[3 * f[1] + k], c = v2[3 * f[2] + k];
      box.l[k] = min(a, min(b, c));
      box.h[k] = max(a, max(b, c));
    }
    int other[] = {start + f[0], start + f[1], start + f[2]};
    t->walk(0, i, box, other);
  }
  t->points.resize(start);
  return t->count;
}
}

// Exact point-to-triangle minimum for the most closely aligned pad sample.
// Degenerate cap triangles still contribute their segments.
extern "C" double distance_to_mesh(const double* point, int count,
                                   const float* p, const int* faces) {
  V x{point[0], point[1], point[2]};
  double best = 1e16;
  for (int i = 0; i < count; i++, faces += 3) {
    V a[3];
    for (int j = 0; j < 3; j++) {
      auto q = p + faces[j] * 3;
      a[j] = V{q[0], q[1], q[2]} - x;
    }
    V n = (a[1] - a[0]).cross(a[2] - a[0]);
    double nn = n.dot(n);
    bool inside = nn > 1e-20;
    for (int j = 0; j < 3; j++) {
      V s = a[j], t = a[(j + 1) % 3], e = t - s;
      inside = inside && (s.cross(t).dot(n) >= 0.);
      double u = clamp(-s.dot(e) / max(1e-27, e.dot(e)), 0., 1.);
      V y = s - V{-u * e.x, -u * e.y, -u * e.z};
      best = min(best, y.dot(y));
    }
    if (inside) {
      double d = a[0].dot(n);
      best = min(best, d * d / nn);
    }
  }
  return sqrt(best);
}
