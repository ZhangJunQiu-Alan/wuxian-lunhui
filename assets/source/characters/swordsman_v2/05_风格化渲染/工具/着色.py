"""第 05 步：给 剑士_整套.blend 换上浮世绘木刻着色，按 方案.json 里的一个方案渲染。和 Godot 的
scripts/roguelite/courtyard_ukiyoe_actor.gdshader / courtyard_ukiyoe_outline.gdshader 是同一套算法：
  贴图 → 饱和度 → 纸色 → 斑驳、木纹、纸纹（物体本地坐标的噪声）→ 两级硬明暗（主光方向固定，暗部乘靛蓝）。
  描边：每件复制一份，沿法线往外推「width_px 个像素」那么远，只画背面（正面透明），就是一圈细墨线。
  壳再沿视线往后推 depth_bias（米）：Tripo 网格里有小褶皱，不推的话褶皱里壳的背面会从表面露出来，成一道道细线。
渲染：四视图、斜前方、上半身近景（1024×1536），游戏镜头（1920×1080 透明底，相机同 04_精修/工具/整套渲染.py）。
用法: Blender -b --factory-startup <剑士_整套.blend> --python 着色.py -- <方案.json> <方案名> <输出目录>"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
cfg = json.load(open(argv[0])); P = cfg['方案'][argv[1]]; OUT = Path(argv[2]); OUT.mkdir(parents=True, exist_ok=True)
kx, ky, kz = P.get('key_dir', cfg['key_dir'])                          # 方案自带方向时不跟太阳
KEY = Vector((kx, -kz, ky)).normalized()                               # Godot (x, y 上, z) → Blender (x, -z, y)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.render.film_transparent = True
sc.eevee.taa_render_samples = 16


def node(nt, kind, x, y, **kw):
    n = nt.nodes.new(kind); n.location = (x * 200, y * 160)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def mix(nt, x, y, a, b, fac=1.0, blend='MIX'):
    n = node(nt, 'ShaderNodeMix', x, y, data_type='RGBA', blend_type=blend)
    n.inputs['Factor'].default_value = fac
    for i, v in ((6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = (*v, 1.0)
    return n.outputs[2]


def math_(nt, x, y, op, a, b=None):
    n = node(nt, 'ShaderNodeMath', x, y, operation=op)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def noise(nt, x, y, vec, scale):
    n = node(nt, 'ShaderNodeTexNoise', x, y, noise_dimensions='3D')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 0.0; n.inputs['Roughness'].default_value = 0.0
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']


def factor(nt, x, y, val, amount):
    """1 + (val - 0.5) * 2 * amount"""
    return math_(nt, x + 1, y, 'ADD', math_(nt, x, y, 'MULTIPLY', math_(nt, x - 1, y, 'SUBTRACT', val, 0.5), 2 * amount), 1.0)


def main_material(img):
    m = bpy.data.materials.new(f'浮世绘_{img.name}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tex = node(nt, 'ShaderNodeTexImage', -8, 0, image=img)
    lum = node(nt, 'ShaderNodeRGBToBW', -7, 1); nt.links.new(tex.outputs['Color'], lum.inputs[0])
    c = mix(nt, -6, 0, lum.outputs[0], tex.outputs['Color'], P['saturation'])
    c = mix(nt, -5, 0, c, P['paper_tint'], 1.0, 'MULTIPLY')
    p = node(nt, 'ShaderNodeTexCoord', -12, -3).outputs['Object']
    m_ = math_(nt, -8, -2, 'ADD', math_(nt, -9, -2, 'MULTIPLY', noise(nt, -10, -2, p, 4.0), 0.65),
               math_(nt, -9, -3, 'MULTIPLY', noise(nt, -10, -3, p, 11.0), 0.35))
    sep = node(nt, 'ShaderNodeSeparateXYZ', -11, -5); nt.links.new(p, sep.inputs[0])
    vm = node(nt, 'ShaderNodeVectorMath', -11, -6, operation='MULTIPLY'); nt.links.new(p, vm.inputs[0]); vm.inputs[1].default_value = (3.0, 3.0, 0.6)
    warp = math_(nt, -9, -6, 'MULTIPLY', math_(nt, -10, -6, 'SUBTRACT', noise(nt, -10.5, -6.5, vm.outputs[0], 1.0), 0.5), 8.0)
    # Godot 的 p.x*60 + p.z*60（z 是水平）→ Blender 的 x*60 - y*60
    ph = math_(nt, -8, -5, 'ADD', math_(nt, -9, -5, 'SUBTRACT', math_(nt, -10, -4, 'MULTIPLY', sep.outputs[0], 60.0),
                                          math_(nt, -10, -5, 'MULTIPLY', sep.outputs[1], 60.0)), warp)
    w = math_(nt, -6, -5, 'ADD', math_(nt, -7, -5, 'MULTIPLY', math_(nt, -7.5, -5.5, 'SINE', ph), 0.5), 0.5)
    g = noise(nt, -8, -8, p, 300.0)
    f = math_(nt, -2, -4, 'MULTIPLY', math_(nt, -3, -3, 'MULTIPLY', factor(nt, -5, -2, m_, P['mottle']), factor(nt, -5, -5, w, P['wood'])),
              factor(nt, -5, -8, g, P['grain']))
    fc = node(nt, 'ShaderNodeCombineColor', -1, -4); [nt.links.new(f, fc.inputs[i]) for i in range(3)]
    c = mix(nt, -1, 0, c, fc.outputs[0], 1.0, 'MULTIPLY')
    geo = node(nt, 'ShaderNodeNewGeometry', -6, 4)
    dot = node(nt, 'ShaderNodeVectorMath', -5, 4, operation='DOT_PRODUCT'); nt.links.new(geo.outputs['Normal'], dot.inputs[0]); dot.inputs[1].default_value = KEY
    lit = node(nt, 'ShaderNodeMapRange', -4, 4, interpolation_type='SMOOTHSTEP'); nt.links.new(dot.outputs['Value'], lit.inputs['Value'])
    lit.inputs['From Min'].default_value = P['threshold'] - P['softness']; lit.inputs['From Max'].default_value = P['threshold'] + P['softness']
    k = mix(nt, -3, 3, P['shade_color'], P['light_color'], 0.5)
    nt.links.new(lit.outputs['Result'], k.node.inputs['Factor'])
    c = mix(nt, 0, 1, c, k, 1.0, 'MULTIPLY')
    em = node(nt, 'ShaderNodeEmission', 1, 1); nt.links.new(c, em.inputs['Color']); em.inputs['Strength'].default_value = P['exposure']
    out = node(nt, 'ShaderNodeOutputMaterial', 2, 1); nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def ink_material(img):
    m = bpy.data.materials.new(f'墨线_{img.name}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tex = node(nt, 'ShaderNodeTexImage', -4, 0, image=img)
    t = mix(nt, -3, 0, tex.outputs['Color'], (0.25, 0.25, 0.25), 1.0, 'MULTIPLY')
    c = mix(nt, -2, 0, P['ink_color'], t, P['ink_tint'])
    em = node(nt, 'ShaderNodeEmission', -1, 0); nt.links.new(c, em.inputs['Color'])
    tr = node(nt, 'ShaderNodeBsdfTransparent', -1, 1)
    geo = node(nt, 'ShaderNodeNewGeometry', -2, 2)
    ms = node(nt, 'ShaderNodeMixShader', 0, 0)                       # 正面透明，只留背面：外推的壳在轮廓外面露出一圈
    nt.links.new(geo.outputs['Backfacing'], ms.inputs[0]); nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2])
    out = node(nt, 'ShaderNodeOutputMaterial', 1, 0); nt.links.new(ms.outputs[0], out.inputs['Surface'])
    return m


def image_of(mat):
    return next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)


ms = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
shells = []; base = {}
for o in ms:
    for s in o.material_slots:
        img = image_of(s.material); s.material = main_material(img)
    sh = o.copy(); sc.collection.objects.link(sh); sh.name = o.name + '_墨线'
    for md in list(sh.modifiers):
        if md.type != 'MASK':
            sh.modifiers.remove(md)
    d = sh.modifiers.new('外推', 'DISPLACE'); d.direction = 'NORMAL'; d.mid_level = 0.0; d.strength = 0.001
    for i, s in enumerate(sh.material_slots):
        s.link = 'OBJECT'; s.material = ink_material(image_of(o.material_slots[i].material))
    shells.append(d); base[sh.name] = sh.location.copy()

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'


def render(name, rx, ry, scale):
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; cam.data.ortho_scale = scale
    bpy.context.view_layer.update()
    back = cam.matrix_world.to_3x3() @ Vector((0, 0, -P['depth_bias']))   # 沿视线往后（离相机远）
    for d in shells:
        d.strength = P['width_px'] * scale / max(rx, ry)              # 一个像素在世界里多长
        o = d.id_data; o.location = base[o.name] + ((o.parent.matrix_world.inverted().to_3x3() @ back) if o.parent else back)
    sc.render.filepath = str(OUT / f'{name}.png'); bpy.ops.render.render(write_still=True)


zc = 0.99
for n, (loc, rot) in {'正面': ((0, -10, zc), (90, 0, 0)), '左侧': ((10, 0, zc), (90, 0, 90)), '背面': ((0, 10, zc), (90, 0, 180)),
                      '斜前方': ((-7.07, -7.07, zc), (90, 0, -45))}.items():
    cam.location = loc; cam.rotation_euler = [math.radians(x) for x in rot]; render(n, 1024, 1536, 2.2297)
cam.location = (-7.07, -7.07, 1.45); cam.rotation_euler = [math.radians(x) for x in (90, 0, -45)]; render('近景', 1024, 1536, 0.9)

k = 1.8 / 1.5
off = Vector((-8.0, -9.8, 14.4)) * k
turn = bpy.data.objects.new('turn', None); sc.collection.objects.link(turn)
for o in sc.objects:
    if o.type == 'MESH':
        o.parent = turn
turn.rotation_euler = (0, 0, math.atan2(-off.x, off.y) + math.pi)
cam.location = off; cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
render('游戏镜头', 1920, 1080, 9.4 * 1920 / 1080 * k)
print('DONE', argv[1])
