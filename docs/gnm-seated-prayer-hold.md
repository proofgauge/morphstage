# Seated prayer quality hold: crash fix is not a natural gesture

At 2026-12-25 JST, the chair-height seated gesture `pray_gassho_sit` was
repaired on an isolated branch (`d183793a`). This reuses its existing five
standing-prayer joints, seated pose, and preserves neck/posture. This is
not a formally correct seiza pose; the model has 86° hip flex and 88° knees.

Primary reference (observed 25 December 2026):
- Columbia's [JAANUS gasshō record](https://projects.mcah.columbia.edu/jaanus/node/4482)
  describes a chest-level hand gesture with extended fingers and the palms
  together, and distinguishes particular forms of hand clasp.
- The official [Sōtō Zen practice guide, PDF page 44](https://sotozen.com/eng/library/leaflet/sotozen/pdf/soto_zen.pdf#page=44)
  contains the actual front photograph reviewed here. The particular formal
  gasshō in that image has fingertips pointing upward near nose level,
  palms joined, arms away from the chest and elbows extended laterally.
  This is a different, explicitly documented form from a lower chest-level
  gesture. The image itself is not included or copied.

Actual GNM Body 4.0 (clothed chair-height preset, four sampled phases)
produced **818.47 mm** minimum hand-vertex separation, palm landmark
separation **914.42 mm**, wrist separation **852.50 mm**. Lower mesh lowest
Y varied from -11.4 to -16.9 mm. The repaired clip runs, but the hands do not
meet, and the floor criterion is not yet met. The nearest-vertex measure
is not a certified triangle contact result.

A bounded static geometry feasibility experiment assumed a Z-aligned elbow
flexion hinge while fitting shoulder, elbow, and wrist controls. It did not
achieve the intended palm frame even in that approximation: shoulder and wrist
bounds and 170° arm flex saturated, with 128–138 mm elbow-target errors and
roughly 55° palm-across-axis errors. The direct production evaluation of those
trial controls still separated the hands by 235.7–583.3 mm (four identities)
and put wrist bending around 66°. A further diagnosis explained the mismatch:
the legacy semantic elbow flex channel is actually multiplied by zero. The
official GNM Body local elbow frame must first be respected and then the
entire anatomy, garment, hand contact and foot support reevaluated.

**HOLD.** Do not ship these trial angles, do not represent the crash repair as
natural prayer, and do not use the hypothetical hinge to justify a pass.
Elbow-only axis mapping has its own independent candidate; wrist, shoulder
and fingers and seated support are future concerns.
