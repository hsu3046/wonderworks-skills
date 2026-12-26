// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Draws the light that scripts/bake_lightmap.py or scripts/bake_vertex_light.py stored. Sky, bounced sun and lamps
// stay apart, so evening can fall and lamps can go on without a second bake. The sun itself stays a real
// DirectionalLight with a shadow map. For WebGLRenderer; WebGPURenderer does not run onBeforeCompile and needs the
// same few lines in TSL. Written against three 0.186.
import {Color, LinearFilter, NoColorSpace, TextureLoader, Vector3} from 'three';

const read = {
  packed: `vec3 baked=texture2D(tBaked,vBakedUv).rgb;baked*=baked*uBakedMax[0];
    vec3 bakedSky=vec3(baked.r),bakedSun=vec3(baked.g),bakedLamp=vec3(baked.b);`,
  colour: `vec3 bakedSky=texture2D(tBaked,vBakedUv).rgb,bakedSun=texture2D(tBakedSun,vBakedUv).rgb,bakedLamp=texture2D(tBakedLamp,vBakedUv).rgb;
    bakedSky*=bakedSky*uBakedMax[0];bakedSun*=bakedSun*uBakedMax[1];bakedLamp*=bakedLamp*uBakedMax[2];`,
  vertex: 'vec3 bakedSky=vBakedSky,bakedSun=vec3(0),bakedLamp=vBakedLamp;',
};

export class BakedLight {
  /**
   * `maps` comes from `loadBakedLight`; leave it out for light stored in the attributes _sky and _lamp.
   * The three colours are the light itself, linear, and may be changed at any time.
   */
  constructor(maps) {
    this.mode = maps ? maps.mode : 'vertex';
    this.sky = new Color(.55, .7, 1);
    this.sun = new Color(1, .9, .75).multiplyScalar(3);
    this.lamp = new Color(1, .62, .3);
    this.uniforms = {
      uBakedSky: {value: this.sky}, uBakedSun: {value: this.sun}, uBakedLamp: {value: this.lamp}, uBakedMax: {value: maps?.max ?? [new Vector3(), new Vector3(), new Vector3()]},
      tBaked: {value: maps?.textures[0] ?? null}, tBakedSun: {value: maps?.textures[1] ?? null}, tBakedLamp: {value: maps?.textures[2] ?? null},
    };
  }
  /** Patches every standard or physical material below `root`. Meshes without the baked data are left alone and returned. */
  apply(root) {
    const wanted = this.mode === 'vertex' ? '_sky' : 'uv1', without = [];
    root.traverse(o => {
      if (!o.isMesh) return;
      if (!o.geometry.attributes[wanted]) return void without.push(o);
      for (const m of [o.material].flat()) this.patch(m);
    });
    return without;
  }
  patch(material) {
    if (material.userData.baked) return;
    material.userData.baked = true;
    const before = material.onBeforeCompile, key = material.customProgramCacheKey(), vertex = this.mode === 'vertex';
    material.customProgramCacheKey = () => `${key} baked ${this.mode}`;
    material.onBeforeCompile = (shader, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, this.uniforms);
      const varying = vertex ? 'varying vec3 vBakedSky,vBakedLamp;' : 'varying vec2 vBakedUv;';
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', `#include <common>\n${varying}\n${vertex ? 'attribute vec3 _sky,_lamp;' : '#ifndef USE_UV1\nattribute vec2 uv1;\n#endif'}`)
        .replace('#include <uv_vertex>', `#include <uv_vertex>\n${vertex ? 'vBakedSky=_sky;vBakedLamp=_lamp;' : 'vBakedUv=uv1;'}`);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${varying}\nuniform vec3 uBakedSky,uBakedSun,uBakedLamp,uBakedMax[3];uniform sampler2D tBaked,tBakedSun,tBakedLamp;`)
        // The bake replaces ambient light and the diffuse half of the environment map; adding it to them would light everything twice.
        // What the bake says about open sky also dims the reflection of the sky, or a dark room gets shiny floors.
        .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
          {
            ${read[this.mode]}
            irradiance=PI*(bakedSky*uBakedSky+bakedSun*uBakedSun+bakedLamp*uBakedLamp);
            iblIrradiance=vec3(0);
            float bakedOpen=.5+.5*(vec4(normal,0.)*viewMatrix).y;
            #if defined( RE_IndirectSpecular )
              radiance*=clamp(dot(bakedSky,vec3(.333))/max(bakedOpen,.15),0.,1.);
            #endif
          }`);
    };
    material.needsUpdate = true;
  }
}

/** Reads the JSON that bake_lightmap.py wrote, and the pictures next to it. */
export async function loadBakedLight(url) {
  const info = await (await fetch(url)).json(), loader = new TextureLoader(), folder = url.slice(0, url.lastIndexOf('/') + 1);
  const names = info.maps.light ? ['light'] : ['sky', 'sun', 'lamps'];
  const textures = await Promise.all(names.map(async name => {
    const map = info.maps[name] ?? info.maps.sky, texture = await loader.loadAsync(folder + map.file);
    texture.flipY = false;
    texture.colorSpace = NoColorSpace;
    // No mipmaps: a small mip would mix islands that are neighbours in the picture but not in the place.
    texture.generateMipmaps = false;
    texture.minFilter = LinearFilter;
    return texture;
  }));
  return {mode: info.maps.light ? 'packed' : 'colour', textures, max: [0, 1, 2].map(i => new Vector3(...(info.maps[names[i] ?? 'light']?.max ?? [0, 0, 0])))};
}
