// Deterministic studio lighting. All distances in mm. Embree 4, Apache-2.0.
#include <embree4/rtcore.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace std;
namespace {
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float f) const { return {x * f, y * f, z * f}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  V unit() const { return *this * (1.f / sqrtf(max(dot(*this), 1.e-23f))); }
};
struct Vertex {
  V p, n, c, q;
  float m, age, wear, fold;
};
struct Face {
  unsigned a, b, c;
};
const V one{1, 1, 1};
float sat(float a) { return max(0.f, min(1.f, a)); }

float fade(float t) { return t * t * (3.f - 2.f * t); }
unsigned mix32(unsigned x) {
  x ^= x >> 16;
  x *= 0x7feb352du;
  x ^= x >> 15;
  x *= 0x846ca68bu;
  x ^= x >> 16;
  return x;
}
float rnd(unsigned x) { return float(mix32(x) >> 8) * 1.1920929e-7f - 1.f; }
float noise(V p) {
  int ix = int(floorf(p.x)), iy = int(floorf(p.y)), iz = int(floorf(p.z));
  float a = fade(p.x - ix), b = fade(p.y - iy), c = fade(p.z - iz);
  unsigned i = ix * 191981u + iy * 104729u + iz * 578267u;
  auto line = [&](unsigned j) {
    return rnd(j) * (1 - a) + rnd(j + 191981u) * a;
  };
  auto plane = [&](unsigned j) {
    return line(j) * (1 - b) + line(j + 104729u) * b;
  };
  return plane(i) * (1 - c) + plane(i + 578267u) * c;
}
V tex(V rgb, V q, int m, float age, float wear, float fold, V& n) {
  float fine = noise(q * 4.9f);
  float rough = noise(q * .40f), wide = noise(q * .089f);
  float g = noise(q * 1.65f);
  V s{fine, noise(q * 4.1f + V{14.f, 36.f, 14.f}),
      noise(q * 3.95f + V{104.f, 10.f, 51.f})};
  float b = .02f;
  if (m == 1) {
    // Three irregular families of fine lines in stable material coordinates.
    float a = noise(q * .67f), h = q.y * 1.35f + a * 1.3f;
    float k = sin(h * 3.1f + q.x * 2.76f + q.z * .9f),
          l = sin(h * 2.3f - q.x * 2.f + 2.2f * q.z + rough * 4.f);
    float f = sat((k - .88f) * 8.f) * sat(g + .42f) +
              sat((l - .885f) * 9.f) * sat(.4f - g);
    float dark = sat((rough + .26f * g - .735f) * 3.f) * (age * .132f + .008f) *
                 sat(.6f + wide);
    float crack = sat((.32f + wear) * (.14f + fold) * (.75f + age)) * f;
    b = .046f + .038f * wear + .024f * age;
    rgb = rgb * (1.f + .038f * wide + .041f * rough + .027f * g + fine * .033f -
                 .10f * crack - .013f * f);
    rgb = rgb - V{.65f, .87f, .84f} * dark;
  } else if (m == 2) {
    rgb = rgb * (1 + .02f * rough + .014f * fine +
                 .017f * sin(q.x * 23.f + .44f * rough));
    b = .028f;
  } else if (m == 3) {
    float grain = noise(V{q.x * .026f, q.y * .6f + wide * .34f, q.z * .41f});
    rgb = rgb * (1 + .22f * grain + .09f * g + .055f * wide + .044f * fine);
    b = .09f;
  } else if (m == 4) {
    rgb = rgb * (1 + .025f * wide + .04f * rough + .03f * fine + .024f * g);
    b = .08f;
  } else if (m == 5 || m == 10 || m == 8) {
    float hole = sat((g + .37f * fine - .58f) * 4.f);
    rgb = rgb * (1 + .13f * wide + .13f * rough + .09f * g + .075f * fine -
                 .29f * hole);
    b = .18f + .3f * hole;
  } else if (m == 6) {
    float k = sin(10.6f * q.x + rough) * sin(11.8f * (q.y + .3f * q.z));
    rgb = rgb * (1 + .13f * k + .07f * rough + .085f * fine + .045f * wide);
    b = .23f;
  } else if (m == 7) {
    rgb = rgb * (.75f + .5f * wide + .4f * rough + .15f * g);
  } else if (m == 0)
    rgb = rgb * (1 + .105f * wide + .06f * rough + .037f * fine);
  n = (n + s * b).unit();
  return rgb;
}
float vis(RTCScene scene, V p, V d, float range) {
  RTCRay ray{};
  ray.org_x = p.x;
  ray.org_y = p.y;
  ray.org_z = p.z;
  ray.dir_x = d.x;
  ray.dir_y = d.y;
  ray.dir_z = d.z;
  ray.tnear = .018f;
  ray.tfar = range;
  ray.mask = -1;
  rtcOccluded1(scene, &ray);
  return ray.tfar < 0 ? 0.f : 1.f;
}
V light(RTCScene scene, V eye, V key, V pos, V normal, V color, V uv, int m,
        float age, float wear, float fold, int taps, float seed, V emitter) {
  if (normal.dot(eye) < 0) normal = normal * (-1);
  V base = pos + normal * .07f;
  V n = normal;
  V rgb = tex(color, uv, m, age, wear, fold, n);
  if (m == 9 || m == 7) return rgb;
  if (m == 0) return rgb * (.73f + .23f * sat(uv.y * .002f + .5f));
  V ax = key.cross({0, 1, 0}).unit(), ay = key.cross(ax);
  V tangent =
        normal.cross(abs(normal.x) > .75f ? V{0, 1, 0} : V{1, 0, 0}).unit(),
    binormal = normal.cross(tangent);
  float amb = 0, sun = 0, gloss = 0;
  float angle = seed * 6.2831853f;
  float x = cos(angle), y = sin(angle);
  float shininess = m == 2 ? 87 : m == 1 ? 27 : 16;
  for (int i = 0; i < taps; i++) {
    float u = (i + .5f) / taps, t = sqrtf(u), z = sqrtf(1 - u);
    V a = normal * z + (tangent * x + binormal * y) * t;
    amb += vis(scene, base, a, i % 2 ? 57.f : 14.f);
    V l = (key + (ax * y - ay * x) * (.29f * t)).unit();
    float incidence = n.dot(l);
    if (incidence > -.22f && vis(scene, base, l, 450)) {
      sun += max(0.f, (incidence + .185f) / 1.185f);
      gloss += powf(max(0.f, n.dot((eye + l).unit())), shininess) *
               sat(incidence * 3);
    }
    float next = -.73736888f * x - .67549029f * y;
    y = .67549029f * x - .73736888f * y;
    x = next;
  }
  amb /= taps;
  sun /= taps;
  gloss /= taps;
  float edge = 1.f - sat(eye.dot(n));
  float sky = .76f + .24f * normal.y;
  float rim = max(0.f, n.dot((eye * (-.75f) + V{-.75f, .72f, -.26f}).unit()));
  V c = (rgb * rgb) *
        (V{.31f, .34f, .39f} * ((.065f + amb * .935f) * sky) +
         V{1.12f, 1.057f, .967f} * sun + V{.41f, .48f, .56f} * (rim * amb));
  c = c + V{1, .92f, .83f} * (gloss * (m == 2   ? .256f
                                       : m == 1 ? .069f
                                                : .017f));
  if (emitter.z < 10000.f) {
    V d = emitter - pos;
    float r2 = d.dot(d), dist = sqrtf(r2);
    V l = d.unit();
    c = c * .76f;
    float heat = sat(.27f + .73f * n.dot(l)) * (4600.f / (r2 + 1300.f));
    if (dist > 9 && heat > .001f && vis(scene, base, l, dist - 7.f)) {
      c = c + ((rgb * rgb) * V{1.f, .53f, .19f} +
               V{.12f, .07f, .04f} * powf(sat(n.dot((eye + l).unit())), 30.f)) *
                  heat;
    }
  }
  if (m == 1 || m == 2) {
    float scatter = (.12f + edge * edge) * (.32f + amb * .68f) *
                    (.38f + sat(1.f - abs(normal.dot(key))));
    c = c + V{.078f, .019f, .011f} * scatter +
        V{.012f, .0028f, .0014f} * (1.f - amb);
  }
  return {sqrtf(max(c.x, 0.f)), sqrtf(max(c.y, 0.f)), sqrtf(max(c.z, 0.f))};
}
}  // namespace
extern "C" int render(const Vertex* v, int nv, const Face* faces, int nf,
                      const V* camera, int W, int H, int taps,
                      unsigned char* out) {
  static auto dev = rtcNewDevice("threads=3");
  if (!dev) return 1;
  RTCScene scene = rtcNewScene(dev);
  auto geom = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(geom, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                             v, 0, sizeof(Vertex), nv);
  rtcSetSharedGeometryBuffer(geom, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3,
                             faces, 0, sizeof(Face), nf);
  rtcCommitGeometry(geom);
  rtcAttachGeometry(scene, geom);
  rtcReleaseGeometry(geom);
  rtcCommitScene(scene);
  if (rtcGetDeviceError(dev) != RTC_ERROR_NONE) return 2;
  const V center = camera[0], right = camera[1], up = camera[2],
          eye = camera[3], key = camera[4];
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++) {
      V orig = center + right * (x - (W - 1) * .5f) + up * ((H - 1) * .5f - y) +
               eye * 660;
      V col = V{.155f, .161f, .17f} * (1.06f - .33f * y / H);
      RTCRayHit r{};
      r.ray.org_x = orig.x;
      r.ray.org_y = orig.y;
      r.ray.org_z = orig.z;
      r.ray.dir_x = -eye.x;
      r.ray.dir_y = -eye.y;
      r.ray.dir_z = -eye.z;
      r.ray.mask = -1;
      r.ray.tfar = 1700;
      r.hit.geomID = RTC_INVALID_GEOMETRY_ID;
      rtcIntersect1(scene, &r);
      if (r.hit.geomID != RTC_INVALID_GEOMETRY_ID) {
        Face f = faces[r.hit.primID];
        auto& a = v[f.a];
        auto& b = v[f.b];
        auto& c = v[f.c];
        float j = r.hit.u, k = r.hit.v, i = 1 - j - k;
        V normal = (a.n * i + b.n * j + c.n * k).unit(),
          rgb = a.c * i + b.c * j + c.c * k;
        V uv = a.q * i + b.q * j + c.q * k;
        float seed = .5f + .5f * rnd(x * 1373u + y * 11839u);
        col =
            light(scene, eye, key, orig - eye * r.ray.tfar, normal, rgb, uv,
                  int(a.m), a.age, a.wear, a.fold * i + b.fold * j + c.fold * k,
                  taps, seed, camera[5]);
      }
      float radius = (x / (float)W - .5f) * (x / (float)W - .5f) +
                     (y / (float)H - .48f) * (y / (float)H - .48f);
      col = col * (1.035f - .31f * radius);
      auto dst = out + (y * W + x) * 3;
      dst[0] = sat(col.x) * 255 + .5f;
      dst[1] = sat(col.y) * 255 + .5f;
      dst[2] = sat(col.z) * 255 + .5f;
    }
  rtcReleaseScene(scene);
  return 0;
}
extern "C" void normals(int n, const V* p, int count, const Face* f, V* out) {
  memset(out, 0, n * sizeof(V));
  for (int i = 0; i < count; i++) {
    int a = f[i].a, b = f[i].b, c = f[i].c;
    V q = (p[b] - p[a]).cross(p[c] - p[a]);
    out[a] = out[a] + q;
    out[b] = out[b] + q;
    out[c] = out[c] + q;
  }
  for (int i = 0; i < n; i++) out[i] = out[i].unit();
}
