#pragma once
void architecture(Mesh &m, const Street &road, int n, Person *a, Pose *p, V look) {
  V travertine = rgb(0xd7b783), timber = rgb(0x6b462d);
  RNG rng = {839};
  for (int j = 1; j < road.n; j++) {
    auto A = road.rows[j - 1], B = road.rows[j];
    auto wall = [](Section at, int s) { return V{at.x + at.w * .5f * s, at.y, at.z}; };
    int steps = max(1, int(ceilf((B.y - A.y) / .65f)));
    for (int step = 0; step <= steps; step++) {
      for (int k = 0; k <= 12; k++) {
        float u = float(k) / 12, v = float(step) / steps;
        auto line = [&](Section at) { return mix(wall(at, -1), wall(at, 1), u); };
        int l = m.put(mix(line(A), line(B), v), A.y == B.y ? -Y : unit(Z - Y * ((B.z - A.z) / (B.y - A.y))),
                      rgb(0xc3a477));
        if (k && step)
          m.quad(l - 14, l - 13, l, l - 1, Soil);
      }
    }
    if (A.y == B.y)
      continue;
    int blocks = ceilf((B.y - A.y) / 3.86f);
    for (int dir : {-1, 1})
      for (int i = 0; i < blocks; i++) {
        V l = mix(wall(A, dir), wall(B, dir), float(i) / blocks);
        V r = mix(wall(A, dir), wall(B, dir), float(i + 1) / blocks);
        V along = unit(V{r.x - l.x, r.y - l.y, 0});
        V front = unit(cross(along, Z)) * -dir;
        float w = len(V{r.x - l.x, r.y - l.y, 0}), height = rng(3.28f, 5.863f);
        V mid = mix(l, r, .5f);
        float hh = height - max(0.f, r.z - l.z) * .5f;
        V tint = travertine * rng(.682f, 1.2f);
        box(m, mid - front * .261f + Z * (hh * .5f - .308f), along * w, front * .521f, Z * (hh + .932f),
            tint, StoneTile);
        box(m, mid - front * .24f + Z * (hh + .171f), along * (w + .08f), front * .7f, Z * .135f,
            tint * .81f, StoneTile);
        if (w < 1.23f)
          continue;
        for (int t = 0; t < 2; t++) {
          V q = mid + along * ((t ? .234f : -.234f) * w) + Z * (2.53f + min(.72f, hh - 3.2f));
          box(m, q, along * (w * .20f), front * .045f, Z * .74f, rgb(0x39261e), Frame);
          for (int b = -2; b <= 2; b++)
            box(m, q + front * .037f + along * (w * .037f * b), along * .031f, front * .035f, Z * .74f,
                timber, Frame);
          box(m, q + front * .039f - Z * .408f, along * (w * .238f), front * .159f, Z * .105f, tint * .861f,
              StoneTile);
        }
        if (abs(mid.y - look.y) > 14) {
          V door = mid + Z * 1.014f;
          box(m, door, along * 1.17f, front * .032f, Z * 2.3f, rgb(0x4c3021), Frame);
          for (int b = -3; b <= 3; b++)
            box(m, door + front * .026f + along * (.149f * b), along * .141f, front * .024f, Z * 2.29f,
                timber * rng(.68, 1.26), Frame);
        }
      }
  }
  // Hand carts are omitted. Keep stalls on the level section between a seller and a buyer.
  for (int i = 0; i < n; i++) {
    if (a[i].role != Sell && a[i].role != Door)
      continue;
    float sign = a[i].sign, y = p[i].hip.y;
    Section pos = road.at(y);
    V edge = {pos.x + pos.w * .5f * sign, y, pos.z}, in = X * (-sign);
    V tint = rgb(0xc69a6e), shadow = rgb(0x392619);
    plank(m, edge + in * .009f + Z * 1.088f, {.024f, 1.55f, 2.19f}, shadow);
    for (int s : {-1, 1})
      plank(m, edge + in * .039f + Y * .781f * s + Z * 1.103f, {.091f, .144f, 2.206f}, tint, StoneTile);
    plank(m, edge + in * .069f + Z * 2.221f, {.188f, 1.816f, .164f}, timber);
    if (a[i].role == Door)
      continue;
    V center = edge + in * 1.01f;
    V top = center + Z * .79f;
    plank(m, top, {.48f, 2.078f, .113f}, timber);
    for (int s : {-1, 1})
      for (int j : {-1, 1})
        plank(m, center + Y * (.891f * s) + X * (j * .193f) + Z * .374f, {.06f, .07f, .747f}, timber);
    for (int j = -2; j <= 2; j++) {
      V plate = top + Y * (j * .407f) + Z * .078f;
      m.stick(plate - Z * .021f, plate + Z * .031f, .163f, .19f, rgb(0xb98549), 14);
      for (int u = 0; u < 11; u++) {
        V q = plate + forward(u * golden) * (.125f * sqrtf(u * .1f)) + Z * (.137f - u * .008f);
        m.oval(q, Z * .054f, .047f,
               rgb(j == 2    ? 0x7f8b3b
                   : j == -1 ? 0xab4521
                   : j       ? 0xdba03f
                             : 0x604430),
               8, 4);
      }
    }
    for (int j = -5; j <= 5; j++) {
      V q = edge + Y * (j * .322f) + in * 1.02f + Z * 2.89f;
      V awning = rgb(j % 3 ? 0xaf5039 : 0xe5c799);
      box(m, q, in * 2.084f - Z * .606f, Y * .323f, Z * .041f, awning, Garment);
      plank(m, q + in * 1.04f - Z * .385f, {.019f, .324f, .196f}, awning * .91f, Garment);
    }
    for (int sign : {-1, 1})
      m.stick(edge + Y * (sign * 1.74f) + Z * 2.324f, edge + Y * (sign * 1.74f) + in * 2.21f + Z * 2.571f,
              .044f, .041f, timber, 8);
  }
}
float film(float x) { return sat((x * (2.43f * x + .03f)) / (x * (2.43f * x + .59f) + .14f)); }
V shade(const Mesh &m, Buffer &v, Buffer &d, int i, int j, V light) {
  int k = i + j * v.c.w;
  int id = v.face[k];
  if (id < 0)
    return mix(V{1.42f, 1.21f, .91f}, V{.31f, .537f, .695f}, smooth(.85f - 1.68f * j / v.c.h));
  auto f = m.f[id];
  auto a = m.v[f.a], b = m.v[f.b], c = m.v[f.c];
  float u = v.wa[k], w = v.wb[k], z = 1 - u - w;
  V p = a.p * z + b.p * u + c.p * w;
  V n = unit(a.n * z + b.n * u + c.n * w);
  if (dot(n, v.c.eye - p) < 0)
    n = -n;
  V col = a.c * z + b.c * u + c.c * w;
  if (f.mat == Flame)
    return col;
  if (f.mat == Soil) {
    float r = p.y / .381f;
    float x = p.x * 1.469f + .418f * floorf(r);
    float gap = min(abs(fract(x) - .5f) * .641f, min(fract(r), 1 - fract(r)) * .39f);
    float fine = noise(62 * p.x, 68 * p.y);
    float cloud = noise(1.41f * p.x, p.y * 1.28f);
    float flag = wave(107 * floorf(r) + 73 * floorf(x + .5f));
    col = col * (.641f + .214f * fine + .133f * cloud + .212f * flag) *
          (.667f + .333f * smooth((gap + fine * .014f) * 49));
  }
  if (f.mat == StoneTile) {
    float hor = p.x + p.y, off = p.z / .321f;
    float w = hor * .96f + .262f * floorf(off);
    float gap = min(abs(fract(off) - .5f) * .326f, min(fract(w), 1 - fract(w)) * .931f);
    col = col *
          (.676f + .107f * noise(28 * hor, 31 * p.z) + .23f * noise(hor, 1.39f * p.z) +
           .124f * noise(hor * 7, p.z * 8)) *
          (.813f + .187f * smooth(69 * gap));
  }
  if (f.mat == Frame)
    col = col * (.79f + .39f * noise(59 * p.x + 11 * p.z, 51 * p.y + 7 * p.z));
  if (f.mat == Garment && a.u >= 0) {
    float phi = (a.u * z + b.u * u + c.u * w) * tau, h = a.v * z + b.v * u + c.v * w;
    if (abs(sinf(phi)) < .092f && h > .59f)
      col = col * .65f;
    if ((h > .039f && h < .052f) || (h > .113f && h < .125f))
      col = col * 1.41f;
    col = col * (.924f + .076f * cosf(phi * 28 + 2 * h));
  }
  float bright = d.light(p), cs = sat(dot(n, light));
  V sky = {.407f, .487f, .618f}, sun = {1.94f, 1.632f, 1.21f};
  if (f.mat == Flesh)
    col = col * V{1.17f, 1.091f, 1.052f};
  V color = col * (sky * (.723f + .241f * n.z + .12f * cs) + sun * (bright * cs));
  color += col * V{.113f, .072f, .048f} * (1 - n.z);
  float dist = sat((v.depth[k] - 10.1f) * .0104f);
  return mix(color, V{.794f, .692f, .52f}, dist);
}
struct View {
  V eye, look, sun;
  float lens;
};
extern "C" void picture(Cache *cache, int n, Person *a, Pose *keys, int nf, int index, int nr,
                        Section *rows, View *view, int width, int height, int aa, uint8_t *out,
                        int *visible, float *sight) {
  omp_set_num_threads(4);
  Mesh m;
  Street road{nr, rows};
  Pose *p = keys + index * n;
  Projection camera(view->eye, view->look, 36 / view->lens, width * aa, height * aa, false);
  vector<Mesh> locals(n);
  vector<int> last;
#pragma omp parallel for schedule(dynamic, 3)
  for (int i = 0; i < n; i++) {
    if (dot(p[i].hip - view->eye, camera.look) < -2)
      continue;
    auto &l = locals[i];
    l.v.reserve(a[i].level > 1 ? 5000 : 2300);
    l.f.reserve(2 * l.v.capacity());
    (*cache)[i].sample(l, a[i], keys + i, n, nf, index);
  }
  int total = 0;
  for (auto &l : locals)
    total += l.v.size();
  m.v.reserve(total + 36000);
  m.f.reserve(total * 2 + 72000);
  for (auto &l : locals) {
    int k = m.v.size();
    m.v.insert(m.v.end(), l.v.begin(), l.v.end());
    for (auto f : l.f)
      m.tri(f.a + k, f.b + k, f.c + k, f.mat);
    last.push_back(m.f.size());
  }
  architecture(m, road, n, a, p, view->look);
  V focus = view->look + camera.look * 2;
  int res = width < 850 ? 1240 : 2050;
  V sun = view->sun;
  Buffer depth(Projection(focus + sun * 39, focus, 33, res, res, true), true), image(camera, false);
#pragma omp parallel sections
  {
#pragma omp section
    depth.draw(m);
#pragma omp section
    image.draw(m);
  }
  for (int k : image.face)
    if (k >= 0 && k < last.back()) {
      visible[upper_bound(last.begin(), last.end(), k) - last.begin()]++;
      if (m.f[k].mat == Flame)
        visible[n]++;
    }
  for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++) {
      int j = (height * aa / 2 + 4 * y) * width * aa + width * aa / 2 + 4 * x;
      int face = image.face[j];
      *sight++ = face < 0 ? 1e5f : (face >= last.back() && m.f[face].mat != Soil ? -1 : 1) * image.depth[j];
    }
#pragma omp parallel for schedule(dynamic, 8)
  for (int y = 0; y < height; y++)
    for (int x = 0; x < width; x++) {
      V color;
      for (int j = 0; j < aa; j++)
        for (int i = 0; i < aa; i++)
          color += shade(m, image, depth, x * aa + i, y * aa + j, sun);
      float dim = 1.f - .361f * sq(float(x) / width - .5f) - .371f * sq(float(y) / height - .5f);
      color = color * (dim * .679f / (aa * aa));
      int k = (y * width + x) * 3;
      for (float v : {color.x, color.y, color.z})
        out[k++] = uint8_t(255 * powf(film(v), 1 / 2.2f) + .5f);
    }
}
