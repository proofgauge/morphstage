# One reference-scale periodic actual weighted gait preview: NO-GO

Tested source `a557c6cd7bff1394207935c4d83fc5fea0330255`, direct exact-source math functions 2/2 (not formal pytest), actual original verified GNM Body v4 pack SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`; same actual default morphed rest, neutral and independent fitted joint-bind runtime `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`. No asset/derived geometry or rendered body output and no production change.

Choice is a **trial inside published reference ranges**, not a copied actual participant cycle: cadence 1.85 steps/s and average speed 1.2 m/s imply step 0.648649 m, stride 1.297297 m, period 1.081081 s. Compare the ten-person healthy young cohort at 1.25 m/s in [van der Zee et al. Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC9669008/) (0.60–0.74 m step length and 1.70–2.07 Hz). Actual default GNM thigh+shank ~.800 m neutral or .861–.863 m fitted; actual hip-joint-to-morphed-floor proxy and ratio recorded below. Do not conflate either proxy with source study floor-to-trochanter anthropometry; no actual measured pelvis/heel/toe motion retarget was available. Current selected roll and nominal foot phase timings are prior isolated experiment parameters, not a measured human trajectory.

Periodic translated material sole anchor lattice (both foot phases), original actual static weighed heel/flat/toe calibration and swing target. Root Z is free per sample within one translated stride, start/end root Z exact, actual pelvis lateral offset ±.028 m and roll ≤4.2 degrees, grid for actual leg attachment height and original measured root-height band. Both actual leg lengths and knee flex range in root candidate selection. For each feasible sampled root, both real weighted source feet evaluated through existing LBS and original posed knee/hip correctives, fixed root during contact correction; actual local rig ROM of hip/knee/ankle checked (not only nominal degree values). Per-frame independent candidate selection **does not constitute a continuous trajectory**; no independently optimized time law/force solution is claimed. Missing geometric roots are failures, not skipped acceptable frames.

| One cycle (131 frames) | Neutral bind | Independent fitted bind |
|---|---:|---:|
| Bounded root grid size | 8514 | 9288 |
| Both-leg geometry failures | 97 | 93 |
| Actual dynamic LBS residual converged frames | 34 | 38 |
| Actual local rig ROM violations (count) | 12 | 13 |
| Actual converged heel/toe phase samples | 0 / 0 | 0 / 0 |
| Adjacent independent root speed max m/s | 5.9305 | 5.6730 |
| Adjacent root roll rate max deg/s | 288.6000 | 240.5000 |
| Root vertical offset min/max in successful samples (m) | 0.018427 / 0.018427 | 0.015093 / 0.015093 |
| Elapsed seconds | 0.820 | 1.193 |

Neutral 97/131 and fitted 93/131 frames fail even bounded simultaneous root/leg geometry (including cycle start). Reachable subset active-source residual and floor pass alone are not acceptance: no solved heel/toe phases, actual right knee yaw ROM and other violations, gross independent frame root speed/angle rates, only roots at old height minimum, no periodic seam complete. Do not infer that normal human reference stride is intrinsically impossible: this finite static-source anchor/roll/timing and old height/rotation model lacks a full reference-retargeted pelvis/ankle/knee dynamics model. The original real gait conditions are not met. No shortening reference-scale steps, hidden pelvis lowering or threshold changes to make it appear to pass. Fit needs actual source contact phase data and joint/contact/COM-informed event-time design, not more repetitions of the same independent root projection.

Reproduce from isolated exact runtime and already verified local pack:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_periodic_gait_math.py -q -s
PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_periodic_gait_preview.py --local-only --bind neutral
```
Fitted mode only on separately verified independent fitted pack/runtime. All production heel/toe/swing/stride/jerk and full actor/body/cloth gates unchanged.

Complete bounded scalar records:
```json
[
  {
    "bind": "neutral",
    "period_s": 1.081081081081081,
    "cadence_steps_per_s": 1.85,
    "mean_speed_mps": 1.2,
    "step_length_m": 0.6486486486486486,
    "stride_m": 1.2972972972972971,
    "body_proxies": {
      "left": {
        "actual_thigh_shank_m": 0.799747614007601,
        "actual_bind_hip_to_morphed_floor_proxy_m": 0.8731492416700348,
        "step_to_joint_chain_ratio": 0.8110666881495487
      },
      "right": {
        "actual_thigh_shank_m": 0.8010449546388339,
        "actual_bind_hip_to_morphed_floor_proxy_m": 0.8736828406108543,
        "step_to_joint_chain_ratio": 0.8097531167162821
      }
    },
    "legacy_root_height_offset_band_m": [
      0.018427252769470215,
      0.05860435962677002
    ],
    "root_grid_size": 8514,
    "frames": 131,
    "geometry_fail_count": 97,
    "geometry_fail_first_s": [
      0,
      0.008316008316008315,
      0.01663201663201663,
      0.024948024948024942,
      0.03326403326403326,
      0.041580041580041575,
      0.049896049896049885,
      0.0582120582120582
    ],
    "actual_dynamic_fail_count": 0,
    "actual_dynamic_first_failures": [],
    "actual_contact_converged_frames": 34,
    "actual_local_rom_violation_count": 12,
    "actual_first_rom_violations": [
      {
        "time_s": 0.31600831600831597,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.458280740458905,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3243243243243243,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.768162853133615,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3326403326403326,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.912576112667678,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3409563409563409,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.888999727716483,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.34927234927234924,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.667110758277454,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.35758835758835755,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.405032079955886,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.8565488565488564,
        "violations": [
          {
            "joint": "left_knee",
            "channel": "yaw",
            "value_deg": 5.2759387320735485,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.8648648648648647,
        "violations": [
          {
            "joint": "left_knee",
            "channel": "yaw",
            "value_deg": 5.620626821744666,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      }
    ],
    "contact_semantic": {
      "left": {
        "toe_count": 0,
        "old_toe_proxy_count": 0,
        "actual_anatomic_toe_count": 0,
        "heel_count": 0,
        "heel_proxy_count": 0,
        "mid_swing_count": 15,
        "floor_min_m": -2.0384788513433394e-8,
        "stance_floor_abs_max_m": 2.0384788513433394e-8,
        "mid_swing_min_m": 0.03590568351745606,
        "max_active_residual_m": 9.797116825027707e-7
      },
      "right": {
        "toe_count": 0,
        "old_toe_proxy_count": 0,
        "actual_anatomic_toe_count": 0,
        "heel_count": 0,
        "heel_proxy_count": 0,
        "mid_swing_count": 15,
        "floor_min_m": -8.270144465083451e-10,
        "stance_floor_abs_max_m": 2.898275851953569e-9,
        "mid_swing_min_m": 0.035906659543514255,
        "max_active_residual_m": 1.935981386314012e-8
      }
    },
    "continuity_diagnostic": {
      "all_frames_actual_solve": false,
      "adjacent_success_pairs": 32,
      "root_z_speed_min_mps": 0,
      "root_z_speed_max_mps": 5.930468765207848,
      "root_roll_rate_max_deg_s": 288.6,
      "root_y_rate_max_mps": 0
    },
    "root_y_observed_min_m": 0.018427252769470215,
    "root_y_observed_max_m": 0.018427252769470215,
    "seconds": 0.8202685889991699,
    "limits": "one nominal periodic reference, root grid independently sampled, both true weighted feet/ROM only. No continuity optimization/contact force, no whole body/cloth/gait acceptance."
  },
  {
    "bind": "fitted",
    "period_s": 1.081081081081081,
    "cadence_steps_per_s": 1.85,
    "mean_speed_mps": 1.2,
    "step_length_m": 0.6486486486486486,
    "stride_m": 1.2972972972972971,
    "body_proxies": {
      "left": {
        "actual_thigh_shank_m": 0.8612328769472706,
        "actual_bind_hip_to_morphed_floor_proxy_m": 0.9342762486776337,
        "step_to_joint_chain_ratio": 0.7531628970643238
      },
      "right": {
        "actual_thigh_shank_m": 0.8627194522930572,
        "actual_bind_hip_to_morphed_floor_proxy_m": 0.9347858865512535,
        "step_to_joint_chain_ratio": 0.7518651015977197
      }
    },
    "legacy_root_height_offset_band_m": [
      0.015093207359313965,
      0.05971860885620117
    ],
    "root_grid_size": 9288,
    "frames": 131,
    "geometry_fail_count": 93,
    "geometry_fail_first_s": [
      0,
      0.008316008316008315,
      0.01663201663201663,
      0.024948024948024942,
      0.03326403326403326,
      0.041580041580041575,
      0.049896049896049885,
      0.0582120582120582
    ],
    "actual_dynamic_fail_count": 0,
    "actual_dynamic_first_failures": [],
    "actual_contact_converged_frames": 38,
    "actual_local_rom_violation_count": 13,
    "actual_first_rom_violations": [
      {
        "time_s": 0.31600831600831597,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.051510631678867,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3243243243243243,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.442486470102955,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3326403326403326,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.6668139701535765,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.3409563409563409,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.742910156817183,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.34927234927234924,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.667103129134464,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.35758835758835755,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.5898690723193,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.36590436590436587,
        "violations": [
          {
            "joint": "right_knee",
            "channel": "yaw",
            "value_deg": -5.329745014247655,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      },
      {
        "time_s": 0.8648648648648647,
        "violations": [
          {
            "joint": "left_knee",
            "channel": "yaw",
            "value_deg": 5.306150794636648,
            "limits_deg": [
              -5,
              5
            ]
          }
        ]
      }
    ],
    "contact_semantic": {
      "left": {
        "toe_count": 0,
        "old_toe_proxy_count": 0,
        "actual_anatomic_toe_count": 0,
        "heel_count": 0,
        "heel_proxy_count": 0,
        "mid_swing_count": 15,
        "floor_min_m": -2.0384788513433394e-8,
        "stance_floor_abs_max_m": 2.0384788513433394e-8,
        "mid_swing_min_m": 0.03590570586919785,
        "max_active_residual_m": 9.573599407119993e-7
      },
      "right": {
        "toe_count": 0,
        "old_toe_proxy_count": 0,
        "actual_anatomic_toe_count": 0,
        "heel_count": 0,
        "heel_proxy_count": 0,
        "mid_swing_count": 15,
        "floor_min_m": -8.270144465083451e-10,
        "stance_floor_abs_max_m": 2.898275851953569e-9,
        "mid_swing_min_m": 0.03590665209293366,
        "max_active_residual_m": 1.6241910887823396e-8
      }
    },
    "continuity_diagnostic": {
      "all_frames_actual_solve": false,
      "adjacent_success_pairs": 36,
      "root_z_speed_min_mps": 0,
      "root_z_speed_max_mps": 5.673005244282791,
      "root_roll_rate_max_deg_s": 240.5,
      "root_y_rate_max_mps": 0
    },
    "root_y_observed_min_m": 0.015093207359313965,
    "root_y_observed_max_m": 0.015093207359313965,
    "seconds": 1.1926030009999522,
    "limits": "one nominal periodic reference, root grid independently sampled, both true weighted feet/ROM only. No continuity optimization/contact force, no whole body/cloth/gait acceptance."
  }
]
```
