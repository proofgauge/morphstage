/** Authored textile colors use the scene schema's hexColor, not CSS color syntax. */
const FIELDS = ['primary', 'secondary', 'trim', 'accessory_color', 'gem_color', 'leather_color'] as const;

export function assertWardrobeHex(value: unknown, path: string): asserts value is string {
  if (typeof value !== 'string' || !/^#(?:[a-fA-F0-9]{3}|[a-fA-F0-9]{6})$/.test(value)) {
    throw new Error(`${path} must be #RGB or #RRGGBB`);
  }
}

export function checkWardrobeColors(actor: { outfit_color?: unknown; wardrobe?: unknown }, path: string) {
  if (actor.outfit_color !== undefined) assertWardrobeHex(actor.outfit_color, path + '.outfit_color');
  const values = actor.wardrobe;
  if (values === undefined) return;
  if (!values || typeof values !== 'object' || Array.isArray(values)) throw new Error(path + '.wardrobe must be an object');
  for (const key of FIELDS) {
    if (Object.hasOwn(values, key)) assertWardrobeHex((values as Record<string, unknown>)[key], path + '.wardrobe.' + key);
  }
}
