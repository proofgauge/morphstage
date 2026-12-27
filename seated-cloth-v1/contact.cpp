// Triangle intersection audit for the actual exported tessellation.
// Refit the BVH in place while the topology is unchanged.
#include <algorithm>
#include <cmath>
#include <limits>
#include <numeric>
#include <vector>
using namespace std;
struct P {
  double x, y, z;
  P operator-(P b) const { return {x - b.x, y - b.y, z - b.z}; }
  double dot(P b) const { return x * b.x + y * b.y + z * b.z; }
  P cross(P b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
};
struct Box {
  float l[3], h[3];
  bool overlap(const Box &b) const {
    for (int k = 0; k < 3; k++)
      if (l[k] > b.h[k] || b.l[k] > h[k])
        return false;
    return true;
  }
  void include(const Box &b) {
    for (int k = 0; k < 3; k++) {
      l[k] = min(l[k], b.l[k]);
      h[k] = max(h[k], b.h[k]);
    }
  }
};
struct T {
  int v[3];
  Box box;
  bool adjacent(const T &u) const {
    for (int i : v)
      for (int j : u.v)
        if (i == j)
          return true;
    return false;
  }
};
bool separate(P axis, P *a, P *b) {
  double x = axis.dot(a[1]), y = axis.dot(a[2]), p = axis.dot(b[0]), q = axis.dot(b[1]),
         r = axis.dot(b[2]);
  return max({0., x, y}) < min({p, q, r}) || min({0., x, y}) > max({p, q, r});
}
bool intersect(P *a, P *b) {
  P origin = a[0];
  for (int i = 0; i < 3; i++) {
    a[i] = a[i] - origin;
    b[i] = b[i] - origin;
  }
  P e[] = {a[1], a[2] - a[1], a[0] - a[2]}, f[] = {b[1] - b[0], b[2] - b[1], b[0] - b[2]};
  P n = e[0].cross(e[1]), m = f[0].cross(f[1]);
  if (separate(n, a, b) || separate(m, a, b))
    return false;
  for (P x : e)
    for (P y : f)
      if (separate(x.cross(y), a, b))
        return false;
  // In-plane separating axes are necessary in the coplanar case.
  for (P x : e)
    if (separate(n.cross(x), a, b))
      return false;
  for (P y : f)
    if (separate(m.cross(y), a, b))
      return false;
  return true;
}
struct Node {
  Box box;
  int a, b, child = -1;
};
struct Tree {
  vector<T> tris;
  vector<int> ids;
  vector<Node> nodes;
  const float *xyz;
  Tree(int n, int *faces) : tris(n), ids(n) {
    for (int i = 0; i < n; i++)
      copy_n(faces + 3 * i, 3, tris[i].v);
    iota(ids.begin(), ids.end(), 0);
    nodes.reserve(n * 2);
  }
  void build(int a, int b, int i) {
    auto &node = nodes[i];
    node.a = a;
    node.b = b;
    Box box = tris[ids[a]].box;
    for (int j = a + 1; j < b; j++)
      box.include(tris[ids[j]].box);
    node.box = box;
    if (b - a <= 5)
      return;
    int k = 0;
    for (int d = 1; d < 3; d++)
      if (box.h[d] - box.l[d] > box.h[k] - box.l[k])
        k = d;
    int mid = (a + b) / 2;
    nth_element(ids.begin() + a, ids.begin() + mid, ids.begin() + b, [&](int r, int s) {
      return tris[r].box.l[k] + tris[r].box.h[k] < tris[s].box.l[k] + tris[s].box.h[k];
    });
    node.child = nodes.size();
    nodes.resize(nodes.size() + 2);
    build(a, mid, node.child);
    build(mid, b, node.child + 1);
  }
  void update(const float *v) {
    xyz = v;
    for (auto &t : tris) {
      for (int k = 0; k < 3; k++) {
        float a = v[3 * t.v[0] + k], b = v[3 * t.v[1] + k], c = v[3 * t.v[2] + k];
        t.box.l[k] = min({a, b, c});
        t.box.h[k] = max({a, b, c});
      }
    }
    if (nodes.empty()) {
      nodes.emplace_back();
      build(0, tris.size(), 0);
      return;
    }
    for (int i = int(nodes.size()) - 1; i >= 0; i--) {
      Node &n = nodes[i];
      if (n.child < 0) {
        n.box = tris[ids[n.a]].box;
        for (int j = n.a + 1; j < n.b; j++)
          n.box.include(tris[ids[j]].box);
      } else {
        n.box = nodes[n.child].box;
        n.box.include(nodes[n.child + 1].box);
      }
    }
  }
  void points(const T &t, P *p) const {
    for (int i : t.v) {
      const float *v = xyz + 3 * i;
      *p++ = P{v[0], v[1], v[2]};
    }
  }
  int check(int u, Tree &other, int v, int *out, int cap) {
    const Node &x = nodes[u], &y = other.nodes[v];
    if (!x.box.overlap(y.box))
      return 0;
    int hits = 0;
    if (this == &other && u == v && x.child >= 0) {
      for (int i = x.child; i <= x.child + 1; i++)
        for (int j = i; j <= x.child + 1; j++)
          hits += check(i, other, j, out + 2 * min(hits, cap), max(0, cap - hits));
    } else if (x.child >= 0 && (y.child < 0 || x.b - x.a >= y.b - y.a)) {
      for (int i = x.child; i <= x.child + 1; i++)
        hits += check(i, other, v, out + 2 * min(hits, cap), max(0, cap - hits));
    } else if (y.child >= 0) {
      for (int j = y.child; j <= y.child + 1; j++)
        hits += check(u, other, j, out + 2 * min(hits, cap), max(0, cap - hits));
    } else {
      for (int i = x.a; i < x.b; i++) {
        auto &t = tris[ids[i]];
        if (!t.box.overlap(y.box))
          continue;
        for (int j = (this == &other && u == v) ? i + 1 : y.a; j < y.b; j++) {
          int id = other.ids[j];
          auto &s = other.tris[id];
          if (!t.box.overlap(s.box) || (this == &other && t.adjacent(s)))
            continue;
          P a[3], b[3];
          points(t, a);
          other.points(s, b);
          if (intersect(a, b)) {
            if (hits < cap) {
              out[2 * hits] = ids[i];
              out[2 * hits + 1] = id;
            }
            hits++;
          }
        }
      }
    }
    return hits;
  }
};
extern "C" {
Tree *make_tree(int n, int *f) { return new Tree(n, f); }
void refit(Tree *t, float *v) { t->update(v); }
int audit(Tree *a, Tree *b, int *pairs, int count) { return a->check(0, *b, 0, pairs, count); }
void release(Tree *t) { delete t; }
}

// Nearest point on a triangle or one of its edges, with signed displacement.
P operator+(P a, P b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
P operator*(P a, double s) { return {a.x * s, a.y * s, a.z * s}; }
P norm(P a) { return a * (1 / sqrt(max(1.e-30, a.dot(a)))); }
P line(P p, P a, P b) {
  P d = b - a;
  return a + d * clamp((p - a).dot(d) / max(1.e-30, d.dot(d)), 0., 1.);
}
double dst(P p) { return p.dot(p); }
double bound(const Box &b, P p) {
  double x[] = {p.x, p.y, p.z};
  double sum = 0;
  for (int j = 0; j < 3; j++) {
    double d = max({b.l[j] - x[j], x[j] - b.h[j], 0.});
    sum += d * d;
  }
  return sum;
}
struct Search {
  const Tree &t;
  P p;
  double d;
  P delta = {}, out = {};
  void visit(int j) {
    auto &node = t.nodes[j];
    if (node.child != -1) {
      int a = node.child, b = a + 1;
      double x = bound(t.nodes[a].box, p), y = bound(t.nodes[b].box, p);
      if (y < x) {
        swap(x, y);
        swap(a, b);
      }
      if (x <= d)
        visit(a);
      if (y <= d)
        visit(b);
      return;
    }
    for (int i = node.a; i < node.b; i++) {
      auto &tri = t.tris[t.ids[i]];
      if (bound(tri.box, p) > d)
        continue;
      P v[3];
      t.points(tri, v);
      P a = v[0], b = v[1], c = v[2], n = (b - a).cross(c - a);
      if (dst(n) < 1.e-25)
        continue;
      P q = p - n * (n.dot(p - a) / dst(n));
      if ((b - a).cross(q - a).dot(n) < 0 || (c - b).cross(q - b).dot(n) < 0 ||
          (a - c).cross(q - c).dot(n) < 0) {
        q = line(p, a, b);
        for (P r : {line(p, b, c), line(p, c, a)})
          if (dst(p - r) < dst(p - q))
            q = r;
      }
      if (dst(p - q) < d) {
        d = dst(p - q);
        delta = p - q;
        out = norm(n);
      }
    }
  }
};
extern "C" void directions(Tree *t, const double *v, int n, double reach, double *result) {
  for (int j = 0; j < n; j++) {
    Search q{*t, {v[0], v[1], v[2]}, reach * reach};
    q.visit(0);
    double sign = q.delta.dot(q.out) >= 0 ? 1. : -1.;
    P dir = q.d > 1.e-20 ? norm(q.delta) * sign : q.out;
    result[0] = dir.x;
    result[1] = dir.y;
    result[2] = dir.z;
    result[3] = sqrt(q.d) * sign;
    result += 4;
    v += 3;
  }
}
