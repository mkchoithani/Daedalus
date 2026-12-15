// The robot's screen face: an animated canvas texture on the part that carries the display.
// Self-contained: give it the host part's node and an emotion; it finds the front of the part (CAD +X),
// sizes itself, animates between emotions, blinks, and can follow the cursor. Drive it from real robot
// state later by changing `emotion` (and `gaze`).

import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { EMOTION_PARAMS, type Emotion, type FaceParams } from './faceEmotions'

const TEAL = '#3FB4C6'
const TEAL_HI = '#9AF0F4'
/** HDR multiplier: lifts the teal above the bloom threshold (1.0) so the face glows. */
const GLOW = 1.9

export interface EmotionFaceProps {
  /** The node of the part that carries the face (display_face, or the head for a preview). */
  host: THREE.Object3D
  emotion: Emotion
  /** Eyes follow the cursor. */
  gaze?: boolean
  /** Visible screen size in mm, when the spec gives it; otherwise the part's front face sets the size. */
  sizeMm?: [number, number] | null
  /** True when drawing on the head as a stand-in: a smaller screen inset on the face. */
  preview?: boolean
}

export default function EmotionFace({ host, emotion, gaze = true, sizeMm = null, preview = false }: EmotionFaceProps) {
  const { mesh, canvas, ctx, texture } = useMemo(() => {
    const placement = placeOnFront(host, sizeMm, preview)
    const aspect = placement.width / placement.height
    const canvas = document.createElement('canvas')
    canvas.width = 512
    canvas.height = Math.max(128, Math.round(512 / aspect))
    const ctx = canvas.getContext('2d')!
    const texture = new THREE.CanvasTexture(canvas)
    texture.colorSpace = THREE.SRGBColorSpace
    texture.anisotropy = 4
    const material = new THREE.MeshBasicMaterial({ map: texture, transparent: true, toneMapped: false, color: new THREE.Color(GLOW, GLOW, GLOW) })
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(placement.width, placement.height), material)
    mesh.name = 'emotion_face'
    mesh.position.copy(placement.position)
    mesh.quaternion.copy(placement.quaternion)
    mesh.renderOrder = 2
    return { mesh, canvas, ctx, texture }
  }, [host, sizeMm, preview])

  useEffect(() => {
    host.add(mesh)
    return () => {
      host.remove(mesh)
      mesh.geometry.dispose()
      ;(mesh.material as THREE.Material).dispose()
      texture.dispose()
    }
  }, [host, mesh, texture])

  // Animation state lives in refs: the face redraws every frame without React re-renders.
  const cur = useRef<FaceParams>({ ...EMOTION_PARAMS[emotion] })
  const blink = useRef({ next: 1.5 + Math.random() * 2, t: -1 })
  const hostMesh = useMemo(() => firstMesh(host, mesh), [host, mesh])

  useFrame(({ clock, pointer }, dt) => {
    const time = clock.getElapsedTime()
    const target = EMOTION_PARAMS[emotion]
    const k = 1 - Math.exp(-Math.min(dt, 0.1) * 9) // smooth ease toward the target emotion
    const c = cur.current
    for (const key of Object.keys(target) as (keyof FaceParams)[]) c[key] += (target[key] - c[key]) * k
    const lookX = THREE.MathUtils.clamp(c.lookX + (gaze ? pointer.x * 0.9 : 0), -1, 1)
    const lookY = THREE.MathUtils.clamp(c.lookY + (gaze ? pointer.y * 0.7 : 0), -1, 1)

    // Idle blink every 2–5.5 s, ~160 ms long.
    const b = blink.current
    if (b.t < 0 && time > b.next) b.t = 0
    let lid = 1
    if (b.t >= 0) {
      b.t += dt / 0.16
      lid = 1 - Math.sin(Math.min(b.t, 1) * Math.PI)
      if (b.t >= 1) { b.t = -1; b.next = time + 2 + Math.random() * 3.5 }
    }

    drawFace(ctx, canvas.width, canvas.height, { ...c, lookX, lookY, eyeOpen: c.eyeOpen * lid }, time)
    texture.needsUpdate = true

    // Follow the host part: hidden with its layer, faded with isolate.
    if (hostMesh) {
      mesh.visible = hostMesh.visible
      const mat = mesh.material as THREE.MeshBasicMaterial
      mat.opacity = (hostMesh.material as THREE.Material).opacity
    }
  })

  return null
}

/* ------------------------------------------------------------------ placement */

interface Placement { position: THREE.Vector3; quaternion: THREE.Quaternion; width: number; height: number }

/** Puts a plane on the host's front face (CAD +X), in the host's own frame. */
function placeOnFront(host: THREE.Object3D, sizeMm: [number, number] | null, preview: boolean): Placement {
  host.updateWorldMatrix(true, true)
  const toLocal = host.matrixWorld.clone().invert()
  const box = new THREE.Box3()
  host.traverse(o => {
    const m = o as THREE.Mesh
    if (!m.isMesh || m.name === 'emotion_face') return
    m.geometry.computeBoundingBox()
    box.union(m.geometry.boundingBox!.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(toLocal, m.matrixWorld)))
  })
  if (box.isEmpty()) box.set(new THREE.Vector3(-10, -10, -10), new THREE.Vector3(10, 10, 10))

  // Forward (+X of the CAD frame = the host's parent frame) and up (+Z in CAD), expressed in the host frame.
  const parentQ = host.parent ? host.parent.getWorldQuaternion(new THREE.Quaternion()) : new THREE.Quaternion()
  const hostQinv = host.getWorldQuaternion(new THREE.Quaternion()).invert()
  const fwd = new THREE.Vector3(1, 0, 0).applyQuaternion(parentQ).applyQuaternion(hostQinv)
  const upHint = new THREE.Vector3(0, 0, 1).applyQuaternion(parentQ).applyQuaternion(hostQinv)

  const axes = ['x', 'y', 'z'] as const
  const a = axes.reduce((best, ax) => (Math.abs(fwd[ax]) > Math.abs(fwd[best]) ? ax : best), 'x' as (typeof axes)[number])
  const sign = Math.sign(fwd[a]) || 1
  const others = axes.filter(ax => ax !== a)
  const v = others.reduce((best, ax) => (Math.abs(upHint[ax]) > Math.abs(upHint[best]) ? ax : best), others[0])
  const u = others.find(ax => ax !== v)!

  const size = box.getSize(new THREE.Vector3())
  const centre = box.getCenter(new THREE.Vector3())
  const worldScale = host.getWorldScale(new THREE.Vector3()).x || 1 // host units per scene mm
  let width = size[u], height = size[v]
  if (sizeMm) {
    width = sizeMm[0] / worldScale
    height = sizeMm[1] / worldScale
  } else if (preview) {
    // Stand-in on the head: lower part of the front, clear of the forward-facing camera on top.
    width = size[u] * 0.72
    height = Math.min(size[v] * 0.46, width * 0.7)
  } else {
    width *= 0.96
    height *= 0.96
  }

  const normal = new THREE.Vector3(); normal[a] = sign
  const up = new THREE.Vector3(); up[v] = Math.sign(upHint[v]) || 1
  const right = new THREE.Vector3().crossVectors(up, normal)
  const position = centre.clone()
  position[a] = (sign > 0 ? box.max[a] : box.min[a]) + sign * (0.6 / worldScale)
  if (preview) position[v] -= (Math.sign(upHint[v]) || 1) * size[v] * 0.16
  const quaternion = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, up, normal))
  return { position, quaternion, width, height }
}

function firstMesh(host: THREE.Object3D, except: THREE.Object3D): THREE.Mesh | null {
  let found: THREE.Mesh | null = null
  host.traverse(o => { if (!found && (o as THREE.Mesh).isMesh && o !== except) found = o as THREE.Mesh })
  return found
}

/* ------------------------------------------------------------------ drawing */

/** Draws one frame of the face. Exported so a 2D preview (or a test) can reuse it. */
export function drawFace(ctx: CanvasRenderingContext2D, W: number, H: number, p: FaceParams, time: number) {
  ctx.clearRect(0, 0, W, H)
  // Screen: black glass with a faint teal rim.
  const r = Math.min(W, H) * 0.14
  roundRect(ctx, 2, 2, W - 4, H - 4, r)
  const bg = ctx.createLinearGradient(0, 0, 0, H)
  bg.addColorStop(0, '#04090b'); bg.addColorStop(1, '#010304')
  ctx.fillStyle = bg
  ctx.fill()
  ctx.lineWidth = 3
  ctx.strokeStyle = 'rgba(63,180,198,0.28)'
  ctx.stroke()

  ctx.save()
  roundRect(ctx, 2, 2, W - 4, H - 4, r)
  ctx.clip()
  ctx.shadowColor = TEAL
  ctx.shadowBlur = H * 0.06

  const bob = Math.sin(time * 1.6) * H * 0.006
  const eyeY = H * 0.42 - p.lookY * H * 0.06 + bob
  const eyeDX = W * 0.2
  const lookDX = p.lookX * W * 0.045
  const ew = W * 0.105 * p.eyeScale
  const eh = H * 0.34 * p.eyeScale

  for (const side of [-1, 1]) {
    const cx = W / 2 + side * eyeDX + lookDX
    const h = Math.max(eh * p.eyeOpen, H * 0.025)
    // Round (pill) eyes, fading out as the smile arcs fade in.
    ctx.globalAlpha = 1 - p.eyeSmile
    ctx.fillStyle = TEAL
    roundRect(ctx, cx - ew / 2, eyeY - h / 2, ew, h, Math.min(ew, h) / 2)
    ctx.fill()
    // Highlight.
    if (p.eyeOpen > 0.4) {
      ctx.globalAlpha = (1 - p.eyeSmile) * 0.7
      ctx.fillStyle = TEAL_HI
      ctx.beginPath()
      ctx.ellipse(cx - ew * 0.15, eyeY - h * 0.2, ew * 0.14, Math.min(h * 0.12, ew * 0.2), 0, 0, Math.PI * 2)
      ctx.fill()
    }
    // Happy arcs (^ ^).
    if (p.eyeSmile > 0.01) {
      ctx.globalAlpha = p.eyeSmile
      ctx.strokeStyle = TEAL
      ctx.lineWidth = ew * 0.3
      ctx.lineCap = 'round'
      ctx.beginPath()
      ctx.arc(cx, eyeY + ew * 0.35, ew * 0.55, Math.PI * 1.12, Math.PI * 1.88)
      ctx.stroke()
    }
    // Lids: a black wedge over the top of the eye, tilted for angry (+) or sad (-).
    if (p.lidLevel > 0.01) {
      ctx.globalAlpha = 1
      ctx.shadowBlur = 0
      ctx.fillStyle = '#020607'
      const top = eyeY - eh / 2 - H * 0.02
      const base = eyeY - eh / 2 + p.lidLevel * eh
      const tilt = p.lidAngle * eh * 0.32
      const inner = cx - side * ew * 0.9, outer = cx + side * ew * 0.9
      ctx.beginPath()
      ctx.moveTo(outer, top - H * 0.2)
      ctx.lineTo(inner, top - H * 0.2)
      ctx.lineTo(inner, base + tilt)
      ctx.lineTo(outer, base - tilt)
      ctx.closePath()
      ctx.fill()
      ctx.shadowBlur = H * 0.06
    }
  }
  ctx.globalAlpha = 1

  // Mouth: a curve that smiles or frowns, and opens into a shape.
  const mx = W / 2 + p.mouthX * W * 0.12 + lookDX * 0.4
  const my = H * 0.76 + bob
  const mw = (p.mouthWidth * W) / 2
  const curve = p.mouthCurve * H * 0.11
  const open = p.mouthOpen * H * 0.2
  ctx.strokeStyle = TEAL
  ctx.fillStyle = TEAL
  ctx.lineWidth = H * 0.045
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  ctx.moveTo(mx - mw, my - open * 0.35)
  ctx.quadraticCurveTo(mx, my + curve * 1.6 - open * 0.35, mx + mw, my - open * 0.35)
  if (open > H * 0.01) {
    ctx.quadraticCurveTo(mx, my + curve * 1.6 + open * 2.2, mx - mw, my - open * 0.35)
    ctx.globalAlpha = 0.9
    ctx.fill()
    ctx.globalAlpha = 1
  }
  ctx.stroke()

  // Thinking: a slow ellipsis beside the mouth.
  if (p.dots > 0.01) {
    for (let i = 0; i < 3; i++) {
      const phase = (time * 1.4 - i * 0.25) % 1.5
      ctx.globalAlpha = p.dots * (0.35 + 0.65 * Math.max(0, Math.sin(Math.min(phase, 1) * Math.PI)))
      ctx.beginPath()
      ctx.arc(W * 0.74 + i * W * 0.045, H * 0.22, H * 0.022, 0, Math.PI * 2)
      ctx.fill()
    }
  }
  // Sleepy: z's drifting up.
  if (p.zzz > 0.01) {
    ctx.font = `600 ${Math.round(H * 0.13)}px Outfit, system-ui, sans-serif`
    for (let i = 0; i < 3; i++) {
      const t = (time * 0.35 + i / 3) % 1
      ctx.globalAlpha = p.zzz * Math.sin(t * Math.PI)
      const s = 0.6 + i * 0.2
      ctx.save()
      ctx.translate(W * 0.73 + t * W * 0.1, H * 0.36 - t * H * 0.26)
      ctx.scale(s, s)
      ctx.fillText('z', 0, 0)
      ctx.restore()
    }
  }
  ctx.restore()
  ctx.globalAlpha = 1
}

function roundRect(ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  const rr = Math.max(0, Math.min(r, w / 2, h / 2))
  ctx.beginPath()
  ctx.moveTo(x + rr, y)
  ctx.arcTo(x + w, y, x + w, y + h, rr)
  ctx.arcTo(x + w, y + h, x, y + h, rr)
  ctx.arcTo(x, y + h, x, y, rr)
  ctx.arcTo(x, y, x + w, y, rr)
  ctx.closePath()
}
