# Studio import fidelity

The scene v1 schema is shared by Studio and the Blender renderer. Importing a valid scene and exporting it from Studio should not silently lose schema-supported information merely because a particular field has no editor control. Primary character IDs/placements and authored pose-key data are preserved by the Studio document parser. This is an import/export fidelity change; it does not claim that the Studio currently renders all keyed poses or placement behavior exactly as Blender does.

Studio checks core numeric camera, animation and render settings against the existing v1 bounds and requires finite authored camera-key and morph-key times. Missing/defaultable fields retain their previous defaults. It rejects non-finite numbers (including JSON numerical overflow) and out-of-range core settings rather than constructing an invalid preview. This targeted boundary check is not a replacement for full JSON Schema validation and does not validate external media.

The regression tests use ordinary scenes and synthetic keys; they do not need or simulate the authentic GNM mesh. Full visual and cross-renderer parity still requires the real assets and renders.
