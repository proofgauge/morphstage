#pragma once
#include "geo.hpp"

enum Role {
  Walk,
  Water,
  Wood,
  Fruit,
  Sell,
  Buy,
  Talk,
  Escort,
  Child,
  Elder,
  Wait,
  Door,
  Palm,
  Drum,
  Dance
};
struct Person {
  float role, level, height, bulk, phase, swing, style, trim, cut, interval, sign, peer;
  V skin, hairColor, whiskers, robe, mantle, band;
  float width, bridge, chin, gap, line, beard, hair, veil, lamp;
};
struct Anchor {
  V p;
  float yaw, rise;
};
struct Pose {
  V hip;
  float bearing, torso, head;
  Anchor sole[2];
  V knee[2];
  float bow, lean, waveArm, gesture, voice, blink, breath, cycle;
  V contact;
};
static_assert(sizeof(Person) == 39 * sizeof(float) && sizeof(Pose) == 33 * sizeof(float));
struct Walker {
  const Person &a;
  const Pose &p;
  Mesh &m;
  int detail, role;
  float h, w, extent;
  V F, R, collar, chin;
  V *points;
  bool draw;
  Walker(const Person &a, const Pose &p, Mesh &m, V *pts, bool draw)
      : a(a), p(p), m(m), detail(a.level), role(a.role), points(pts), draw(draw) {
    h = a.height / 1.72f;
    w = a.bulk * h;
    extent = .57f * h + .43f;
    F = forward(p.torso);
    R = cross(F, Z);
    collar = p.hip + Z * (.538f * h + p.breath) + F * (h * p.lean);
    chin = collar + Z * (.041f * h) + F * (.015f * h);
  }
  int resolution(int near, int mid, int far) const { return detail == 2 ? near : detail ? mid : far; }
#include "face.inc"
  void pot(V root, const vector<array<float, 2>> &profile, V tint, int rings) {
    skin(m, rings, int(profile.size()) - 1, MATTE, [&](int i, int j) {
      auto [r, z] = profile[j];
      return Vertex{
          root + (forward(tau * i / rings) * r + Z * z) * h, {}, tint * (.74f + .26f * smooth(z * 6)), 0};
    });
  }
  void rim(V c, float radius, float strand, V col, int n = 20) {
    vector<V> v;
    for (int i = 0; i <= n; i++)
      v.push_back(c + forward(tau * i / n) * radius);
    m.tube(v, strand, strand, col, 5);
  }
  // Use the free hand. The oil surface stays level as the torso turns.
  V lampHand() const {
    float lift = role == Door ? -.158f + .085f * p.gesture : -.232f + .032f * p.gesture;
    return collar + (F * .357f - R * (.153f + .032f * sinf(a.phase)) + Z * lift) * h;
  }
  V oilLamp(int n) {
    V foot = lampHand() + Z * (.044f * h);
    V dir = unit(F * .68f - R * .74f);
    V spout = foot + (dir * .109f + Z * .072f) * h;
    V wick = spout + Z * (.027f * h);
    if (!draw)
      return wick;
    V clay = rgb(0xa24520);
    pot(foot, {{.001f, 0}, {.052f, 0}, {.098f, .038f}, {.106f, .070f},
               {.092f, .081f}, {.037f, .087f}, {.034f, .057f}}, clay, n);
    rim(foot + Z * .075f * h, .101f * h, .007f * h, rgb(0xe8a44e), n);
    rim(foot + Z * .086f * h, .037f * h, .007f * h, rgb(0x5a3119), n);
    m.stick(foot + Z * (.061f * h), spout, .044f * h, .026f * h, clay, 10);
    m.stick(spout, wick, .010f * h, .008f * h, rgb(0x3c2015), 6);
    // Constant output, with a slow lean against the direction of travel.
    m.part = 9;
    skin(m, 12, 10, Flame, [&](int i, int j) {
      float t = .1f * j, r = .042f * sqrtf(t) * (1 - t) * (1.65f - t);
      V center = wick + (Z * (.134f * t) - F * (.027f * t * t) +
                         R * (.011f * p.gesture * t * t)) * h;
      V fire = mix(V{9.f, 3.47f, .34f}, V{4.7f, .21f, .007f}, smooth((t - .28f) * 1.9f));
      return Vertex{center + forward(tau * i / 12) * (h * r), {}, fire, 0};
    });
    return wick;
  }
  V load() {
    V base = collar;
    int n = resolution(24, 14, 9);
    if (a.lamp)
      return oilLamp(n);
    if (role == Water) {
      base = chin + Z * (extent * .231f) + F * (.231f * extent * sinf(p.bow) - .012f);
      if (draw) {
        rim(base, .064f * h, .016f * h, a.band, n);
        V clay = mix(rgb(0x993e24), rgb(0xd99959), .52f + .25f * sinf(a.phase));
        pot(base,
            {{.001f, .0f},
             {.061f, .0f},
             {.069f, .045f},
             {.136f, .129f},
             {.149f, .191f},
             {.143f, .237f},
             {.117f, .279f},
             {.061f, .306f},
             {.057f, .36f},
             {.069f, .368f},
             {.067f, .381f},
             {.048f, .381f},
             {.045f, .24f}},
            clay, n);
        for (int sign : {-1, 1}) {
          V r = R * sign;
          m.tube({base + (Z * .326f + r * .054f) * h, base + (Z * .324f + r * .116f) * h,
                  base + (Z * .299f + r * .157f) * h, base + (Z * .267f + r * .162f) * h,
                  base + (Z * .216f + r * .142f) * h},
                 .013f * h, .016f * h, clay * .85f, 7);
        }
        rim(base + Z * .225f * h, .146f * h, .009f * h, rgb(0x623129), n);
        if (detail)
          rim(base + Z * .205f * h, .149f * h, .004f * h, rgb(0xdab783), n);
      }
    }
    if (role == Fruit) {
      base = p.hip + F * (.337f * h) + Z * ((.061f + .044f * sinf(a.phase)) * h) +
             R * ((.024f * p.gesture + .066f * cosf(a.phase)) * h);
      if (draw)
        basket(base, n);
    }
    if (role == Wood) {
      base = collar - F * (.233f * h) - Z * (.154f * h);
      if (draw) {
        V along = unit(Z * .8f + R * .264f - F * .12f);
        for (int j = 0; j < 10; j++) {
          V o = base + (R * (.046f * ((j % 4) - 1.55f)) - F * (.055f * (j / 4))) * h;
          V end = o + along * ((.347f + .061f * sinf(a.phase + j * 3.7f)) * h);
          V c = rgb(j % 3 == 1 ? 0x835533 : 0x63402a);
          m.stick(o - along * .317f * h, end, .033f * h, .023f * h, c, 7);
          m.stick(end, end + along * .004f, .024f * h, .023f * h, rgb(0xe0bb82), 6);
          if (j % 3 == 0)
            m.stick(end - along * .137f * h, end + F * .06f * h, .013f * h, .01f * h, c, 6);
        }
        for (float s : {-.157f, .169f}) {
          V q = base + along * s * h - F * .039f * h;
          m.tube({q - R * .104f * h, q - F * .091f * h - R * .075f * h, q - F * .094f * h + R * .092f * h,
                  q + R * .11f * h},
                 .014f * h, .014f * h, rgb(0xc1a16a), 6);
        }
      }
    }
    if (role == Drum) {
      base = collar + F * .329f * h - Z * .21f * h;
      if (draw) {
        m.stick(base - R * .191f * h, base + R * .191f * h, .144f * h, .144f * h, rgb(0x934329), 18);
        for (int dir : {-1, 1})
          m.tube({base + R * dir * .18f * h, collar + F * .164f * h + R * dir * .125f * h + Z * .028f * h,
                  collar + R * dir * .094f * h + Z * .049f * h},
                 .012f * h, .015f * h, rgb(0x683c24), 6);
        for (int sign : {-1, 1}) {
          V end = base + R * .191f * h * sign;
          m.stick(end, end + R * .012f * h * sign, .137f * h, .137f * h, rgb(0xe7cfa6), 18);
        }
        for (int j = 0; j < 14; j++) {
          auto edge = [&](int k) {
            return base + ((F * cosf(tau * k / 14) + Z * sinf(tau * k / 14)) * .145f +
                           R * (k % 2 ? -.186f : .186f)) *
                              h;
          };
          m.stick(edge(j), edge(j + 1), .005f, .005f, rgb(0xe3b067));
        }
      }
    }
    return base;
  }
  void basket(V base, int n) {
    auto straw = rgb(0xcb9654);
    pot(base, {{.001f, 0}, {.12f, 0}, {.175f, .159f}, {.169f, .164f}, {.106f, .04f}}, straw, n);
    for (int j = 1; j <= 7; j++) {
      if (detail || j == 7)
        rim(base + Z * (.0225f * h * j), (.12f + j * .008f) * h, .007f * h, straw * (j % 2 ? .61f : .93f),
            n);
    }
    if (detail)
      for (int i = 0; i < 14; i++) {
        V q = forward(tau * i / 14);
        m.stick(base + q * .124f * h, base + (q * .174f + Z * .158f) * h, .004f * h, .004f * h,
                straw * 1.2f);
      }
    for (int i = 0; i < 9; i++) {
      V q = forward(i * tau / 9) * .111f * h;
      m.oval(base + q + Z * .146f * h, Z * .049f * h, .046f * h, rgb(i % 2 ? 0xb34521 : 0xdfa32e), 7, 4);
    }
    m.oval(base + Z * .181f * h, Z * .065f * h, .073f * h, rgb(0xa19738), 9, 4);
  }
  void palm(V hand) {
    V along = unit(Z + R * (.137f * p.gesture + .012f) + F * .124f);
    V tip = hand + along * .862f * h;
    m.stick(hand - along * .14f * h, tip, .012f, .006f, rgb(0x84792d));
    for (int i = 0; i < 11; i++) {
      float a = i * .1f;
      for (int s : {-1, 1}) {
        V c = mix(hand, tip, .29f + .06f * i);
        float spread = (.148f - .076f * a * a) * h;
        V end = c + R * spread * s + along * (.156f * h - .04f * a) - Z * (.066f * (1 - a));
        V tint = rgb(i % 2 ? 0x577039 : 0x72863b);
        m.oval(mix(c, end, .5f), (end - c) * .51f, .019f * h, tint, 6, 3, LEAF);
      }
    }
  }
  void cloth() {
    int n = resolution(38, 22, 12), k = resolution(24, 14, 8);
    float hem = (.195f + .047f * a.cut) * h;
    V hip = p.hip;
    float diff = dot(p.sole[1].p - p.sole[0].p, F);
    float base = min(p.sole[1].p.z, p.sole[0].p.z) + hem;
    V low = mix(mix(p.sole[0].p, p.sole[1].p, .5f), mix(p.knee[0], p.knee[1], .5f), .44f);
    float split = dot(p.knee[1] - p.knee[0], F);
    low.z = base;
    skin(m, n, k, Garment, [&](int i, int j) {
      float u = float(i) / n, v = float(j) / k, phi = tau * u;
      float x = sinf(phi), y = cosf(phi);
      float top = smooth((v - .45f) * 1.96f);
      float drop = 1 - smooth(v * 1.716f);
      V forward = mix(::forward(p.bearing), F, top);
      V across = cross(forward, Z);
      V o = mix(mix(low, hip, smooth(v * 1.84f)), collar, top);
      o.z = mix(base, collar.z, v);
      float band = smooth((v - .565f) * 10) * (1 - smooth((v - .66f) * 16));
      float fit = 1 - .596f * smooth((v - .927f) * 13.71f);
      float fold =
          (.013f * sinf(11 * phi + .62f * v + a.phase) + .007f * sinf(17 * phi - 1.26f * v + p.waveArm)) *
          (1 - v * .68f);
      float width = (.181f + .046f * drop - .028f * band + .034f * top + fold) * w;
      float depth = (.144f + .046f * drop - .023f * band + .03f * top + fold) * w;
      depth += drop * (.437f * abs(diff) + .049f * abs(split));
      float push = .225f * drop * mix(diff, split, v) * x;
      V tint = a.robe * (.89f + fold * 8.f + .146f * v);
      if (v < .12f && j % 2 == 0)
        tint = mix(tint, a.band, .65f);
      if (v > .604f && v < .678f)
        tint = a.band;
      if (v > .81f && abs(x) > .49f && abs(x) < .71f && a.cut > 1)
        tint = a.mantle;
      return Vertex{o + (forward * (y * depth + push) + across * (x * width)) * fit, {}, tint, 0, u, v};
    });
    if (int(a.style) % 3 || a.veil) {
      skin(m, n, 6, Garment, [&](int i, int j) {
        float v = j / 6.f, t = tau * i / n, x = sinf(t), y = cosf(t);
        float left = smooth(.49f + .64f * x);
        float rib = .009f * sinf(13 * t + v + a.phase);
        V o = collar + (R * (x * (.287f - .179f * powf(v, 3) + rib)) +
                        F * (y * (.233f - .133f * powf(v, 3) + rib))) *
                           w;
        o.z += h * (.036f * v - (1 - v) * (.147f + .174f * left + .07f * (1 - y)) + .043f * x * x);
        V c = a.mantle * (.827f + .149f * v + .08f * sinf(19 * t + v));
        return Vertex{o, {}, j == 1 ? mix(a.band, c, .5f) : c, 0};
      });
    }
  }
  void limbs(int j, V base) {
    int sign = j * 2 - 1;
    auto shoe = p.sole[j];
    V hip = p.hip + cross(forward(p.bearing), Z) * (.094f * h * sign);
    V ankle = shoe.p + Z * .064f * h;
    V S = collar + R * (.194f * w * sign) - Z * .067f * h;
    V D = R * sign;
    V hand =
        collar + (D * (.304f + .018f * p.cycle) - Z * .603f + F * (.087f - sign * p.waveArm * a.swing)) * h;
    bool linked = (role == Escort && j == 1) || (role == Child && j == 0);
    if (linked)
      hand = p.contact + X * (role == Escort ? .037f : -.030f);
    if (role == Water && (j == 1 || int(a.style) % 4 == 1))
      hand = base + (D * .151f + Z * .123f) * h;
    if (role == Fruit)
      hand = base + (D * .17f + Z * .084f + F * .022f) * h;
    if (role == Wood)
      hand = collar + (D * .154f - Z * .225f + F * .192f) * h;
    if (role == Drum)
      hand = base + (D * (.265f + sign * .034f * p.gesture) + Z * .057f + F * .039f) * h;
    if (role == Palm && j == 0)
      hand = collar + (D * .244f + Z * (.04f + .15f * p.gesture) + F * .269f) * h;
    if (role == Dance)
      hand = collar +
             (D * (.272f + .127f * p.gesture) + Z * (.367f - sign * .101f * p.gesture) + F * .158f) * h;
    if ((role == Talk || role == Buy || role == Sell || role == Wait || role == Door) &&
        j == int(a.style) % 2) {
      float v = role == Sell || role == Buy ? .85f : p.voice;
      hand = collar + (D * (.226f - .12f * v) + F * (.203f + .193f * v) +
                       Z * (-.511f + v * (.318f + .114f * p.gesture))) *
                          h;
    }
    V cane = shoe.p - cross(forward(shoe.yaw), Z) * .188f * h + forward(shoe.yaw) * .257f * h;
    if (role == Elder && j == 0) {
      V neutral = collar + D * .288f * h + F * .19f * h;
      V delta = mix(neutral, cane, .276f) - cane;
      delta.z = 0;
      hand = cane + delta + Z * sqrtf(max(.01f, sq(.922f * h) - dot(delta, delta)));
    }
    if (a.lamp && j == 0)
      hand = lampHand();
    V limb = hand - S;
    V cue = D * .33f - F * .38f - Z;
    if (role == Water && hand.z > S.z)
      cue = D - F * .09f;
    if (role == Elder && j == 0)
      cue = D * .53f - F;
    if (linked)
      cue = role == Child ? -Z + Y * .81f : -Z - F * .53f;
    V u = unit(limb);
    V elbow = mix(S, hand, .509f) +
              unit(cue - u * dot(cue, u)) * sqrtf(max(.00037f, sq(.315f * h) - .25f * dot(limb, limb)));
    // Rotate about the shoulder-to-hand axis if the sleeve approaches the other arm.
    if (linked && role == Child) {
      V mid = mix(S, hand, .509f), normal = unit(X - u * u.x);
      V axis = unit(cross(u, normal));
      float length = len(elbow - mid);
      float a = -.043f * h;
      float b = sqrtf(max(0.f, length * length - a * a));
      elbow = mid + normal * a + axis * (axis.z < 0 ? b : -b);
    }
    V wrist = mix(hand, elbow, .147f);
    int id = 2 + 8 * j;
    for (V v : {hip, p.knee[j], ankle, shoe.p, S, elbow, wrist, hand})
      points[id++] = v;
    if (!draw)
      return;
    m.part = 7 + j;
    int n = resolution(12, 8, 6);

    m.stick(mix(p.knee[j], ankle, .153f), ankle, .059f * h, .033f * h, a.skin * .768f, n, Flesh);
    m.part = 2 + j;
    V fw = forward(shoe.yaw), rt = cross(fw, Z);
    V plane = fw + Z * (fw.y * shoe.rise), wide = rt + Z * (rt.y * shoe.rise);
    V leather = rgb(0x573426);
    // Under-surface passes exactly through the contact target, also on a grade.
    box(m, shoe.p + plane * .036f * h + Z * .011f * h, wide * .1f * h, plane * .228f * h, Z * .022f * h,
        leather, Leather);
    m.oval(shoe.p + Z * .0485f * h + plane * .036f * h, plane * .107f * h, .036f * h, a.skin * .71f, n, 5,
           Flesh);
    for (float q : {.031f, .092f})
      m.stick(shoe.p + Z * .064f * h + plane * q * h - wide * .043f * h,
              shoe.p + Z * .064f * h + plane * q * h + wide * .043f * h, .014f * h, .014f * h, leather, 6,
              Leather);
    m.part = 4 + j;
    m.tube({S, mix(S, elbow, .51f) + D * .009f * h, elbow}, .082f * h, .059f * h, a.robe, n, .028f, a.phase,
           Garment);
    m.oval(S, Z * .076f * h, .078f * h, int(a.style) % 3 || a.veil ? mix(a.robe, a.mantle, .48f) : a.robe,
           n, 5, Garment);
    m.oval(elbow, Z * .067f * h, .067f * h, a.robe * .782f, n, 5, Garment);
    m.stick(elbow, wrist, .047f * h, .029f * h, a.skin, n, Flesh);
    m.stick(elbow, mix(elbow, wrist, .237f), .065f * h, .066f * h, a.robe, n, Garment);
    m.stick(mix(elbow, wrist, .22f), mix(elbow, wrist, .295f), .067f * h, .066f * h, a.band, n, Trim);
    m.stick(wrist, hand, .034f * h, .031f * h, a.skin, n, Flesh);
    if (linked) {
      V r = role == Escort ? X * .037f : X * .030f;
      m.oval(hand, r, role == Escort ? .045f : .033f, a.skin, n, 6, Flesh);
    } else {
      V end = unit(hand - wrist);
      m.oval(hand, end * .063f * h, .043f * h, a.skin, n, 6, Flesh);
      if (detail == 2) {
        for (int f = -1; f <= 2; f++) {
          V perp = unit(cross(end, F));
          V b = hand + perp * (.014f * h * (f - .5f)) + end * .032f * h;
          m.stick(b, b + end * ((.044f - .004f * abs(f)) * h) - D * .016f * h, .009f * h, .007f * h, a.skin,
                  6, Flesh);
        }
      }
    }
    if (role == Palm && j == 0)
      palm(hand);
    if (role == Wood)
      m.tube({base + R * sign * .08f * h, collar + D * .154f * w + Z * .024f * h, hand,
              base - D * .074f * h - Z * .184f * h},
             .018f * h, .017f * h, rgb(0x59371b), 7);
    if (role == Elder && j == 0)
      m.stick(hand, cane, .019f, .016f, rgb(0x64402c), 7);
  }
  void build() {
    points[0] = p.hip;
    points[1] = chin;
    m.part = 0;
    if (draw) {
      cloth();
      m.stick(collar - Z * .086f * h, chin + Z * .078f * h, .073f * h, .064f * h, a.skin, 10, Flesh);
      face(chin, extent);
    }
    m.part = 6;
    V base = load();
    limbs(0, base);
    limbs(1, base);
    // A local warm contribution on the carrier, independent of the street lighting.
    if (draw && a.lamp) {
      V origin = base + Z * (.057f * h);
      for (auto &v : m.v) {
        if (v.part == 9)
          continue;
        V delta = origin - v.p;
        float strength = sat(dot(v.n, unit(delta))) / (.018f + dot(delta, delta));
        v.c += v.c * V{.22f, .059f, .006f} * strength;
      }
    }
    points[18] = base;
  }
};
