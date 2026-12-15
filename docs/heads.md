# Heads: screen face vs expressive head

The humanoid can carry one of two heads on its neck (yaw + pitch, two Feetech STS3250):

- **Screen face**: a display that draws the face (another Wave 3 workstream; `expressions.screen`).
- **Expressive head**: [`cad/modules/expressive_head.py`](../cad/modules/expressive_head.py), spec
  [`spec/examples/expressive_head.robot.json`](../spec/examples/expressive_head.robot.json), a mechanical face with a
  silicone skin pulled by 12 wire "muscles". It is inspired by Eva (Faraj et al., Columbia University, HardwareX 2020,
  BSD-3-Clause, design files doi:10.5281/zenodo.3539723). We drew it from the paper's description; none of Eva's files
  are used.

## Comparison

Figures for the expressive head come from the model (`cad run cad/modules/expressive_head.py --check`). Figures for
the screen face are typical values for a 4–5 inch display head, not from a model, so treat them as rough.

| | Screen face | Expressive head |
|---|---|---|
| Parts cost | ~$80–150 (display, driver, shell) | ~$400 (see below), plus mould making for the mask |
| Mass | ~0.3–0.5 kg | 1.02 kg (estimate; Eva is 3 kg at adult size) |
| Power | 2–4 W, steady | ~3 A at 5 V typical, **~13 A peak** (all 19 servos moving at once, plus the Pi 5 and both cameras) |
| Noise | Silent | Servo whine during expressions. Eva's authors list noise as a weakness. |
| Heat | Low | 19 servos plus a Pi 5 in a closed skull: needs the crown fan. Eva's authors list heat too. |
| Robustness | Glass display can crack. No wear parts. | The silicone tears near anchors and wires fray or stretch: plan to service the mask and wires. Jaw opening is skin-limited (Eva reached about 15°). |
| Expressiveness | Any face, instantly. No physical presence. | 18 DoF: brows, cheeks, lip corners, lips, jaw, eyelids, eye gaze; six FACS emotions plus neutral |
| Uncanny-valley risk | Low (reads as a cartoon) | **High.** A near-human silicone face that moves slightly wrong is the classic uncanny case. Keep the skin stylised, the motion slow and smooth, and the eyes alive (blinks, gaze shifts). |
| Sensing | Usually a camera above the screen | Cameras **inside both eyeballs** (gaze = camera view), two microphones at the ears, a speaker |
| Build effort | Low | High: printed skull in five sections, cast mask, 12 Bowden routes, servo calibration per AU |

**Recommendation:** use the screen face for the default robot. Offer the expressive head as an option for social
robots, where face-to-face expression is the point and cost, noise and service are acceptable.

## Mounting on the humanoid

- The module is built in its own frame: the origin is on the humanoid's **neck-pitch axis**, +X forward, +Y left,
  +Z up. To mount it, translate by the humanoid `neck_pitch` origin, (-58.4, 0, 1127.4) mm
  (`HUMANOID_NECK_PITCH` in the module).
- `neck_adapter` replaces the humanoid's `head` as the child of `neck_pitch`. Its two yoke plates sit at
  |y| = 23.6–31.6 mm around the pitch axis, exactly where the old head's plates were, straddling the STS3250.
  Everything else in the head is fixed to the adapter, either directly or through the skull base.
- Robot height rises from 1279 mm to about **1386 mm** (head top 259 mm above the pitch axis vs 130 mm before).
  The humanoid spec's `height_mm` and the sim exports would need regenerating by the humanoid workstream.
- **Load on the neck:** head 1.02 kg with its centre of mass at (13, 0, 128) mm from the pitch axis. The worst static
  pitch torque over ±30° is **0.76 N·m**, against the STS3250's rated 1.57 N·m (stall 4.9), a margin of 2.1×
  (target 1.5). That is about 0.79 kg more than today's head (PA12-CF shell 157 g + depth camera 75 g), and it raises
  the robot's centre of mass. The radial load on the pitch servo's output bearing should be checked with the
  vendor; a support bearing on the yoke's far side would remove the doubt.
- **Clearance** (checked by `--check`): with the head pitched -30°, 0° and +30°, and the jaw shut or fully open
  (25°), every head part stays at least 28.7 mm from the humanoid's neck servo, neck bracket and torso top.
- **Power and data:** the head takes 48 V from the humanoid bus into its own 5 V 15 A buck (`psu_5v`), and talks to
  the main computer over Ethernet or USB from the Pi 5. Only those two cables pass through the neck.
- **Neck DoF:** Eva has a 6-servo Stewart-platform neck with springs carrying the head. We kept the humanoid's
  2-DoF neck: it is already sized, and its 4.9 N·m servos are far stronger than Eva's micro servos. A Stewart neck
  would add six more noisy servos and about 0.1 kg. The cost is that we lose head roll (tilt), which matters for
  curiosity and sadness; see Open questions.

## Cost estimate (parts, unverified prices, December 2026)

| Item | Qty | Est. USD |
|---|---|---|
| MG90S-class micro servos (12 muscles, 3 eye, 2 eyelid) | 17 | 70 |
| Dynamixel XL330-M288-T (jaw) | 2 | 50 |
| Raspberry Pi 5 (4 GB) | 1 | 60 |
| 16-ch PWM servo HAT (PCA9685) | 2 | 40 |
| Camera modules, 8.5 mm, for the eyeballs | 2 | 50 |
| I2S MEMS microphones | 2 | 10 |
| Speaker + I2S amplifier | 1 | 10 |
| 48 V → 5 V 15 A buck, fan, wiring | 1 | 35 |
| Ecoflex 00-30 (mask) + mould filament | 1 | 45 |
| PETG for the skull (~0.4 kg), PTFE Bowden tube, steel wire, fasteners | 1 | 30 |
| **Total** | | **~$400** |

Eva's authors report about $900 for theirs. Our parts list differs: no Stewart neck, and cameras and microphones
added. These prices are estimates and are not sourced, so check them before quoting.

## Open questions

- **Catalog entries a future workstream should add** (not added here: `actuators/` is owned by the actuators
  workstream). Until they exist, the micro servos are proxies with no `actuator` id.
  - `servo-mg90s`: TowerPro MG90S, 22.8 × 12.2 × 28.5 mm, 13.4 g, about 1.8 kg·cm at 4.8 V / 2.2 at 6 V, PWM, metal
    gears. Used for the 12 face muscles, the eye pitch and yaw, and the eyelids.
  - Possibly a quieter alternative for the face (for example a micro serial-bus servo with a lower-noise gear train),
    to tackle the noise weakness.
- **Head roll:** add a neck-roll joint in the adapter (servo-20kgcm class; about 0.4 N·m is needed at 15° tilt)?
- **The mask is rigid in CAD.** The muscle joints move the anchors, but the skin can't stretch, so the portal won't
  show skin motion. Showing it needs blendshapes on the mask, driven by the anchor joints.
- **Anchors and mask:** at full travel the anchors overlap the mask by up to 11 mm³. They are bonded into the
  silicone, so this is the intended contact, recorded as fits in the interference check.
- **Mouth corners:** with one wire up-back and one down-back per corner, AU20 (lip stretcher) is their sum. A
  dedicated lateral wire would be more faithful.
- **Brow:** AU1 and AU4 share the inner-brow wire (push-pull). Fear's "raised and drawn together" brow is only
  approximated.
- **Jaw torque:** the jaw is sized on geometry, not on skin stiffness. Measure the force needed to stretch the cast
  mask before committing to the XL330.
- **Speaker placement:** a mouth-facing speaker would sound better, but it clashes with the lower Bowden bundle, so
  the speaker faces backwards through a grille.
- **Eva's design files:** not downloaded. They could help with mask moulding and anchor details. If they are wanted,
  ask the user first; the Zenodo record is doi:10.5281/zenodo.3539723 (BSD-3-Clause), and attribution must be kept.
