#include <embree4/rtcore.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace {
struct V {
  float x, y, z;
  V operator+(V v) const { return {x + v.x, y + v.y, z + v.z}; }
  V operator-(V v) const { return {x - v.x, y - v.y, z - v.z}; }
  V operator*(float k) const { return {x * k, y * k, z * k}; }
  V operator*(V v) const { return {x * v.x, y * v.y, z * v.z}; }
  float dot(V v) const { return x * v.x + y * v.y + z * v.z; }
  V cross(V v) const { return {y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x}; }
  float len() const { return sqrtf(dot(*this)); }
  V unit() const { return *this * (1.f / max(1e-12f, len())); }
};
struct Vertex {
  V p, n;
  float mat, tint;
};
struct Face {
  int v[3];
};
struct Material {
  V color;
  float rough, metal, mode, power;
};
const V white{1, 1, 1}, up{0, 0, 1};
float sat(float a) { return clamp(a, 0.f, 1.f); }
float curve(float t) { return t * t * (3 - 2 * t); }
V mix(V a, V b, float x) { return a + (b - a) * x; }
uint32_t hash32(uint32_t x) {
  x ^= x >> 16;
  x *= 0x7feb352d;
  x ^= x >> 15;
  x *= 0x846ca68b;
  x ^= x >> 16;
  return x;
}
float rnd(uint32_t x) { return (hash32(x) >> 8) * 5.9604645e-8f; }
float noise(V p) {
  int x = floorf(p.x), y = floorf(p.y), z = floorf(p.z);
  uint32_t s = x * 23437u + y * 253469u + z * 195121u;
  float a = curve(p.x - x), b = curve(p.y - y), c = curve(p.z - z);
  auto row = [&](uint32_t k) { return rnd(k) * (1 - a) + rnd(k + 23437u) * a; };
  auto plane = [&](uint32_t k) { return row(k) * (1 - b) + row(k + 253469u) * b; };
  return (plane(s) * (1 - c) + plane(s + 195121u) * c) * 2 - 1;
}
struct World {
  RTCScene scene;
  const Vertex *v;
  const Face *tris;
  const Material *m;
  const V *cfg;
  int hour, ns;
  float visibility(V pos, V d, float distance) const {
    RTCRay r{};
    r.org_x = pos.x;
    r.org_y = pos.y;
    r.org_z = pos.z;
    r.dir_x = d.x;
    r.dir_y = d.y;
    r.dir_z = d.z;
    r.tnear = .00037f;
    r.tfar = distance;
    r.mask = 1;
    rtcOccluded1(scene, &r);
    return r.tfar < 0 ? 0.f : 1.f;
  }
  V sky(V d) const {
    float t = sat(d.z);
    V sky = hour == 0 ? V{.185, .423, .742}
                      : (hour == 1 ? V{.203, .217, .376} : V{.013, .035, .121});
    V horizon =
        hour == 0 ? V{.987, .93, .81} : (hour == 1 ? V{1.59, .584, .246} : V{.109, .141, .205});
    float k = powf(1 - t, 4.f);
    float cloud = noise(d * 5) + noise(d * 12) * .52f + noise(d * 27) * .34f;
    return mix(sky, horizon, k) + sky * (sat(cloud + .13f) * .44f);
  }
  V sample(V eye, V d, float seed, int depth = 0) const {
    RTCRayHit r{};
    r.ray.org_x = eye.x;
    r.ray.org_y = eye.y;
    r.ray.org_z = eye.z;
    r.ray.dir_x = d.x;
    r.ray.dir_y = d.y;
    r.ray.dir_z = d.z;
    r.ray.tnear = .001f;
    r.ray.tfar = 900;
    r.ray.mask = 1;
    r.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &r);
    if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID)
      return sky(d);
    const auto &f = tris[r.hit.primID];
    const auto &a = v[f.v[0]], &b = v[f.v[1]], &c = v[f.v[2]];
    const auto &mat = m[int(a.mat)];
    float u = r.hit.u, w = r.hit.v;
    V n = (a.n * (1 - u - w) + b.n * u + c.n * w).unit();
    if (n.dot(d) > 0)
      n = n * (-1);
    if (n.dot(n) < .3f)
      n = d * (-1);
    float dist = r.ray.tfar;
    V p = eye + d * dist;
    V start = p + n * .00072f;
    V key = cfg[5];
    V sun = cfg[6], diffuse = cfg[7];
    if (mat.power > 0 && int(a.tint) <= int(cfg[4].z))
      return V{7.8, 2.696, .492} * cfg[4].x;
    float shade = mat.power > 0 ? .381f : a.tint;
    V color = mat.color * (shade * shade);
    V surf = p;
    if (mat.mode == 1) {
      V g = V{fabsf(n.x), fabsf(n.y), fabsf(n.z)};
      surf = V{g.x > .72f ? p.x : p.x * .108f, p.y, p.z};
      if (g.z > .8f)
        surf = V{p.x, p.y * .134f, p.z};
    }
    float macro = noise(surf * 1.33f) + .51f * noise(surf * 3.7f) + .41f * noise(surf * 9.4f);
    float fine = noise(surf * 47.4f);
    float fade = 1 - sat((dist - 16) / 39);
    float micro = noise(surf * 157.3f) * fade;
    float dust = noise(surf * 469.11f) * fade;
    float chips = sat((micro + fine * .47f - .595f) * 4.36f);
    float patina = mat.mode == 1 ? .83f : mat.mode == 2 ? 1.42f : mat.mode == 3 ? .29f : mat.mode == 6 ? .23f : .69f;
    color = color * max(.137f, 1 + patina * (.172f * macro + .172f * fine + .22f * micro +
                                             .166f * dust - .37f * chips));
    if (mat.mode == 1)
      color = color * (1 + .41f * noise(surf * V{123, 152, 334.f}));
    if (mat.mode == 4 || mat.mode == 5) {
      float holes = sat((fine * .81f + micro + .22f * macro - .47f) * 4.64f);
      float grain = noise(surf * V{6, 6, 29.f});
      float bedding = noise(surf * V{2.7f, 2.7f, 65.f} + V{0, 0, grain});
      float moss = sat((noise(surf * 3.6f) + .41f * macro + fine * .236f - .173f) * 3);
      float crust = sat(1 - p.z * .97f) * moss * (mat.mode == 5 ? .36f : .727f);
      color = color * (1 - .46f * holes + .108f * bedding + .158f * grain);
      color = color * V{1 - .51f * crust, 1 - .36f * crust, 1 - .443f * crust};
      if (mat.mode == 5)
        color = color * (1 + .213f * noise(surf * V{21, 8, 6}));
    }
    float ground = expf(-2.3f * max(0.f, p.z + .36f * macro));
    float stain = sat((macro + .42f * fine - .73f) * 2.1f) * .23f;
    color = color *
            V{1 - .22f * ground - stain, 1 - .33f * ground - stain, 1 - .44f * ground - stain};
    V n2 = (n + V{fine, micro, dust} * (.148f * patina)).unit();
    if (mat.mode == 4 || mat.mode == 5)
      n2 = (n2 + V{fine, micro, macro} * (.108f * fade)).unit();
    float direct = 0, ambient = 0;
    V t = n.cross(fabsf(n.z) > .95f ? V{1, 0, 0} : up).unit(), bt = n.cross(t);
    float phase = seed * 6.2831853f;
    int rays = depth ? 1 : ns;
    for (int i = 0; i < rays; i++) {
      float q = (i + .5f) / rays, a = phase + i * 2.3999632f;
      float b = sqrtf(q), sx = cosf(a) * b, sy = sinf(a) * b;
      V l = (key + V{sx, sy, 0} * .009f).unit();
      if (n.dot(l) > 0)
        direct += visibility(start, l, 225) * sat(l.dot(n2));
      V hemi = t * sx + bt * sy + n * sqrtf(1 - q);
      ambient += visibility(start, hemi, i % 3 == 1 ? .24f : 1.97f);
    }
    direct /= rays;
    ambient /= rays;
    V bounced = hour == 0   ? V{.135, .083, .042}
                : hour == 1 ? V{.055, .039, .029}
                            : V{.014, .016, .035};
    V highlights{};
    V light = sun * direct + diffuse * ((.637f + .326f * n.z) * (.145f + .855f * ambient)) +
              bounced * (.16f + .84f * ambient) * (.84f - .43f * n.z);

    if (cfg[4].z > 0 && !depth) {
      for (int i = 0; i < int(cfg[4].z); i++) {
        V delta = cfg[8 + i] - p;
        float r2 = delta.dot(delta);
        if (r2 > 47.f)
          continue;
        V l = delta.unit();
        float power = cfg[4].x * (1.f - r2 / 47.f) *
                      visibility(start, l, max(.00039f, sqrtf(r2) - .019f)) *
                      (.048f + sat(n2.dot(l))) * 1.f / (r2 + .048f);
        light = light + V{1, .489, .207} * power;
        if (mat.rough < .60f)
          highlights =
              highlights +
              V{1, .62, .316} * (power * powf(sat(n2.dot((l - d).unit())),
                                              min(470.f, 6.f / (mat.rough * mat.rough))));
      }
    }
    float fr = powf(1.f - sat(-d.dot(n)), 5);
    float rough = mat.rough;
    float gloss = powf(sat(n2.dot((key - d).unit())), min(480.f, 5.f / (rough * rough)));
    V ks = mix(white * .046f, color, mat.metal);
    V fresnel = mix(ks, white, fr);
    if (hour == 0)
      light = light + V{.223, .163, .095} * ((.16f + .84f * ambient) * (.52f - .38f * n.z));
    V lit = color * light * (1 - mat.metal * .806f);
    lit = lit + ks * highlights * (1 - rough) * 8.f +
          ks * sun * (gloss * direct * (1 - rough) * 5.13f);
    if (rough < .49f) {
      V reflected = d - n2 * (2.f * d.dot(n2));
      V sampledir =
          (reflected + (t * cosf(phase) + bt * sinf(phase)) * (rough * rough * .69f)).unit();
      V bounce = sampledir.z > 0 ? sky(sampledir) : V{.512, .353, .232};
      if (!depth && sampledir.dot(n) > .001f)
        bounce = sample(start + n * .0007f, sampledir, seed + .715f, 1);
      lit = lit + fresnel * bounce * (1 - rough * .5f);
      if (mat.metal > 0)
        lit = lit + ks * light * .33f;
    }
    float amount =
        1 - expf(-max(0.f, dist - 4) * cfg[4].y * (1 + .91f * sat((dist - 31) / 66)));
    return mix(lit, sky(d) * .805f, amount);
  }
};
float encode(float a) {
  a = max(0.f, a);
  return sqrtf(sat(a * (1 + .103f * a) / (1 + .663f * a)));
}
} // namespace
extern "C" int render(const Vertex *v, int nv, const Face *f, int nf, const Material *m,
                      const V *cfg, int hour, int W, int H, int aa, int ns,
                      unsigned char *rgb) {
  static auto dev = rtcNewDevice("threads=4");
  if (!dev)
    return 1;
  auto scene = rtcNewScene(dev);
  World world{scene, v, f, m, cfg, hour, ns};
  auto g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, v, 0,
                             sizeof(Vertex), nv);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, f, 0, sizeof(Face),
                             nf);
  rtcCommitGeometry(g);
  rtcAttachGeometry(scene, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(scene);
  if (rtcGetDeviceError(dev) != RTC_ERROR_NONE) {
    rtcReleaseScene(scene);
    return 2;
  }
#pragma omp parallel for schedule(dynamic, 3)
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++) {
      V color{};
      for (int j = 0; j < aa; j++)
        for (int i = 0; i < aa; i++) {
          V d = (cfg[1] + cfg[2] * (x + (i + .5f) / aa - W * .5f) +
                 cfg[3] * (H * .5f - y - (j + .5f) / aa))
                    .unit();
          color = color +
                  world.sample(cfg[0], d, rnd((x * aa + i) * 16759u + (y * aa + j) * 196727u));
        }
      float u = (x + .5f) / W - .5f, w = (y + .5f) / H - .5f;
      color = color * ((1.164f - .616f * u * u - .481f * w * w) / (aa * aa));
      auto o = rgb + (y * W + x) * 3;
      o[0] = 255 * encode(color.x) + .5f;
      o[1] = 255 * encode(color.y) + .5f;
      o[2] = 255 * encode(color.z) + .5f;
    }
  rtcReleaseScene(scene);
  return 0;
}

// Batch line segments through the same triangles used by the renderer.
// Result columns are distance and triangle index, with -1 for misses.
extern "C" int query(const Vertex *v, int nv, const Face *f, int nf, const V *ends, int count,
                     float *out) {
  static auto dev = rtcNewDevice("threads=4");
  if (!dev)
    return 1;
  auto scene = rtcNewScene(dev);
  auto g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, v, 0,
                             sizeof(Vertex), nv);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, f, 0, sizeof(Face),
                             nf);
  rtcCommitGeometry(g);
  rtcAttachGeometry(scene, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(scene);
  if (rtcGetDeviceError(dev) != RTC_ERROR_NONE) {
    rtcReleaseScene(scene);
    return 2;
  }
#pragma omp parallel for num_threads(4)
  for (int i = 0; i < count; i++) {
    V p = ends[2 * i], delta = ends[2 * i + 1] - p, d = delta.unit();
    RTCRayHit r{};
    r.ray.org_x = p.x;
    r.ray.org_y = p.y;
    r.ray.org_z = p.z;
    r.ray.dir_x = d.x;
    r.ray.dir_y = d.y;
    r.ray.dir_z = d.z;
    r.ray.tnear = .0000001f;
    r.ray.tfar = delta.len();
    r.ray.mask = 1;
    r.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &r);
    out[2 * i] = r.ray.tfar;
    out[2 * i + 1] = r.hit.geomID == RTC_INVALID_GEOMETRY_ID ? -1.f : float(r.hit.primID);
  }
  rtcReleaseScene(scene);
  return 0;
}
