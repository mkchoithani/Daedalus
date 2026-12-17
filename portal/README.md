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
| **Design** | A robot picker (arm, two arms, legs, humanoid) and a full-width 3D stage driven by the robot spec: a **layers / parts panel** (the contract layers present in the spec plus overlays), an **exploded view** (slider + Explode/Assemble), **isolate and fly-to** (click a part or a parts-list row; Esc returns), fit robot / fit part / zoom buttons, torque-margin colours, and the actuator table with the torque check |
| **Build** | Print kit (parts, filament, print time), parts to buy with total cost, wiring checklist |
| **Train & deploy** | Simulated training curve with the 90% success check, sim-to-real calibration steps, deploy target |

The top bar shows the four steps with a dot per stage (10 in all), and each step ends with a human checkpoint you approve.

## Stack

- React 19 + TypeScript + Vite
- [Tailwind CSS](https://tailwindcss.com/) v4 with the Daedalus tokens in [src/index.css](src/index.css) (black canvas, teal gradient, Outfit / Inter / JetBrains Mono)
- [shadcn/ui](https://ui.shadcn.com/) components in [src/components/ui](src/components/ui), with [lucide](https://lucide.dev/) icons
- [Motion](https://motion.dev/) for page transitions, staggered reveals, count-ups and the drawn training curve (respects the system "reduce motion" setting)
- [React Three Fiber](https://r3f.docs.pmnd.rs/) + drei + postprocessing for the 3D stage ([src/components/viewer/RobotStage.tsx](src/components/viewer/RobotStage.tsx)): procedural studio lighting, reflective floor, bloom, turntable, camera-controls fly-to

## The 3D stage and robot specs

The Design page reads every `../spec/examples/*.robot.json` and `../actuators/catalog.json` at build time ([src/data/robots.ts](src/data/robots.ts)). Each spec's parts give the layers, names, printed weights and actuators; its joints give the explode directions and the torque check. A new spec appears in the picker without a portal change; until its GLB (`assets.glb`, served from `public/models/`) exists, the stage shows a placeholder instead.

Deep links for reviews and screenshots: `/design?robot=biped&part=link_upper&explode=0.6&hide=structure,links&spin=0`.

Explode directions, in order: the part's `explode_dir` (CAD frame); for an actuator body, its joint axis; otherwise away from its parent part along the joint chain (children travel with their parents); a part outside the joint tree moves away from the assembly centre. At 0 every part is back at its exact CAD position.

## The 3D arm

`public/models/arm.glb` is exported from the parametric CAD model in [`../cad/arm.py`](../cad/arm.py) (build123d, built with the `cad` tool). Every part's label (`motor_shoulder`, `link_upper`, …) is a GLB node name and matches a part in `spec/examples/arm.robot.json`. To change the arm, edit the parameters in `arm.py`, then:

```bash
cd ../cad
cad run arm.py
cad model export <id printed by the run> ../portal/public/models/arm.glb
```

## Deploy to GitHub Pages

The portal is fully static, so it is published at <https://mkchoithani.github.io/Daedalus/> by `.github/workflows/pages.yml` (on push to `feat/portal-ui` or `main`, or manually from the Actions tab).

- The build uses `PORTAL_BASE=/Daedalus/` (see `vite.config.ts`); without it the base is `/`, so `npm run dev` is unchanged. The router `basename` and asset URLs derive from `import.meta.env.BASE_URL`.
- `scripts/pages-postbuild.mjs` copies `dist/index.html` to one `<route>.html` per page (Pages serves `design.html` for `/design`, so deep links like `/design?robot=humanoid` load with a 200) and to `dist/404.html` as the fallback for anything else, and writes `dist/.nojekyll`. Add new routes to its `ROUTES` list.
- Local check: `PORTAL_BASE=/Daedalus/ npm run build && npx vite preview --base /Daedalus/`, then open <http://localhost:4173/Daedalus/design?robot=humanoid>.

One-time setup in the GitHub repo:

1. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
2. Because the deploy runs from `feat/portal-ui` before the PR is merged: **Settings → Environments → github-pages → Deployment branches and tags** → allow `feat/portal-ui` (add it as a selected branch). Once the PR is merged, deploys from `main` need no extra step.
3. Run the workflow (push, or Actions → "Deploy portal to GitHub Pages" → Run workflow).
