// Local frame for a neutral GNM 4.0 head. Positive Z points towards the viewer.
#include "field.hpp"
constexpr int K = 19;
struct Recipe {
  float flow, mm, fill, kink, grey, line, loft, shade, veil, beard, age;
};
struct Root {
  V p, n;
  float scale, phase;
  int lip;
};
V radial(V p) {
  V d = p - O;
  return (d * V{1.33f, .98f, 1}).unit();
}
float canopy(float x, float z) {
  return 1475.f - .00078f * x * x - .0013f * sq(z - 12) - .011f * sq(max(0.f, abs(x) - 179.f));
}
// Open towards +Z. The folds of the actual cloth are outside this inside limit.
V hood(V p) { return (p - V{0, 1608, 31}) * V{1 / 115.f, 1 / 141.f, 1 / 151.f}; }
V limit(Bind *a, V p, bool veil) {
  p.y = max(p.y, canopy(p.x, p.z) + 2.f);
  if (veil) {
    V h = hood(p);
    h.y = max(h.y, 0.f);
    float l = h.len();
    if (l > .982f)
      p = p - h * V{115, 141, 151} * (1 - .982f / l);
  }
  return a->push(p);
}
// Walk along the reachable side of a contact. An unconstrained nearest-point
// projection can flip a strand to the opposite side of a neck or ear.
V advance(Bind *a, V prev, V goal, bool veil, float maxstep) {
  auto v = goal - prev;
  V q = prev + v * min(1.f, maxstep / max(.001f, v.len()));
  q = limit(a, q, veil);
  for (int it = 0; it < 9; it++) {
    V delta = q - prev;
    float length = delta.len();
    bool ok = length < 1.29f * maxstep;
    int cuts = max(1, int(ceilf(length / 1.58f)));
    for (int i = 1; ok && i <= cuts; i++) {
      V pt = prev + delta * (float(i) / cuts);
      if (a->field.depth(pt) > 1.47f || pt.y < canopy(pt.x, pt.z) + .3f)
        ok = false;
      if (veil) {
        auto u = hood(pt);
        u.y = max(0.f, u.y);
        if (u.len() > .998f)
          ok = false;
      }
    }
    if (ok)
      return q;
    q = mix(prev, q, .52f);
  }
  return prev + Y * .012f;
}
Root follicle(Bind *b, Recipe r, Random &rng, int j) {
  for (int tries = 0; tries < 500; tries++) {
    if (r.beard) {
      bool lip = j % 6 == 0;
      float side = rng() < .5f ? -1 : 1;
      float angle = lip ? .002f + rng() * .44f : rng() * 1.435f;
      float x = angle / 1.435f;
      float low = 1483 + 59 * powf(x, 2.05f);
      float high = 1516 + 70 * x + 28 * powf(x, 8.f) + 2.2f * cosf(angle * 5);
      if (r.flow == 9 || r.flow == 11)
        high -= 8;
      if (r.flow == 10 && angle > .51f)
        continue;
      if (r.flow == 12 && angle < .38f)
        continue;
      if (r.flow == 13 && angle > .72f && angle < 1.22f)
        continue;
      if (r.flow == 14 && !lip)
        continue;
      if (r.flow == 15 && angle > .75f)
        continue;
      float y = mix(low, high, rng());
      if (lip)
        y = 1543 + 10 * rng() - 15 * sq(angle / .405f) + rng.bell() * 2;
      V out{sinf(angle * side), 0, cosf(angle)};
      V base{0, y, 65};
      V p = base + out * 143;
      auto h = ray(b->skin, p, out * (-1), 128);
      if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
        continue;
      p = p - out * h.ray.tfar;
      if (!lip && abs(p.x) < 23 && y > 1519 - .013f * sq(p.x) && y < 1541)
        continue;
      if (lip && abs(p.x) < 1.f && rng() > .58f)
        continue;
      float extent = sat((y - low) / max(1.f, high - low));
      if (!lip && rng() < extent * extent * .32f)
        continue;
      float len = (1 - .59f * extent) * (.46f + .54f * powf(1 - x, 1.5f));
      if (r.flow == 11)
        len *= .52f + .48f * ramp(abs(p.x) / 17);
      if (r.flow == 9)
        len = .61f + .29f * len;
      if (r.flow == 12)
        len = .44f + .61f * x;
      if (r.flow == 16)
        len = .55f + .45f * sq(cosf(x * pi));
      if (lip)
        len = min(1.f, 23 / r.mm) * (.68f + .44f * angle / .44f) + .008f;
      return {p, out, len, p.x * .21f + y * .058f, lip ? int(side) : 0};
    }
    float h = -.746f + 1.746f * rng(), a = (rng() - .5f) * 2 * pi, m = sqrtf(1 - h * h);
    V d{m * sinf(a), h, m * cosf(a)};
    auto hit = ray(b->skin, O + d * 175, d * (-1), 133);
    if (hit.hit.geomID == RTC_INVALID_GEOMETRY_ID)
      continue;
    V p = O + d * (175 - hit.ray.tfar);
    float angle = abs(a);
    float edge = 1651 + 2.25f * cosf(.11f * p.x) + 2.4f * sinf(.23f * p.x + .2f * p.z) +
                 r.line * (1 - ramp((angle - .9f) / .58f)) + 7.f * sq(sinf(2.83f * angle)) -
                 56 * ramp((angle - .46f) / .72f) + 14 * ramp((angle - 1.16f) / .25f) -
                 61 * ramp((angle - 1.7f) / .88f);
    if (r.flow == 7)
      edge += 41 * ramp((angle - .66f) / .5f);
    if (p.y < edge + rng.bell() * 7 || rng() > ramp((p.y - edge + 4) / 14))
      continue;
    if (p.y < 1611 && abs(p.x) > 69 && p.z < 45 && p.z > -16)
      continue;
    if (r.age > 0 && h > .36f && rng() < r.age * ramp((h - .36f) / .36f))
      continue;
    if ((r.flow == 3 || r.flow == 4) && p.z > 24 &&
        abs(p.x - (r.flow == 4 ? -31.f : 1.f) - .95f * sinf(.21f * p.z)) < 1.6f && rng() < .92f)
      continue;
    float longer = .58f + .42f * ramp((h + .1f) / .88f);
    if (r.flow == 2 || r.flow == 3 || r.flow == 6)
      longer = .99f - .24f * h;
    if (r.flow == 5 || r.flow == 7)
      longer = .15f + .85f * ramp((h - .1f) / .8f);
    if (r.flow == 6 && p.z > 86)
      longer *= .53f + .45f * ramp((h - .4f) * 4);
    if (r.flow == 1)
      longer *= 1 - .56f * ramp((p.y - edge + 6) / -13.f + 1);
    float phase = 2.5f * sinf(p.x * .091f + p.z * .027f) + cosf(p.y * .165f - p.z * .089f);
    return {p, radial(p), longer, phase, 0};
  }
  return {{0, 1708, 30}, Y, .1f, 0, 0};
}
void strand(Bind *a, const Recipe &r, Random rng, int id, P *out, V &color) {
  Root u = follicle(a, r, rng, id);
  V p = u.p, n = u.n;
  float side = p.x > 0 ? 1.f : -1.f;
  float loose = rng() < .041f ? 1.f : 0.f;
  float length = max(3.f, r.mm * u.scale * (.958f + .185f * rng.bell() + .15f * loose));
  float phase = u.phase + rng.bell() * .35f;
  float lift = r.loft * max(.16f, .9f + .37f * rng.bell() + loose * .51f + .18f * sinf(phase));
  float curl = r.kink * (.89f + .12f * rng() + .19f * loose);
  float wave = .058f + .141f * curl + .009f * rng.bell();
  float random = rng.bell() * (.19f + .26f * loose);
  float spread = .72f + .46f * rng();
  float radius = (r.beard ? .215f : .204f) * spread * (loose ? .59f : 1);
  float tint = (.56f + .98f * rng()) * (.82f + .19f * sinf(phase));
  color = mix(V{.042f, .019f, .012f}, V{.366f, .173f, .063f}, r.shade) * tint;
  if (rng() < r.grey)
    color = V{.48f, .45f, .397f} * mix(.28f, 1.36f, rng());
  V tangent{0, -1, 0};
  if (r.beard) {
    if (u.lip)
      tangent = V{u.lip * .75f, -.81f, .22f};
    else
      tangent = V{-.207f * side - .24f * n.x, -1, .35f};
    if (r.flow == 11 && !u.lip)
      tangent.x += side * .23f;
    if (r.flow == 10 && !u.lip)
      tangent.x -= side * .22f;
    if (r.flow == 16 && !u.lip)
      tangent.z += .19f;
  } else {
    float under = ramp((.61f - n.y) * 1.52f);
    float part = tanhf((p.x + (r.flow == 4 ? 30.f : 0.f)) * .098f);
    V comb{random, -.25f - under, -.84f};
    switch (int(r.flow)) {
    case 0:
      comb = {random + .12f, -.27f - under, .74f};
      break;
    case 1:
      comb = {random + .31f, -.57f - under, .28f};
      break;
    case 2:
      comb = {random * .5f, -.25f - under * 1.3f, -.86f};
      break;
    case 3:
    case 4:
      comb = {part * .95f + random * .5f, -.22f - 1.3f * under, -.42f};
      break;
    case 5:
      comb = {.23f + random, .27f - under, -.84f};
      break;
    case 6:
      comb = {.22f * part + random, -.42f - under, -.27f};
      break;
    case 7:
      comb = {-.35f + random, .42f - under, .49f};
      break;
    case 8:
      comb = {-.95f + random, -.39f - under, -.31f};
      break;
    }
    tangent = (comb - n * n.dot(comb)).unit();
  }
  V across = n.cross(tangent).unit();

  V prev = p;
  for (int i = 0; i < K; i++) {
    float t = float(i) / (K - 1), s = length * t;
    float spin = phase + wave * s;
    V q;
    if (!r.beard) {
      float path = s / (1 + curl * .56f),
            lambda = min(path / 93, .93f * ramp((n.y + .72f) * 1.2f));
      V root = O + n * V{78, 92, 94};
      V arc = p + (root - O) * (cosf(lambda) - 1) + tangent * (93 * sinf(lambda));
      V dir = tangent * cosf(lambda) - n * sinf(lambda);
      V away = (n * cosf(lambda) + tangent * sinf(lambda)).unit();
      float trailing = max(0.f, path - lambda * 93);
      V drift = (dir * .38f + V{away.x * .079f, -1.f, away.z * .09f}).unit();
      q = arc + drift * trailing;
      float arch = (1 - expf(-s * .085f)) * (1 - .37f * t * t);
      if (r.flow == 5 || r.flow == 7)
        arch *= 1.28f;
      q = q + away * (arch * lift);
      q = q + across * (random * s * .39f);
    } else {
      q = p + tangent.unit() * s + n * (1 - expf(-s * .139f)) * lift * (1 - .53f * t);
    }
    float amount = (curl * (2.75f + 4.1f * min(1.f, length / 68.f)) + .24f) * ramp(s * .12f);
    V clump = across * (sinf(spin) + .17f * sinf(1.79f * spin)) + n * cosf(spin);
    q = q + clump * amount;
    if (r.beard && q.y < canopy(q.x, q.z) + 5.f) {
      float drop = canopy(q.x, q.z) + 5.f - q.y;
      q.z += .74f * drop;
      q.x += side * .18f * drop;
    }
    if (i)
      q = advance(a, prev, q, r.veil > 0, 2.8f + length * .088f);
    if (i > 0 && (q - prev).len() < .015f)
      q.y += .035f;
    out[i] = {q, radius * (.97f - .26f * t - .65f * powf(t, 6.f))};
    prev = q;
  }
}
extern "C" void groom(Bind *a, Recipe *r, unsigned seed, int n, P *out, V *rgb) {
#pragma omp parallel for schedule(dynamic, 128)
  for (int i = 0; i < n; i++)
    strand(a, *r, {hash32(seed + i * 179u)}, i, out + i * K, rgb[i]);
}
// Motion budgets use the clearance of adjacent segments, including body,
// ceiling of the mantle and inside of the head covering.
extern "C" void room(Bind *a, P *src, float *dst, int n, int veil) {
#pragma omp parallel for
  for (int i = 0; i < n; i++) {
    auto p = src + K * i;
    float last = 0;
    for (int j = 1; j < K; j++) {
      float lower = 1e3f;
      int steps = max(2, int(ceilf((p[j].p - p[j - 1].p).len() / 1.9f)));
      for (int k = 0; k <= steps; k++) {
        V v = mix(p[j - 1].p, p[j].p, float(k) / steps);
        float d = min(-a->field.depth(v), .69f * (v.y - canopy(v.x, v.z)));
        if (veil) {
          V h = hood(v);
          h.y = max(h.y, 0.f);
          d = min(d, (1 - h.len()) * 114);
        }
        lower = min(lower, d);
      }
      float cap = max(.0f, lower - .98f);
      dst[i * K + j - 1] = min(last, cap);
      last = cap;
    }
    dst[i * K + K - 1] = last;
  }
}
// A delayed bend per control vertex with fixed roots. Relative motion scales
// with squared free length, allowing dense short hair to remain close to skin.
extern "C" void bend(Bind *a, P *src, P *dst, int n, int veil, float *history, float t,
                     float *room) {
  (void)a;
  (void)veil;
#pragma omp parallel for
  for (int i = 0; i < n; i++) {
    const auto r = src + i * K;
    V delta = r[K - 1].p - r[0].p;
    float w = sat((delta.len() + 2) / 135), phase = r[0].p.x * .047f + r[0].p.z * .031f;
    for (int j = 0; j < K; j++) {
      float u = float(j) / (K - 1), k = u * u * w;
      auto p = r[j];
      float *h = history + j * 3;
      float a0 = k * (1 + .18f * sinf(phase + t * 6.2f) + .08f * cosf(t * 12 + u * 4 + phase));
      V force = V{h[0], h[1], h[2]} * a0;
      force.y += .0034f * sq(force.x);
      force = force - delta * (.58f * delta.dot(force) / max(1.f, delta.dot(delta)));
      float max_move = room[i * K + j];
      p.p = p.p + force * (max_move / sqrtf(1e-10f + max_move * max_move + force.dot(force)));
      dst[i * K + j] = p;
    }
  }
}
extern "C" void check(Bind *a, P *pts, int n, int veil, float *values) {
  float face = 0, shoulder = 0, cloth = 0;
#pragma omp parallel for reduction(max : face, shoulder, cloth)
  for (int i = 0; i < n; i++) {
    for (int j = 1; j < K; j++) {
      auto p = pts[i * K + j - 1], q = pts[i * K + j];
      int steps = max(1, int(ceilf((q.p - p.p).len() / .95f)));
      for (int k = 0; k <= steps; k++) {
        auto v = mix(p.p, q.p, float(k) / steps);
        float radius = max(p.r, q.r);
        face = max(face, a->field.depth(v) + radius);
        shoulder = max(shoulder, canopy(v.x, v.z) + radius - v.y);
        if (veil) {
          V h = hood(v);
          h.y = max(h.y, 0.f);
          cloth = max(cloth, (h.len() - 1) * 151 + radius);
        }
      }
    }
  }
  values[0] = face;
  values[1] = shoulder;
  values[2] = cloth;
}
#include "light.hpp"
