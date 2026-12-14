# Daedalus portal

The web UI for Daedalus: describe a robot, review its design in 3D, get the build kit, and follow training. This first version runs on **demo data**; there is no backend yet.

## Run it

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

## What's here

| Page | What it shows |
|---|---|
| **Describe** | Chat intake that fills the robot spec, the spec itself, and a video drop zone (videos stay in the browser) |
| **Design** | The arm in 3D with a **layers panel** (structure, links, motors, gripper, reach envelope, waypoints from video, grid): toggle and fade each layer, click a part to inspect it, colour motors by torque margin, and the actuator table with the 1.5× torque check |
| **Build** | Print kit (parts, filament, print time), parts to buy with total cost, wiring checklist |
| **Train & deploy** | Simulated training curve with the 90% success check, sim-to-real calibration steps, deploy target |

A pipeline rail at the top shows all 10 stages, and each group ends with a human checkpoint you approve.

## Stack

- React 19 + TypeScript + Vite
- [Material UI](https://mui.com/) with a custom dark theme ([src/theme.ts](src/theme.ts)) in the Daedalus colours
- [React Three Fiber](https://r3f.docs.pmnd.rs/) + drei for the 3D view ([src/components/ArmViewer.tsx](src/components/ArmViewer.tsx))

## The 3D arm

`public/models/arm.glb` is exported from the parametric CAD model in [`../cad/arm.py`](../cad/arm.py) (build123d, built with the `cad` tool). Every part has a label (`motor_shoulder`, `link_upper`, …), which the viewer uses to put parts into layers. To change the arm, edit the parameters in `arm.py`, then:

```bash
cd ../cad
cad run arm.py
cad model export <id printed by the run> ../portal/public/models/arm.glb
```
