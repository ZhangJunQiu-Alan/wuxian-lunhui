"""第 04 步工具共用：读 .glb / .fbx / .blend，写 .glb 或 .blend。
GLB 导出时 Blender 会把四边面拆成三角面，所以中间步骤和成品存 .blend（保留 Tripo 重拓扑的四边面）；
写 .blend 时只存给定的物体和它们用到的网格、材质、贴图（贴图打包进去），可以同时导出一份同名 GLB。"""
import bpy
from pathlib import Path


def import_any(path):
    """导入一个文件，返回新增的物体。"""
    p = str(path); before = set(bpy.data.objects); ext = Path(p).suffix.lower()
    if ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=p)
    elif ext == '.blend':
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def save_any(path, objs=None, glb_too=False, image_format='AUTO'):
    """.blend：只存 objs（默认场景里全部物体）；.glb：导出 objs。glb_too=True 时 .blend 旁边再导出同名 .glb。"""
    p = Path(path); objs = list(objs) if objs is not None else list(bpy.context.scene.objects)
    objs = list({o for x in objs for o in [x, *x.children_recursive]})
    if p.suffix.lower() == '.blend':
        for im in bpy.data.images:
            if im.users and not im.packed_file and im.source in ('FILE', 'GENERATED'):
                try:
                    im.pack()
                except RuntimeError as e:
                    print('PACK FAIL', im.name, e)
        bpy.data.libraries.write(str(p), set(objs), path_remap='NONE', fake_user=False, compress=True)
        if glb_too:
            save_any(p.with_suffix('.glb'), objs, image_format=image_format)
        return
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    kw = {'export_jpeg_quality': 92} if image_format == 'JPEG' else {}
    bpy.ops.export_scene.gltf(filepath=str(p), export_format='GLB', use_selection=True, export_image_format=image_format, **kw)


def split_ngons(bm):
    """五边以上的面（水平面切开时，相邻没切的面边上多了顶点）拆成四边面 + 三角面：先三角化，再只在这些三角形之间合回四边面。
    三角面总数不变（n 边面本来就算 n−2 个三角面）。返回拆掉的 n 边面个数。"""
    import bmesh, math
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if not ng:
        return 0
    tri = bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')['faces']
    bmesh.ops.join_triangles(bm, faces=tri, cmp_uvs=True, cmp_materials=True,
                             angle_face_threshold=math.radians(40), angle_shape_threshold=math.radians(40))
    return len(ng)
