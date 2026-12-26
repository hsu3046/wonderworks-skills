// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Ground fog that lies in a layer, drifts with the wind and passes behind and in front of things, plus the haze that
// ties near ground to a far backdrop, plus the glow of lamps in damp air. Give it to frame.js.
// For WebGLRenderer, written against three 0.186.
import {Color, Data3DTexture, HalfFloatType, LinearFilter, Matrix4, NearestFilter, RedFormat, RepeatWrapping, ShaderMaterial, Vector2, Vector3, Vector4, WebGLRenderTarget} from 'three';
import {windGLSL} from './wind.js';

/** Soft lumps that repeat in all three directions. */
function lumps(size = 48) {
  const data = new Uint8Array(size ** 3), layers = [[4, .55], [8, .3], [16, .15]].map(([n, weight], s) => {
    let state = 11 + s * 97;
    return {n, weight, values: Float32Array.from({length: n ** 3}, () => (state = state * 16807 % 2147483647) / 2147483647)};
  });
  for (let z = 0, i = 0; z < size; z++) for (let y = 0; y < size; y++) for (let x = 0; x < size; x++, i++) {
    let sum = 0;
    for (const {n, weight, values} of layers) {
      const p = [x, y, z].map(v => v / size * n), a = p.map(Math.floor), f = p.map((v, k) => { const t = v - a[k]; return t * t * (3 - 2 * t); });
      for (let c = 0; c < 8; c++) {
        const o = [c & 1, c >> 1 & 1, c >> 2], q = o.map((v, k) => (a[k] + v) % n);
        sum += weight * values[(q[2] * n + q[1]) * n + q[0]] * o.reduce((w, v, k) => w * (v ? f[k] : 1 - f[k]), 1);
      }
    }
    data[i] = sum * 255;
  }
  const texture = new Data3DTexture(data, size, size, size);
  texture.format = RedFormat;
  texture.minFilter = texture.magFilter = LinearFilter;
  texture.wrapS = texture.wrapT = texture.wrapR = RepeatWrapping;
  texture.unpackAlignment = 1;
  texture.needsUpdate = true;
  return texture;
}

const shared = /* glsl */`
uniform sampler2D tDepth;uniform mat4 uUnproject;uniform vec3 uEye;
vec3 wayTo(vec2 uv,out float far){
  float depth=textureLod(tDepth,uv,0.).r;vec4 p=uUnproject*vec4(vec3(uv,depth)*2.-1.,1.);
  vec3 d=p.xyz/p.w-uEye;far=length(d);d/=far;if(depth>.999999)far=1e5;return d;
}`;

export class LayeredFog {
  /**
   * `base` is the height of the ground under the fog and `thickness` the rise in which it thins to a third.
   * `density` is the loss per metre at the ground: .02 veil, .08 morning fog, .3 a wall. `clear` from 0 to 1 opens gaps.
   * `haze` works everywhere: .0004 clear day, .003 hazy hills at 300 m. `lamps`: up to four {position, colour}.
   */
  constructor(wind, {base = 0, thickness = 1.2, density = .08, clear = .6, haze = .0008, hazeTop = 250, steps = 24, reach = 120, lamps = [], scale = .5} = {}) {
    this.scale = scale;
    this.target = new WebGLRenderTarget(1, 1, {type: HalfFloatType, minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: false});
    this.uniforms = {
      ...wind.uniforms, tDepth: {value: null}, tFog: {value: this.target.texture}, tLumps: {value: lumps()}, uUnproject: {value: new Matrix4()}, uEye: {value: new Vector3()}, uFogSize: {value: new Vector2(1, 1)},
      uLayer: {value: new Vector4(base, thickness, density, clear)}, uReach: {value: reach}, uHaze: {value: haze}, uHazeTop: {value: hazeTop},
      uFogSky: {value: new Color(.42, .5, .6)}, uFogSun: {value: new Color(.9, .75, .55)}, uHazeColour: {value: new Color(.5, .6, .72)}, uSunWay: {value: new Vector3(.4, .5, .3).normalize()},
      uLamps: {value: [0, 1, 2, 3].map(i => lamps[i]?.position.clone() ?? new Vector3())}, uLampColours: {value: [0, 1, 2, 3].map(i => lamps[i]?.colour.clone() ?? new Color(0, 0, 0))},
    };
    this.material = new ShaderMaterial({
      uniforms: this.uniforms, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0,1);}',
      fragmentShader: /* glsl */`precision highp sampler3D;
        varying vec2 vUv;uniform sampler3D tLumps;uniform vec4 uLayer;uniform float uReach;uniform vec3 uFogSky,uFogSun,uSunWay;
        ${shared}${windGLSL}
        float thick(vec3 p){
          vec2 blown=p.xz-uWindTravel*.55;
          float a=texture(tLumps,vec3(blown.x,p.y*1.6-uWindTime*.05,blown.y)/19.).r,b=texture(tLumps,vec3(blown.y,p.y*2.-uWindTime*.09,-blown.x)/6.3).r;
          return uLayer.z*exp(-max(p.y-uLayer.x,0.)/uLayer.y)*mix(1.,smoothstep(.36,.66,a*.68+b*.32)*1.6,uLayer.w);
        }
        void main(){
          float far;vec3 way=wayTo(vUv,far);
          // Only the part of the ray inside the layer is worth steps.
          float top=uLayer.x+uLayer.y*4.5,start=0.,end=min(far,uReach);
          if(abs(way.y)>1e-4){float t=(top-uEye.y)/way.y;if(uEye.y>top)start=way.y<0.?t:1e6;else if(way.y>0.)end=min(end,t);}else if(uEye.y>top)start=1e6;
          vec4 sum=vec4(0,0,0,1);
          if(start<end){
            float grain=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),before=start;
            float c=dot(way,uSunWay),lobe=.55+.45*(1.-.36)/pow(1.36-1.2*c,1.5);
            for(int i=0;i<${steps};i++){
              float u=(float(i)+grain)/float(${steps}),t=start+(end-start)*mix(u,u*u,.6),gone=t-before;before=t;
              float rho=thick(uEye+way*t),stay=exp(-rho*gone);
              // Fog above this point shades it. In a layer that thins evenly the sum has a closed form, so no second march.
              vec3 light=uFogSky*(.45+.55*exp(-rho*uLayer.y*1.2))+uFogSun*lobe*exp(-rho*uLayer.y/max(uSunWay.y,.12))*smoothstep(-.05,.1,uSunWay.y);
              sum.rgb+=sum.a*(1.-stay)*light;sum.a*=stay;
              if(sum.a<.01)break;
            }
          }
          gl_FragColor=sum;
        }`,
    });
    this.glsl = /* glsl */`uniform sampler2D tFog;uniform vec2 uFogSize;uniform float uHaze,uHazeTop;uniform vec3 uHazeColour,uLamps[4],uLampColours[4];uniform vec4 uLayer;${shared}
      vec3 applyFog(vec3 colour,vec2 uv){
        float far;vec3 way=wayTo(uv,far);
        // Of the four coarse pixels around, those at another distance count for nothing: no halo round a tree.
        vec2 q=uv*uFogSize-.5,cell=floor(q),f=q-cell;vec4 fog=vec4(0);float total=0.;
        for(int i=0;i<4;i++){
          vec2 o=vec2(i&1,i>>1),at=(cell+o+.5)/uFogSize;float there;wayTo(at,there);
          vec2 b=mix(1.-f,f,o);float w=(b.x*b.y+.02)/(.004+abs(there-far)/far);
          fog+=textureLod(tFog,at,0.)*w;total+=w;
        }
        fog/=total;
        // Haze thins upwards, to a third at uHazeTop metres, so the zenith keeps its colour while the horizon drowns.
        float rise=max(way.y,1e-4)/uHazeTop,veil=exp(-uHaze*(way.y>0.?(1.-exp(-min(far,2e5)*rise))/rise:min(far,2e4)));
        colour=mix(uHazeColour,colour,veil)*fog.a+fog.rgb;
        // Light of a lamp scattered along the ray, solved exactly. It does not know walls: keep lamps on the visitor's side.
        for(int i=0;i<4;i++){
          vec3 to=uLamps[i]-uEye;float b=dot(to,way),h=sqrt(max(dot(to,to)-b*b,0.)+.012);
          colour+=uLampColours[i]*(uLayer.z*exp(-max(uLamps[i].y-uLayer.x,0.)/uLayer.y*.5)+uHaze)*(atan((min(far,300.)-b)/h)+atan(b/h))/h*.08;
        }
        return colour;
      }`;
  }
  resize(width, height) {
    this.target.setSize(Math.max(1, Math.round(width * this.scale)), Math.max(1, Math.round(height * this.scale)));
    this.uniforms.uFogSize.value.set(this.target.width, this.target.height);
  }
  prepare(camera, depth) {
    this.uniforms.tDepth.value = depth;
    this.uniforms.uEye.value.setFromMatrixPosition(camera.matrixWorld);
    this.uniforms.uUnproject.value.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
  }
}
