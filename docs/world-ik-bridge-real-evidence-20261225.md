# Actual weighted world-contact bridge: NO-GO

Tested source `517e84b23603555c6716778b7b099a0592b9fc82` (exact route/footfall/analytic helper sources), independent read-only local source/fixture harness. Synthetic test functions 3/3 passed (not a formal pytest run). This actual diagnostic used the original verified official GNM Body v4 pack, SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, 37105 vertices, independently prepared joint-aware local runtime `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`. The same actual default morphed rest and identical straight route/8 planned movement steps were used with original neutral bind and separately the actual fitted joint bind. The fitted pack/runtime remains unadopted. No raw asset/derived geometry was saved or uploaded.

| Metric | Original neutral bind use | Independent fitted bind use |
|---|---:|---:|
| Sample count | 292 | 292 |
| Unreachable/nonconverged frames | 18 | 10 |
| Worst active target residual in successful frames (m) | 8.9626e-8 | 2.2194e-7 |
| Root Y range (m) | 0.653628 | 0.791116 |
| Left fixed patch max XZ target error (m) | 3.97715e-7 | 1.17484e-2 |
| Left same-anchor fixed patch speed (m/s) | 0.000000 | 0.704902 |
| Right same-anchor fixed patch speed (m/s) | 0.000000 | 0.000000 |
| Left/right actual foot source count | 1431/1431 | 1431/1431 |
| Left/right fixed sole patch count | 548/579 | 548/579 |
| Elapsed seconds | 1.622 | 0.829 |

Both fail actual full timeline reach. Root excursion 0.65–0.79 m is manifestly inappropriate for ordinary walking; reaching the target by lowering the pelvis is not a successful solution. Fitted left fixed-source patch speed exceeds the unchanged .30 m/s actual contact limit despite successful individual contact residuals; do not equate one lowest point with motionless sole contact. No heel/toe roll, natural pelvis, actual whole-body, garment or commercial gait pass.

Root cause hypotheses to verify next: current pure route touchdown sole station equals root station, rather than forward reach of sole; equal step spacing and late lift under terminal deceleration overburden the actual stance leg. Pure footfall reference planner remains independently valid but not morphology-aware. A next candidate must plan station/step timing within actual restored sole/ankle/hip reach and a separately bounded plausible root-height envelope, not translate planted anchors, move the body off route or choose arbitrary large crouch. Existing thresholds stand.

Complete bounded scalar output for reproducibility:
```json
[
  {
    "profile": "default",
    "bind": "neutral",
    "route": "straight",
    "duration_s": 4.533333333333334,
    "samples": 292,
    "failed_frames": 18,
    "first_errors": [
      {
        "time_s": 3.7333333333333334,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.75,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.7666666666666666,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.783333333333333,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.816666666666667,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8333333333333335,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.85,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8666666666666667,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8833333333333333,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.9,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.9166666666666665,
        "error": "Unreachable world contact: horizontal leg reach"
      }
    ],
    "actual_foot_source_counts": {
      "left": 1431,
      "right": 1431
    },
    "actual_fixed_patch_counts": {
      "left": 548,
      "right": 579
    },
    "actual_leg_lengths_m": {
      "left": [
        0.40990165824208474,
        0.3898459557655162
      ],
      "right": [
        0.41116308807949076,
        0.38988186655934315
      ]
    },
    "max_iterations": 0,
    "max_active_residual_m": 8.96258252559686e-8,
    "root_y_min_m": -0.6686280579887083,
    "root_y_max_m": -0.015,
    "root_y_range_m": 0.6536280579887083,
    "metrics": {
      "left": {
        "stance_count": 167,
        "swing_count": 107,
        "mid_swing_count": 36,
        "floor_min_m": 1.9669532773380904e-9,
        "stance_floor_abs_max_m": 1.9669532773380904e-9,
        "stance_patch_xz_max_m": 3.977154960018611e-7,
        "stance_patch_speed_max_mps": 0,
        "mid_swing_floor_min_m": 0.03464745926856995,
        "same_anchor_pairs": 149,
        "knee_flex_max_deg": 134.47434179170642
      },
      "right": {
        "stance_count": 181,
        "swing_count": 93,
        "mid_swing_count": 36,
        "floor_min_m": 1.9669532773380904e-9,
        "stance_floor_abs_max_m": 1.9669532773380904e-9,
        "stance_patch_xz_max_m": 4.173867580780846e-7,
        "stance_patch_speed_max_mps": 0,
        "mid_swing_floor_min_m": 0.03464745926856995,
        "same_anchor_pairs": 165,
        "knee_flex_max_deg": 129.89927833490395
      }
    },
    "conditional_flat_bridge_gates": {
      "all_frames_reachable_and_converged": false,
      "left_sample_support": true,
      "left_floor": true,
      "left_fixed_patch": true,
      "left_mid_swing": true,
      "right_sample_support": true,
      "right_floor": true,
      "right_fixed_patch": true,
      "right_mid_swing": true
    },
    "conditional_flat_bridge_pass": false,
    "seconds": 1.6215648389998023,
    "limits": "only actual weighted foot-source contact, no heel/toe roll, natural pelvis, upper body, collision, cloth or gait acceptance"
  },
  {
    "profile": "default",
    "bind": "fitted",
    "route": "straight",
    "duration_s": 4.533333333333334,
    "samples": 292,
    "failed_frames": 10,
    "first_errors": [
      {
        "time_s": 3.816666666666667,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8333333333333335,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.85,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8666666666666667,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.8833333333333333,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.9,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.9166666666666665,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.933333333333333,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.95,
        "error": "Unreachable world contact: horizontal leg reach"
      },
      {
        "time_s": 3.966666666666667,
        "error": "Unreachable world contact: horizontal leg reach"
      }
    ],
    "actual_foot_source_counts": {
      "left": 1431,
      "right": 1431
    },
    "actual_fixed_patch_counts": {
      "left": 548,
      "right": 579
    },
    "actual_leg_lengths_m": {
      "left": [
        0.4713869138042554,
        0.3898459631430151
      ],
      "right": [
        0.47283758573371415,
        0.38988186655934315
      ]
    },
    "max_iterations": 6,
    "max_active_residual_m": 2.2194458825479623e-7,
    "root_y_min_m": -0.8061164724677796,
    "root_y_max_m": -0.015,
    "root_y_range_m": 0.7911164724677796,
    "metrics": {
      "left": {
        "stance_count": 175,
        "swing_count": 107,
        "mid_swing_count": 36,
        "floor_min_m": -7.998943328882402e-8,
        "stance_floor_abs_max_m": 7.998943328882402e-8,
        "stance_patch_xz_max_m": 0.01174840958905902,
        "stance_patch_speed_max_mps": 0.7049021095271959,
        "mid_swing_floor_min_m": 0.03464745181798935,
        "same_anchor_pairs": 157,
        "knee_flex_max_deg": 131.8567497510482
      },
      "right": {
        "stance_count": 184,
        "swing_count": 98,
        "mid_swing_count": 36,
        "floor_min_m": 1.9669532773380904e-9,
        "stance_floor_abs_max_m": 1.9669532773380904e-9,
        "stance_patch_xz_max_m": 6.110910615438475e-7,
        "stance_patch_speed_max_mps": 0,
        "mid_swing_floor_min_m": 0.03464745926856995,
        "same_anchor_pairs": 168,
        "knee_flex_max_deg": 116.10400498234841
      }
    },
    "conditional_flat_bridge_gates": {
      "all_frames_reachable_and_converged": false,
      "left_sample_support": true,
      "left_floor": true,
      "left_fixed_patch": false,
      "left_mid_swing": true,
      "right_sample_support": true,
      "right_floor": true,
      "right_fixed_patch": true,
      "right_mid_swing": true
    },
    "conditional_flat_bridge_pass": false,
    "seconds": 0.8287091610000061,
    "limits": "only actual weighted foot-source contact, no heel/toe roll, natural pelvis, upper body, collision, cloth or gait acceptance"
  }
]
```
