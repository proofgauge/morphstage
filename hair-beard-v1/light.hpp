#pragma once
// Linear fibres are real curved silhouettes and contribute to shadow rays.
struct Paint {
  V *points;
  V *normals;
  Tri *faces;
  int *surfaces;
  P *locks;
  V *dyes;
  RTCScene scene;
  V shade(V eye, V d, float spin, int mode) const {
    auto h = ray(scene, eye, d);
    if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID) {
      float f = sat((eye.y - 1300.f) * .0022f);
      return mode ? V{1, 1, 1} : mix(V{.274f, .218f, .172f}, V{.043f, .055f, .064f}, f);
    }
    unsigned i = h.hit.primID;
    bool hair = h.hit.geomID == 1;
    if (mode)
      return mode == 2 && !hair ? V{1, 1, 1} : V{0, 0, 0};
    V p = eye + d * h.ray.tfar;
    V n = V{h.hit.Ng_x, h.hit.Ng_y, h.hit.Ng_z}.unit(), t{};
    if (n.dot(d) > 0)
      n = n * (-1);
    float base = .095f, gloss = .04f;
    V c{.475f, .264f, .16f};
    int material = -1;
    if (hair) {
      int j = i / (K - 1), ii = i + j;
      t = (locks[ii + 1].p - locks[ii].p).unit();
      c = dyes[j];
    } else {
      auto f = faces[i];
      material = surfaces[i];
      float u = h.hit.u, v = h.hit.v;
      V smooth = (normals[f.a] * (1 - u - v) + normals[f.b] * u + normals[f.c] * v).unit();
      if (smooth.dot(n) < 0)
        smooth = smooth * (-1);
      n = smooth;
      if (material == 0) {
        float blush = expf(-sq((p.y - 1581) / 14) - sq((abs(p.x) - 43) / 18));
        float brow = expf(-sq((p.y - 1618 + sq((abs(p.x) - 32) * .082f)) / 3.3f) -
                          powf((abs(p.x) - 33) / 19, 4.f));
        float mouth =
            expf(-powf(abs(p.x) / 22, 4.f) - powf((p.y - 1534 + sq(p.x) * .004f) / 7.5f, 4));
        c = mix(c, V{.442f, .134f, .092f},
                (.26f * blush + .72f * mouth) * ramp((p.z - 95) / 33));
        c = mix(c, V{.052f, .032f, .018f}, .96f * brow * ramp((p.z - 85) / 20));
        float freckles = value(int(2 * p.y) * 183u + int(2 * p.x));
        c = c * (.973f + .046f * freckles);
        base = .22f;
      } else if (material == 1) {
        float dx = abs(p.x) - 31.f, dy = p.y - 1604.1f;
        float r = sqrtf(dx * dx + dy * dy);
        c = r < 2.48f ? V{.004f, .002f, .001f}
                      : (r < 6.3f ? V{.067f, .037f, .016f} : V{.63f, .53f, .429f});
        if (sq(dx - 1.7f) + sq(dy - 2.5f) < 1.33f)
          c = V{1.3f, 1.17f, 1.f};
        gloss = .22f;
      } else {
        c = material == 2 ? V{.077f, .115f, .116f}
                          : (material == 4 ? V{.29f, .114f, .052f} : V{.537f, .387f, .255f});
        c = c * (.948f + .044f * sinf((p.x + p.y) * 3.58f) + .045f * sinf((p.z - p.y) * 3.59f) +
                 .08f * spin);
        gloss = .015f;
      }
    }
    V sun = V{.69f + .23f * (spin - .5f), .68f, .73f}.unit(),
      rim = V{-.66f, .79f, -.67f}.unit();
    auto lit = [&](V dir) {
      RTCRay r{};
      V o = p + n * (hair ? .035f : .12f);
      r.org_x = o.x;
      r.org_y = o.y;
      r.org_z = o.z;
      r.dir_x = dir.x;
      r.dir_y = dir.y;
      r.dir_z = dir.z;
      r.tnear = .018f;
      r.tfar = 550;
      r.mask = ~0u;
      rtcOccluded1(scene, &r);
      return float(r.tfar >= 0);
    };
    float key = lit(sun), back = lit(rim);
    V warm{1.05f, .92f, .77f}, cool{.58f, .78f, 1.04f};
    V halfway = (sun - d).unit();
    if (hair) {
      // Longitudinal highlight, spread by melanin and tangent changes.
      float diff = sqrtf(sat(1 - sq(sun.dot(t))));
      float s1 = powf(sat(1 - sq(halfway.dot(t) + .087f)), 34);
      float s2 = powf(sat(1 - sq((rim - d).unit().dot(t) - .105f)), 23);
      return c * (V{.28f, .295f, .34f} + warm * (1.44f * key * diff) + cool * (.72f * back)) +
             warm * (key * (.004f + .027f * s1)) + cool * (back * (.006f + .036f * s2));
    }
    float nl = sat((n.dot(sun) + base) / (1 + base));
    float nd = sat(n.dot(d * (-1)));
    V fill = mix(V{.125f, .101f, .104f}, V{.325f, .36f, .435f}, sat(.49f + .61f * n.y));
    V light = fill + warm * (1.13f * nl * (.19f + .81f * key)) +
              cool * (1.25f * back * sat(n.dot(rim)));
    return c * light + warm * (key * gloss * powf(sat(n.dot(halfway)), 26)) +
           cool * (back * .083f * powf(1 - nd, 4));
  }
};
extern "C" int image(Bind *a, V *points, V *normals, int nv, Tri *tri, int nf, int *surfaces,
                     P *locks, V *dyes, int strands, int w, int h, float *args, int aa,
                     int mode, unsigned char *rgb) {
  RTCScene sc = triangles(a->dev, points, nv, tri, nf);
  vector<uint32_t> idx(strands * (K - 1));
  for (uint32_t j = 0; j < idx.size(); j++)
    idx[j] = j + j / (K - 1);
  if (strands) {
    auto g = rtcNewGeometry(a->dev, RTC_GEOMETRY_TYPE_ROUND_LINEAR_CURVE);
    rtcSetGeometryBuildQuality(g, RTC_BUILD_QUALITY_LOW);
    rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT4, locks, 0,
                               sizeof(P), strands * K);
    rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT, idx.data(), 0, 4,
                               idx.size());
    rtcCommitGeometry(g);
    rtcAttachGeometry(sc, g);
    rtcReleaseGeometry(g);
    rtcCommitScene(sc);
  }
  Paint ctx{points, normals, tri, surfaces, locks, dyes, sc};
  float theta = args[0] * pi / 180, elev = args[1] * pi / 180, mm = args[2] / w;
  V axis{sinf(theta) * cosf(elev), sinf(elev), cosf(theta) * cosf(elev)},
      side = Y.cross(axis).unit(), up = axis.cross(side);
  V mid{args[3], args[4], args[5]};
#pragma omp parallel for schedule(dynamic, 3)
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      V sum{};
      for (int j = 0; j < aa; j++)
        for (int i = 0; i < aa; i++) {
          float du = (x + (i + .5f) / aa - w * .5f) * mm,
                dv = (h * .5f - y - (j + .5f) / aa) * mm;
          V eye = mid + axis * 690 + side * du + up * dv;
          sum = sum + ctx.shade(eye, axis * (-1), value(y * w + x + j * 13 + i * 23), mode);
        }
      int k = (y * w + x) * 3;
      auto channel = [&](float c) {
        c /= aa * aa;
        float m = mode ? c : (1.14f * c / (1 + .43f * c));
        return (uint8_t)(255.99f * powf(sat(m), .47f));
      };
      rgb[k] = channel(sum.x);
      rgb[k + 1] = channel(sum.y);
      rgb[k + 2] = channel(sum.z);
    }
  rtcReleaseScene(sc);
  return int(rtcGetDeviceError(a->dev));
}
