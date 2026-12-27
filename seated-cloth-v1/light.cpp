// CPU orthographic rasterizer. No geometry changes after collision checks.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator*(float b) const { return {x * b, y * b, z * b}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const { return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x}; }
  V unit() const { return *this * (1.f / sqrtf(max(1e-20f, dot(*this)))); }
};
float sat(float x) { return clamp(x, 0.f, 1.f); }
float ease(float x) {
  x = sat(x);
  return x * x * (3 - 2 * x);
}
float lerp(float a, float b, float t) { return a + (b - a) * t; }
float grain(int x, int y) {
  uint32_t s = uint32_t(x) * 1588635695u + uint32_t(y) * 1117695901u;
  s ^= s >> 15;
  s *= 0x68e31da4u;
  s ^= s >> 13;
  return float(s >> 8) / 16777216.f;
}
float noise(float x, float y) {
  int i = floorf(x), j = floorf(y);
  return lerp(lerp(grain(i, j), grain(i + 1, j), ease(x - i)),
              lerp(grain(i, j + 1), grain(i + 1, j + 1), ease(x - i)), ease(y - j)) -
         .5f;
}
struct Fiber {
  V dye;
  float sheen;
};
// UV is in material metres. Use alternating weft and warp with slubs,
// filtering the individual picks according to projected yarn width.
Fiber yarn(float u, float v, float pitch, V dye, int material, float wear) {
  if (material == 0)
    return {dye, .022f};
  if (material == 4)
    return {dye * (1 + .14f * noise(u * 204, v * 213)), .45f};
  if (material == 3)
    return {dye * (1 + .28f * noise(u * 244, v * 226)), .16f};
  float variation = .063f * noise(u * 24, v * 27) + .082f * noise(u * 81, v * 79);
  float strand = ease((.0012f - pitch) / .00097f);
  float n = variation + .021f * wear, gloss = .104f;
  const float pi = 3.14159265f;
  if (material == 1) { // wool: napped, with short contrasting fibres
    float r = .0022f * noise(u * 71, v * 42);
    float a = noise((u + r) * 181, v * 780);
    float b = noise((u + v) * 634, (v - u) * 148);
    float fly = noise((v + .27f * u) * 3341, (u + r) * 531);
    n += .237f * noise(u * 308, v * 349) + strand * (.697f * a + .524f * b + 1.01f * fly);
    gloss = .218f;
  } else if (material == 2) { // plain weave
    if (strand > 0) {
      float a = u * 864 + .21f * noise(v * 73, u * 263), b = v * 884 + .24f * noise(u * 65, v * 301);
      int i = floorf(a), j = floorf(b);
      float x = (a - i - .5f) * 2, y = (b - j - .5f) * 2;
      float warp = 1 - x * x * (1.18f + .54f * noise(i * 11, v * 73));
      float weft = 1 - y * y * (1.11f + .49f * noise(u * 74, j * 9));
      bool top = (i + j) & 1;
      float h = top ? max(warp, .54f * weft) : max(weft, .54f * warp);
      n += strand * (.98f * (h - .72f) + .14f * (top ? x : y) + .24f * noise(u * 3910, v * 4190));
    }
  } else if (material == 5) { // 3/1 warp-faced twill
    float u1 = u * 744 + .156f * noise(u * 92, v * 116), v1 = v * 704 + .14f * noise(u * 97, v * 111);
    float bias = ease((.0028f - pitch) / .0024f);
    float thread = cosf((u1 + v1) * pi * .5f);
    float pale = ease(2.95f * (thread - .53f));
    float pick = .64f + .29f * cosf(2 * pi * v1) + .24f * noise(u * 332, v * 320);
    pale *= max(.04f, pick);
    float slub = noise(u * 346, v * 35);
    n += .158f * slub + bias * (.259f * thread - .12f) +
         strand * (.24f * cosf(2 * pi * u1) + .28f * noise(2140 * u, 2450 * v));
    dye = dye + V{.112f, .101f, .085f} * (bias * pale * (.69f + .41f * slub));
  } else if (material == 6) { // stocking stitch: paired legs of a loop
    float a = u * 181 + .104f * noise(67 * u, 37 * v), b = v * 205 + .081f * noise(64 * u, 61 * v);
    float x = a - floorf(a) - .5f;
    float t = b - floorf(b);
    float k = 0;
    for (int j = -1; j <= 1; j++) {
      float h = t + .14f + j;
      float leg = fabsf(x) - (.06f + .32f * h + .033f * sinf(h * 6.28f));
      float end = h - clamp(h, .0f, 1.12f);
      float elev =
          expf(-44 * (leg * leg + end * end)) * (1.f - .33f * h - clamp(3 * leg, -.23f, .3f));
      k = max(k, elev);
    }
    float s = ease((.0039f - pitch) / .0035f);
    n += s * (1.07f * (k - .44f) + .07f * cosf(a * pi) + .211f * noise(u * 691, v * 637)) +
         strand * (.135f * cosf(93 * fabsf(x) - 19 * b) + .48f * noise(u * 3700, v * 3418));
    gloss = .17f;
  }
  return {dye * max(.13f, 1 + n), gloss};
}
struct Pixel {
  V normal, albedo;
  float sheen;
};
struct View {
  int w, h;
  float scale;
  float pixel = 1.f;
  vector<float> depth;
  vector<Pixel> pixels;
  View(int w, int h, float size, bool shadow)
      : w(w), h(h), scale(h / size), depth(w * h, -1e5f), pixels(shadow ? 0 : w * h) {}
  V project(V v) const { return {w * .5f + scale * v.x, h * .5f - scale * v.y, v.z}; }
  void tri(V *p, V *norm, V *color, V *attr, int *f, int id) {
    V a = project(p[f[0]]), b = project(p[f[1]]), c = project(p[f[2]]);
    int x0 = max(0, int(ceilf(min({a.x, b.x, c.x})))), x1 = min(w - 1, int(max({a.x, b.x, c.x})));
    int y0 = max(0, int(ceilf(min({a.y, b.y, c.y})))), y1 = min(h - 1, int(max({a.y, b.y, c.y})));
    if (x1 < x0 || y1 < y0)
      return;
    V e = b - a, g = c - a;
    float den = e.x * g.y - e.y * g.x;
    if (fabsf(den) < 1e-8f)
      return;
    float pitch = 0;
    if (attr) {
      V d = attr[1] - attr[0], l = attr[2] - attr[0];
      pitch = pixel * sqrtf(fabsf((d.x * l.y - d.y * l.x) / den));
    }
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float i = ((x - a.x) * g.y - (y - a.y) * g.x) / den,
              j = (e.x * (y - a.y) - e.y * (x - a.x)) / den;
        if (i < -.000001f || j < -.000001f || i + j > 1.000001f)
          continue;
        int idx = y * w + x;
        float z = a.z + e.z * i + g.z * j;
        if (z <= depth[idx])
          continue;
        depth[idx] = z;
        if (!attr)
          continue;
        auto read = [&](V *v) { return v[f[0]] * (1 - i - j) + v[f[1]] * i + v[f[2]] * j; };
        V n = read(norm).unit();
        if (n.z < 0)
          n = n * (-1);
        V uv = attr[0] * (1 - i - j) + attr[1] * i + attr[2] * j;
        auto wool = yarn(uv.x, uv.y, pitch, read(color), id, uv.z);
        pixels[idx] = {n, wool.dye, wool.sheen};
      }
  }
};
struct Light {
  V l, h, v;
  View d;
  Light(V axis, int size, float span = 3.35f)
      : l(axis.unit()), h(V{0, 1, 0}.cross(l).unit()), v(l.cross(h)), d(size, size, span, true) {}
  V map(V p) const { return {h.dot(p), v.dot(p), l.dot(p)}; }
  float shade(V p, V n, V *disk, int count, float softness) const {
    V q = d.project(map(p));
    float bias = .0017f + .0018f * (1 - sat(n.dot(l)));
    float pen = 0, hit = 0;
    for (int i = 0; i < 10; i++) {
      int x = roundf(q.x + disk[i].x * 13), y = roundf(q.y + disk[i].y * 13);
      if (x < 0 || x >= d.w || y < 0 || y >= d.h)
        continue;
      float off = d.depth[y * d.w + x] - q.z;
      if (off > bias) {
        pen += off;
        hit++;
      }
    }
    float blur = 1.15f + min(.078f, softness * pen / max(1.f, hit)) * d.scale;
    float shadow = 0;
    for (int i = 0; i < count; i++) {
      float dx = disk[i].x * blur, dy = disk[i].y * blur;
      int x = roundf(q.x + dx), y = roundf(q.y + dy);
      if (x < 0 || x >= d.w || y < 0 || y >= d.h)
        continue;
      float dep = d.depth[y * d.w + x] - q.z;
      shadow += sat((dep - bias - .38f * disk[i].z * blur / d.scale) * 480);
    }
    return 1.f - shadow / count;
  }
};
extern "C" void render(int w, int h, float size, float mid, float tilt, int quality, int nv, V *pts,
                       V *color, int nf, int *faces, V *attr, int *mat, unsigned char *out,
                       int mode) {
  // Four subpixel samples for stills keep the fine selvages legible.
  // Retain the final pixel footprint for the yarn filter.
  if (quality) {
    w *= 2;
    h *= 2;
  }
  View base(w, h, size, false);
  if (quality)
    base.pixel = 2.f;
  float reach = mode == 0 ? 3.35f : max(5.8f, size * float(w) / h + .52f);
  V sun = mode == 1   ? V{-.92f, .38f, .28f}
          : mode == 2 ? V{.64f, .87f, .42f}
          : mode == 3 ? V{-.12f, 1.f, .48f}
                      : V{-.83f, .76f, .47f};
  Light key(sun, quality == 1 ? 2048 : 1152, reach), rim({.80f, .63f, -.62f}, 1024, reach);
  vector<V> normals(nv), a(nv), b(nv);
  for (int i = 0; i < nv; i++) {
    a[i] = key.map(pts[i]);
    b[i] = rim.map(pts[i]);
  }
  for (int j = 0; j < nf; j++) {
    int *f = faces + 3 * j;
    V x = pts[f[0]], y = pts[f[1]], z = pts[f[2]], n = (y - x).cross(z - x).unit();
    for (int k = 0; k < 3; k++)
      normals[f[k]] = normals[f[k]] + n;
    key.d.tri(a.data(), nullptr, nullptr, nullptr, f, 0);
    rim.d.tri(b.data(), nullptr, nullptr, nullptr, f, 0);
  }
  for (auto &n : normals)
    n = n.unit();
  for (int j = 0; j < nf; j++)
    base.tri(pts, normals.data(), color, attr + j * 3, faces + j * 3, mat[j]);
  V disk[128] = {}, ao[128] = {};
  int ns = quality == 2 ? 8 : (quality ? 28 : 16);
  for (int i = 0; i < ns; i++) {
    float k = (i + .5f) / ns, t = i * 2.39996323f;
    disk[i] = V{cosf(t), sinf(t), 1} * sqrtf(k);
    ao[i] = V{cosf(t), sinf(t), 1} * (.004f + k * k * .118f);
  }
  float ct = cosf(tilt), st = sinf(tilt);
  V half = (key.l + V{0, 0, 1}).unit(), fill = V{.78f, .23f, .8f}.unit();
  vector<V> row(quality ? w / 2 : 0);
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      int idx = y * w + x;
      float px = (x - w * .5f) / base.scale, py = (h * .5f - y) / base.scale, z = base.depth[idx];
      V light;
      if (z < -99) {
        float k = sat(.22f + .73f * y / h - .33f * px * px);
        float floor = (-mid - py * ct) / max(st, .001f);
        float sh = 1;
        if (fabsf(floor) < 1.85f) {
          V fp = {px, py, floor};
          sh = 1 -
               .33f * (1 - key.shade(fp, {0, ct, st}, disk, ns, .21f)) * ease(1.84f - fabsf(floor));
          sh *= 1 - .36f * expf(-px * px * 5 - floor * floor * 12);
        }
        light = (V{.055f, .067f, .078f} + V{.305f, .27f, .214f} * k) * sh;
        if (mode == 1)
          light = V{.045f, .056f, .079f} * (.54f + .68f * k) * sh;
        if (mode == 2)
          light = V{.42f, .29f, .184f} * (.37f + .65f * k) * sh;
        if (mode == 3)
          light = V{.57f, .679f, .733f} * (.67f + .32f * k) * sh;
      } else {
        V p{px, py, z};
        Pixel pix = base.pixels[idx];
        V n = pix.normal;
        float occ = 0;
        for (int j = 0; j < ns; j++) {
          V q = ao[j];
          int u = roundf(x + q.x * base.scale), v = roundf(y + q.y * base.scale);
          if (u < 0 || u >= w || v < 0 || v >= h)
            continue;
          V r = {(u - x) / base.scale, (y - v) / base.scale, base.depth[v * w + u] - z};
          float len = sqrtf(r.dot(r));
          occ += sat((r.dot(n) - .00065f) / max(.0001f, len) - .075f) * sat(1 - len * 5.5f);
        }
        float ambient = expf(-4.6f * occ / ns);
        float main = key.shade(p, n, disk, ns, .125f);
        float back = rim.shade(p, n, disk, ns / 2, .09f);
        float front = sat(.04f + .96f * n.dot(key.l)) * main;
        float edge = sat(n.dot(rim.l)) * back;
        V diffuse =
            V{.20f, .205f, .224f} * (.93f + .45f * n.y) + V{.19f, .208f, .248f} * sat(n.dot(fill));
        diffuse = diffuse + V{1.58f, 1.31f, 1.05f} * front + V{1.14f, .91f, .66f} * edge;
        float spec = powf(sat(n.dot(half)), pix.sheen > .4f ? 40 : 13) * main;
        float fuzz = powf(1 - n.z, 3) * pix.sheen;
        V reflection = V{1.f, .865f, .716f} * (fuzz * (.12f + .57f * edge + .19f * front) +
                                               spec * (pix.sheen > .4f ? .38f : .013f));
        light = (diffuse * pix.albedo + reflection) * ambient;
        if (mode == 1) {
          float glass = ease(6 * (py + .48f * px + .05f)) * ease(9 * (.56f - py - .32f * px));
          diffuse = V{.159f, .209f, .301f} * (.91f + .47f * n.y + .61f * edge) +
                    V{1.57f, 1.69f, 1.74f} * (front * (.18f + glass));
          light = (diffuse * pix.albedo + reflection * (.49f + .42f * glass)) * ambient;
        }
        if (mode == 2) {
          diffuse = V{.287f, .219f, .193f} * (.92f + .41f * n.y) + V{1.85f, 1.31f, .75f} * front +
                    V{.52f, .576f, .667f} * sat(n.dot(V{-.74f, .06f, .35f}));
          light = (diffuse * pix.albedo + reflection * .82f) * ambient;
        }
        if (mode == 3) {
          diffuse = V{.476f, .571f, .61f} * (1 + .24f * n.y) + V{1.13f, 1.21f, 1.31f} * front +
                    V{.43f, .63f, .71f} * edge;
          light = (diffuse * pix.albedo + reflection * V{.8f, 1.f, 1.2f}) * ambient;
        }
      }
      if (quality) {
        auto &value = row[x / 2];
        if (!(x % 2) && !(y % 2))
          value = {0, 0, 0};
        value = value + light;
        if (!(x % 2) || !(y % 2))
          continue;
        idx = (y / 2) * (w / 2) + (x / 2);
        light = value * .25f;
      }
      auto byte = [](float c) {
        float l = c < .73f ? c : 1 - .27f * expf((.73f - c) / .27f);
        return uint8_t(255 * powf(sat(l), .455f) + .5f);
      };
      out[idx * 3] = byte(light.x);
      out[idx * 3 + 1] = byte(light.y);
      out[idx * 3 + 2] = byte(light.z);
    }
}
