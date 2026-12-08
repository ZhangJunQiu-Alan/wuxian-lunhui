extends Node3D

const PaintedCourtyard := preload("res://scripts/roguelite/fimbulwinter_courtyard_painted.gd")
const Layout := preload("res://scripts/roguelite/fimbulwinter_courtyard_layout.gd")
const FimbulwinterPlayer := preload("res://scripts/roguelite/fimbulwinter_courtyard_player.gd")
const SCALE := 0.01
const CAMERA_OFFSET := Vector3(-8.0, 14.4, 9.8)
const FIRES := [Vector2(-2387, 192), Vector2(-1373, -251), Vector2(-855, -218),
	Vector2(-349, -500), Vector2(735, -69)]
const AMBER := Color("#ffd290")
const ICE := Color("#9ddff7")
const HEADLAND := preload("res://assets/models/midgard/courtyard/v4/headland.glb")
const SHADOW_SHADER := preload("res://scripts/roguelite/courtyard_contact_shadow.gdshader")
const PORTAL_SHADER := preload("res://scripts/roguelite/courtyard_portal.gdshader")
const OUTLINE_SHADER := preload("res://scripts/roguelite/courtyard_actor_outline.gdshader")
const Hero3D := preload("res://scripts/roguelite/courtyard_hero_3d.gd")
const Enemy3D := preload("res://scripts/roguelite/courtyard_enemy_3d.gd")
const AIM_LENGTH := 4.2  # 冰锥瞄准线长度（世界单位）

var player: Player
var camera: Camera3D
var shutter: Node3D
var entrance_shutter: Node3D
var entrance_sealed := false
var portal_ready := false
var _approach_seal: Node3D
var _dormant_gate: Node3D
var _awakened_gate: Node3D
var _portal_material: ShaderMaterial
var _painted: PaintedCourtyard
var _snow: GPUParticles3D
var _portal_dust: CPUParticles3D
var _center := Vector3.ZERO
var hero: Hero3D
var _hero_shadow: MeshInstance3D
var _contact: ShaderMaterial
var _sun: DirectionalLight3D
var _actors: Dictionary[Enemy, Node3D] = {}
var _shots: Dictionary[EnemyProjectile, Node3D] = {}
var _clock := 0.0
var _impact := 0.0
var _impact_direction := Vector3.RIGHT
var _player_hp := 0.0
var exit_threshold: PackedVector2Array


func _ready() -> void:
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color("#17263a")
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color("#97aac8")
	world.environment.ambient_light_energy = 0.57
	world.environment.glow_enabled = true
	world.environment.glow_intensity = 0.21
	world.environment.glow_strength = 0.82
	world.environment.glow_hdr_threshold = 1.18
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-27, -36, 0)
	sun.light_color = Color("#fff0dc")
	sun.light_energy = 0.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40.0
	add_child(sun)
	_sun = sun
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-37, 144, 0)
	fill.light_color = Color("#95b4ec")
	fill.light_energy = 0.29
	add_child(fill)
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 9.4
	camera.position = CAMERA_OFFSET
	add_child(camera)
	camera.look_at(Vector3.ZERO, Vector3.UP)

	_follow_camera(1.0)
	var ruins := HEADLAND.instantiate()
	add_child(ruins)
	var perimeter := Layout.boundary_anchors(ruins)
	(player as FimbulwinterPlayer).perimeter = perimeter
	for anchor in perimeter:
		RoomCollision.add_obstacle(Vector2(anchor.x, anchor.y + RoomCollision.FOOT), anchor.z)
	for cover in Layout.COVERS:
		RoomCollision.add_obstacle(cover.foot + Vector2(0, RoomCollision.FOOT), cover.radius)
	shutter = ruins.find_child("GateShutter*", true, false) as Node3D
	entrance_shutter = ruins.find_child("EntranceShutter*", true, false) as Node3D
	_dormant_gate = ruins.find_child("DormantGate*", true, false) as Node3D
	_awakened_gate = ruins.find_child("AwakenedGate*", true, false) as Node3D
	_painted = PaintedCourtyard.new()
	_painted.name = "PaintedCourtyard"
	add_child(_painted)
	_painted.install(ruins, camera, _dormant_gate, _awakened_gate, entrance_shutter, CAMERA_OFFSET)
	entrance_shutter.position.y = 2.83
	entrance_shutter.hide()
	_setup_portal()
	_contact = ShaderMaterial.new()
	_contact.shader = SHADOW_SHADER

	for point: Vector2 in FIRES:
		var at := world_at(Layout.expand(point))
		_painted.add_brazier(at)
		_motes(at + Vector3.UP * .76, Color("#ffc189"), 14, 1.08,
			Vector3(.10, .025, .10), Vector3(.14, 1.0, 0))
	_snow = _snowfall()

	_hero_shadow = _contact_shadow(self)
	hero = Hero3D.new()
	hero.name = "Hero3D"
	if player.swordsman_weapon:
		hero.kit = player.swordsman_weapon.kit_id
	add_child(hero)
	hero.light_from(sun)
	player.died.connect(func() -> void:
		if player.is_dead:
			hero.die(player.death_duration()))
	player.struck.connect(_on_struck)
	_player_hp = player.hp
	player.hp_changed.connect(_on_player_hp)
	_ring(self, 0.235, Color("#b3e0e8b8"), 0.015).name = "PlayerRing"
	_approach_seal = Node3D.new()
	_approach_seal.position = world_at(Vector2(get_parent().APPROACH_LIMIT, 0))
	add_child(_approach_seal)
	for i in range(-8, 9):
		var z := i * 0.48
		var warmth := Color(0.94, 0.79, 0.51, 0.32 + 0.25 * (1.0 - absf(z) / 4.0))
		_beam(_approach_seal, Vector3(0.035 * sin(i), 0.030, z), Vector3(0.036, 0.008, 0.29), warmth)
	_approach_seal.hide()
	_sync_hero(0.0)


func world_at(point: Vector2) -> Vector3:
	return Vector3(point.x, 0, point.y) * SCALE


func exit_gate_position() -> Vector3:
	return _dormant_gate.global_position


func ground_at(screen_point: Vector2) -> Vector2:
	var origin := camera.project_ray_origin(screen_point)
	var direction := camera.project_ray_normal(screen_point)
	var point := origin - direction * (origin.y / direction.y)
	return Vector2(point.x, point.z) / SCALE


func track(enemy: Enemy) -> void:
	var actor := Node3D.new()
	actor.position = world_at(enemy.global_position)
	add_child(actor)
	_contact_shadow(actor).position.y = 0.018
	var top := 0.83
	if Enemy3D.MODELS.has(enemy.type_id):  # 有 3D 模型的敌人（尸鬼、冰霜精魂）；模型挂在场景下，敌人死后还要留着播倒地
		var model := Enemy3D.new()
		model.name = "Foe3D"
		add_child(model, true)
		model.setup(enemy.type_id, _sun)
		model.configure(enemy as CourtFoe)
		actor.set_meta("model", model)
		top = model.head_height() + 0.16
	else:
		_billboard(actor, 0.0187).name = "Body"
	_ring(actor, 0.22, Color("#a64f477c"), 0.013)
	var hp := _beam(actor, Vector3(0, top, -0.30), Vector3(0.33, 0.027, 0.035), Color("#ff8270"))
	hp.name = "Health"
	hp.hide()
	if enemy.type_id == "ice_spirit":
		var cast := _ring(actor, 0.37, ICE, 0.025)
		cast.name = "Cast"
		cast.hide()
		actor.add_child(_aim_line())
	if enemy is CourtFoe:
		(enemy as CourtFoe).spike_cast.connect(_ice_spike)
	actor.set_meta("hp", enemy.hp)
	_actors[enemy] = actor
	enemy.killed.connect(_foe_fell)
	enemy.tree_exiting.connect(_forget.bind(enemy, actor))
	_sync_enemy(enemy, actor)


func _forget(enemy: Enemy, actor: Node3D) -> void:
	_actors.erase(enemy)
	if is_instance_valid(actor):
		var model: Enemy3D = actor.get_meta("model", null)
		if is_instance_valid(model) and not model.dying:
			model.queue_free()
		actor.queue_free()


func _foe_fell(enemy: Enemy) -> void:
	if _actors.has(enemy):
		var actor := _actors[enemy]
		actor.set_meta("hp", enemy.hp)
		_hit(enemy.global_position, true)
		var model: Enemy3D = actor.get_meta("model", null)
		if is_instance_valid(model):  # 砍死时尸体被击飞 1–1.5 m（不穿墙）
			var away := player.global_position.direction_to(enemy.global_position)
			var landing := enemy.global_position + away * randf_range(100.0, 150.0)
			landing = RoomCollision.push_out(Game.clamp_to_map(landing, enemy.radius), enemy.radius)
			model.die(away, world_at(landing))


func set_approach_seal(visible_seal: bool) -> void:
	_approach_seal.visible = visible_seal


func seal_entrance() -> void:
	entrance_sealed = true
	entrance_shutter.show()
	var drop := create_tween().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	drop.tween_property(entrance_shutter, "position:y", 0.0, 0.42)
	drop.tween_callback(_shutter_impact)


func _shutter_impact() -> void:
	Audio.sfx("surtr_gate", -7.0)
	_impact = .15
	_impact_direction = Vector3(.4, .37, .58)
	var dust := _motes(entrance_shutter.global_position + Vector3.UP * .1, Color("#b6c9dd9c"),
		32, .58, Vector3(.6,.04,.39), Vector3(.08, 1, .11))
	dust.one_shot = true
	get_tree().create_timer(.85).timeout.connect(dust.queue_free)


func _setup_portal() -> void:
	_awakened_gate.hide()
	var aperture := _painted.portal_aperture(_awakened_gate)
	var veil := _mesh(_awakened_gate, aperture, Vector3.ZERO, Color.WHITE)
	_portal_material = ShaderMaterial.new()
	_portal_material.shader = PORTAL_SHADER
	_portal_material.render_priority = 3
	veil.material_override = _portal_material

	_portal_dust = _motes(_awakened_gate.global_position + Vector3.UP * .16,
		Color("#88d9fccc"), 26, 1.8, Vector3(.46,.04,.63), Vector3(.05,1,.03))
	(_portal_dust.mesh as QuadMesh).size *= .65
	_portal_dust.emitting = false

	_dormant_gate.get_parent_node_3d().global_position.x += Layout.EAST_SHIFT * SCALE
	var arrays := aperture.surface_get_arrays(0)
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	# Match the painted sill by projecting the light curtain's lower edge onto walkable ground.
	for uv in [Vector2.DOWN, Vector2.ONE]:
		var corner := veil.to_global(vertices[uvs.find(uv)])
		exit_threshold.append(ground_at(camera.unproject_position(corner)))


func awaken_exit() -> void:
	var reveal := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	reveal.tween_property(shutter, "position:y", 2.72, 0.25)
	reveal.tween_callback(_reveal_restored_arch)
	reveal.tween_method(_set_portal_light, 0.0, 1.0, 0.47)
	reveal.tween_callback(func() -> void: portal_ready = true)


func _reveal_restored_arch() -> void:
	shutter.hide()
	_dormant_gate.hide()
	_awakened_gate.show()
	_portal_dust.emitting = true
	Audio.sfx("milestone", -6.0)

func _set_portal_light(amount: float) -> void:
	_portal_material.set_shader_parameter("reveal", amount)
	_painted.set_portal_reveal(amount)


func _process(delta: float) -> void:
	_clock += delta
	_painted.pulse(_clock)
	_impact = maxf(0.0, _impact - delta)
	_follow_camera(1.0 - exp(-7.0 * delta))
	_snow.position = _center + Vector3(0,3.1,0)
	_sync_hero(delta)
	for enemy: Enemy in _actors:
		_sync_enemy(enemy, _actors[enemy])
	for shot: EnemyProjectile in get_tree().get_nodes_in_group("enemy_projectiles"):
		if not _shots.has(shot):
			var projectile := _ice_shard()
			_shots[shot] = projectile
			shot.tree_exiting.connect(_forget_shot.bind(shot, projectile))
		var visual := _shots[shot]
		visual.position = world_at(shot.global_position) + Vector3.UP * 0.72  # 精魂胸口的高度
		visual.rotation.y = atan2(shot.direction.x, shot.direction.y)


func _follow_camera(weight: float) -> void:
	var at := world_at(player.global_position)
	var court_weight := smoothstep(-6.72, -4.5, at.x)
	var target := Vector3(clampf(at.x + lerpf(1.34, 1.12, court_weight), -25.4, 19.6), 0.0,
		lerpf(clampf(at.z * .68 - .83, -4.8, 4.05), clampf(at.z * .77 - .78, -7.0, 6.0), court_weight))
	_center = _center.lerp(target, weight)
	var approach_size := 9.0 + 1.88 * (1.0 - smoothstep(4.5, 8.3, absf(at.x)))
	var court_size := 9.0 + .62 * smoothstep(-6.0, -.8, at.x) * (1.0 - smoothstep(10.4, 14.0, at.x))
	camera.size = lerpf(camera.size, lerpf(approach_size, court_size, court_weight), weight)
	var shake := _impact_direction * sin(_impact * 155.0) * _impact * .59 * Settings.screen_shake
	camera.position = _center + CAMERA_OFFSET + shake


func _contact_shadow(parent: Node3D) -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = Vector2(1.01, 0.81)
	var shadow := _mesh(parent, plane, Vector3.ZERO, Color.WHITE)
	shadow.material_override = _contact
	return shadow


func _forget_shot(shot: EnemyProjectile, visual: Node3D) -> void:
	_shots.erase(shot)
	if is_instance_valid(visual) and is_inside_tree() and not is_queued_for_deletion():
		var trail := visual.get_node("Trail") as CPUParticles3D  # 冰棱碎掉时尾迹留一下再消失
		trail.emitting = false
		trail.reparent(self)
		get_tree().create_timer(trail.lifetime).timeout.connect(trail.queue_free)
		visual.queue_free()


## 冰霜精魂射出的冰棱：发亮的尖锥（亮度超过泛光阈值），后面拖一串冷雾
func _ice_shard() -> Node3D:
	var shard := Node3D.new()
	add_child(shard)
	var cone := CylinderMesh.new()
	cone.top_radius = 0.0
	cone.bottom_radius = 0.055
	cone.height = 0.34
	cone.radial_segments = 5
	cone.rings = 1
	var tip := _mesh(shard, cone, Vector3.ZERO, Color(1.2, 1.55, 1.85))
	tip.rotation.x = PI / 2.0  # 尖头朝 +Z（前进方向）
	var trail := CPUParticles3D.new()
	trail.name = "Trail"
	trail.position.z = -0.12
	trail.local_coords = false
	trail.amount = 14
	trail.lifetime = 0.35
	trail.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	trail.emission_sphere_radius = 0.03
	trail.spread = 180.0
	trail.gravity = Vector3.ZERO
	trail.initial_velocity_min = 0.02
	trail.initial_velocity_max = 0.12
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 1.0))
	fade.add_point(Vector2(1.0, 0.0))
	trail.scale_amount_curve = fade
	var puff := QuadMesh.new()
	puff.size = Vector2.ONE * 0.13
	var material := Enemy3D.soft_material(Color("#cdeeffc0"), false)
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	puff.material = material
	trail.mesh = puff
	shard.add_child(trail)
	return shard


## 冰锥的瞄准线：施法时从精魂脚下沿出手方向铺一条细线，越来越亮；锁定方向后变白变粗
func _aim_line() -> Node3D:
	var aim := Node3D.new()
	aim.name = "Aim"
	aim.hide()
	var line := _beam(aim, Vector3(0, 0.03, 0.3 + AIM_LENGTH * 0.5), Vector3(0.05, 0.004, AIM_LENGTH), ICE)
	line.name = "Line"
	(line.material_override as StandardMaterial3D).blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	return aim


func _show_aim(aim: Node3D, foe: CourtFoe) -> void:
	aim.visible = foe.action == "bolt" and not foe._struck
	if not aim.visible:
		return
	aim.rotation.y = atan2(foe.aim.x, foe.aim.y)
	var line := aim.get_node("Line") as MeshInstance3D
	var locked := foe.aim_locked()
	line.scale.x = 1.8 if locked else 1.0
	(line.material_override as StandardMaterial3D).albedo_color = Color(1.0, 1.0, 1.0, 0.85) if locked else Color(ICE, 0.15 + 0.45 * foe.charge())


## 冰刺：玩家脚下先亮一圈预警，圈里慢慢填满；delay 秒后一簇冰棱从地里刺出来，那时还站在圈里就挨打
func _ice_spike(at: Vector2, radius: float, delay: float, damage: float) -> void:
	var spot := Node3D.new()
	spot.name = "IceSpike"
	spot.position = world_at(at)
	add_child(spot)
	var size := radius * SCALE
	var edge := _ring(spot, size, ICE, 0.03)
	var fill := _mesh(spot, CylinderMesh.new(), Vector3.UP * 0.02, Color(ICE, 0.22))
	var disc := fill.mesh as CylinderMesh
	disc.top_radius = size
	disc.bottom_radius = size
	disc.height = 0.004
	fill.scale = Vector3(0.05, 1.0, 0.05)
	var warn := spot.create_tween()
	warn.tween_property(fill, "scale", Vector3.ONE, delay).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	warn.tween_callback(func() -> void:
		edge.queue_free()
		fill.queue_free()
		if is_instance_valid(player) and player.global_position.distance_to(at) <= radius + Player.RADIUS * 0.5:
			player.take_damage(damage, null)
		_erupt(spot, size))


func _erupt(spot: Node3D, size: float) -> void:
	_impact = maxf(_impact, 0.06)
	_impact_direction = Vector3(0.0, 1.0, 0.0)
	var grow := spot.create_tween().set_parallel(true)
	for i in 7:
		var cone := CylinderMesh.new()
		cone.top_radius = 0.0
		cone.bottom_radius = 0.07 if i == 0 else randf_range(0.04, 0.06)
		cone.height = 0.75 if i == 0 else randf_range(0.35, 0.6)
		cone.radial_segments = 5
		cone.rings = 1
		var angle := TAU * i / 6.0 + randf_range(-0.3, 0.3)
		var offset := Vector3.ZERO if i == 0 else Vector3(cos(angle), 0.0, sin(angle)) * size * randf_range(0.45, 0.8)
		var shard := _mesh(spot, cone, offset, Color(1.15, 1.45, 1.75) if i % 2 == 0 else Color(0.8, 1.05, 1.3))
		shard.rotation = Vector3(offset.z, 0.0, -offset.x) * 0.9  # 外圈的冰棱往外斜
		shard.scale = Vector3(1.0, 0.01, 1.0)
		var top := shard.position + Vector3.UP * cone.height * 0.5
		grow.tween_property(shard, "scale", Vector3.ONE, 0.09).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		grow.tween_property(shard, "position", top, 0.09).set_ease(Tween.EASE_OUT)
		grow.tween_property(shard, "scale", Vector3(1.0, 0.01, 1.0), 0.3).set_delay(0.55).set_ease(Tween.EASE_IN)
		grow.tween_property(shard, "position", shard.position, 0.3).set_delay(0.55).set_ease(Tween.EASE_IN)
	var ring := _shockwave(spot, Color(0.7, 0.9, 1.0, 0.8))
	grow.tween_property(ring, "scale", Vector3.ONE * size * 18.0, 0.22).from(Vector3.ONE * size * 4.0).set_ease(Tween.EASE_OUT)
	grow.tween_property(ring.material_override, "albedo_color:a", 0.0, 0.22)
	grow.chain().tween_callback(spot.queue_free)


func _billboard(parent: Node3D, pixel_size: float) -> Sprite3D:
	var body := Sprite3D.new()
	body.rotation = camera.rotation
	body.pixel_size = pixel_size
	body.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	body.alpha_scissor_threshold = 0.36
	body.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(body)
	var outline_mesh := QuadMesh.new()
	var outline := _mesh(body, outline_mesh, Vector3.ZERO, Color.WHITE)
	outline.name = "OccludedOutline"
	var hint := ShaderMaterial.new()
	hint.shader = OUTLINE_SHADER
	hint.render_priority = 12
	outline.material_override = hint
	return body


func _frame(body: Sprite3D, texture: Texture2D, flipped: bool, at: Vector3) -> void:
	var outline := body.get_node("OccludedOutline") as MeshInstance3D
	var hint := outline.material_override as ShaderMaterial
	if body.texture != texture:
		body.texture = texture
		var quad := outline.mesh as QuadMesh
		quad.size = texture.get_size() * body.pixel_size
		var frame := texture as AtlasTexture
		if frame:
			var atlas := frame.atlas
			var size := atlas.get_size()
			var region := frame.region
			hint.set_shader_parameter("body_texture", atlas)
			hint.set_shader_parameter("frame_region", Vector4(
				region.position.x / size.x, region.position.y / size.y,
				region.size.x / size.x, region.size.y / size.y))
		else:
			hint.set_shader_parameter("body_texture", texture)
			hint.set_shader_parameter("frame_region", Vector4(0.0,0.0,1.0,1.0))
	body.flip_h = flipped
	hint.set_shader_parameter("flipped", flipped)
	body.position = at + camera.basis.y * (texture.get_height() * body.pixel_size * 0.5 - 0.087)


## 武器打中敌人：重击、砍死敌人时镜头冲得更狠（普通命中的火花和轻推在 _hit 里，按敌人掉血触发）
func _on_struck(direction: Vector2, heavy: bool, killed: bool) -> void:
	_impact_direction = Vector3(direction.x, 0.0, direction.y)
	_impact = maxf(_impact, 0.13 if heavy else (0.1 if killed else 0.075))


## 剑士挨打：从打过来的方向在胸口迸出一簇暗红碎屑和一圈冲击波，镜头往挨打方向顿一下（不做全屏闪）
func _on_player_hp(hp: float, _max_hp: float) -> void:
	var lost := hp < _player_hp
	_player_hp = hp
	if not lost or hero.dead:
		return
	var from := player.global_position + Vector2.RIGHT
	var best := INF
	for enemy: Enemy in _actors:
		var d := enemy.global_position.distance_squared_to(player.global_position)
		if d < best:
			best = d
			from = enemy.global_position
	var push := from.direction_to(player.global_position)
	_impact_direction = Vector3(push.x, 0.0, push.y)
	_impact = maxf(_impact, 0.12)
	var burst := Node3D.new()
	burst.position = world_at(player.global_position) - _impact_direction * 0.22 + Vector3.UP * 0.9  # 在挨打的那一侧，别被身体挡住
	add_child(burst)
	var scatter := burst.create_tween().set_parallel(true)
	for i in 12:
		var angle := push.angle() + randf_range(-0.9, 0.9)
		var direction := Vector3(cos(angle), randf_range(-0.1, 0.5), sin(angle))
		var bit := _beam(burst, direction * 0.05, Vector3(0.03, 0.03, randf_range(0.1, 0.2)), Color("#e0453a") if i % 3 else Color("#fff0e6"))
		bit.rotation.y = atan2(direction.x, direction.z)
		var life := randf_range(0.18, 0.32)
		scatter.tween_property(bit, "position", direction * randf_range(0.3, 0.6), life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		scatter.tween_property(bit, "scale", Vector3.ZERO, life).set_ease(Tween.EASE_IN)
	var ring := _shockwave(burst, Color(1.0, 0.45, 0.38, 0.8))
	scatter.tween_property(ring, "scale", Vector3.ONE * 2.6, 0.2).from(Vector3.ONE * 0.5).set_ease(Tween.EASE_OUT)
	scatter.tween_property(ring.material_override, "albedo_color:a", 0.0, 0.2)
	scatter.chain().tween_callback(burst.queue_free)


func _sync_hero(delta: float) -> void:
	var at := world_at(player.global_position)
	if hero.dead and not player.is_dead:
		hero.revive()
	hero.sync(player, at, delta)
	_hero_shadow.position = at + Vector3.UP * 0.018
	get_node("PlayerRing").position = at + Vector3.UP * 0.027


func _sync_enemy(enemy: Enemy, actor: Node3D) -> void:
	actor.position = world_at(enemy.global_position)
	var model: Enemy3D = actor.get_meta("model", null)
	var hp := actor.get_node("Health") as MeshInstance3D
	hp.visible = enemy.hp < enemy.max_hp and enemy.hp > 0.0
	hp.scale.x = maxf(0.01, enemy.hp / enemy.max_hp)
	if enemy.hp < float(actor.get_meta("hp")):
		_hit(enemy.global_position, false)
		if model:
			model.react()
	actor.set_meta("hp", enemy.hp)
	var foe := enemy as CourtFoe
	if actor.has_node("Cast"):
		actor.get_node("Cast").visible = foe.action != ""
		_show_aim(actor.get_node("Aim") as Node3D, foe)
	if model:
		model.sync(foe, actor.position, get_process_delta_time())
		return
	var anim := enemy._actions
	var body := actor.get_node("Body") as Sprite3D
	var texture := anim.sprite_frames.get_frame_texture(anim.animation, anim.frame) if anim else (enemy._sprite as Sprite2D).texture
	var floating := 0.12 + sin(_clock * 5.0) * 0.05 if enemy.type_id == "ice_spirit" else 0.0
	_frame(body, texture, bool(enemy._sprite.get("flip_h")), Vector3.UP * floating)
	body.modulate = Color("#e2e8f4").lerp(Color(2.2, 2.1, 1.8), enemy.hit_flash())  # 受击闪白，逐渐褪去
	var squash := enemy.hit_squash()
	body.scale = Vector3(squash.x, squash.y, 1.0)


func show_slash(at: Vector2, direction: Vector2, radius: float, half_angle: float, critical: bool) -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var outer := radius * SCALE
	for i in 24:
		var u := float(i) / 24.0
		var v := float(i + 1) / 24.0
		var a := direction.rotated(lerpf(-half_angle, half_angle, u))
		var b := direction.rotated(lerpf(-half_angle, half_angle, v))
		var ai := Vector3(a.x, 0.0, a.y) * outer
		var bi := Vector3(b.x, 0.0, b.y) * outer
		var inner_a := ai * (1.0 - 0.24 * sin(PI * u))
		var inner_b := bi * (1.0 - 0.24 * sin(PI * v))
		for vertex: Vector3 in [ai, bi, inner_a, bi, inner_b, inner_a]:
			surface.add_vertex(vertex)
	var slash := _mesh(self, surface.commit(), world_at(at) + Vector3.UP * 0.27, AMBER if critical else Color("#e5faffed"))
	var trail := create_tween().set_parallel(true)
	trail.tween_property(slash.material_override, "albedo_color:a", 0.0, 0.18)
	trail.tween_property(slash, "scale", Vector3(1.10, 1.0, 1.10), 0.18)
	trail.chain().tween_callback(slash.queue_free)


func _hit(point: Vector2, defeated: bool) -> void:
	var aim := player.global_position.direction_to(point)
	_impact_direction = Vector3(aim.x, 0.0, aim.y)
	_impact = 0.09 if defeated else 0.065
	var sparks := Node3D.new()
	sparks.position = world_at(point) + Vector3.UP * 0.28
	add_child(sparks)
	var scatter := sparks.create_tween().set_parallel(true)
	var count := 22 if defeated else 14  # 火花顺着出刀方向喷出去，一半贴着刀向，一半散开
	for i in count:
		var spread := randf_range(-0.5, 0.5) if i % 2 == 0 else randf_range(-1.4, 1.4)
		var angle := aim.angle() + spread
		var direction := Vector3(cos(angle), randf_range(0.15, 0.55), sin(angle))
		var length := randf_range(0.09, 0.2)
		var particle := _beam(sparks, direction * 0.06, Vector3(0.018, 0.02, length), AMBER if i % 3 else Color.WHITE)
		particle.rotation.y = atan2(direction.x, direction.z)
		var life := randf_range(0.16, 0.3)
		scatter.tween_property(particle, "position", direction * randf_range(0.4, 0.8), life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
		scatter.tween_property(particle, "scale", Vector3.ZERO, life).set_ease(Tween.EASE_IN)
	var ring := _shockwave(sparks, Color(1.0, 0.95, 0.85, 0.85))  # 命中点扩散的一圈冲击波
	scatter.tween_property(ring, "scale", Vector3.ONE * (3.2 if defeated else 2.4), 0.22).from(Vector3.ONE * 0.4).set_ease(Tween.EASE_OUT)
	scatter.tween_property(ring.material_override, "albedo_color:a", 0.0, 0.22)
	scatter.chain().tween_callback(sparks.queue_free)


func _shockwave(parent: Node3D, color: Color) -> MeshInstance3D:
	var torus := TorusMesh.new()
	torus.inner_radius = 0.085
	torus.outer_radius = 0.1
	torus.rings = 24
	torus.ring_segments = 4
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.no_depth_test = true
	material.albedo_color = color
	var ring := MeshInstance3D.new()
	ring.mesh = torus
	ring.material_override = material
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.rotation = camera.rotation  # 正对镜头，像一圈平面冲击波
	ring.rotate_object_local(Vector3.RIGHT, PI / 2.0)
	parent.add_child(ring)
	return ring


func _motes(at: Vector3, color: Color, count: int, life: float, area: Vector3, drift: Vector3) -> CPUParticles3D:
	var air := CPUParticles3D.new()
	air.position = at
	air.amount = count
	air.lifetime = life
	air.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	air.emission_box_extents = area
	air.direction = drift
	air.spread = 28.0
	air.gravity = Vector3(.13, .07, .0)
	air.initial_velocity_min = .2
	air.initial_velocity_max = 1.1
	air.scale_amount_min = .24
	air.scale_amount_max = 1.20
	var mote := QuadMesh.new()
	mote.size = Vector2.ONE * .054
	var material := _material(color)
	material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mote.material = material
	air.mesh = mote
	add_child(air)
	return air


func _snowfall() -> GPUParticles3D:
	var air := GPUParticles3D.new()
	air.amount = 150
	air.lifetime = 4.3
	air.preprocess = 4.3
	air.local_coords = true
	air.visibility_aabb = AABB(Vector3(-11,-5,-10),Vector3(22,10,20))
	var wind := ParticleProcessMaterial.new()
	wind.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	wind.emission_box_extents = Vector3(10.6,1.66,8.5)
	wind.direction = Vector3(.67,-.65,.23)
	wind.spread = 28
	wind.gravity = Vector3(.04,-.17,.0)
	wind.initial_velocity_min = .39
	wind.initial_velocity_max = .91
	wind.scale_min = .53
	wind.scale_max = 1.26
	air.process_material = wind
	var flake := QuadMesh.new()
	flake.size = Vector2.ONE * .034
	var material := _material(Color("#cfe8ff6c"))
	material.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	flake.material = material
	air.draw_pass_1 = flake
	add_child(air)
	return air


func _ring(parent: Node3D, radius: float, color: Color, stroke: float) -> MeshInstance3D:
	var ring := TorusMesh.new()
	ring.inner_radius = radius - stroke
	ring.outer_radius = radius
	ring.rings = 32
	ring.ring_segments = 5
	return _mesh(parent, ring, Vector3.UP * 0.027, color)


func _beam(parent: Node3D, at: Vector3, size: Vector3, color: Color) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	return _mesh(parent, box, at, color)


func _mesh(parent: Node3D, mesh: Mesh, at: Vector3, color: Color) -> MeshInstance3D:
	var visual := MeshInstance3D.new()
	visual.position = at
	visual.mesh = mesh
	visual.material_override = _material(color)
	visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(visual)
	return visual


func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.albedo_color = color
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return material
