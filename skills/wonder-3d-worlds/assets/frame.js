// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// The order that water and fog need: solid things first, a copy of what lies behind the water, water, fog, screen.
// Water is drawn into the same multisampled picture as the rest, with the real depth test, so posts and stones that
// stand in it keep smooth edges. For WebGLRenderer, written against three 0.186.
import {DepthTexture, HalfFloatType, LinearFilter, Mesh, NearestFilter, OrthographicCamera, PlaneGeometry, Scene, ShaderMaterial, Vector2, WebGLRenderTarget} from 'three';

const whole = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0,1);}';

export class Frame {
  /** `maxPixels` keeps large screens at a price that the graphics card can pay; `samples` 0 turns multisampling off, for phones. */
  constructor(renderer, {samples = 4, maxPixels = 3.2e6, fog = null} = {}) {
    if (!renderer.extensions.has('EXT_color_buffer_float') && !renderer.extensions.has('EXT_color_buffer_half_float')) throw new Error('This device cannot draw into half-float pictures. Show a still picture instead.');
    Object.assign(this, {renderer, maxPixels, fog, size: new Vector2(1, 1)});
    const make = count => {
      const target = new WebGLRenderTarget(1, 1, {type: HalfFloatType, samples: count, minFilter: LinearFilter, magFilter: LinearFilter});
      target.depthTexture = new DepthTexture(1, 1);
      target.depthTexture.minFilter = target.depthTexture.magFilter = NearestFilter;
      return target;
    };
    this.main = make(Math.min(samples, renderer.capabilities.maxSamples));
    this.behind = make(0);
    this.camera = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new Mesh(new PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.stage = new Scene().add(this.quad);
    const sources = {tColour: {value: this.main.texture}, tDepth: {value: this.main.depthTexture}};
    this.copy = new ShaderMaterial({
      uniforms: sources, vertexShader: whole, depthFunc: 7, toneMapped: false, // 7: AlwaysDepth
      fragmentShader: 'varying vec2 vUv;uniform sampler2D tColour,tDepth;void main(){gl_FragColor=texture2D(tColour,vUv);gl_FragDepth=texture2D(tDepth,vUv).r;}',
    });
    this.show = new ShaderMaterial({
      uniforms: {...sources, ...fog?.uniforms}, vertexShader: whole, depthTest: false, depthWrite: false,
      fragmentShader: `varying vec2 vUv;uniform sampler2D tColour;${fog ? fog.glsl : 'uniform sampler2D tDepth;'}
        void main(){gl_FragColor=vec4(texture2D(tColour,vUv).rgb,1);${fog ? 'gl_FragColor.rgb=applyFog(gl_FragColor.rgb,vUv);' : ''}
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
  }
  /** Width and height of the canvas in CSS pixels. */
  resize(width, height, ratio = Math.min(devicePixelRatio, 2)) {
    const pixels = Math.min(ratio, Math.sqrt(this.maxPixels / (width * height)));
    this.renderer.setPixelRatio(pixels);
    this.renderer.setSize(width, height, false);
    this.renderer.getDrawingBufferSize(this.size);
    this.main.setSize(this.size.x, this.size.y);
    this.behind.setSize(this.size.x, this.size.y);
    this.fog?.resize(this.size.x, this.size.y);
  }
  draw(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.stage, this.camera);
  }
  /** `scene` holds the solid things. The waters live outside it, in `waters`. */
  render(scene, camera, waters = []) {
    const {renderer} = this, {autoClear} = renderer, shadows = renderer.shadowMap.autoUpdate;
    camera.updateMatrixWorld();
    scene.updateMatrixWorld();
    const seen = waters.filter(w => w.visible && w.inView(camera));
    for (const water of seen) {
      water.reflect(renderer, scene, camera);
      renderer.shadowMap.autoUpdate = false; // the first pass of the frame drew the shadows
    }
    renderer.setRenderTarget(this.main);
    renderer.render(scene, camera);
    if (seen.length) {
      this.draw(this.copy, this.behind);
      renderer.autoClear = false;
      for (const water of seen) {
        water.prepare(camera, this.behind, this.size);
        renderer.setRenderTarget(this.main);
        renderer.render(water, camera);
      }
      renderer.autoClear = autoClear;
    }
    if (this.fog) {
      this.fog.prepare(camera, this.main.depthTexture);
      this.draw(this.fog.material, this.fog.target);
    }
    this.draw(this.show, null);
    renderer.shadowMap.autoUpdate = shadows;
  }
}
