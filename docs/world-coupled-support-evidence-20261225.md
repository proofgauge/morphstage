# Coupled fixed-station/roll/height diagnostic: four actual NO-GO cases

Tested exact source `83ab9a03b108c81b4e1ced598de640d1dd020e53`, direct read-only saved-source math functions 2/2 (not formal pytest), actual official GNM Body v4 prepared pack SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, same actual morphed default rest, neutral and independent fitted bind runtime `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`. No raw geometry or asset output. Same measured old pelvis height bands, unchanged 2 mm extension reserve, old foot-region proxy retained and actual toe semantics measured independently. Standing or running not claimed.

Bounded straight 4 m route, original authored 1.2 m/s and explicit different authored 0.9 m/s (same acceleration/deceleration); preserve actual morphology-scaled contact clocks and static weighted foot roll. First intersect sampled-angle allowable station *sets* across each stance (not convex hull across disjoint gaps). Candidate stations spaced at most 5 mm in allowed components including exact endpoints and original lead. 85 pelvis roll angles at 0.1 degree spacing, old amplitude 4.2 degrees. Actual pelvis-to-leg attachments are rotated around fixed pelvis center. Coupled sampled state tracks both fixed contact station identities through swing/stance, two-leg full height interval and roll angle. Continuous C2 interpolation is bounded by declared maximum angular rate (2π·4.2/1.08) degrees/s, and maximum vertical rate (2π·(measured height range)/1.08) m/s (experimental smooth-rate scales, not physiologic norms); the exact legacy height band is unchanged. Both swing reach and double-support span remain original plan limits. State uses interval union across predecessor paths, not filling gaps. No old contact or pose acceptance threshold changed. Finite grids/timing and bounded resources mean failure is for **this** search, not a universal impossibility theorem.

| Bind | Authored speed m/s | Steps | Sample count | Stances with no optimistic sampled-angle common station | Max station candidates | Coupled result | Seconds |
|---|---:|---:|---:|---:|---:|---|---:|
| neutral | 1.2 | 17 | 595 | 3 | 39 | optimistic any-roll common station impossible before coupled search | 0.917 |
| neutral | 0.9 | 17 | 693 | 3 | 39 | optimistic any-roll common station impossible before coupled search | 0.755 |
| fitted | 1.2 | 15 | 588 | 0 | 54 | no coupled angle/station/height path at 1.208333s | 61.808 |
| fitted | 0.9 | 15 | 686 | 0 | 54 | no coupled angle/station/height path at 1.075000s | 66.123 |

Fitted 1.2 m/s enumerated 2,518,352 transitions and maximum 14,819 states before no reachable sampled state at 1.208333 s; explicit 0.9 m/s enumerated 2,180,585 transitions and maximum 13,302 states before no state at 1.075 s. Neither was exhausted by declared transition/state/history budgets. Neutral had three empty common stance station sets at both speeds already in the optimistic individually sampled-angle union (without coupled angle/height velocity). Slowing only the route in this finite existing roll/step schedule is not sufficient. Neither speed is an accepted actor movement.

## Independent anatomical contact evidence

All sampled positive-toe-roll commands are true lowest distal toe-base skin (weight ≥ .5 and actual rest distal to toe-base plane), despite the historical far-front percentile proxy often missing that source:

| Bind/speed | Left actual toe / commanded, old fore count | Right actual toe / commanded, old fore count |
|---|---|---|
| neutral/1.2 | 104/104, old 49 | 109/109, old 0 |
| neutral/0.9 | 122/122, old 56 | 125/125, old 0 |
| fitted/1.2 | 100/100, old 43 | 101/101, old 0 |
| fitted/0.9 | 118/118, old 51 | 122/122, old 0 |

This is calibrated actual weighted source orientation only, not dynamic toe contact force/patch continuity; existing legacy heel/toe/swing/stride/jerk tests remain and are not replaced. World root height band, continuous angle rate and all previous contact/geometry thresholds unchanged. No sampled witness was found, no actual full body/cloth/gait rendering, run flight or production integration was attempted. Next improvement requires jointly authored support/roll/step/cadence or more complete actual dynamic pelvis/foot/leg geometry, not lowering the old band or allowing slide.

Reproduce with already prepared verified local asset:
```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_world_coupled_support_math.py -q -s
PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_world_coupled_support.py --local-only --bind neutral --speed-mps 1.2
```
Fitted mode requires independently verified fitted pack/runtime. Alternative --speed-mps .9 is a different explicit route input.

Complete bounded scalar output:
```json
[
  {
    "bind": "neutral",
    "authored_speed_mps": 1.2,
    "seconds": 0.9168646569996781,
    "route_duration_s": 4.533333333333334,
    "samples": 595,
    "steps": 17,
    "nominal_step_m": 0.2399242842022803,
    "unchanged_legacy_root_offset_band_m": [
      0.018427252769470215,
      0.05860435962677002
    ],
    "roll_amplitude_deg": 4.2,
    "roll_rate_limit_deg_s": 24.43460952792061,
    "angle_grid_deg": 0.09999999999999964,
    "station_grid_m": 0.005,
    "old_proxy_and_actual_toe_semantic": {
      "left": {
        "toe_command_samples": 104,
        "old_fore_proxy_count": 49,
        "actual_toe_distal_weight_count": 104
      },
      "right": {
        "toe_command_samples": 109,
        "old_fore_proxy_count": 0,
        "actual_toe_distal_weight_count": 109
      }
    },
    "interval_candidate_reports": {
      "left": [
        {
          "start_s": 0,
          "end_s": 0.17149858514250882,
          "samples": 22,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.03685269848176438,
              0.2174007227598601
            ]
          ],
          "bounded_station_candidates": 39
        },
        {
          "start_s": 0.6859943405700353,
          "end_s": 1.0246511380020014,
          "samples": 45,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.46202771187173775,
              0.48837809303198315
            ]
          ],
          "bounded_station_candidates": 8
        },
        {
          "start_s": 1.1881770515720094,
          "end_s": 1.4333333333333333,
          "samples": 34,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.9471765206953373,
              0.9675779492031171
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 1.5803921568627453,
          "end_s": 1.825490196078431,
          "samples": 35,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.417733007668554,
              1.4381658941956168
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 1.9725490196078428,
          "end_s": 2.2176470588235295,
          "samples": 35,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.8882033274999324,
              1.9084173981031354
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 2.3647058823529408,
          "end_s": 2.609803921568627,
          "samples": 35,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.35860897655461,
              2.3787132352611993
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 2.756862745098039,
          "end_s": 3.0019607843137255,
          "samples": 35,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.828953346893759,
              2.8490551743076638
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 3.1490196078431367,
          "end_s": 3.3996649196179933,
          "samples": 35,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.3045974568155154,
              3.320142122541103
            ]
          ],
          "bounded_station_candidates": 5
        },
        {
          "start_s": 3.563190833188002,
          "end_s": 4.018837577905807,
          "samples": 60,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        },
        {
          "start_s": 4.533333333333334,
          "end_s": 4.533333333333334,
          "samples": 1,
          "individual_angle_free_empty_samples": 1,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        }
      ],
      "right": [
        {
          "start_s": 0,
          "end_s": 0.7570313804638594,
          "samples": 95,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.17177099712690397,
              0.22747134836885585
            ]
          ],
          "bounded_station_candidates": 13
        },
        {
          "start_s": 0.9701425001453319,
          "end_s": 1.237211220051556,
          "samples": 37,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.6971602638547967,
              0.7363093664946828
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 1.384313725490196,
          "end_s": 1.6294117647058823,
          "samples": 33,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.1727085526168064,
              1.21024147920775
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 1.776470588235294,
          "end_s": 2.0215686274509803,
          "samples": 34,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.643777956600368,
              1.6807972731641594
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 2.1686274509803924,
          "end_s": 2.413725490196078,
          "samples": 34,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.1147740098518253,
              2.1513938036552847
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 2.56078431372549,
          "end_s": 2.8058823529411763,
          "samples": 34,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.5856967030665046,
              2.622029813961213
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 2.9529411764705884,
          "end_s": 3.1980537763226833,
          "samples": 34,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.056564162939011,
              3.0927062007360373
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 3.345156281761324,
          "end_s": 3.6342278730818256,
          "samples": 40,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.5406233215530203,
              3.568973361152207
            ]
          ],
          "bounded_station_candidates": 7
        },
        {
          "start_s": 3.847338992763298,
          "end_s": 4.533333333333334,
          "samples": 87,
          "individual_angle_free_empty_samples": 27,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        }
      ]
    },
    "zero_candidate_intervals": 3,
    "max_candidates_per_interval": 39,
    "result": {
      "status": "optimistic any-roll common station impossible before coupled search"
    },
    "limits": "bounded sampled static roll source and true two-leg reach only; no dynamic swing/heel/toe/foot patch/contact run/whole actor/gait acceptance"
  },
  {
    "bind": "neutral",
    "authored_speed_mps": 0.9,
    "seconds": 0.754730340999231,
    "route_duration_s": 5.344444444444444,
    "samples": 693,
    "steps": 17,
    "nominal_step_m": 0.2399242842022803,
    "unchanged_legacy_root_offset_band_m": [
      0.018427252769470215,
      0.05860435962677002
    ],
    "roll_amplitude_deg": 4.2,
    "roll_rate_limit_deg_s": 24.43460952792061,
    "angle_grid_deg": 0.09999999999999964,
    "station_grid_m": 0.005,
    "old_proxy_and_actual_toe_semantic": {
      "left": {
        "toe_command_samples": 122,
        "old_fore_proxy_count": 56,
        "actual_toe_distal_weight_count": 122
      },
      "right": {
        "toe_command_samples": 125,
        "old_fore_proxy_count": 0,
        "actual_toe_distal_weight_count": 125
      }
    },
    "interval_candidate_reports": {
      "left": [
        {
          "start_s": 0,
          "end_s": 0.17149858514250882,
          "samples": 22,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.03685269848176438,
              0.2174007227598601
            ]
          ],
          "bounded_station_candidates": 39
        },
        {
          "start_s": 0.6859943405700353,
          "end_s": 1.038235294117647,
          "samples": 47,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.4702718442729931,
              0.4896804721539767
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 1.2343137254901961,
          "end_s": 1.5611111111111111,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.9466030203206648,
              0.9665659019863303
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 1.75718954248366,
          "end_s": 2.083986928104575,
          "samples": 45,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.4168034584672753,
              1.436789665528455
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 2.280065359477124,
          "end_s": 2.606862745098039,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.8882033274999326,
              1.9074983474535017
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 2.802941176470588,
          "end_s": 3.129738562091503,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.358923675100269,
              2.3787132352611993
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 3.325816993464052,
          "end_s": 3.652614379084967,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.828878944637595,
              2.848874710167878
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 3.848692810457515,
          "end_s": 4.17549019607843,
          "samples": 45,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.2992402352740835,
              3.319134117626957
            ]
          ],
          "bounded_station_candidates": 6
        },
        {
          "start_s": 4.37156862745098,
          "end_s": 4.829948689016917,
          "samples": 60,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        },
        {
          "start_s": 5.344444444444444,
          "end_s": 5.344444444444444,
          "samples": 1,
          "individual_angle_free_empty_samples": 1,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        }
      ],
      "right": [
        {
          "start_s": 0,
          "end_s": 0.7577147096758925,
          "samples": 95,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.1720559417088628,
              0.22747134836885585
            ]
          ],
          "bounded_station_candidates": 13
        },
        {
          "start_s": 0.9728758169934639,
          "end_s": 1.2996732026143791,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.7032988093659467,
              0.7397273973911137
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 1.4957516339869281,
          "end_s": 1.822549019607843,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.1744932806600938,
              1.2108509773560658
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 2.018627450980392,
          "end_s": 2.345424836601307,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.645006928074871,
              1.6810965614913342
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 2.541503267973856,
          "end_s": 2.868300653594771,
          "samples": 45,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.1147740098518253,
              2.1513938036552847
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 3.06437908496732,
          "end_s": 3.391176470588235,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.5857203642504154,
              2.6221054785441877
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 3.587254901960784,
          "end_s": 3.914052287581698,
          "samples": 44,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.0568657509726553,
              3.0932637553892093
            ]
          ],
          "bounded_station_candidates": 10
        },
        {
          "start_s": 4.110130718954247,
          "end_s": 4.443288996556837,
          "samples": 45,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.5308758861977556,
              3.5643483450020184
            ]
          ],
          "bounded_station_candidates": 9
        },
        {
          "start_s": 4.658450103874408,
          "end_s": 5.344444444444444,
          "samples": 86,
          "individual_angle_free_empty_samples": 26,
          "optimistic_common_station_count": 0,
          "optimistic_common_station_intervals_m": [],
          "bounded_station_candidates": 0
        }
      ]
    },
    "zero_candidate_intervals": 3,
    "max_candidates_per_interval": 39,
    "result": {
      "status": "optimistic any-roll common station impossible before coupled search"
    },
    "limits": "bounded sampled static roll source and true two-leg reach only; no dynamic swing/heel/toe/foot patch/contact run/whole actor/gait acceptance"
  },
  {
    "bind": "fitted",
    "authored_speed_mps": 1.2,
    "seconds": 61.807846531000905,
    "route_duration_s": 4.533333333333334,
    "samples": 588,
    "steps": 15,
    "nominal_step_m": 0.25836986308418114,
    "unchanged_legacy_root_offset_band_m": [
      0.015093207359313965,
      0.05971860885620117
    ],
    "roll_amplitude_deg": 4.2,
    "roll_rate_limit_deg_s": 24.43460952792061,
    "angle_grid_deg": 0.09999999999999964,
    "station_grid_m": 0.005,
    "old_proxy_and_actual_toe_semantic": {
      "left": {
        "toe_command_samples": 100,
        "old_fore_proxy_count": 43,
        "actual_toe_distal_weight_count": 100
      },
      "right": {
        "toe_command_samples": 101,
        "old_fore_proxy_count": 0,
        "actual_toe_distal_weight_count": 101
      }
    },
    "interval_candidate_reports": {
      "left": [
        {
          "start_s": 0,
          "end_s": 0.18257418583505536,
          "samples": 23,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.0028588577543619542,
              0.2618037760446545
            ]
          ],
          "bounded_station_candidates": 54
        },
        {
          "start_s": 0.7302967433402214,
          "end_s": 1.0912633359081498,
          "samples": 48,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.4858019050322342,
              0.5673874614304444
            ]
          ],
          "bounded_station_candidates": 19
        },
        {
          "start_s": 1.2666666666666666,
          "end_s": 1.5444444444444443,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.0342657040679883,
              1.1082911164106646
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 1.7111111111111108,
          "end_s": 1.988888888888889,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.5691136404407395,
              1.6422028340544248
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 2.155555555555556,
          "end_s": 2.4333333333333327,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.1023738658558533,
              2.175377628538677
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 2.5999999999999996,
          "end_s": 2.8777777777777773,
          "samples": 39,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.6342657040679875,
              2.7082911164106647
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 3.0444444444444443,
          "end_s": 3.3251344435861725,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.171752558004606,
              3.2427280325536607
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 3.5005377743446893,
          "end_s": 3.9856107758281674,
          "samples": 63,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.762220774803533,
              3.776174441482824
            ]
          ],
          "bounded_station_candidates": 4
        },
        {
          "start_s": 4.533333333333334,
          "end_s": 4.533333333333334,
          "samples": 1,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.995046357754362,
              4
            ]
          ],
          "bounded_station_candidates": 2
        }
      ],
      "right": [
        {
          "start_s": 0,
          "end_s": 0.8059214472523272,
          "samples": 101,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.16140829003510287,
              0.2697166174423563
            ]
          ],
          "bounded_station_candidates": 23
        },
        {
          "start_s": 1.0327955589886444,
          "end_s": 1.3222222222222222,
          "samples": 39,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.7583569010700533,
              0.8450372028781384
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 1.488888888888889,
          "end_s": 1.7666666666666664,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.2964935548129417,
              1.3823089708771412
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 1.9333333333333331,
          "end_s": 2.2111111111111112,
          "samples": 39,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.8286143571601816,
              1.9149809572734533
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 2.3777777777777773,
          "end_s": 2.655555555555555,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.363329134921323,
              2.4491638363024526
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 2.822222222222222,
          "end_s": 3.0999999999999996,
          "samples": 38,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.8964935548129422,
              2.9823089708771415
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 3.2666666666666666,
          "end_s": 3.576162478256795,
          "samples": 42,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.4446281858093553,
              3.5165479835679285
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 3.803036589993112,
          "end_s": 4.533333333333334,
          "samples": 92,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.9890834791112377,
              4
            ]
          ],
          "bounded_station_candidates": 5
        }
      ]
    },
    "zero_candidate_intervals": 0,
    "max_candidates_per_interval": 54,
    "result": {
      "status": "no coupled angle/station/height path",
      "first_failed_time_s": 1.2083333333333333,
      "transitions": 2518352,
      "max_states": 14819
    },
    "limits": "bounded sampled static roll source and true two-leg reach only; no dynamic swing/heel/toe/foot patch/contact run/whole actor/gait acceptance"
  },
  {
    "bind": "fitted",
    "authored_speed_mps": 0.9,
    "seconds": 66.12258320499859,
    "route_duration_s": 5.344444444444444,
    "samples": 686,
    "steps": 15,
    "nominal_step_m": 0.25836986308418114,
    "unchanged_legacy_root_offset_band_m": [
      0.015093207359313965,
      0.05971860885620117
    ],
    "roll_amplitude_deg": 4.2,
    "roll_rate_limit_deg_s": 24.43460952792061,
    "angle_grid_deg": 0.09999999999999964,
    "station_grid_m": 0.005,
    "old_proxy_and_actual_toe_semantic": {
      "left": {
        "toe_command_samples": 118,
        "old_fore_proxy_count": 51,
        "actual_toe_distal_weight_count": 118
      },
      "right": {
        "toe_command_samples": 122,
        "old_fore_proxy_count": 0,
        "actual_toe_distal_weight_count": 122
      }
    },
    "interval_candidate_reports": {
      "left": [
        {
          "start_s": 0,
          "end_s": 0.18257418583505536,
          "samples": 23,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.0028588577543619542,
              0.2618037760446545
            ]
          ],
          "bounded_station_candidates": 54
        },
        {
          "start_s": 0.7302967433402214,
          "end_s": 1.1166666666666667,
          "samples": 51,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.4986253323559441,
              0.5700898657010991
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 1.338888888888889,
          "end_s": 1.7092592592592593,
          "samples": 50,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.035455912744797,
              1.1082911164106646
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 1.9314814814814816,
          "end_s": 2.301851851851852,
          "samples": 50,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.56845199751426,
              1.6416402857478194
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 2.5240740740740737,
          "end_s": 2.8944444444444444,
          "samples": 50,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.1018918064169934,
              2.175030894674144
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 3.1166666666666663,
          "end_s": 3.487037037037037,
          "samples": 50,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.635553166979277,
              2.7085780142211737
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 3.709259259259259,
          "end_s": 4.079629629629629,
          "samples": 49,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.16911364044074,
              3.2422028340544244
            ]
          ],
          "bounded_station_candidates": 17
        },
        {
          "start_s": 4.3018518518518505,
          "end_s": 4.796721886939278,
          "samples": 64,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.7604938037488855,
              3.7761744414828233
            ]
          ],
          "bounded_station_candidates": 5
        },
        {
          "start_s": 5.344444444444444,
          "end_s": 5.344444444444444,
          "samples": 1,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.995046357754362,
              4
            ]
          ],
          "bounded_station_candidates": 2
        }
      ],
      "right": [
        {
          "start_s": 0,
          "end_s": 0.8083707056533143,
          "samples": 102,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.16241315079644064,
              0.2697166174423563
            ]
          ],
          "bounded_station_candidates": 23
        },
        {
          "start_s": 1.0425925925925927,
          "end_s": 1.412962962962963,
          "samples": 48,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              0.7633291349213229,
              0.8491638363024527
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 1.6351851851851853,
          "end_s": 2.0055555555555555,
          "samples": 49,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.2967619258688283,
              1.3823089708771412
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 2.227777777777778,
          "end_s": 2.598148148148148,
          "samples": 49,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              1.8300986716454728,
              1.9153993637868647
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 2.8203703703703704,
          "end_s": 3.1907407407407407,
          "samples": 49,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.363341621504611,
              2.448538934185663
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 3.412962962962963,
          "end_s": 3.7833333333333328,
          "samples": 49,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              2.8964935548129422,
              2.981725361243759
            ]
          ],
          "bounded_station_candidates": 20
        },
        {
          "start_s": 4.005555555555555,
          "end_s": 4.3799258141649435,
          "samples": 50,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.4325182787716204,
              3.5154758931814287
            ]
          ],
          "bounded_station_candidates": 19
        },
        {
          "start_s": 4.614147701104223,
          "end_s": 5.344444444444444,
          "samples": 92,
          "individual_angle_free_empty_samples": 0,
          "optimistic_common_station_count": 1,
          "optimistic_common_station_intervals_m": [
            [
              3.9890834791112377,
              4
            ]
          ],
          "bounded_station_candidates": 5
        }
      ]
    },
    "zero_candidate_intervals": 0,
    "max_candidates_per_interval": 54,
    "result": {
      "status": "no coupled angle/station/height path",
      "first_failed_time_s": 1.075,
      "transitions": 2180585,
      "max_states": 13302
    },
    "limits": "bounded sampled static roll source and true two-leg reach only; no dynamic swing/heel/toe/foot patch/contact run/whole actor/gait acceptance"
  }
]
```
