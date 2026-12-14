import { Suspense, useEffect, useLayoutEffect, useMemo, useState } from 'react'
import { Canvas, useThree, type ThreeEvent } from '@react-three/fiber'
import { ContactShadows, Environment, Grid, Lightformer, Line, MeshReflectorMaterial, OrbitControls, useGLTF } from '@react-three/drei'
import { Bloom, EffectComposer, Vignette } from '@react-three/postprocessing'
import * as THREE from 'three'
import { ACTUATORS, margin, marginColor } from '@/data/project'
import { palette } from '@/lib/palette'
import { layerOfPart, PART_LABELS, type LayerStates } from './layers'

const MODEL_URL = '/models/arm.glb'
const ARM_HEIGHT_MM = 253 // from cad/arm.py bounds: 295.5 × 120 × 253 mm
const SHOULDER_Z_MM = 90
const REACH_MM = 400

/** CAD frame (X, Y, Z-up, mm) → scene frame (X, Y-up, -Z). */
const cad = (x: number, y: number, z: number) => new THREE.Vector3(x, z, -y)

// Motion extracted from the demo video: from the gripper over to a part in the tray.
const WAYPOINTS = [cad(229, 0, 102), cad(240, 35, 120), cad(236, 70, 80), cad(230, 80, 38)]
const TARGET = cad(230, 80, 15)

function partOf(obj: THREE.Object3D): string | null {
  for (let o: THREE.Object3D | null = obj; o; o = o.parent) if (PART_LABELS[o.name]) return o.name
  return null
}

export interface StageProps {
  layers: LayerStates
  selected: string | null
  onSelect: (part: string | null) => void
  colorByMargin: boolean
}

function Arm({ layers, selected, onSelect, colorByMargin }: StageProps) {
  const { scene } = useGLTF(MODEL_URL)
  const [hovered, setHovered] = useState<string | null>(null)

  // Clone once, normalise to millimetres with +Y up and the base on the floor; give parts a satin finish.
  const model = useMemo(() => {
    const root = scene.clone(true)
    let size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3())
    const want = ARM_HEIGHT_MM / 295.5
    if (Math.abs(size.z / size.x - want) < Math.abs(size.y / size.x - want)) {
      root.rotation.x = -Math.PI / 2
      root.updateMatrixWorld(true)
      size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3())
    }
    root.scale.multiplyScalar(ARM_HEIGHT_MM / size.y)
    root.updateMatrixWorld(true)
    root.position.y -= new THREE.Box3().setFromObject(root).min.y
    root.traverse(o => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      const src = m.material as THREE.MeshStandardMaterial
      const part = partOf(m)
      const mat = new THREE.MeshPhysicalMaterial({
        color: src.color.clone(),
        roughness: part?.startsWith('motor_') ? 0.28 : 0.42,
        metalness: part?.startsWith('motor_') ? 0.35 : 0.08,
        clearcoat: 0.6,
        clearcoatRoughness: 0.35,
      })
      m.material = mat
      m.userData.part = part
      m.userData.baseColor = mat.color.clone()
      m.castShadow = true
      m.receiveShadow = true
    })
    return root
  }, [scene])

  // Layer visibility/opacity, hover + selection glow (picked up by bloom), torque-margin colours.
  useLayoutEffect(() => {
    const marginByPart = Object.fromEntries(ACTUATORS.filter(a => a.part).map(a => [a.part!, margin(a)]))
    model.traverse(o => {
      const m = o as THREE.Mesh
      if (!m.isMesh || !m.userData.part) return
      const part = m.userData.part as string
      const ls = layers[layerOfPart(part)]
      const mat = m.material as THREE.MeshPhysicalMaterial
      m.visible = ls.visible
      mat.transparent = ls.opacity < 0.999
      mat.opacity = ls.opacity
      mat.depthWrite = !mat.transparent
      const tint = colorByMargin && marginByPart[part] ? new THREE.Color(marginColor(marginByPart[part])) : null
      mat.color.copy(tint ?? m.userData.baseColor)
      const glow = part === selected ? 1.4 : part === hovered ? 0.45 : tint ? 0.5 : part.startsWith('motor_') ? 0.12 : 0
      mat.emissive.set(part === selected || part === hovered ? palette.teal : tint ?? (part.startsWith('motor_') ? palette.teal : '#000000'))
      mat.emissiveIntensity = glow
      mat.needsUpdate = true
    })
  }, [model, layers, selected, hovered, colorByMargin])

  return (
    <primitive
      object={model}
      onClick={(e: ThreeEvent<MouseEvent>) => { e.stopPropagation(); onSelect(partOf(e.object)) }}
      onPointerOver={(e: ThreeEvent<PointerEvent>) => { e.stopPropagation(); setHovered(partOf(e.object)); document.body.style.cursor = 'pointer' }}
      onPointerOut={() => { setHovered(null); document.body.style.cursor = '' }}
    />
  )
}

function ReachEnvelope({ opacity }: { opacity: number }) {
  return (
    <group position={cad(0, 0, SHOULDER_Z_MM)}>
      <mesh>
        <sphereGeometry args={[REACH_MM, 40, 12, 0, Math.PI * 2, 0, Math.PI / 2]} />
        <meshBasicMaterial color={palette.teal} wireframe transparent opacity={0.025 * opacity} depthWrite={false} toneMapped={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -SHOULDER_Z_MM + 0.6, 0]}>
        <ringGeometry args={[REACH_MM - 3, REACH_MM, 128]} />
        <meshBasicMaterial color={palette.teal} toneMapped={false} transparent opacity={0.9 * opacity} side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

function Waypoints({ opacity }: { opacity: number }) {
  const curve = useMemo(() => new THREE.CatmullRomCurve3(WAYPOINTS).getPoints(64), [])
  return (
    <group>
      <Line points={curve} color={palette.warn} lineWidth={2.2} dashed dashSize={8} gapSize={6} transparent opacity={opacity} />
      {WAYPOINTS.map((p, i) => (
        <mesh key={i} position={p}>
          <sphereGeometry args={[5.5, 24, 24]} />
          <meshStandardMaterial color={palette.warn} emissive={palette.warn} emissiveIntensity={1.6} toneMapped={false} transparent opacity={opacity} />
        </mesh>
      ))}
      <mesh position={TARGET} castShadow>
        <boxGeometry args={[30, 30, 30]} />
        <meshPhysicalMaterial color={palette.warn} transparent opacity={0.4 * opacity} roughness={0.2} transmission={0.4} />
      </mesh>
    </group>
  )
}

function Floor() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.5, 0]} receiveShadow>
      <circleGeometry args={[1400, 96]} />
      <MeshReflectorMaterial
        resolution={1024} blur={[400, 120]} mixBlur={1} mixStrength={18} depthScale={0.8} minDepthThreshold={0.4}
        maxDepthThreshold={1.2} color="#05090b" metalness={0.6} roughness={0.85} mirror={0}
      />
    </mesh>
  )
}

/** Zoom by button: each change of `zoom` (a step counter, ± sign) dollies the camera toward or away from the target. */
function ZoomBridge({ zoom }: { zoom: { n: number; dir: 1 | -1 } }) {
  const camera = useThree(s => s.camera)
  const controls = useThree(s => s.controls) as unknown as { target: THREE.Vector3; update: () => void } | null
  useEffect(() => {
    if (!zoom.n || !controls) return
    const offset = camera.position.clone().sub(controls.target)
    const len = THREE.MathUtils.clamp(offset.length() * (zoom.dir > 0 ? 0.8 : 1.25), 260, 2000)
    camera.position.copy(controls.target.clone().add(offset.setLength(len)))
    controls.update()
  }, [zoom, camera, controls])
  return null
}

export default function ArmStage(props: StageProps & { autoRotate: boolean; onInteract: () => void; zoom: { n: number; dir: 1 | -1 } }) {
  const { layers, autoRotate, onInteract, zoom } = props
  return (
    <Canvas shadows dpr={[1, 2]} camera={{ position: [620, 330, 560], fov: 34, near: 1, far: 20000 }}
      gl={{ antialias: true, toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.05 }}
      onPointerMissed={() => props.onSelect(null)}>
      <color attach="background" args={[palette.ink]} />
      <fog attach="fog" args={[palette.ink, 1200, 2600]} />

      {/* Studio: soft overhead panel, teal rim, cool fill. Procedural, so nothing downloads. */}
      <Environment resolution={256} frames={1}>
        <Lightformer form="rect" intensity={3} position={[0, 800, 0]} rotation-x={Math.PI / 2} scale={[900, 600, 1]} />
        <Lightformer form="rect" intensity={2.2} color={palette.teal} position={[-900, 300, -300]} rotation-y={Math.PI / 2} scale={[400, 900, 1]} />
        <Lightformer form="rect" intensity={1.2} position={[900, 200, 600]} rotation-y={-Math.PI / 3} scale={[600, 400, 1]} />
        <Lightformer form="ring" intensity={1.5} color={palette.tealPale} position={[0, 400, 900]} scale={300} />
      </Environment>
      <ambientLight intensity={0.15} />
      <directionalLight position={[300, 900, 400]} intensity={1.6} castShadow shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-600} shadow-camera-right={600} shadow-camera-top={600} shadow-camera-bottom={-600} shadow-bias={-0.0004} />
      <spotLight position={[-600, 500, -500]} angle={0.5} penumbra={1} intensity={4} color={palette.teal} distance={2400} decay={0} />

      <Suspense fallback={null}>
        <Arm {...props} />
      </Suspense>
      {layers.reach.visible && <ReachEnvelope opacity={layers.reach.opacity} />}
      {layers.waypoints.visible && <Waypoints opacity={layers.waypoints.opacity} />}

      <Floor />
      {layers.grid.visible && (
        <Grid args={[1600, 1600]} cellSize={20} sectionSize={100} cellColor="#0f1a1f" sectionColor="#1d3a42"
          cellThickness={0.6} sectionThickness={1} fadeDistance={1600} fadeStrength={2} infiniteGrid position={[0, 0.3, 0]} />
      )}
      <ContactShadows position={[0, 0.4, 0]} opacity={0.6} scale={900} blur={2.6} far={300} />

      <OrbitControls makeDefault target={[110, 115, 0]} minDistance={260} maxDistance={2000} maxPolarAngle={Math.PI / 2 - 0.04}
        autoRotate={autoRotate} autoRotateSpeed={0.6} enableDamping dampingFactor={0.08} enableZoom={false} onStart={onInteract} />
      <ZoomBridge zoom={zoom} />

      <EffectComposer multisampling={4}>
        <Bloom intensity={0.9} luminanceThreshold={0.85} luminanceSmoothing={0.2} mipmapBlur radius={0.7} />
        <Vignette offset={0.25} darkness={0.75} />
      </EffectComposer>
    </Canvas>
  )
}

useGLTF.preload(MODEL_URL)
