// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Level water: pond, canal, slow river, harbour. Mirrors the place, bends and dims what lies below by the length of
// the way through the water, lays caustics on the bed, drifts with a current, foams at the bank. Draw it with frame.js.
// A steep river or a wave that breaks needs a height field instead. For WebGLRenderer, written against three 0.186.
import {Box3, Color, DataTexture, DataUtils, DepthTexture, DoubleSide, Frustum, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Matrix4, Mesh, NearestFilter, PerspectiveCamera, Plane, RepeatWrapping, RGBAFormat, ShaderMaterial, Vector2, Vector3, Vector4, WebGLRenderTarget} from 'three';
import {windGLSL} from './wind.js';

/** One tile of small waves: slope in red and green, height in blue, and in alpha the light that they focus on the bed. */
function ripples(size = 256, seed = 7) {
  let state = seed;
  const random = () => (state = state * 16807 % 2147483647) / 2147483647, waves = [];
  // Whole numbers of waves per tile, so that it repeats; short waves are flatter, as in light wind.
  while (waves.length < 34) {
    const x = Math.round((random() - .5) * 26), y = Math.round((random() - .5) * 26), k = Math.hypot(x, y);
    if (k > 2 && k < 13) waves.push([x, y, 1 / k ** 1.7, random() * 6.283]);
  }
  const height = new Float32Array(size * size), dx = height.slice(), dy = height.slice(), light = height.slice();
  let most = 0, top = 0;
  for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) {
    const n = j * size + i;
    for (const [x, y, a, p] of waves) {
      const angle = (x * i + y * j) / size * 6.283185 + p, c = Math.cos(angle) * a;
      height[n] += Math.sin(angle) * a;
      dx[n] += c * x;
      dy[n] += c * y;
    }
    most = Math.max(most, Math.abs(dx[n]), Math.abs(dy[n]));
    top = Math.max(top, Math.abs(height[n]));
  }
  // Send nine rays through every texel and count where they land: real caustics, and they tile. Slopes between texels
  // are interpolated; rays that share one slope land in clumps and draw a grid.
  const between = (field, x, y) => {
    const a = Math.floor(x), b = Math.floor(y), u = x - a, v = y - b, at = (p, q) => field[(q & size - 1) * size + (p & size - 1)];
    return (at(a, b) * (1 - u) + at(a + 1, b) * u) * (1 - v) + (at(a, b + 1) * (1 - u) + at(a + 1, b + 1) * u) * v;
  };
  const reach = size * .075 / most;
  for (let j = 0; j < size * 3; j++) for (let i = 0; i < size * 3; i++) {
    const x = i / 3 - between(dx, i / 3, j / 3) * reach, y = j / 3 - between(dy, i / 3, j / 3) * reach, a = Math.floor(x), b = Math.floor(y), u = x - a, v = y - b;
    for (const [p, q, w] of [[a, b, (1 - u) * (1 - v)], [a + 1, b, u * (1 - v)], [a, b + 1, (1 - u) * v], [a + 1, b + 1, u * v]]) light[(q & size - 1) * size + (p & size - 1)] += w / 9;
  }
  // Half floats: with 8 bits the slope of a long wave has so few steps that they show as contour lines close by.
  const data = new Uint16Array(size * size * 4), half = DataUtils.toHalfFloat;
  for (let n = 0; n < size * size; n++) data.set([half(dx[n] / most), half(dy[n] / most), half(height[n] / top), half(Math.min(light[n], 5))], n * 4);
  const texture = new DataTexture(data, size, size, RGBAFormat, HalfFloatType);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.magFilter = LinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = 8;
  texture.needsUpdate = true;
  return texture;
}

const vertexShader = 'varying vec3 vPlace;void main(){vec4 p=modelMatrix*vec4(position,1.);vPlace=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}';
const fragmentShader = /* glsl */`
varying vec3 vPlace;
uniform sampler2D tMirror,tMirrorDepth,tBehind,tBehindDepth,tRipple,tFlow;
uniform mat4 projectionMatrix,uMirror,uUnproject;uniform vec2 uSize;uniform vec3 uAbsorb,uBody,uSunColour,uSunWay;uniform vec4 uFlow,uFlowArea;
uniform float uRipple,uShore,uFoam,uCaustic;
${windGLSL}
vec3 worldAt(vec2 uv,float depth){vec4 p=uUnproject*vec4(vec3(uv,depth)*2.-1.,1.);return p.xyz/p.w;}
// The pattern is carried along the current for a while, then fades into a fresh copy: carried for ever it would be torn to threads.
vec4 carried(vec2 p,vec2 flow,float metres){
  float t=uWindTime/3.,a=fract(t),b=fract(t+.5);
  return mix(texture2D(tRipple,(p-flow*a*3.)/metres),texture2D(tRipple,(p-flow*b*3.)/metres+.37),abs(1.-2.*a));
}
void main(){
  vec3 view=vPlace-cameraPosition;float far=length(view);view/=far;
  vec2 flow=uFlow.xy;
  if(uFlow.z>.5)flow=(texture2D(tFlow,(vPlace.xz-uFlowArea.xy)/uFlowArea.zw).xy*2.-1.)*uFlow.w;
  vec2 drift=uWind.xy*(.05+uWind.z*.02);
  vec4 one=carried(vPlace.xz,flow+drift,1.9),two=carried(vPlace.zx*vec2(1,-1)+3.1,(flow-drift*.6).yx*vec2(1,-1),.71);
  float gust=.35+.65*gustAt(vPlace.xz);
  // The second layer lies a quarter turn from the first; its slope turns back with it.
  vec2 slope=(one.xy+vec2(-two.y,two.x)*.5)*uRipple*gust;
  vec3 n=normalize(vec3(-slope.x,1.,-slope.y));

  vec2 here=gl_FragCoord.xy/uSize;
  vec3 bed=worldAt(here,texture2D(tBehindDepth,here).r);
  float down=max(vPlace.y-bed.y,0.);
  vec3 bent=refract(view,n,.7502);
  vec4 clip=projectionMatrix*viewMatrix*vec4(vPlace+bent*min(down/max(-bent.y,.2),3.),1.);
  // Beyond the edge of the screen there is no picture to bend. The shift shrinks on the way there, at a rate that never
  // stretches the bed to more than twice its size; a plain clamp would draw it out into curtains.
  vec2 shift=clip.xy/clip.w*.5+.5-here,room=mix(here,1.-here,step(0.,shift));
  vec2 there=here+shift*room/(room+2.*abs(shift)+1e-5);
  float depth=texture2D(tBehindDepth,there).r;
  // A post in front of the water must not smear into it.
  if(depth<gl_FragCoord.z){there=here;depth=texture2D(tBehindDepth,here).r;}
  vec3 seen=worldAt(there,depth);
  float way=min(distance(seen,vPlace),60.),deep=max(vPlace.y-seen.y,0.);
  vec3 below=texture2D(tBehind,there).rgb;
  // Follow the ray to that depth instead of taking the place of the pixel, which jumps and draws a grid.
  vec2 spot=vPlace.xz+bent.xz*deep/max(-bent.y,.2)+uSunWay.xz/max(uSunWay.y,.15)*deep;
  float focus=min(texture2D(tRipple,(spot+uWindTime*drift)/2.3).a,texture2D(tRipple,(spot.yx-uWindTime*drift.yx)/1.7+.31).a);
  // Only on what lies flat: down a wall the pattern would be drawn out. Neighbours are read two pixels away, because the
  // difference between adjoining pixels is zero wherever the bent picture is stretched.
  vec2 px=2./uSize;vec3 u1=worldAt(there+vec2(px.x,0),texture2D(tBehindDepth,there+vec2(px.x,0)).r)-seen,u2=worldAt(there+vec2(0,px.y),texture2D(tBehindDepth,there+vec2(0,px.y)).r)-seen;
  float flat_=smoothstep(.45,.8,abs(normalize(cross(u1,u2)+1e-9).y));
  below*=1.+uCaustic*flat_*(focus*1.5-.9)*smoothstep(.02,.3,deep)*exp(-deep*.45);
  vec3 through=exp(-uAbsorb*way);
  vec3 colour=below*through+uBody*(1.-through);

  float facing=clamp(dot(n,-view),.02,1.),fresnel=.0204+.9796*pow(1.-facing,5.);
  vec4 m=uMirror*vec4(vPlace+vec3(n.x,0,n.z)*min(far*.35,2.2),1.);
  vec2 mirrored=clamp(m.xy/m.w,.002,.998);
  vec3 above=texture2D(tMirror,mirrored).rgb;
  // The sun glitters only where the mirror shows open sky, so walls keep their shade on the water.
  float sky=step(.99999,texture2D(tMirrorDepth,mirrored).r),rough=.045+.09*smoothstep(6.,60.,far);
  vec3 half_=normalize(uSunWay-view);float nh=max(dot(n,half_),0.),a2=rough*rough,q=nh*nh*(a2-1.)+1.;
  above+=uSunColour*min(a2/(3.1416*q*q)*.25,40.)*sky*step(0.,uSunWay.y);
  colour=mix(colour,above,fresnel);

  // Foam is a lace, like the lines that light draws on the bed, so the same tile serves. Dense at the bank, in and out
  // with each lap of the water; a closed line there would read as paint. Its light is that of the ground beneath it.
  if(uShore+uFoam>0.){
    float lap=.55+.45*sin(uWindTime*1.1+one.z*4.+vPlace.x*.7),edge=(1.-smoothstep(0.,max(uShore*lap,1e-4),down))*step(1e-4,uShore);
    float lace=carried(vPlace.zx,flow.yx,.9).a*.6+carried(vPlace.xz+5.,flow,.37).a*.4,much=max(edge,uFoam*smoothstep(-.1,.5,one.z+two.z*.5));
    vec3 ground=texture2D(tBehind,here).rgb;
    colour=mix(colour,vec3(max(dot(ground,vec3(.8)),.02)),smoothstep(1.9-much*1.3,2.5-much*1.2,lace)*min(much*1.5,1.)*.85);
  }
  // The last centimetre melts into the bank: no hard line where the two surfaces meet.
  gl_FragColor=vec4(mix(texture2D(tBehind,here).rgb,colour,smoothstep(0.,.012,down)),1.);
}`;

export class Water extends Mesh {
  /**
   * `geometry` lies flat, in world metres after the mesh is placed. `absorb` is the loss per metre for red, green and
   * blue: clear .45 .09 .06, green pond 1.6 .75 1.1, dark river 2.4 1.5 1.3. `flow` is a current in metres a second,
   * or {texture, x, z, width, depth, speed} for a map of it: red and green, .5 is no current.
   */
  constructor(geometry, wind, {absorb = [1.6, .75, 1.1], body = [.02, .045, .03], ripple = .09, shore = .05, foam = 0, caustic = .8, flow = [0, 0], mirrorScale = .5} = {}) {
    const mapped = !Array.isArray(flow);
    const mirror = new WebGLRenderTarget(1, 1, {type: HalfFloatType});
    mirror.depthTexture = new DepthTexture(1, 1);
    mirror.depthTexture.minFilter = mirror.depthTexture.magFilter = NearestFilter;
    super(geometry, new ShaderMaterial({
      vertexShader, fragmentShader, side: DoubleSide, uniforms: {
        ...wind.uniforms, tMirror: {value: mirror.texture}, tMirrorDepth: {value: mirror.depthTexture}, tBehind: {value: null}, tBehindDepth: {value: null}, tRipple: {value: ripples()},
        uMirror: {value: new Matrix4()}, uUnproject: {value: new Matrix4()}, uSize: {value: new Vector2()}, uAbsorb: {value: new Vector3(...absorb)}, uBody: {value: new Color(...body)},
        uSunColour: {value: new Color(3, 2.8, 2.4)}, uSunWay: {value: new Vector3(.4, .8, .3).normalize()}, uRipple: {value: ripple}, uShore: {value: shore}, uFoam: {value: foam}, uCaustic: {value: caustic},
        tFlow: {value: mapped ? flow.texture : null}, uFlow: {value: mapped ? new Vector4(0, 0, 1, flow.speed) : new Vector4(...flow, 0, 0)}, uFlowArea: {value: mapped ? new Vector4(flow.x, flow.z, flow.width, flow.depth) : new Vector4(0, 0, 1, 1)},
      },
    }));
    Object.assign(this, {mirror, mirrorScale, eye: new PerspectiveCamera(), frustum: new Frustum(), box: new Box3()});
  }
  get uniforms() { return this.material.uniforms; }
  inView(camera) {
    this.updateMatrixWorld();
    this.level = this.box.setFromObject(this).max.y;
    return camera.getWorldPosition(new Vector3()).y > this.level && this.frustum.setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)).intersectsBox(this.box);
  }
  /** Draws the place from below the water, with everything under the surface cut away. */
  reflect(renderer, scene, camera) {
    const {eye, mirror, level} = this, size = renderer.getDrawingBufferSize(new Vector2()).multiplyScalar(this.mirrorScale).round();
    if (mirror.width !== size.x || mirror.height !== size.y) mirror.setSize(size.x, size.y);
    const from = new Vector3().setFromMatrixPosition(camera.matrixWorld), way = new Vector3(0, 0, -1).transformDirection(camera.matrixWorld), up = new Vector3(0, 1, 0).transformDirection(camera.matrixWorld);
    eye.position.set(from.x, 2 * level - from.y, from.z);
    eye.up.set(up.x, -up.y, up.z);
    eye.lookAt(eye.position.x + way.x, eye.position.y - way.y, eye.position.z + way.z);
    eye.updateMatrixWorld();
    eye.projectionMatrix.copy(camera.projectionMatrix);
    this.uniforms.uMirror.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);
    // The near plane is laid along the water (Lengyel, "Oblique View Frustum Depth Projection and Clipping", 2005).
    const cut = new Plane().setFromNormalAndCoplanarPoint(new Vector3(0, 1, 0), new Vector3(0, level - .004, 0)).applyMatrix4(eye.matrixWorldInverse), e = eye.projectionMatrix.elements;
    const plane = new Vector4(cut.normal.x, cut.normal.y, cut.normal.z, cut.constant), corner = new Vector4((Math.sign(plane.x) + e[8]) / e[0], (Math.sign(plane.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
    plane.multiplyScalar(2 / plane.dot(corner));
    e[2] = plane.x; e[6] = plane.y; e[10] = plane.z + 1; e[14] = plane.w;
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();
    renderer.setRenderTarget(mirror);
    renderer.render(scene, eye);
    renderer.setRenderTarget(null);
  }
  prepare(camera, behind, size) {
    const u = this.uniforms;
    u.tBehind.value = behind.texture;
    u.tBehindDepth.value = behind.depthTexture;
    u.uSize.value.copy(size);
    u.uUnproject.value.multiplyMatrices(camera.matrixWorld, camera.projectionMatrixInverse);
  }
}
