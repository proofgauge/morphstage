void face(V root, float extent, bool baby = false) {
  float turn = baby ? -.4f + p.head * .4f : p.torso + p.head, tilt = baby ? -.1f : .038f * p.gesture,
        bow = baby ? .02f : p.bow;
  auto local = [&](float x, float y, float z) {
    float u = cosf(tilt) * x + sinf(tilt) * z, v = -sinf(tilt) * x + cosf(tilt) * z;
    return root + rotate({u, y * cosf(bow) + v * sinf(bow), -y * sinf(bow) + v * cosf(bow)}, turn) * extent;
  };
  auto skinColor = a.skin * (baby ? 1.24f : 1.f);
  float beard = baby || !a.beard ? 0
                : a.beard == 1   ? .021f
                : a.beard == 3   ? .097f
                : a.beard == 4   ? .065f
                                 : .047f;
  float hair = baby ? 0 : a.hair;
  bool veil = !baby && a.veil;
  float sideburn = a.line * .001f;
  float jaw = .077f * a.chin;
  float breadth = .080f * a.width;
  int n = resolution(30, 16, 10), h = resolution(22, 12, 6);
  auto surface = [&](float phi, float t) {
    float x = sinf(phi), y = cosf(phi), s = t * 2 - 1;
    float k = powf(max(.0001f, 1 - s * s), .413f);
    float lower = smooth((.46f - t) * 3.42f);
    float wide = mix(breadth, jaw * .85f, lower) * k;
    float cheek = expf(-sq((t - .416f) * 11)) * expf(-sq((abs(x) - .574f) * 4.3f));
    float lid = expf(-sq((t - .524f) * 17)) * expf(-sq((abs(x) - .389f) * 7));
    float brow = expf(-sq((t - .602f) * 18)) * expf(-sq((abs(x) - .452f) * 4.4f));
    float chin = expf(-sq((t - .141f) * 8)) * expf(-sq(x * 1.87f));
    float top = .546f + sideburn * 4.49f - .38f * (1 - y) + .018f * cosf(5 * phi + a.phase);
    if (hair == 2 || hair == 5)
      top += .058f;
    if ((hair == 3 || hair == 5) && role != Child)
      top += .72f * smooth((t - .611f) * 4.3f);
    if (hair == 3 && role != Child)
      top += .127f;
    if (veil)
      top = .693f - .413f * (1 - y);
    float mop = smooth((t - top) * 34);
    float lengths = hair == 7 ? .089f : hair == 1 ? .037f : .018f;
    float locks = .006f * cosf(19 * phi + 3 * t) + .003f * sinf(37 * phi - 7 * t);
    float coat = mop *
                 ((veil                     ? .021f
                   : hair == 0 || hair == 4 ? .015f
                                            : .008f) +
                  locks) *
                 smooth((1 - t) * 32);
    float mask = smooth((.23f + .204f * powf(abs(x), 2.f) - t) * 31) * smooth((y - .08f) * 6);
    if (!beard)
      mask = 0;
    float under = mask * beard * (.68f + .28f * cosf(phi) + .07f * sinf(phi * 21));
    float z = .228f * t - .007f + mop * .007f - under * lower;
    z -= mop * (veil ? .118f : lengths) * smooth((.21f - y) * 3.4f) * smooth((.52f - t) * 3);
    V col = mix(skinColor, a.whiskers, mask);
    col = mix(col, veil ? a.mantle : a.hairColor, mop);
    col = col * (.87f - .32f * lid + .112f * cheek + .081f * brow + .21f * t +
                 (.105f * mop + .093f * mask) * cosf(phi * 27 + 3 * t));
    float skull = mix(.104f, .09f, lower);
    float depth =
        (skull * k + .009f * cheek - .009f * lid + .005f * brow + .024f * chin) * y - .012f + .009f * lower;
    return Vertex{
        local(x * (wide + coat + under * .205f), depth + y * (coat + under * .363f), z), {}, col, 0};
  };
  skin(m, n, h, Flesh, [&](int i, int j) { return surface(tau * i / n, float(j) / h); });

  if (!detail)
    return;
  for (int side : {-1, 1}) {
    V ear = local(side * breadth, -.013f, .094f);
    m.oval(ear, unit(local(0, 0, 1) - root) * (.031f * extent), .0141f * extent, skinColor * .81f, 8, 5,
           Flesh);
    float cx = side * .0312f * a.gap;
    V left = local(cx - .0145f, .086f, .109f), right = local(cx + .0145f, .086f, .109f);
    m.stick(left, right, .004f * extent, .0037f * extent, rgb(0x41271c), 6, Flesh);
    if (detail == 2) {
      V o = local(cx, .0894f, .110f);
      m.oval(o, (right - left) * .401f, extent * .0038f * (1 - p.blink), rgb(0x93765c), 7, 4, Gaze);
      m.oval(local(cx + .014f * p.head * .33f, .0925f, .110f),
             unit(local(0, 0, 1) - root) * (extent * .0043f * (1.01f - p.blink)),
             extent * (.0043f - .0037f * p.blink), rgb(0x412a1e), 6, 4, Gaze);
    }
    m.tube({local(cx - .017f * side, .092f, .124f), local(cx, .092f, .127f + .003f * p.voice),
            local(cx + .018f * side, .079f, .121f)},
           .0049f * extent, .002f * extent, a.hairColor * .68f, 6, 0, 0, Hair);
  }
  m.tube({local(0, .079f, .132f), local(0, .106f, .084f), local(0, .093f, .076f)}, .008f * extent,
         .013f * extent, skinColor, 9, 0, 0, Flesh);
  m.oval(local(0, .108f, .082f), unit(local(1, 0, 0) - root) * (.014f * extent), .009f * a.bridge * extent,
         skinColor, 8, 4, Flesh);
  m.oval(local(0, .094f + .11f * beard, .054f), unit(local(1, 0, 0) - root) * (.021f * extent),
         (.0026f + .003f * p.voice * .5f) * extent, rgb(0x652f22), 9, 4, Flesh);
  if (beard && detail) {
    int k = detail == 2 ? 14 : 8;
    for (int j = 0; j < k; j++) {
      float a0 = -.925f + 1.85f * j / (k - 1),
            len = (.019f + beard * (.66f + .29f * wave(9 * a0 + a.phase)));
      V start = local(.062f * sinf(a0), .095f * cosf(a0), .036f + .013f * abs(a0));
      V end = local(.054f * sinf(a0), .082f * cosf(a0) + .13f * beard, .027f - len * (1 - .36f * abs(a0)));
      m.tube({start, mix(start, end, .51f) + forward(turn) * .005f, end}, .011f * extent, .003f * extent,
             a.whiskers * (.72f + .32f * wave(a.phase + j * 3.8f)), 5, .059f, 0, Hair);
    }
  }
  if ((hair == 4 || hair == 0) && !veil && detail == 2 && role != Child) {
    for (int j = 0; j < 86; j++) {
      float phi = golden * j, u = .72f + .232f * wave(1.37f * j);
      V start = surface(phi, u).p;
      m.oval(start, Z * .0077f * extent, .010f * extent, a.hairColor * (.64f + .24f * wave(phi)), 6, 4,
             Hair);
    }
  }
}
