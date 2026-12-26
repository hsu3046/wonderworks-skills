// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// One wind for the whole place. Leaves, grass, water and fog read the same gusts, so a gust that darkens the pond
// reaches the tree behind it a moment later. Plain GLSL, so it works in any WebGL material.
import {MeshDepthMaterial, Vector2, Vector4} from 'three';

/** Declares the uniforms and `gustAt(place)`: around 1, near .2 in a lull and near 1.9 at the head of a gust. */
export const windGLSL = /* glsl */`
uniform vec4 uWind; // direction x and z, metres a second, gustiness 0 to 1
uniform vec2 uWindTravel; // how far the air has moved
uniform float uWindTime;
float windHash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float windNoise(vec2 p){
  vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(windHash(i),windHash(i+vec2(1,0)),f.x),mix(windHash(i+vec2(0,1)),windHash(i+vec2(1,1)),f.x),f.y);
}
float gustAt(vec2 p){
  vec2 q=p-uWindTravel;q=vec2(dot(q,uWind.xy),dot(q,vec2(-uWind.y,uWind.x)));
  float n=windNoise(q*vec2(.05,.085))*.62+windNoise(q*vec2(.15,.24)+31.7)*.38;
  return mix(1.,.2+1.7*smoothstep(.2,.8,n),uWind.w);
}
// Metres that something carried by the tree at \`trunk\` moves. Every bough and the trunk itself must use the same trunk, or they part.
vec3 windCarry(vec2 trunk,float reach){
  float push=min(uWind.z*uWind.z/36.,2.5)*gustAt(trunk),phase=windHash(floor(trunk*7.))*6.28;
  return vec3(uWind.x,0,uWind.y)*reach*push*(.6+.4*sin(uWindTime*1.7+phase))+vec3(-uWind.y,0,uWind.x)*reach*push*.3*sin(uWindTime*1.1+phase*2.);
}`;

export class Wind {
  /** `speed` in metres a second; `heading` in radians, 0 blows towards +x and a quarter turn towards +z. */
  constructor(speed = 3, heading = 0, gustiness = .75) {
    this.speed = this.felt = speed;
    this.heading = this.facing = heading;
    this.uniforms = {uWind: {value: new Vector4(0, 0, speed, gustiness)}, uWindTravel: {value: new Vector2()}, uWindTime: {value: 0}};
    this.update(0);
  }
  /** Call once a frame with the seconds that passed. The air needs a moment to follow a new speed. */
  update(seconds) {
    const follow = 1 - Math.exp(-seconds / 1.6), {uWind: {value: wind}, uWindTravel: {value: travel}, uWindTime} = this.uniforms;
    this.felt += (this.speed - this.felt) * follow;
    this.facing += Math.atan2(Math.sin(this.heading - this.facing), Math.cos(this.heading - this.facing)) * follow;
    wind.x = Math.cos(this.facing);
    wind.y = Math.sin(this.facing);
    wind.z = this.felt;
    const pace = (this.felt * .9 + .5) * seconds;
    travel.x += wind.x * pace;
    travel.y += wind.y * pace;
    uWindTime.value += seconds;
  }
}

/**
 * Lets the InstancedMesh that holds the trunks lean with its boughs, shadow included. A point `h` metres up the model
 * moves `give * h * h` metres in a 6 m/s wind: give each bough of foliage.js the same number as its `carry`.
 */
export function bendTrunks(trunks, wind, give = .02) {
  const patch = shader => {
    Object.assign(shader.uniforms, wind.uniforms);
    shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${windGLSL}`).replace('#include <begin_vertex>', `#include <begin_vertex>
      {vec3 lean=windCarry(instanceMatrix[3].xz,transformed.y*transformed.y*${give.toFixed(5)}),a=instanceMatrix[0].xyz,b=instanceMatrix[1].xyz,c=instanceMatrix[2].xyz;
      transformed+=vec3(dot(lean,a)/dot(a,a),dot(lean,b)/dot(b,b),dot(lean,c)/dot(c,c));}`);
  };
  trunks.customDepthMaterial = new MeshDepthMaterial();
  for (const material of [trunks.material, trunks.customDepthMaterial]) {
    material.onBeforeCompile = patch;
    material.customProgramCacheKey = () => `trunk ${give}`;
  }
}
