# SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
"""Example shader shot, 4 seconds: a falling row of tiles stops at the one that stands.

blender --background --factory-startup --python ../scripts/blender_gl_film.py -- --shot example_shot.py --out frames --samples 96
"""

import math

FPS, SECONDS = 24, 4
LOOK = dict(exposure=1.15, vignette=0.18, grain=0.012)
COUNT, TALL, THICK, GAP = 12, 1.0, 0.16, 0.34                    # the last tile is the red one
START, BEAT = 0.4, 0.13                                          # one tile starts the next after BEAT seconds
HIT = START + (COUNT - 1) * BEAT                                 # the wave reaches the red tile


def values(t):
    """The lean of every tile. Each one rests on its neighbor, so none passes through another."""
    since = t - HIT
    lean = [0.05 * math.exp(-since * 5) * math.sin(since * 16) ** 2 if since > 0 else 0.0]   # red is pushed, and stays
    for i in reversed(range(COUNT - 1)):
        since = (t - START) / BEAT - i
        touch = math.asin(GAP / TALL)
        lean.insert(0, touch * max(0, since) if since < 1 else       # falls until it touches, then follows
                    lean[0] + math.asin(((GAP + THICK) * math.cos(lean[0]) - THICK) / TALL))
    return lean


def camera(t):
    p = min(1, max(0, (t - 0.3) / 2.1))
    x = 2.4 + 1.8 * p * p * (3 - 2 * p)                          # slow: light and dark tiles racing past would flicker
    return dict(eye=(x + 2.0 - 0.5 * p, -5.6, 1.5), look=(x + 0.4, 0, 0.72), lens=50, fstop=1.4, unit=0.12)   # a unit is 12 cm: toys


def light(t):
    x = camera(t)["look"][0]
    return dict(at=(x - 2.5, -3.0, 6.0), radius=1.0, color=(1.0, 0.92, 0.80), power=75)


GLSL = """
const float PITCH = 0.50, THICK = 0.16; const int RED = 11;
int hit_;
float map(vec3 p){
    float d = p.z; hit_ = -1;
    int near = int(floor(p.x / PITCH));
    for (int i = max(0, near - 3); i <= min(RED, near + 1); i++){
        vec3 q = p - vec3(float(i) * PITCH + THICK, 0.0, 0.0);    // a tile turns about its lower front edge
        q.xz = turn(V(i)) * q.xz;
        float b = box(q - vec3(-THICK * 0.5, 0.0, 0.5), vec3(THICK * 0.5, 0.27, 0.5), 0.025);
        if (b < d){ d = b; hit_ = i; }
    }
    return min(d, 0.4);                                           // only near tiles are measured, so take short steps
}
void material(vec3 p, inout vec3 n, out vec3 color, out float rough, out float metal, out vec3 glow){
    map(p);
    glow = vec3(0.0); metal = 0.0; rough = 0.3;
    color = hit_ == RED ? srgb(0xE5391F) : hit_ % 2 == 0 ? srgb(0x1F5C57) : srgb(0xF4ECDC);
    if (hit_ < 0){                                                // the floor turns into the backdrop, so there is no horizon
        float far = smoothstep(0.5, 9.0, p.y); rough = 0.8;
        color = srgb(0xF0C9A8) * (1.0 - far); glow = srgb(0xF3B98F) * far * 0.85;
    }
}
vec3 sky(vec3 d){ return mix(vec3(0.95, 0.60, 0.40), vec3(0.75, 0.82, 0.90), smoothstep(-0.1, 0.8, d.z)) * 0.7; }
"""
