extends SceneTree
## 在冻石庭院并排看新旧剑士，再把新剑士放到原位。

const SCENE := "res://scenes/fimbulwinter_courtyard.tscn"
const MAIN := preload("res://scripts/roguelite/courtyard_ukiyoe_actor.gdshader")
const OUTLINE := preload("res://scripts/roguelite/courtyard_ukiyoe_outline.gdshader")
const SIZE := Vector2i(1920, 1080)
const SAVE := "user://review_swordsman_v2_save.json"
const SETTINGS := "user://review_swordsman_v2_settings.cfg"
const MAIN_PARAMS := ["saturation", "paper_tint", "light_color", "shade_color", "threshold",
	"softness", "wood", "mottle", "grain", "exposure"]
const OUTLINE_PARAMS := ["width_px", "ink_color", "ink_tint", "depth_bias"]

var output: String
var camera: Camera3D
var materials: Array[ShaderMaterial] = []
var boxes := {}


func _initialize() -> void:
	_run.call_deferred()


func _fail(message: String) -> bool:
	push_error(message)
	quit(1)
	return false


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.trim_prefix("--").split("=", true, 1)
		if pair.size() == 2:
			args[pair[0]] = pair[1]
	if root.get_node("Save").path != SAVE or root.get_node("Settings").path != SETTINGS:
		_fail("请传入验收专用的 --save-file 和 --settings-file")
		return
	for key in ["model", "variants", "output"]:
		if not String(args.get(key, "")).is_absolute_path():
			_fail("缺少绝对路径 --" + key)
			return
	var plan = JSON.parse_string(FileAccess.get_file_as_string(args.variants))
	if not plan is Dictionary or not plan.get("方案") is Dictionary or plan["方案"].is_empty():
		_fail("着色方案为空或格式有误：" + args.variants)
		return
	output = args.output
	if DirAccess.make_dir_recursive_absolute(output) != OK:
		_fail("无法创建截图目录：" + output)
		return

	root.get_node("Settings").change("language", "zh")  # 验收用的设置文件是新的，不设会跟系统语言变成英文界面
	root.mode = Window.MODE_WINDOWED
	root.size = SIZE
	root.content_scale_size = Vector2i(1280, 720)  # 和游戏一样按 1280×720 排界面，3D 按窗口 1920×1080 渲染
	if change_scene_to_file(SCENE) != OK:
		_fail("无法加载冻石庭院")
		return
	await scene_changed
	var stage = current_scene.stage
	if not is_instance_valid(stage) or not is_instance_valid(stage.hero) or not is_instance_valid(stage.camera):
		_fail("找不到庭院、剑士或相机")
		return
	camera = stage.camera
	var hero: Node3D = stage.hero
	var toward := camera.global_basis.z
	# 出生点右侧有一棵前景树，沿石路走过树梢再并排。
	current_scene.player.position += Vector2(148.0, -78.0)
	current_scene.player.facing = Vector2(toward.x, toward.z).normalized().rotated(deg_to_rad(-28.0))
	await create_timer(1.0).timeout
	paused = true
	await RenderingServer.frame_post_draw

	var document := GLTFDocument.new()
	var state := GLTFState.new()
	state.handle_binary_image = GLTFState.HANDLE_BINARY_EMBED_AS_UNCOMPRESSED
	var err := document.append_from_file(args.model, state)
	if err != OK:
		_fail("读取 GLB 失败：%s (%s)" % [args.model, error_string(err)])
		return
	var model := document.generate_scene(state) as Node3D
	if model == null:
		_fail("无法从 GLB 生成场景：" + args.model)
		return
	stage.add_child(model)
	model.global_basis = hero.global_basis.scaled(Vector3.ONE * stage.hero.HEIGHT / stage.hero.MODEL_HEIGHT)
	var at := hero.global_position
	var right := camera.global_basis.x.slide(Vector3.UP).normalized()
	if not _prepare_materials(model):
		return
	var key_dir: Vector3
	if is_instance_valid(stage._sun):
		key_dir = stage._sun.global_basis.z
	elif _is_vector(plan.get("key_dir")):
		key_dir = _vector(plan.key_dir)
	else:
		_fail("缺少太阳方向 key_dir")
		return
	var old_box := _screen_box(hero)
	for label: String in plan["方案"]:
		var variant = plan["方案"][label]
		if not label.is_valid_filename() or not variant is Dictionary:
			_fail("方案名称或内容有误：" + label)
			return
		if not _apply_variant(variant, key_dir):
			return
		hero.show()
		model.global_position = at - right * 1.2  # 右边有火盆，站左边
		if not await _capture(label + "_并排.png", old_box, model):
			return
		hero.hide()
		model.global_position = at
		if not await _capture(label + "_替换.png", old_box, model):
			return

	# 空背景：两个人都藏起来，用来和截图相减，量出人物实际占的像素
	hero.hide()
	model.hide()
	paused = true
	await RenderingServer.frame_post_draw
	var background := root.get_texture().get_image()
	if background == null or background.save_png(output.path_join("背景.png")) != OK:
		_fail("背景截图失败")
		return
	print("CAPTURE ", output.path_join("背景.png"), " OK")

	var path := output.path_join("框.json")
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null or not file.store_string(JSON.stringify(boxes, "\t") + "\n"):
		_fail("无法写入裁切框：" + path)
		return
	file.close()
	print("CAPTURE ", path, " OK")
	quit(0)


func _prepare_materials(model: Node3D) -> bool:
	if MAIN.get_shader_uniform_list().is_empty() or OUTLINE.get_shader_uniform_list().is_empty():
		return _fail("剑士着色器编译失败")
	var meshes := model.find_children("*", "MeshInstance3D", true, false)
	if model is MeshInstance3D:
		meshes.push_front(model)
	for mesh: MeshInstance3D in meshes:
		if mesh.mesh == null:
			continue
		for i in mesh.mesh.get_surface_count():
			var source := mesh.get_active_material(i) as StandardMaterial3D
			if source == null or source.albedo_texture == null:
				return _fail("%s 表面 %d 缺少颜色贴图" % [mesh.name, i])
			var albedo := _mipmapped(source.albedo_texture)
			var ink := ShaderMaterial.new()
			ink.shader = MAIN
			ink.set_shader_parameter("albedo_tex", albedo)
			var line := ShaderMaterial.new()
			line.shader = OUTLINE
			line.set_shader_parameter("albedo_tex", albedo)
			ink.next_pass = line
			mesh.set_surface_override_material(i, ink)
			materials.append(ink)
	if materials.is_empty():
		return _fail("模型没有可着色的表面")
	return true


func _is_vector(value: Variant) -> bool:
	return value is Array and value.size() == 3 and value.all(
		func(v: Variant) -> bool: return v is float or v is int)


func _vector(value: Array) -> Vector3:
	return Vector3(value[0], value[1], value[2])


## 运行时读进来的 GLB 贴图没有 mipmap，缩小后花纹发花；正式导入的贴图有，这里补上
var _mipmap_cache := {}


func _mipmapped(texture: Texture2D) -> Texture2D:
	if not _mipmap_cache.has(texture):
		var image := texture.get_image()
		if image == null:
			return texture
		if image.is_compressed():
			image.decompress()
		if not image.has_mipmaps():
			image.generate_mipmaps()
		_mipmap_cache[texture] = ImageTexture.create_from_image(image)
	return _mipmap_cache[texture]


func _apply_variant(variant: Dictionary, key_dir: Vector3) -> bool:
	for key: String in MAIN_PARAMS + OUTLINE_PARAMS:
		var value = variant.get(key)
		if key in ["paper_tint", "light_color", "shade_color", "ink_color"]:
			if not _is_vector(value):
				return _fail("颜色参数有误：" + key)
			value = _vector(value)
		elif not (value is float or value is int):
			return _fail("数值参数有误：" + key)
		for ink in materials:
			var pass_material: ShaderMaterial = ink.next_pass if key in OUTLINE_PARAMS else ink
			pass_material.set_shader_parameter(key, value)
	if variant.has("key_dir") and not _is_vector(variant.key_dir):
		return _fail("key_dir 格式有误")
	var light := _vector(variant.key_dir) if variant.has("key_dir") else key_dir  # 方案自带方向时不跟太阳
	for ink in materials:
		ink.set_shader_parameter("key_dir", light.normalized())
	return true


func _screen_box(actor: Node3D) -> Array:
	var meshes := actor.find_children("*", "MeshInstance3D", true, false)
	if actor is MeshInstance3D:
		meshes.push_front(actor)
	var world := AABB()
	for mesh: MeshInstance3D in meshes:
		if mesh.mesh == null or not mesh.is_visible_in_tree():
			continue
		var local := mesh.get_aabb()
		if mesh.skin != null:
			# 旧剑士带骨骼，按暂停时的姿势量。
			var posed := mesh.bake_mesh_from_current_skeleton_pose()
			if posed == null:
				return []
			local = posed.get_aabb()
		var box := mesh.global_transform * local
		world = world.merge(box) if world.has_surface() else box
	if not world.has_surface():
		return []
	var rect := Rect2(camera.unproject_position(world.position), Vector2.ZERO)
	for i in 8:
		rect = rect.expand(camera.unproject_position(world.get_endpoint(i)))
	# unproject_position 给的是界面坐标（1280×720），换成截图的像素（1920×1080）。这是包围盒的投影，只用来裁图，比人物实际占的像素大
	var k := Vector2(SIZE) / Vector2(root.content_scale_size)
	rect = Rect2(rect.position * k, rect.size * k)
	return [floori(rect.position.x), floori(rect.position.y), ceili(rect.end.x), ceili(rect.end.y)]


func _capture(filename: String, old_box: Array, model: Node3D) -> bool:
	await RenderingServer.frame_post_draw
	var new_box := _screen_box(model)
	for box: Array in [old_box, new_box]:
		if box.is_empty() or box[0] < 0 or box[1] < 0 or box[2] > SIZE.x or box[3] > SIZE.y:
			return _fail("%s 的人物超出画面或无法量取：%s" % [filename, box])
	var image := root.get_texture().get_image()
	if image == null or image.get_size() != SIZE:
		return _fail("未取得 1920×1080 画面：" + filename)
	var path := output.path_join(filename)
	var err := image.save_png(path)
	if err != OK:
		return _fail("截图失败：%s (%s)" % [path, error_string(err)])
	# 替换图也保留旧剑士的框，方便同位置裁切。
	boxes[filename] = {"old": old_box, "new": new_box}
	print("CAPTURE ", path, " OK")
	return true
