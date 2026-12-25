/** The country behind the land beside the road, out to 7 km: only the road of Skye has it. One mesh in tiles, coloured by three pictures seen from above. Data: pipeline/skye/hills.py, shader: wgsl/hills.wgsl. */
import type { Loader } from '../core/loader';
import { Owned, bufferOf, shader } from '../core/gpu';
import { depthState, entry, layoutOf } from './layouts';
import type { Renderer } from './renderer';
import type { WorldPart, WorldView } from './parts';
import { SHARED } from './shared';
import downs from './wgsl/downs.wgsl?raw';
import fell from './wgsl/fell.wgsl?raw';
import code from './wgsl/hills.wgsl?raw';

interface HillsMeta { lo: [number, number]; cell: number; low: number; unit: number; size: number; sea: number; tiles: number }
/** Place of the planes around the view in ViewData.f; the far one is left out: mountains are seen from everywhere. */
const PLANES_AT = 92, ROW = 8;

export class Hills implements WorldPart {
  readonly name = 'hills'; private layout: GPUBindGroupLayout; private module: GPUShaderModule; private group!: GPUBindGroup; private vb!: GPUBuffer; private ib!: GPUBuffer; private tiles: Float32Array = new Float32Array(0); private pipes = new Map<string, GPURenderPipeline>(); private seen = new Map<WorldView, Uint16Array>(); private count = new Map<WorldView, number>(); private ready = false; private own = new Owned();
  /** triangles in the last main view */ triangles = 0;

  constructor(private R: Renderer) {
    const { uni, smp, tex } = entry, F = 2; this.layout = layoutOf(R.gpu, 'hills', [uni(0, false, 3), { ...smp(1), visibility: F }, tex(2, 'float', '2d', F), tex(3, 'float', '2d', F), tex(4, 'float', '2d', F)]); this.module = shader(R.gpu.device, [SHARED, downs, fell, code].join('\n'), 'hills');
  }

  /** Another road is loaded: the hills go, and load() brings them back. The shaders stay. */
  leave() { this.ready = false; this.own.free(); this.seen.clear(); this.count.clear(); }
  async load(loader: Loader) {
    const d = this.R.gpu.device, U = GPUBufferUsage, own = <T extends GPUBuffer | GPUTexture>(x: T) => this.own.add(x), p = await loader.pack<HillsMeta>('stage/hills.pack'), m = p.meta, image = async (f: string, kind: 'color' | 'data') => own(await this.R.textures.image(await loader.bytes(`stage/${f}.avif`), { kind, label: f }));
    const [vb, ib, tiles, color, shape, light] = await Promise.all([p.bytes('vb'), p.bytes('ib'), p.get<Float32Array>('chunks'), image('hills_color', 'color'), image('hills_shape', 'data'), image('hills_light', 'data')]);
    this.vb = own(bufferOf(d, vb, U.VERTEX, 'hill points')); this.ib = own(bufferOf(d, ib, U.INDEX, 'hill triangles')); this.tiles = tiles; const numbers = own(bufferOf(d, new Float32Array([m.lo[0], m.lo[1], m.cell, m.low, m.unit, m.sea, m.size, 0]), U.UNIFORM, 'hills')), sampler = d.createSampler({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear', maxAnisotropy: 8 });
    this.group = d.createBindGroup({ layout: this.layout, label: 'hills', entries: [{ buffer: numbers }, sampler, color.createView(), shape.createView(), light.createView()].map((resource, binding) => ({ binding, resource })) });
    const v = this.R.main, key = this.key(v); if (!this.pipes.has(key)) this.pipes.set(key, await d.createRenderPipelineAsync(this.descriptor(v))); this.ready = true;
  }

  private key(v: WorldView) { return `${v.format} ${v.frontFace} ${v.target}`; }
  private descriptor(v: WorldView): GPURenderPipelineDescriptor {
    const d = this.R.gpu.device, module = this.module; return { label: `hills ${v.name}`, layout: d.createPipelineLayout({ bindGroupLayouts: [this.R.frameLayout, this.layout] }), vertex: { module, entryPoint: 'hill_vs', buffers: [{ arrayStride: 8, attributes: [{ format: 'uint16x4', offset: 0, shaderLocation: 0 }] }] }, primitive: { topology: 'triangle-list', cullMode: v.target === 'main' ? 'back' : 'none', frontFace: v.frontFace }, depthStencil: depthState(), fragment: { module, entryPoint: 'hill_fs', targets: [{ format: v.format! }] } };
  }

  /** The picture and its mirror in the wet road; the cube around the car and the shadows end long before the first hill. */
  cull(_: GPUCommandEncoder, v: WorldView) {
    if (!this.ready || (v.target !== 'main' && v.target !== 'mirror')) return; const t = this.tiles, f = v.data.f, pos = v.data.pos; let list = this.seen.get(v), n = 0, tris = 0; if (!list) this.seen.set(v, list = new Uint16Array(t.length / ROW));
    for (let i = 0; i < t.length / ROW; i++) {
      const o = i * ROW, lx = t[o + 2] - pos[0], ly = t[o + 3] - pos[1], lz = t[o + 4] - pos[2], hx = t[o + 5] - pos[0], hy = t[o + 6] - pos[1], hz = t[o + 7] - pos[2]; let out = false;
      for (let q = PLANES_AT; q < PLANES_AT + 20 && !out; q += 4) out = (f[q] > 0 ? hx : lx) * f[q] + (f[q + 1] > 0 ? hy : ly) * f[q + 1] + (f[q + 2] > 0 ? hz : lz) * f[q + 2] + f[q + 3] < 0; if (!out) { list[n++] = i; tris += t[o + 1] / 3; }
    }
    this.count.set(v, n); if (v.target === 'main') this.triangles = tris;
  }

  draw(pass: GPURenderPassEncoder, v: WorldView) {
    const n = this.count.get(v) ?? 0, list = this.seen.get(v); if (!this.ready || !n || !list || !v.format) return; const key = this.key(v), t = this.tiles; let p = this.pipes.get(key); if (!p) this.pipes.set(key, p = this.R.gpu.device.createRenderPipeline(this.descriptor(v)));
    pass.setPipeline(p); pass.setBindGroup(1, this.group); pass.setVertexBuffer(0, this.vb); pass.setIndexBuffer(this.ib, 'uint32'); for (let k = 0; k < n; k++) { const o = list[k] * ROW; pass.drawIndexed(t[o + 1], 1, t[o]); }
  }
}
