# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""3D shots for a film, drawn on the graphics card by Blender in the background, without a window.

    blender --background --factory-startup --python blender_gl_film.py -- --shot shot.py --out frames \\
        --size 1280x720 --samples 64 --frames 0-47 --resume

Writes frames/0000.png, 0001.png ... Put letters and sound on them with film.py: c.image(k.still("frames/%04d.png", t, FPS)).
The shot is a Python file of one of two kinds. Both set FPS and SECONDS.

1. Shader shot, the fast way for shapes that a formula can describe. Blender only lends its graphics card.

    FPS, SECONDS = 24, 3
    LOOK = dict(exposure=1.0, vignette=0.2, grain=0.012)          # optional
    def camera(t): return dict(eye=(4, -6, 2), look=(0, 0, .5), lens=50, fstop=2.8, focus=None, unit=1.0)
    def light(t):  return dict(at=(-3, -4, 6), radius=1.2, color=(1, .95, .85), power=60)
    def values(t): return [math.sin(t), 0.4]                      # up to 64 numbers, V(0) and V(1) in the shader
    GLSL = '''
    float map(vec3 p){ return min(p.z, box(p - vec3(V(0), 0, .5), vec3(.5), .05)); }      // distance to the nearest surface
    void material(vec3 p, inout vec3 n, out vec3 color, out float rough, out float metal, out vec3 glow){
        color = p.z < .001 ? vec3(.8) : srgb(0xE9472D); rough = .4; metal = 0.; glow = vec3(0.); }
    vec3 sky(vec3 d){ return mix(vec3(.5), vec3(.75, .85, 1.), d.z * .5 + .5) * .6; }'''

   Light bounces, soft shadows, depth of field and motion blur come with it. z is up. Ready in the shader: T (seconds), V(i),
   rnd(), noise(p), box, capsule, smin, turn(angle) as a mat2, srgb(0xRRGGBB). For full control define
   vec3 shade(vec3 eye, vec3 dir) instead of the three functions, or vec3 pixel(vec2 p) for a flat picture (p.y from -1 to 1).

2. Scene shot, for meshes, text objects and files: build(scene) once, pose(scene, t) for each moment. EEVEE draws it.

    def build(scene): ...                                         # objects, materials, lights, scene.camera
    def pose(scene, t): scene.objects["Lid"].rotation_euler.x = t # moves objects; baked to keys, so motion blur works

   --engine CYCLES gives traced light at many times the cost. Try --samples 16 first and compare.

Frames appear under their final name only when complete, so a stopped run goes on with --resume.
Uses bpy, gpu, mathutils and numpy, which Blender brings. Tested with Blender 5.2.2 on an Apple M1 Pro (Metal).
"""

import argparse
import importlib.util
import math
import os
import re
import struct
import sys
import time
import traceback
import zlib
from pathlib import Path

try:
    import bpy
    import gpu
    import numpy as np
    from gpu_extras.batch import batch_for_shader
    from mathutils import Vector
except ImportError:
    if not {"-h", "--help"} & set(sys.argv):
        raise SystemExit("Start this inside Blender: blender --background --python blender_gl_film.py -- --shot shot.py --out frames")
    bpy = None

LIB = """
uint seed_;
uint mixed(uint x){ x ^= x >> 16; x *= 0x85ebca6bu; x ^= x >> 13; x *= 0xc2b2ae35u; return x ^ (x >> 16); }
float rnd(){ seed_ += 0x9E3779B9u; return float(mixed(seed_) >> 8) / 16777216.0; }
#define T C[0].x
float V(int i){ return P[i / 4][i % 4]; }
vec3 srgb(int c){ return pow(vec3((c >> 16) & 255, (c >> 8) & 255, c & 255) / 255.0, vec3(2.2)); }
float cell(vec3 i){ ivec3 q = ivec3(i); return float(mixed(uint(q.x) * 73856093u ^ uint(q.y) * 19349663u ^ uint(q.z) * 83492791u) >> 8) / 16777216.0; }
float noise(vec3 p){
    vec3 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(cell(i), cell(i + vec3(1,0,0)), f.x), mix(cell(i + vec3(0,1,0)), cell(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(cell(i + vec3(0,0,1)), cell(i + vec3(1,0,1)), f.x), mix(cell(i + vec3(0,1,1)), cell(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float box(vec3 p, vec3 half_, float r){ vec3 q = abs(p) - half_ + r; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - r; }
float capsule(vec3 p, vec3 a, vec3 b, float r){ vec3 q = p - a, d = b - a; return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0)) - r; }
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25; }
mat2 turn(float a){ float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }
"""

TRACER = """
const float FAR = 200.0;
float march(vec3 o, vec3 d, float far){
    float t = 0.0;
    for (int i = 0; i < STEPS; i++){ float s = map(o + d * t); if (s < 0.0004 + 0.0004 * t) return t; t += s; if (t > far) break; }
    return -1.0;
}
vec3 facing(vec3 p){
    vec2 e = vec2(0.0006, -0.0006);
    return normalize(e.xyy * map(p + e.xyy) + e.yyx * map(p + e.yyx) + e.yxy * map(p + e.yxy) + e.xxx * map(p + e.xxx));
}
vec3 around(vec3 n){                                             // a direction from a diffuse surface
    float a = 6.2831853 * rnd(), z = 2.0 * rnd() - 1.0; vec3 q = n + vec3(sqrt(max(0.0, 1.0 - z * z)) * vec2(cos(a), sin(a)), z);
    return dot(q, q) < 1e-6 ? n : normalize(q);
}
vec3 shade(vec3 o, vec3 d){
    vec3 sum = vec3(0.0), left = vec3(1.0);
    for (int bounce = 0; bounce < BOUNCES; bounce++){
        float t = march(o, d, FAR);
        if (t < 0.0){ sum += left * sky(d); break; }
        vec3 p = o + d * t, n = facing(p), color, glow; float rough, metal;
        material(p, n, color, rough, metal, glow);
        sum += left * glow;
        float edge = pow(clamp(1.0 + dot(d, n), 0.0, 1.0), 5.0);
        vec3 mirror = mix(vec3(0.04), color, metal); mirror += (max(vec3(1.0 - rough), mirror) - mirror) * edge;
        float chance = clamp(max(mirror.x, max(mirror.y, mirror.z)), 0.12, 1.0); if (metal > 0.99) chance = 1.0;
        o = p + n * 0.003;
        vec3 to = C[4].xyz + C[4].w * around(normalize(p - C[4].xyz)) - o; float far = length(to); to /= far;
        float faces = dot(n, to);
        if (faces > 0.0 && march(o, to, far - C[4].w * 0.1) < 0.0){
            vec3 h = normalize(to - d); float a = max(rough * rough, 0.02), nh = max(dot(n, h), 0.0), q = nh * nh * (a * a - 1.0) + 1.0;
            float shine = a * a / (3.14159 * q * q) / (4.0 * max(0.08, max(dot(h, to), 0.0) * max(dot(h, to), 0.0)) * (rough + 0.5));
            sum += left * C[5].xyz * faces / (far * far) * (color * (1.0 - metal) / 3.14159 + mirror * min(shine, 40.0));
        }
        if (rnd() < chance){                                     // the shiny layer: a mirror whose direction scatters with roughness
            vec3 r = reflect(d, n); d = normalize(mix(r, around(r), rough * rough));
            if (dot(d, n) <= 0.0) break;
            left *= mirror / chance;
        } else { left *= color * (1.0 - metal) * (1.0 - mirror) / (1.0 - chance); d = around(n); }
        float keep = max(left.x, max(left.y, left.z)); if (keep < 0.02) break;
    }
    return sum;
}
"""

RAYS = """
void main(){
    seed_ = mixed(uint(gl_FragCoord.x) + 8191u * uint(gl_FragCoord.y) + 131071u * uint(C[0].y)) + uint(C[0].z) * 7919u;
    vec2 p = (gl_FragCoord.xy + vec2(rnd(), rnd()) - 0.5 * RES) / (0.5 * RES.y);
#ifdef FLAT
    vec3 x = pixel(p);
#else
    vec3 f = normalize(C[2].xyz - C[1].xyz), r = normalize(cross(f, vec3(0, 0, 1))), u = cross(r, f);
    vec3 d = normalize(f * C[1].w + (r * p.x + u * p.y));
    float a = 6.2831853 * rnd(); vec2 lens = sqrt(rnd()) * C[2].w * vec2(cos(a), sin(a));
    vec3 eye = C[1].xyz + r * lens.x + u * lens.y, at = C[1].xyz + d * C[3].x / dot(d, f);
    vec3 x = shade(eye, normalize(at - eye));
#endif
    bool good = x.x + x.y + x.z >= 0.0 && x.x + x.y + x.z < 1e8;   // one bad number would stay in the average for ever
    col = vec4(good ? min(x, vec3(12.0)) : vec3(0.0), good ? 1.0 : 0.0);
}
"""

ADD = """
void main(){ ivec2 q = ivec2(gl_FragCoord.xy); vec4 a = texelFetch(fresh, q, 0);
    col = C[0].x < 1.5 ? a : mix(texelFetch(old, q, 0), a, 1.0 / C[0].x); }   // the first exposure replaces: new memory holds noise
"""

FINISH = """
void main(){
    seed_ = mixed(uint(gl_FragCoord.x) + 8191u * uint(gl_FragCoord.y)) + uint(C[0].x) * 15485863u;
    vec4 a = texelFetch(sum, ivec2(gl_FragCoord.xy), 0);
    vec3 x = a.rgb / max(a.a, 1e-3) * C[0].y;
    vec2 p = uv * 2.0 - 1.0; x *= 1.0 - C[0].z * dot(p, p) * 0.5;
    const float knee = 0.7;                                       // colors stay as chosen up to here, light above it rolls off
    x = mix(x, knee + (1.0 - knee) * (1.0 - exp(-(x - knee) / (1.0 - knee))), step(knee, x));
    x = pow(clamp(x, 0.0, 1.0), vec3(1.0 / 2.2));
    float g = (rnd() + rnd() + rnd() + rnd() - 2.0) * 1.7, l = dot(x, vec3(0.3, 0.6, 0.1));
    x += g * C[0].w * (0.35 + 2.6 * l * (1.0 - l)) + (rnd() - 0.5) / 255.0;
    col = vec4(clamp(x, 0.0, 1.0), 1.0);
}
"""


class Target:
    def __init__(self, w, h, form="RGBA32F"):
        self.w, self.h, self.off = w, h, gpu.types.GPUOffScreen(w, h, format=form)

    def read(self, whole=True):
        with self.off.bind():
            size = (self.w, self.h) if whole else (1, 1)
            data = gpu.state.active_framebuffer_get().read_color(0, 0, *size, 4, 0, "UBYTE" if whole else "FLOAT")
        return np.frombuffer(data, "u1").reshape(self.h, self.w, 4)[::-1, :, :3] if whole else None


class Program:
    """A shader over the whole picture. It reads uv, RES, P[16], C[6] and its textures, and writes col."""

    def __init__(self, source, textures=(), user=False):
        info, between = gpu.types.GPUShaderCreateInfo(), gpu.types.GPUStageInterfaceInfo(f"between{id(self)}")
        between.smooth("VEC2", "uv")
        info.vertex_in(0, "VEC2", "pos")
        info.vertex_out(between)
        info.push_constant("VEC4", "C", 6)
        if user:
            info.push_constant("VEC4", "P", 16)
        info.push_constant("VEC2", "RES")
        for i, name in enumerate(textures):
            info.sampler(i, "FLOAT_2D", name)
        info.fragment_out(0, "VEC4", "col")
        info.vertex_source("void main(){ uv = pos * 0.5 + 0.5; gl_Position = vec4(pos, 0.0, 1.0); }")
        info.fragment_source((LIB if user else LIB.replace("float V(int i){ return P[i / 4][i % 4]; }\n", "")) + source)
        self.shader, self.user = gpu.shader.create_from_info(info), user
        self.batch = batch_for_shader(self.shader, "TRIS", {"pos": [(-1, -1), (3, -1), (-1, 3)]})

    def __call__(self, target, own, values=(), **textures):
        def fill(name, rows, x):
            x = np.resize(np.r_[np.ravel(x), np.zeros(rows * 4)], rows * 4).astype("f4")
            self.shader.uniform_vector_float(self.shader.uniform_from_name(name), gpu.types.Buffer("FLOAT", rows * 4, x), 4, rows)
        with target.off.bind():
            gpu.state.blend_set("NONE")
            self.shader.bind()
            fill("C", 6, own)
            if self.user:
                fill("P", 16, values)
            self.shader.uniform_float("RES", (target.w, target.h))
            for name, other in textures.items():
                self.shader.uniform_sampler(name, other.off.texture_color)
            self.batch.draw(self.shader)


def write_png(path, x):
    """8-bit RGB. The final name appears only when the file is complete."""
    h, w = x.shape[:2]
    rows = np.zeros((h, w * 3 + 1), "u1")
    rows[:, 0] = 1                                                # each byte as the difference to the pixel on its left
    rows[:, 1:] = x.reshape(h, -1)
    rows[:, 4:] -= x.reshape(h, -1)[:, :-3]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))  # noqa: E731
    part = path.with_suffix(".part")
    part.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"sRGB", b"\0")
                     + chunk(b"IDAT", zlib.compress(rows.tobytes(), 3)) + chunk(b"IEND", b""))
    part.replace(path)


class ShaderShot:
    def __init__(self, shot, w, h, fps, samples, shutter):
        try:
            gpu.init()
        except (SystemError, AttributeError) as error:
            raise SystemExit(f"Blender could not start the graphics card in the background ({error}). It needs Blender 5.2 or later and a machine with a GPU.")
        has = lambda name: re.search(rf"\bvec3\s+{name}\s*\(", shot.GLSL)  # noqa: E731
        limits = f"\n#define STEPS {getattr(shot, 'STEPS', 110)}\n#define BOUNCES {getattr(shot, 'BOUNCES', 4)}\n"
        middle = "\n#define FLAT\n" if has("pixel") else "" if has("shade") else TRACER
        self.rays = Program(limits + shot.GLSL + middle + RAYS, user=True)
        self.add, self.finish = Program(ADD, ("old", "fresh")), Program(FINISH, ("sum",))
        self.one, self.now, self.next, self.done = Target(w, h), Target(w, h), Target(w, h), Target(w, h, "RGBA8")
        self.shot, self.fps, self.samples, self.shutter = shot, fps, samples, shutter
        print("graphics card:", gpu.platform.renderer_get(), gpu.platform.backend_type_get())

    def own(self, t, f, i):
        cam = {"eye": (4, -6, 2), "look": (0, 0, 0.5), "lens": 50, "fstop": 0, "focus": None, "unit": 1.0} | (self.shot.camera(t) if hasattr(self.shot, "camera") else {})
        key = {"at": (-3, -4, 6), "radius": 1.0, "color": (1, 1, 1), "power": 60} | (self.shot.light(t) if hasattr(self.shot, "light") else {})
        zoom = cam["lens"] / 18 * self.one.w / self.one.h         # a 36 mm wide picture, measured in half heights
        blur = cam["lens"] / 1000 / cam["fstop"] / 2 / cam["unit"] if cam["fstop"] else 0   # radius of the lens opening
        focus = cam["focus"] or math.dist(cam["eye"], cam["look"])
        return [t, i, f, 0, *cam["eye"], zoom, *cam["look"], blur, focus, 0, 0, 0, *key["at"], key["radius"], *(c * key["power"] for c in key["color"]), 0]

    def __call__(self, f):
        last = getattr(self.shot, "SECONDS", 1e9) - 1e-6
        for i in range(self.samples):
            t = min(last, max(0.0, (f + self.shutter * ((i + 0.5) / self.samples - 0.5)) / self.fps))
            self.rays(self.one, self.own(t, f, i), self.shot.values(t) if hasattr(self.shot, "values") else ())
            self.add(self.next, [i + 1], old=self.now, fresh=self.one)
            self.now, self.next = self.next, self.now
            if i % 4 == 3:
                self.now.read(False)                              # wait, so work does not pile up and freeze the screen of the computer
        look = {"exposure": 1.0, "vignette": 0.0, "grain": 0.0} | getattr(self.shot, "LOOK", {})
        self.finish(self.done, [f, look["exposure"], look["vignette"], look["grain"]], sum=self.now)
        return self.done.read()


class SceneShot:
    def __init__(self, shot, w, h, fps, samples, shutter, engine, frames):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = self.scene = bpy.context.scene
        scene.world = bpy.data.worlds.new("World")
        r = scene.render
        r.engine = "CYCLES" if engine == "CYCLES" else "BLENDER_EEVEE"
        r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, round(fps)
        scene.view_settings.view_transform = "Standard"           # chosen colors stay as chosen; build() may set "AgX"
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
        r.use_motion_blur, r.motion_blur_shutter = shutter > 0, shutter
        if engine == "CYCLES":
            scene.cycles.samples, scene.cycles.use_denoising = samples, True
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
                try:
                    prefs.compute_device_type = kind
                except TypeError:
                    continue
                prefs.get_devices()
                if any(d.type == kind for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == kind
                    scene.cycles.device = "GPU"
                    print("Cycles on", kind)
                    break
        else:
            scene.eevee.taa_render_samples = samples
        shot.build(scene)
        if scene.camera is None:
            raise SystemExit("build(scene) must set scene.camera")
        if hasattr(shot, "pose"):   # Motion blur looks at the moments beside a frame, which only keyframes can answer
            for f in range(min(frames) - 1, max(frames) + 2):
                shot.pose(scene, max(0.0, f / fps))
                for ob in scene.objects:
                    turn = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(ob.rotation_mode, "rotation_euler")
                    for path in ("location", turn, "scale"):
                        ob.keyframe_insert(path, frame=f)
            for action in bpy.data.actions:
                for layer in action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for curve in bag.fcurves:
                                for key in curve.keyframe_points:
                                    key.interpolation = "LINEAR"

    def __call__(self, f, path):
        self.scene.frame_set(f)
        part = path.with_name("part-" + path.name)
        self.scene.render.filepath = str(part)
        bpy.ops.render.render(write_still=True)
        part.replace(path)


def main():
    a = argparse.ArgumentParser(prog="blender --background --python blender_gl_film.py --", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--shot", required=True, type=Path)
    a.add_argument("--out", required=True, type=Path, help="folder for the numbered pictures")
    a.add_argument("--size", default="1280x720")
    a.add_argument("--fps", type=float, help="default: FPS of the shot")
    a.add_argument("--frames", help="such as 0-47 or 0,12,40 (default: the whole shot)")
    a.add_argument("--samples", type=int, default=32, help="exposures for each picture (default: %(default)s)")
    a.add_argument("--shutter", type=float, default=0.5, help="share of a frame that is exposed; 0 for no motion blur")
    a.add_argument("--engine", choices=("EEVEE", "CYCLES"), default="EEVEE", help="for scene shots")
    a.add_argument("--resume", action="store_true", help="keep the pictures that exist")
    a = a.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    if not a.shot.is_file():
        raise SystemExit(f"No shot {a.shot}")
    w, h = (int(v) // 2 * 2 for v in a.size.split("x"))
    spec = importlib.util.spec_from_file_location("the_shot", a.shot)
    shot = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(a.shot.resolve().parent))
    spec.loader.exec_module(shot)
    if hasattr(shot, "GLSL") == hasattr(shot, "build"):
        raise SystemExit(f"{a.shot} must define GLSL (a shader shot) or build(scene) (a scene shot), one of the two")
    fps = a.fps or shot.FPS
    if a.frames:
        frames = [f for part in a.frames.split(",") for lo, _, hi in [part.partition("-")] for f in range(int(lo), int(hi or lo) + 1)]
    else:
        frames = list(range(round(shot.SECONDS * fps)))
    a.out.mkdir(parents=True, exist_ok=True)
    todo = [f for f in frames if not (a.resume and (a.out / f"{f:04d}.png").exists())]
    print(f"{len(todo)} of {len(frames)} pictures to make, {w}x{h}, {a.samples} samples")
    if not todo:
        return
    began = time.time()
    draw = ShaderShot(shot, w, h, fps, a.samples, a.shutter) if hasattr(shot, "GLSL") else SceneShot(shot, w, h, fps, a.samples, a.shutter, a.engine, todo)
    ready, light = time.time(), []
    for f in todo:
        path = a.out / f"{f:04d}.png"
        if isinstance(draw, ShaderShot):
            x = draw(f)
            light.append(x.mean())
            write_png(path, x)
        else:
            draw(f, path)
    took = time.time() - ready
    print(f"DONE {len(todo)} pictures in {a.out}: ready after {ready - began:.1f} s, then {took / len(todo):.2f} s a picture"
          + (f", mean brightness {min(light):.0f} to {max(light):.0f} of 255" if light else ""))
    if light and max(light) < 3:
        print("The pictures are almost black: check the camera, the light and the shader")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as stop:
        if stop.code:
            print(stop.code, file=sys.stderr)
        sys.stdout.flush()
        os._exit(1 if stop.code else 0)
    except Exception:   # Blender would go on and report success
        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
