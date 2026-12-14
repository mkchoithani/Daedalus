import { Suspense, useLayoutEffect, useMemo } from 'react'
import { Canvas, type ThreeEvent } from '@react-three/fiber'
import { ContactShadows, Grid, Line, OrbitControls, useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { ACTUATORS, margin, marginColor } from '../data/project'
import { brand } from '../theme'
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

function Arm({ layers, selected, onSelect, colorByMargin }: ViewerProps) {
  const { scene } = useGLTF(MODEL_URL)

  // Clone once, normalise to millimetres with +Y up and the base on the floor.
  const model = useMemo(() => {
    const root = scene.clone(true)
    let size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3())
    const want = ARM_HEIGHT_MM / 295.5
    if (Math.abs(size.z / size.x - want) < Math.abs(size.y / size.x - want)) {
      root.rotation.x = -Math.PI / 2 // file was exported Z-up
      root.updateMatrixWorld(true)
      size = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3())
    }
    root.scale.multiplyScalar(ARM_HEIGHT_MM / size.y)
    root.updateMatrixWorld(true)
    root.position.y -= new THREE.Box3().setFromObject(root).min.y
    root.traverse(o => {
      const m = o as THREE.Mesh
      if (!m.isMesh) return
      m.material = (m.material as THREE.MeshStandardMaterial).clone()
      m.userData.part = partOf(m)
      m.userData.baseColor = (m.material as THREE.MeshStandardMaterial).color.clone()
      m.castShadow = true
      m.receiveShadow = true
    })
    return root
  }, [scene])

  // Apply layer visibility/opacity, selection highlight and the torque-margin colouring.
  useLayoutEffect(() => {
    const marginByPart = Object.fromEntries(ACTUATORS.filter(a => a.part).map(a => [a.part!, margin(a)]))
    model.traverse(o => {
      const m = o as THREE.Mesh
      if (!m.isMesh || !m.userData.part) return
      const part = m.userData.part as string
      const ls = layers[layerOfPart(part)]
      const mat = m.material as THREE.MeshStandardMaterial
      m.visible = ls.visible
      mat.transparent = ls.opacity < 0.999
      mat.opacity = ls.opacity
      mat.depthWrite = !mat.transparent
      mat.color.copy(colorByMargin && marginByPart[part] ? new THREE.Color(marginColor(marginByPart[part])) : m.userData.baseColor)
      mat.emissive.set(part === selected ? brand.orange : '#000000')
      mat.emissiveIntensity = part === selected ? 0.45 : 0
      mat.needsUpdate = true
    })
  }, [model, layers, selected, colorByMargin])

  const click = (e: ThreeEvent<MouseEvent>) => {
    e.stopPropagation()
    onSelect(partOf(e.object))
  }
  return <primitive object={model} onClick={click} />
}

function ReachEnvelope({ opacity }: { opacity: number }) {
  return (
    <group position={cad(0, 0, SHOULDER_Z_MM)}>
      <mesh>
        <sphereGeometry args={[REACH_MM, 32, 10, 0, Math.PI * 2, 0, Math.PI / 2]} />
        <meshBasicMaterial color={brand.mint} wireframe transparent opacity={0.09 * opacity} depthWrite={false} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -SHOULDER_Z_MM + 0.5, 0]}>
        <ringGeometry args={[REACH_MM * 0.98, REACH_MM, 96]} />
        <meshBasicMaterial color={brand.mint} transparent opacity={0.6 * opacity} side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

function Waypoints({ opacity }: { opacity: number }) {
  const curve = useMemo(() => new THREE.CatmullRomCurve3(WAYPOINTS).getPoints(48), [])
  return (
    <group>
      <Line points={curve} color={brand.amber} lineWidth={2.5} dashed dashSize={8} gapSize={6} transparent opacity={opacity} />
      {WAYPOINTS.map((p, i) => (
        <mesh key={i} position={p}>
          <sphereGeometry args={[6, 20, 20]} />
          <meshStandardMaterial color={brand.amber} emissive={brand.amber} emissiveIntensity={0.4} transparent opacity={opacity} />
        </mesh>
      ))}
      <mesh position={TARGET} castShadow>
        <boxGeometry args={[30, 30, 30]} />
        <meshStandardMaterial color={brand.amber} transparent opacity={0.35 * opacity} />
      </mesh>
    </group>
  )
}

export interface ViewerProps {
  layers: LayerStates
  selected: string | null
  onSelect: (part: string | null) => void
  colorByMargin: boolean
}

export default function ArmViewer(props: ViewerProps) {
  const { layers } = props
  return (
    <Canvas shadows dpr={[1, 2]} camera={{ position: [560, 360, 520], fov: 38, near: 1, far: 20000 }}
      onPointerMissed={() => props.onSelect(null)} style={{ background: brand.bgDeep }}>
      <hemisphereLight args={['#ffffff', '#1b1f26', 0.9]} />
      <directionalLight position={[400, 900, 300]} intensity={2.2} castShadow shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-600} shadow-camera-right={600} shadow-camera-top={600} shadow-camera-bottom={-600} />
      <directionalLight position={[-500, 300, -400]} intensity={0.6} color={brand.orange} />
      <Suspense fallback={null}>
        <Arm {...props} />
      </Suspense>
      {layers.reach.visible && <ReachEnvelope opacity={layers.reach.opacity} />}
      {layers.waypoints.visible && <Waypoints opacity={layers.waypoints.opacity} />}
      {layers.grid.visible && (
        <Grid args={[1600, 1600]} cellSize={20} sectionSize={100} cellColor="#2E343D" sectionColor="#4A525E"
          cellThickness={0.6} sectionThickness={1.1} fadeDistance={2200} fadeStrength={1.5} infiniteGrid position={[0, 0.2, 0]} />
      )}
      <ContactShadows position={[0, 0.1, 0]} opacity={0.45} scale={900} blur={2.4} far={300} />
      <OrbitControls makeDefault target={[110, 120, 0]} minDistance={200} maxDistance={2500} maxPolarAngle={Math.PI / 2 - 0.02} />
    </Canvas>
  )
}

useGLTF.preload(MODEL_URL)
