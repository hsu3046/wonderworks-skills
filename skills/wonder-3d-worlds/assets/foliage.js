// SPDX-License-Identifier: GPL-3.0-only — © 2026 AIB Inc.
// Leaves, grass and far trees from the cards that scripts/bake_cards.py photographed. One draw call for each Foliage.
// Holds what usually goes wrong: cut-outs that thin out or crawl with distance, boughs that leave their trunk in the
// wind, light that ignores the crown, shadows that do not move with the leaves, and levels that pop.
// For WebGLRenderer, written against three 0.186.
import {Color, DoubleSide, InstancedBufferAttribute, InstancedMesh, Matrix4, MeshDepthMaterial, MeshStandardMaterial, NoColorSpace, PlaneGeometry, SRGBColorSpace, TextureLoader, Vector2, Vector3} from 'three';
import {windGLSL} from './wind.js';

const move = /* glsl */`
attribute vec4 aRect,aSway,aShape;uniform vec3 uEye;uniform float uBend;uniform bool uFacing,uShrink;uniform vec4 uFade;varying float vAway;varying vec3 vCardX,vCardY,vCardZ,vOut;
${windGLSL}`;
const place = /* glsl */`
  vec3 side=instanceMatrix[0].xyz,rise=instanceMatrix[1].xyz,face=instanceMatrix[2].xyz,at=instanceMatrix[3].xyz;
  float width=length(side),height=length(rise);
  vAway=distance(uEye,uFacing?vec3(aSway.x,uEye.y,aSway.y):at);
  if(uShrink)transformed.y*=1.-smoothstep(uFade.z,uFade.w,vAway);
  float reach=aShape.w>.5?transformed.x:transformed.y;
  vec3 spot;
  if(uFacing){
    // A whole tree on one card turns on its trunk, never on the edge of the card.
    vec2 view=normalize(uEye.xz-aSway.xy+1e-4);face=vec3(view.x,0,view.y);side=vec3(view.y,0,-view.x)*width;
    spot=vec3(aSway.x,at.y,aSway.y)+side*(transformed.x+(at.x-aSway.x)/width)+rise*transformed.y;
  }else spot=at+side*transformed.x+rise*transformed.y-normalize(face)*uBend*reach*reach*(aShape.w>.5?width:height);
  float gust=min(uWind.z*uWind.z/36.,2.5)*gustAt(spot.xz),own=windHash(at.xz*13.)*6.28;
  spot+=windCarry(aSway.xy,aSway.z)*(uFacing?transformed.y*transformed.y:1.);
  spot+=reach*reach*aSway.w*gust*(vec3(uWind.x,-.25,uWind.y)*(.5+.5*sin(uWindTime*2.6+own))+normalize(face)*.45*sin(uWindTime*(5.+own*.4)+own*3.+transformed.x*4.));
  vec3 off=spot-at;side=instanceMatrix[0].xyz;
  transformed=vec3(dot(off,side)/dot(side,side),dot(off,rise)/dot(rise,rise),dot(off,instanceMatrix[2].xyz)/dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz));`;
const cut = /* glsl */`
uniform vec4 uFade;uniform vec2 uAtlas;uniform bool uShrink;varying float vAway;
bool faded(){
  if(uShrink)return vAway>uFade.w;
  // Both levels compare with the same pattern, so every pixel shows exactly one of them.
  float grain=fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))));
  return grain>=1.-smoothstep(uFade.z,uFade.w,vAway)||grain<1.-smoothstep(uFade.x,uFade.y,vAway);
}
float cover(float a,vec2 uv){
  // A small mip averages thin leaves away. The share that is lost grows with the mip level, and is given back here.
  vec2 q=uv*uAtlas,dx=dFdx(q),dy=dFdy(q);
  float level=.5*log2(max(max(dot(dx,dx),dot(dy,dy)),1e-6)),lifted=a*(1.+clamp(level,0.,4.)*.28);
  return clamp((lifted-.42)/max(fwidth(lifted),1e-3)+.5,0.,1.);
}`;

/** Loads what bake_cards.py wrote: `loadCards('/cards.json')`. */
export async function loadCards(url, anisotropy = 4) {
  const info = await (await fetch(url)).json(), folder = url.slice(0, url.lastIndexOf('/') + 1), loader = new TextureLoader();
  const [colour, detail] = await Promise.all([info.colour, info.detail].map(file => loader.loadAsync(folder + file)));
  for (const t of [colour, detail]) {
    t.flipY = false;
    t.anisotropy = anisotropy;
  }
  colour.colorSpace = SRGBColorSpace;
  detail.colorSpace = NoColorSpace;
  return {colour, detail, size: info.size, cards: info.cards};
}

export class Foliage extends InstancedMesh {
  /**
   * `items`: {card, matrix} and, if wanted, tint (Color), trunk (Vector2 x and z), carry and play (metres that the root
   * and the tip move in a 6 m/s wind), out (Vector3, away from the middle of the crown), pin ('bottom' or 'left': the end that holds).
   * `matrix` places the point that was the model's origin in Blender, with the card's x to the right and its y up.
   * `from` and `to`: [start, end] in metres, between which this level appears and disappears. Give the next level's
   * `from` the same numbers as this level's `to`. `shrink` lets grass sink into the ground there instead of dissolving. `self` 0 to 1:
   * a whole tree on one card cannot shade its own leaves; raise it until the card is as dark as the near tree.
   */
  constructor(atlas, items, wind, {from = [-2, -1], to = [1e6, 2e6], facing = false, bend = .12, crown = .55, glow = new Color(1, 1.05, .5), self = 0, smooth = false, shrink = false, segments = [2, 2]} = {}) {
    const geometry = new PlaneGeometry(1, 1, ...segments).translate(.5, .5, 0);
    const uniforms = {
      ...wind.uniforms, uEye: {value: new Vector3()}, uBend: {value: facing ? 0 : bend}, uFacing: {value: facing}, uShrink: {value: shrink}, uFade: {value: [...from, ...to]}, uAtlas: {value: new Vector2(atlas.size, atlas.size)},
      tDetail: {value: atlas.detail}, uCrown: {value: crown}, uGlow: {value: glow}, uSelf: {value: self},
    };
    const material = new MeshStandardMaterial({map: atlas.colour, side: DoubleSide, roughness: .72, alphaTest: .5});
    // Softens cut edges, but only in a multisampled target. Without one leave it off: half covered pixels would turn solid.
    material.alphaToCoverage = smooth;
    super(geometry, material, items.length);
    const rect = new Float32Array(items.length * 4), sway = rect.slice(), shape = rect.slice(), m = new Matrix4(), white = new Color(1, 1, 1);
    items.forEach((item, i) => {
      const card = atlas.cards[item.card];
      if (!card) throw new Error(`There is no card "${item.card}". The atlas has ${Object.keys(atlas.cards).join(', ')}.`);
      rect.set(card.rect, i * 4);
      const e = item.matrix.elements, trunk = item.trunk ?? {x: e[12], y: e[14]}, out = item.out ?? {x: 0, y: 1, z: 0};
      sway.set([trunk.x, trunk.y, item.carry ?? 0, item.play ?? .04], i * 4);
      shape.set([out.x, out.y, out.z, item.pin === 'left' ? 1 : 0], i * 4);
      this.setMatrixAt(i, m.copy(item.matrix).multiply(new Matrix4().makeTranslation(card.left, card.bottom, 0)).scale(new Vector3(card.width, card.height, 1)));
      this.setColorAt(i, item.tint ?? white);
    });
    geometry.setAttribute('aRect', new InstancedBufferAttribute(rect, 4));
    geometry.setAttribute('aSway', new InstancedBufferAttribute(sway, 4));
    geometry.setAttribute('aShape', new InstancedBufferAttribute(shape, 4));
    this.uniforms = uniforms;
    this.castShadow = this.receiveShadow = true;
    const vertex = (source, normals) => source
      .replace('#include <common>', `#include <common>\n${move}`)
      .replace('#include <uv_vertex>', '#include <uv_vertex>\nvMapUv=mix(aRect.xy,aRect.zw,vec2(uv.x,1.-uv.y));')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${place}\n${normals ? `
        vec3 turned=uFacing?vec3(face.z,0,-face.x):normalize(side);
        vCardX=normalize((viewMatrix*vec4(turned,0.)).xyz);vCardY=normalize((viewMatrix*vec4(rise,0.)).xyz);
        vCardZ=normalize((viewMatrix*vec4(face,0.)).xyz);vOut=normalize((viewMatrix*vec4(aShape.xyz,0.)).xyz);` : ''}`);
    material.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = vertex(shader.vertexShader, true);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${cut}\nuniform sampler2D tDetail;uniform float uCrown;uniform float uSelf;uniform vec3 uGlow;varying vec3 vCardX,vCardY,vCardZ,vOut;vec4 leaf;`)
        .replace('#include <alphatest_fragment>', `
          if(faded())discard;
          diffuseColor.a=cover(diffuseColor.a,vMapUv);
          if(diffuseColor.a<${smooth ? '.02' : '.5'})discard;
          leaf=texture2D(tDetail,vMapUv);`)
        // The picture is seen from both sides: only the direction towards the viewer turns round. The crown's own
        // direction never does, or the far half of every tree would be lit from the wrong side.
        .replace('#include <normal_fragment_maps>', `
          vec2 lean=leaf.xy*2.-1.;
          vec3 own=normalize(vCardX*lean.x+vCardY*lean.y+vCardZ*faceDirection*sqrt(max(1.-dot(lean,lean),.04)));
          normal=normalize(mix(own,normalize(vOut),uCrown));`)
        .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
          // directLight.color already holds the shadow, so leaves in the shade do not glow.
          void leafLight(const in IncidentLight directLight,const in vec3 p,const in vec3 n,const in vec3 v,const in vec3 c,const in PhysicalMaterial material,inout ReflectedLight reflectedLight){
            vec3 before=reflectedLight.directDiffuse;
            RE_Direct_Physical(directLight,p,n,v,c,material,reflectedLight);
            float lit=mix(mix(.55,1.,leaf.z),smoothstep(0.,.75,leaf.z),uSelf);
            reflectedLight.directDiffuse=before+(reflectedLight.directDiffuse-before)*lit;
            reflectedLight.directDiffuse+=directLight.color*BRDF_Lambert(material.diffuseColor)*uGlow*saturate(-dot(n,directLight.direction))*leaf.w*leaf.w*.6*lit;
          }
          #undef RE_Direct
          #define RE_Direct leafLight`)
        .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse*=leaf.z;reflectedLight.indirectSpecular*=leaf.z*leaf.z;');
    };
    material.customProgramCacheKey = () => `foliage ${smooth}`;
    this.customDepthMaterial = new MeshDepthMaterial({map: atlas.colour, alphaTest: .5, side: DoubleSide});
    this.customDepthMaterial.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = vertex(shader.vertexShader, false);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${cut}`)
        .replace('#include <alphatest_fragment>', 'if(faded()||cover(diffuseColor.a,vMapUv)<.5)discard;');
    };
    this.customDepthMaterial.customProgramCacheKey = () => 'foliage depth';
    this.computeBoundingSphere();
    this.boundingSphere.radius += 1; // room for the wind
  }
  /** Call each frame before drawing: in the shadow pass three's own cameraPosition is that of the lamp. */
  update(camera) { camera.getWorldPosition(this.uniforms.uEye.value); }
}
