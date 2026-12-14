<p align="center">
  <img src="docs/images/hero.png" alt="Daedalus: describe it, show it, get a working robot" width="100%">
</p>

# Daedalus

**Tell it what the robot should do. Show it a phone video. Get a robot you can print, build and run.**

Daedalus is a platform that takes a plain-language description of a task, plus a video of a person doing it, and produces:

- a **CAD design** of the robot, sized for the task
- the **motors** it needs, with torque and speed checked in simulation
- a **simulation model** (URDF / MJCF)
- a **trained control policy**, carried from simulation to the real robot
- **3D-printing files**, a parts list (BOM), a wiring diagram and an assembly guide

People should spend their time on *what* they need the robot to do, not on the CAD, motor sizing, simulation, reinforcement learning and sim-to-real work underneath.

> Named after Daedalus, the inventor of Greek myth who built moving statues. The goal is to make anyone that kind of inventor.

**Status:** early build. The web portal and a parametric CAD arm exist and run on demo data; the rest of the pipeline is still a plan.

---

## The portal

A first version of the web portal is in [`portal/`](portal/README.md): React, Tailwind, shadcn/ui and Motion, with a React Three Fiber 3D stage. It runs on demo data for now.

**Design** — the arm from [`cad/arm.py`](cad/arm.py) on a 3D stage, with a layers panel (structure, links, motors, gripper, reach envelope, waypoints from video), a part inspector and the torque check.

<p align="center"><img src="docs/images/screens/design.jpg" alt="Design page: the robot arm on a 3D stage with a layers panel" width="100%"></p>

<table>
  <tr>
    <td width="33%"><b>Describe</b><br>Chat interview that fills the robot spec, plus the demo video.<br><img src="docs/images/screens/describe.jpg" alt="Describe page: chat interview and robot spec"></td>
    <td width="33%"><b>Build</b><br>Print kit, parts to buy with total cost, wiring steps.<br><img src="docs/images/screens/build.jpg" alt="Build page: print kit and parts list"></td>
    <td width="33%"><b>Train &amp; deploy</b><br>Training curve against the 90% check, calibration steps.<br><img src="docs/images/screens/train.jpg" alt="Train page: training curve and calibration steps"></td>
  </tr>
</table>

Run it with `cd portal && npm install && npm run dev`.

## How it works

<p align="center">
  <img src="docs/images/pipeline.png" alt="Ten stages in four groups: understand, design, build, train and deploy, with a human checkpoint after each group" width="100%">
</p>

Ten automated stages in four groups. After each group, a short **human checkpoint** (in green) keeps the user in control, and after every stage an **automatic check** decides whether to continue or retry.

| Group | Stage | How | Feasible today? |
|---|---|---|---|
| Understand | Talk → spec | An AI interview fills a typed spec: task, payload, reach, speed, precision, budget | ✅ High |
| | Video → task | Hand and object tracking turns the video into task steps, waypoints and grasp types | 🟡 Medium: one camera can't measure scale reliably, and video shows no forces |
| Design | CAD design | Choose and size a proven template (4–6 joint arm, SCARA, gantry, grippers) as parametric build123d code | 🟡 Templates work; designing from scratch doesn't yet |
| | Actuators | Simulate the motion with the payload, then match torque and speed per joint to a motor catalog with a safety margin | ✅ High |
| | Sim model | CAD → URDF / MJCF, with mass and inertia from the CAD plus motor models | ✅ High |
| Build | Print kit | STL / 3MF with print orientation and hole clearances, a strength (FEA) check, slicer profiles | ✅ High |
| | Parts & wiring | BOM, wiring diagram, step-by-step assembly guide | 🟡 The assembly guide is quietly hard |
| Train & deploy | Policy training | Map the demo onto the robot's joints, then imitation learning + RL in GPU simulation with randomized physics | 🟡 Good for pick, place and sort; hard for dexterous tasks |
| | Sim-to-real | Randomized simulation, plus a calibration script the user runs on the built robot, then fine-tuning on a few real runs | 🔴 The hardest stage: it needs the physical robot |
| | Deploy | Export to ONNX, run on a Raspberry Pi or Jetson with ROS 2 or LeRobot drivers | ✅ High |

## Why the checks matter

<p align="center">
  <img src="docs/images/compounding.png" alt="Line chart: at 80% success per stage a 10-stage chain succeeds 11% of the time; at 95% it succeeds 60%" width="80%">
</p>

Errors add up across stages. If each of 10 stages works 80% of the time, the whole chain works only **11%** of the time. Raising each stage to 95% with checks and automatic retries lifts that to about **60%** (illustrative numbers). That's why "everything in one go" has to become **one flow with a check after every stage**, not one giant model.

Checks after each stage include:

- the arm can reach every waypoint without collisions
- every motor has at least **1.5×** the torque it needs
- the policy succeeds at least **90%** of the time in randomized simulation
- printed parts pass an FEA strength check

## Design principles

1. **Narrow first.** Tabletop arm with a gripper, for pick, place, sort and simple insertion.
2. **Templates, not invention.** The system picks a proven template and tunes its parameters (link lengths, number of joints, gripper type) in simulation.
3. **One shared robot spec.** Every stage reads and writes one typed JSON file, so any stage can be checked and redone on its own.
4. **Human checkpoints, kept short.** Confirm the spec, approve the design and cost, assemble and run the calibration, approve the real trial.
5. **Honest limits.** A 3D-printed arm with hobby servos lifts about **0.2–1 kg** and is accurate to a few millimetres. It's for education, labs, small businesses and makers, not factories.

## Building blocks

Daedalus packages tools that already exist and matured in 2024–26:

| Area | Tools |
|---|---|
| Simulation and RL | Isaac Lab, MuJoCo / MuJoCo Playground |
| Robot learning and hardware | LeRobot, SO-100 / SO-101 arms, π0-class policy models |
| CAD | build123d / CadQuery, FEA for strength checks |
| Robot descriptions | URDF, MJCF |
| Printing | OrcaSlicer profiles, STL / 3MF |
| Prior research | Text2Robot (text to a printed, walking robot) |

Nobody has packaged the whole chain. The orchestration, the checks between stages, the templates and the motor catalog are the product.

## Roadmap (bootstrapped)

<p align="center">
  <img src="docs/images/roadmap.png" alt="Roadmap: Phase 0 proof of concept, Phase 1 MVP, Phase 2 reliable v1, Phase 3 expansion" width="100%">
</p>

| Phase | Scope | Rough time (1–2 people) |
|---|---|---|
| **0: Proof of concept** | One fixed arm template, one task (pick and place from a video), running on an SO-101-class arm | 6–8 weeks |
| **1: MVP** | Chat intake, video → waypoints, 3 arm templates + 2 grippers, a catalog of about 50 motors, automatic URDF, simulated training, calibration script, print files + BOM + wiring. First paying users. | 8–12 months |
| **2: Reliable v1** | Automatic retries between stages, a test set of real tasks, fine-tuned π0-style policies in place of training each task from scratch, an assembly-guide generator | +6–9 months |
| **3: Expansion** | Mobile bases, two-arm setups, simple legged robots, ordering parts from suppliers | Paid for by revenue |

These timelines are estimates. They are roughly double what a funded 4–5 person team would need.

## Bootstrapping plan

No outside money. Each phase has to pay for, or at least cheaply prove, the next one.

**Keep costs variable**
- Rent GPUs per job and stop them automatically when the job ends (for example, an H100 on Runpod is about $4.39/hour). Training one robot's policy in simulation is estimated at **$5–50** of GPU time.
- One or two SO-101-class test arms and a 3D printer are the only fixed hardware.
- Use open-source tools everywhere. Spend effort on orchestration and checks, not on rebuilding simulators.

**Earn early**
1. **Design as a service (Phase 0–1).** Deliver custom tabletop robots for labs, schools and small businesses, using the pipeline behind the scenes with manual fixes. This pays the bills and produces real-world data.
2. **Kits (Phase 1).** Sell print-ready designs and kits for common tasks (sorting, pick-and-place stations, classroom arms).
3. **Self-serve platform (Phase 2+).** Charge per robot designed and trained, priced well above GPU cost.

**Metrics to watch from day one**
- share of requests that end with a working robot
- hours from request to the first successful real run
- how often a human has to step in, and at which stage
- GPU cost per finished robot

## Biggest risks

1. **Sim-to-real.** Most robot projects stall here.
2. **Mapping a human video onto a robot.** A human hand moves very differently from a 2-finger gripper.
3. **Users assembling and wiring the kit.** Good assembly guides are hard to generate.
4. **Keeping the motor catalog correct.** Specs, prices and availability change.

## Contributing

Daedalus is at the planning stage, so feedback, motor data, robot templates and test videos are the most useful contributions right now. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
