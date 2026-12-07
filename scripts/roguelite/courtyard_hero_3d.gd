extends Node3D
## 中庭里的 3D 剑士：跟随 2D 玩家的状态播放动作、转向，受击闪色，被遮挡时透出剪影。
## 模型和动作来自 assets/source/characters/swordsman_3d/04_绑骨/（阶段 4）。

const MODEL := preload("res://assets/models/characters/swordsman/swordsman.glb")
const INK := preload("res://scripts/roguelite/courtyard_ink_actor.gdshader")
const XRAY := preload("res://scripts/roguelite/courtyard_actor_xray.gdshader")
const WEAPON_DIR := "res://assets/models/weapons/swordsman/"  # 在 assets/source/weapons_3d/swordsman/ 里用 Blender 脚本做
## 每把武器的模型挂在哪：right 右手、left 左手（双持）、hip 左腰的鞘、back 背上的鞘、gourd 腰间葫芦、float 背后浮着的剑（诛仙另外三把）
const LOADOUT := {
	"katana": {"right": "katana/katana", "hip": "katana/saya"},
	"muramasa": {"right": "muramasa/muramasa", "hip": "muramasa/saya"},
	"monohoshizao": {"right": "monohoshizao/monohoshizao", "back": "monohoshizao/saya"},
	"duanshui": {"right": "duanshui/duanshui", "hip": "duanshui/sheath"},
	"higekiri": {"right": "higekiri/higekiri", "hip": "higekiri/saya"},
	"ganjiang_moye": {"right": "ganjiang_moye/ganjiang", "left": "ganjiang_moye/moye"},
	"zhuxian": {"right": "zhuxian/zhu", "float": ["zhuxian/lu", "zhuxian/xian", "zhuxian/jue"]},
	"qinglong": {"right": "qinglong/qinglong"},
	"excalibur": {"right": "excalibur/excalibur", "hip": "excalibur/sheath"},
	"riyue": {"right": "riyue/sun", "left": "riyue/moon"},
	"chunyang": {"right": "chunyang/chunyang", "back": "chunyang/sheath", "gourd": "chunyang/gourd"},
}
const ZHUXIAN := ["zhu", "lu", "xian", "jue"]
## 握拳：动作素材里拿刀的手常常半张开，长柄会从手掌穿过去。拿着武器的手每帧把手指弯成握住的样子（各节弯多少弧度）
const GRIP_BEND := {"1": 1.25, "2": 1.45, "3": 0.9}
const GRIP_THUMB := {"1": 0.25, "2": 0.45, "3": 0.5}
const UNITS := 100.0 / 1.8  # 骨架空间里一米有多长（模型 1.8 m 高，导出时缩放过）
const MIDLINE := 0.195      # 骨架空间里身体中线的 x（左右手挂点按它镜像）
const BACK := Vector3(0.0, -0.02, -0.15)    # 背上挂点在胸椎骨后面多远（米）
const BACK_TILT := 0.6      # 背上的鞘斜着放：鞘口在右肩上方，往左下斜
const FLOAT_AT := [Vector3(-0.30, -0.22, -0.24), Vector3(0.0, -0.12, -0.28), Vector3(0.30, -0.22, -0.24)]  # 诛仙另外三把浮在背后
const HEIGHT := 1.5        # 世界单位；模型本身 1.8 m
const MODEL_HEIGHT := 1.8
const RUN_REFERENCE := 3.5  # 跑步动作原速下脚着地时的地面速度（在 Blender 里量的 4.2 m/s × 1.5/1.8），用来避免滑步
const TURN_RATE := 16.0
const BLEND := 0.12
const DEATH_FROM := 1.2     # 死亡动作开头一段站着摇晃，跳过，直接从踉跄开始
const DEATH_TO := 3.7       # 之后已经倒地不动

var anim: AnimationPlayer
var model: Node3D
var materials: Array[ShaderMaterial] = []
var dead := false
var _yaw := 0.0
var _swing := 0
var _was_attacking := false
var _was_dashing := false
var _last_attack_time := 0.0
var _flash := 0.0
var kit := "katana"  # 加进场景前设好；之后换武器用 equip()
var weapons := {}  # 槽位 → 模型（float 槽是数组）
var _gear: Array[Node3D] = []
var _gear_materials: Array[ShaderMaterial] = []
var _sockets := {}
var _grip_bones: Array[int] = []
var _grip_poses: Array[Quaternion] = []
var _shown_variant := ""
var _time := 0.0


func _ready() -> void:
	model = MODEL.instantiate() as Node3D
	model.scale = Vector3.ONE * HEIGHT / MODEL_HEIGHT
	add_child(model)
	anim = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
	anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL  # _process 里推进
	for loop: StringName in [&"idle", &"run"]:
		anim.get_animation(loop).loop_mode = Animation.LOOP_LINEAR
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		_ink(mesh)
	equip(kit)
	anim.play(&"idle")


## 明暗用场景太阳的方向，这样和画出来的光影一致
func light_from(sun: DirectionalLight3D) -> void:
	for material in materials:
		material.set_shader_parameter("key_dir", sun.global_transform.basis.z)


func _ink(mesh: MeshInstance3D) -> void:
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for i in mesh.mesh.get_surface_count():
		var source := mesh.mesh.surface_get_material(i) as BaseMaterial3D
		var ink := ShaderMaterial.new()
		ink.shader = INK
		if source and source.albedo_texture:
			ink.set_shader_parameter("albedo_tex", source.albedo_texture)
		else:
			ink.set_shader_parameter("use_texture", false)
			if source:
				ink.set_shader_parameter("base_color", source.albedo_color)
		var xray := ShaderMaterial.new()
		xray.shader = XRAY
		xray.render_priority = 12
		ink.next_pass = xray
		mesh.set_surface_override_material(i, ink)
		materials.append(ink)


## 换武器：刀剑拿在手里（双持的副手拿左手），空鞘插在左腰或背在背上。模型的坐标就是挂点的本地坐标（+Y 刀身方向，握把中心在原点），单位是米
func equip(kit_id: String) -> void:
	kit = kit_id if LOADOUT.has(kit_id) else "katana"
	if model == null:  # 还没进场景：_ready 里再挂
		return
	for node in _gear:
		node.free()  # 立即释放，理由同 _swap_model
	for material in _gear_materials:
		materials.erase(material)
	_gear.clear()
	_gear_materials.clear()
	weapons.clear()
	_shown_variant = ""
	var plan: Dictionary = LOADOUT[kit]
	for slot: String in plan:
		if slot == "float":
			var list: Array[Node3D] = []
			for i in plan.float.size():
				list.append(_attach(plan.float[i], _socket("float%d" % i)))
			weapons[slot] = list
		else:
			weapons[slot] = _attach(plan[slot], _socket(slot))
	_hold(true, plan.has("left"))


func _attach(path: String, socket: Node3D) -> Node3D:
	var weapon := (load(WEAPON_DIR + path + ".glb") as PackedScene).instantiate() as Node3D
	weapon.scale = Vector3.ONE * model.scale.x / socket.global_transform.basis.get_scale().x  # 挂点在缩放过的骨架下
	socket.add_child(weapon)
	_gear.append(weapon)
	for mesh: MeshInstance3D in weapon.find_children("*", "MeshInstance3D", true, false):
		var before := materials.size()
		_ink(mesh)
		for i in range(before, materials.size()):
			_gear_materials.append(materials[i])
	return weapon


## 挂点：右手、左腰用模型自带的 weapon_r / sheath_l；左手、背上、葫芦、浮剑在这里按静止姿势算出来（骨架空间，+Y 朝上、+Z 朝前、-X 是右手边）
func _socket(slot: String) -> Node3D:
	if _sockets.has(slot):
		return _sockets[slot]
	var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
	var right := model.find_child("weapon_r", true, false) as Node3D
	var hip := model.find_child("sheath_l", true, false) as Node3D
	var socket: Node3D
	match slot:
		"right":
			socket = right
		"hip":
			socket = hip
		"left":  # 右手挂点对着身体中线镜像（静止姿势两只手的扭转不完全一样，所以在骨架空间里镜像）
			var held := _rest(skeleton, "mixamorig_RightHand") * right.transform
			var mirror := Basis(Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1))
			var place := Transform3D(mirror * held.basis * mirror, Vector3(2.0 * MIDLINE - held.origin.x, held.origin.y, held.origin.z))
			socket = _bone_socket(skeleton, "mixamorig_LeftHand", place)
		"back":  # 鞘口在右肩上方（剑士右手从肩后拔刀），鞘身往左下斜；鞘的宽面贴着背
			var along := Vector3(sin(BACK_TILT), -cos(BACK_TILT), 0.0)
			var basis := _blade_basis(along, Vector3(0, 0, 1))
			var center := _rest(skeleton, "mixamorig_Spine2").origin + BACK * UNITS
			socket = _bone_socket(skeleton, "mixamorig_Spine2", Transform3D(basis, center - along * 0.32 * UNITS))
		"gourd":  # 葫芦挂在左腰刀鞘的位置，竖直垂下
			var at := (_rest(skeleton, "mixamorig_Hips") * hip.transform).origin + Vector3(0.02, -0.02, 0.05) * UNITS
			socket = _bone_socket(skeleton, "mixamorig_Hips", Transform3D(_blade_basis(Vector3.DOWN, Vector3.RIGHT), at))
		_:  # float0..2：剑尖朝上，往外微微张开
			var i := int(slot.trim_prefix("float"))
			var offset: Vector3 = FLOAT_AT[i]
			var up := Vector3(offset.x * 0.9, 1.0, 0.0).normalized()  # 剑尖往外张开
			var basis := _blade_basis(up, Vector3(0, 0, -1))
			var center := _rest(skeleton, "mixamorig_Spine2").origin + offset * UNITS
			socket = _bone_socket(skeleton, "mixamorig_Spine2", Transform3D(basis, center))
			socket.set_meta("rest", socket.transform)
	_sockets[slot] = socket
	return socket


## 武器模型导出成 glb 后，Blender 里的 +Y（刀身方向）变成 -Z，+Z（刃口）变成 +Y；side 是刀身侧面的朝向（模型的 X）
func _blade_basis(blade: Vector3, side: Vector3) -> Basis:
	var z := -blade.normalized()
	var x := (side - z * side.dot(z)).normalized()
	return Basis(x, z.cross(x), z).scaled(Vector3.ONE * UNITS)


func _rest(skeleton: Skeleton3D, bone: String) -> Transform3D:
	return skeleton.get_bone_global_rest(skeleton.find_bone(bone))


func _bone_socket(skeleton: Skeleton3D, bone: String, place: Transform3D) -> Node3D:
	var attachment := BoneAttachment3D.new()
	attachment.bone_name = bone
	skeleton.add_child(attachment)
	var socket := Node3D.new()
	socket.transform = _rest(skeleton, bone).affine_inverse() * place
	attachment.add_child(socket)
	return socket


## 双持和诛仙随出招换手上的剑：莫邪掷出后左手空着；诛仙手里拿当前那把，另外三把浮在背后轻轻起伏
func _sync_weapons(player: Player, delta: float) -> void:
	_time += delta
	var weapon := player.swordsman_weapon
	if weapon == null:
		return
	if kit == "ganjiang_moye" and weapons.has("left"):
		weapons.left.visible = weapon._moye_state == ""
	if kit == "zhuxian":
		var current: String = weapon._variant if weapon._variant != "" else "zhu"
		if current != _shown_variant:
			_shown_variant = current
			var order := ZHUXIAN.slice(ZHUXIAN.find(current)) + ZHUXIAN.slice(0, ZHUXIAN.find(current))
			_swap_model(weapons.right, "zhuxian/" + order[0])
			for i in 3:
				_swap_model(weapons.float[i], "zhuxian/" + order[i + 1])
		for i in 3:
			var socket := weapons.float[i].get_parent() as Node3D
			var rest: Transform3D = socket.get_meta("rest")
			socket.transform = rest.translated_local(Vector3(0, 0, -sin(_time * 2.2 + i * 2.1) * 0.025))  # 顺着剑身上下 2.5 cm


## 把挂点上的模型换成另一把（诛仙轮换）
func _swap_model(holder: Node3D, path: String) -> void:
	if holder.get_meta("path", "") == path:
		return
	holder.set_meta("path", path)
	for mesh: MeshInstance3D in holder.find_children("*", "MeshInstance3D", true, false):
		for i in mesh.get_surface_override_material_count():
			var used := mesh.get_surface_override_material(i) as ShaderMaterial
			materials.erase(used)
			_gear_materials.erase(used)
	for child in holder.get_children():
		child.free()  # 立即释放：留到帧末释放时，渲染器会去读已经换掉的材质而报错
	var fresh := (load(WEAPON_DIR + path + ".glb") as PackedScene).instantiate() as Node3D
	for mesh: MeshInstance3D in fresh.find_children("*", "MeshInstance3D", true, false):
		var copy := mesh.duplicate() as MeshInstance3D
		holder.add_child(copy)
		copy.transform = mesh.transform
		var before := materials.size()
		_ink(copy)
		for i in range(before, materials.size()):
			_gear_materials.append(materials[i])
	fresh.free()


func sync(player: Player, at: Vector3, delta: float) -> void:
	position = at
	if dead:
		return
	_sync_weapons(player, delta)
	var attacking := player.weapon_pose_active()
	var dashing := player.is_dashing()
	var moving := player.velocity.length() > 1.0
	var look := player.weapon_aim() if attacking else (player.velocity if moving else player.facing)
	if look.length_squared() > 0.0001:
		var target := atan2(look.x, look.y)
		_yaw = lerp_angle(_yaw, target, 1.0 - exp(-(TURN_RATE * 2.0 if attacking else TURN_RATE) * delta))
		rotation.y = _yaw
	if dashing:
		if not _was_dashing:
			_play(&"dash", (Player.DASH_TIME + Player.DASH_INVINCIBLE) * 1.2, true)
	elif player.is_hurt():
		if anim.current_animation != "hit":
			_play(&"hit", 0.25 * 1.6, true)
	elif attacking:
		if not _was_attacking or player._attack_time > _last_attack_time + 0.001:
			_swing = (_swing + 1) % 2
			_play(&"attack" if _swing == 0 else &"attack2", maxf(0.28, player._attack_time), true)
	elif moving:
		_loop(&"run", clampf(player.velocity.length() * 0.01 / RUN_REFERENCE, 0.6, 1.6))
	else:
		_loop(&"idle", 1.0)
	_last_attack_time = player._attack_time
	_was_attacking = attacking
	_was_dashing = dashing
	_flash = maxf(_flash - delta * 5.0, 0.55 if player.is_hurt() else 0.0)
	for material in materials:
		material.set_shader_parameter("flash", Color(1.0, 0.62, 0.58, _flash))


## 播放一次性动作，按给定时长加速（游戏里的出招、冲刺都比动作素材短得多）
func _play(action: StringName, duration: float, restart: bool) -> void:
	anim.speed_scale = 1.0
	var speed := clampf(anim.get_animation(action).length / duration, 1.0, 6.0)
	anim.play(action, BLEND * 0.5, speed)
	if restart:
		anim.seek(0.0, true)


## 循环动作；跑步的播放速度跟着实际移动速度走
func _loop(action: StringName, speed: float) -> void:
	if anim.current_animation != String(action):
		anim.play(action, BLEND)
	anim.speed_scale = speed


## 倒地：游戏会立刻暂停，所以动作要在暂停时继续播；整段压进 duration 秒里
func die(duration: float) -> void:
	dead = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	var span := DEATH_TO - DEATH_FROM
	anim.speed_scale = 1.0
	anim.play(&"death", 0.08, span / maxf(0.4, duration))
	anim.seek(DEATH_FROM, true)


func revive() -> void:
	dead = false
	process_mode = Node.PROCESS_MODE_INHERIT
	anim.play(&"idle", BLEND)


## 哪只手握着武器：记下这些手指骨骼和握拳时的姿势（相对静止姿势往掌心弯）
func _hold(right: bool, left: bool) -> void:
	var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
	_grip_bones.clear()
	_grip_poses.clear()
	for side: String in (["Right"] if right else []) + (["Left"] if left else []):
		var sign := 1.0 if side == "Right" else -1.0  # 左手是镜像：往掌心弯的方向相反
		for finger: String in ["Index", "Middle", "Ring", "Pinky", "Thumb"]:
			for joint: String in ["1", "2", "3"]:
				var bone := skeleton.find_bone("mixamorig_%sHand%s%s" % [side, finger, joint])
				if bone < 0:
					continue
				var bend: float = (GRIP_THUMB if finger == "Thumb" else GRIP_BEND)[joint]
				_grip_bones.append(bone)
				_grip_poses.append(skeleton.get_bone_rest(bone).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, bend * sign))


## 动作由这里推进（不让动作播放器自己跑），推进完再把握刀的手指弯回握拳，不然会被动作素材的张开手盖掉
func _process(delta: float) -> void:
	if anim == null:
		return
	anim.advance(delta)
	var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
	for i in _grip_bones.size():
		skeleton.set_bone_pose_rotation(_grip_bones[i], _grip_poses[i])

