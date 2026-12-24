# Pure route/world-footfall reproducibility evidence

Tested exact source `154fd692cfe32d609b0a2480d219ea56c0749bf7`. Parent observed formal local **pytest 13/13**, **Studio Vitest 13/13**, **full Studio TypeScript typecheck exit 0**; no new dependency. Standard WebCrypto parity digest in TS, no Node-specific type dependency. These are tests of a pure planned event contract, not actual human motion.

Six common event records plus 101 evenly spaced absolute-time samples (canonical sorted primitive representation quantized at 1e-7 units) have matching SHA-256 in both runtimes:

| Fixture | Events | SHA-256 |
|---|---:|---|
| straight | 8 | `d2e55d001b404693e276e6ae833cde07249bb08ea80f80d40c340f7f50924c1c` |
| stop/restart | 8 | `95a7c55a8c9fa7d8a629dc49723af2ca8abc0f50edd789a79d2ce42037672540` |
| sharp stationary turn | 12 | `6341f73b667d747359f02ad473beec1c8971d96d7482f6bf04e287071680561c` |
| rounded | 9 | `5921cc30e9f7860b2c1881ea4180b18a2349d4bfc4dc7769c57e2640245b576f` |
| U-turn | 16 | `5341b188ad2964e22129f9600c08c13d0320bcf2f0dc784cfebbc8bd3120f422` |
| ordered self-crossing | 28 | `21ce454a694c69a1777a2ebd5c101f1836163c8eb4b1f3e3981ea330b4e328f2` |

Five explicit infeasible/unsupported route refusals, invalid settings, and subnormal numerical count/swing/pivot safeguards passed. Exact common world reference stance/yaw, explicit time-based stationary pivot, support/DS, ordering, bounds and repeat/backward/24/30/60 common-time checks only. Run flight expressly unsupported. No actual foot swept mesh, articulated stance, natural pelvis, body collision, cloth, wind or gait approval. In particular separately measured actual GNM bridge was HOLD for reach and root height (not a failure of this pure mathematical contract), and actual fixed-station/roll timing remains unresolved; these must not be merged into an assertion that an actor can already walk naturally.
