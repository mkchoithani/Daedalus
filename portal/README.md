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
| **Design** | A full-width 3D stage with floating glass panels: a **layers panel** (structure, links, motors, gripper, reach envelope, waypoints from video, grid): toggle and fade each layer, click a part to inspect it, colour motors by torque margin, and the actuator table with the 1.5× torque check |
| **Build** | Print kit (parts, filament, print time), parts to buy with total cost, wiring checklist |
| **Train & deploy** | Simulated training curve with the 90% success check, sim-to-real calibration steps, deploy target |

The top bar shows the four steps with a dot per stage (10 in all), and each step ends with a human checkpoint you approve.

## Stack

- React 19 + TypeScript + Vite
- [Tailwind CSS](https://tailwindcss.com/) v4 with the Daedalus tokens in [src/index.css](src/index.css) (black canvas, teal gradient, Outfit / Inter / JetBrains Mono)
- [shadcn/ui](https://ui.shadcn.com/) components in [src/components/ui](src/components/ui), with [lucide](https://lucide.dev/) icons
- [Motion](https://motion.dev/) for page transitions, staggered reveals, count-ups and the drawn training curve (respects the system "reduce motion" setting)
- [React Three Fiber](https://r3f.docs.pmnd.rs/) + drei + postprocessing for the 3D stage ([src/components/viewer/ArmStage.tsx](src/components/viewer/ArmStage.tsx)): procedural studio lighting, reflective floor, bloom, turntable

## The 3D arm

`public/models/arm.glb` is exported from the parametric CAD model in [`../cad/arm.py`](../cad/arm.py) (build123d, built with the `cad` tool). Every part has a label (`motor_shoulder`, `link_upper`, …), which the viewer uses to put parts into layers. To change the arm, edit the parameters in `arm.py`, then:

```bash
cd ../cad
cad run arm.py
cad model export <id printed by the run> ../portal/public/models/arm.glb
```
