extends Game

const Stage := preload("res://scripts/roguelite/fimbulwinter_courtyard_stage.gd")
const CourtPlayer := preload("res://scripts/roguelite/fimbulwinter_courtyard_player.gd")
const Layout := preload("res://scripts/roguelite/fimbulwinter_courtyard_layout.gd")
const START := Vector2(-2625, 91)
const APPROACH_TRIGGER := -2325.0
const APPROACH_LIMIT := -1710.0
const ENTRANCE := Vector2(-672, -165)
const ENCOUNTER_X := -600.0
const SEALED_EDGE := -642.0
const CLOSED_EDGE := 808.0 + Layout.EAST_SHIFT
const FOES := [
	["draugr", Vector2(-195, -470)], ["draugr", Vector2(350, 420)],
	["draugr", Vector2(905, 100)], ["ice_spirit", Vector2(545, -556)],
]
const APPROACH_FOES := [
	["draugr", Vector2(-2138, -140)], ["draugr", Vector2(-1990, 157)],
	["ice_spirit", Vector2(-1825, -132)],
]

enum Phase { ENTRY, APPROACH_FIGHT, COURT_ENTRY, BATTLE, REWARD, EXIT, COMPLETE }

var phase := Phase.ENTRY
var stage: Stage
var _objective: Label
var _reward_delay := 0.0


func _ready() -> void:
	Engine.time_scale = 1.0
	view_bounds = Rect2(-2770, -1030, 4340 + Layout.EAST_SHIFT, 2060)
	bounds = Rect2(-2720, -390, APPROACH_LIMIT + 2720.0, 818)
	RoomCollision.obstacles.clear()
	Enemy.crit_chance = 0.0
	GodPower.fusions.clear()
	add_child(FxLayer.new())
	FxLayer.instance.hide()
	Audio.music("midgard")

	player = CourtPlayer.new()
	player.character_id = "swordsman"
	player.swordsman_kit_override = "katana"
	player.dash_through_obstacles = false
	player.position = START
	_setup_player()
	player.hide()
	player._camera.enabled = false
	(player as CourtPlayer).foot_moved.connect(_on_foot_moved)
	player.xp_to_next = 1000
	player.katana.cooldown = 0.40
	player.katana.reach = 86.0
	player.katana.damage = 22.0
	player.aim_point = func(screen: Vector2) -> Vector2: return stage.ground_at(screen)  # 鼠标投到 3D 地面上
	player.swordsman_weapon._timer = 0.0

	stage = Stage.new()
	stage.player = player
	add_child(stage)
	player.swordsman_weapon.swung.connect(stage.show_slash)
	_setup_interface()
	hud._xp_bar.hide()
	hud._ult_bar.hide()
	hud._ult_label.hide()
	hud._level_label.hide()
	hud._hurt_flash.hide()  # 不要全屏泛红；挨打由 3D 剑士闪红、受击动作和胸口迸出的碎屑提示（stage._on_player_hp）
	UiKit.style_bar(hud._hp_bar, Color("#a85048"))
	_objective = _caption(tr("沿雪崖前行"), 52, true, 17, Color("#e4eaf4"))
	_caption(tr("芬布尔之冬 · 冻石庭院"), 21, true, 20, Color("#ffda9d"))
	_caption(tr("WASD 移动    鼠标左键挥砍    空格闪避    Esc 暂停"), -34, false, 13, Color("#dfecf8"))


func _caption(message: String, y: float, top: bool, size: int, color: Color) -> Label:
	var label := UiKit.outlined(UiKit.label(message, size, color, HORIZONTAL_ALIGNMENT_CENTER), 5)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP if top else Control.PRESET_CENTER_BOTTOM)
	label.offset_left = -410.0
	label.offset_right = 410.0
	label.offset_top = y
	label.offset_bottom = y + 26.0
	hud.add_child(label)
	return label


func _process(delta: float) -> void:
	if not is_running():
		return
	elapsed += delta
	match phase:
		Phase.ENTRY:
			if player.position.x >= APPROACH_TRIGGER:
				phase = Phase.APPROACH_FIGHT
				stage.set_approach_seal(true)
				_spawn_encounter(APPROACH_FOES)
		Phase.APPROACH_FIGHT:
			var alive := get_tree().get_node_count_in_group("enemies")
			_objective.text = tr("清理雪崖前路 · 剩余 %d") % alive
			if alive == 0:
				phase = Phase.COURT_ENTRY
				bounds.end.x = CLOSED_EDGE
				stage.set_approach_seal(false)
				_objective.text = tr("进入庭院")
		Phase.COURT_ENTRY:
			if player.position.x >= ENCOUNTER_X and absf(player.position.y - ENTRANCE.y) < 87.0:
				phase = Phase.BATTLE
				bounds = Rect2(SEALED_EDGE, -936, CLOSED_EDGE - SEALED_EDGE, 1872)
				stage.seal_entrance()
				_spawn_encounter(FOES)
		Phase.BATTLE:
			var alive := get_tree().get_node_count_in_group("enemies")
			_objective.text = tr("清理庭院 · 剩余 %d") % alive
			if alive == 0:
				phase = Phase.REWARD
				_spawn_chest()
				stage.awaken_exit()
				_reward_delay = 0.86
				_objective.text = tr("庭院已清理")
		Phase.REWARD:
			_reward_delay -= delta
			if _reward_delay <= 0.0 and stage.portal_ready:
				_queue_reward({"kind": "god", "fixed_offers": [
					{"id": "thor_skill", "rarity": -1}, {"id": "skadi_skill", "rarity": -1}]})
	hud.set_kills(kills)


func _spawn_encounter(foes: Array) -> void:
	for entry in foes:
		var enemy := spawn_enemy(entry[0], entry[1])
		enemy.hide()
		enemy.xp_value = 0
		stage.track(enemy)


func _create_enemy(_type_id: String) -> Enemy:
	return CourtFoe.new()  # 尸鬼、精魂的招式和硬直按房间战斗重调过（court_foe.gd），血量也在那里


func _on_upgrade_chosen(offer: Dictionary) -> void:
	super._on_upgrade_chosen(offer)
	if phase != Phase.REWARD or player.faith.is_empty() or not stage.portal_ready:
		return
	var threshold := stage.exit_threshold
	bounds.end.x = ceilf(maxf(threshold[0].x, threshold[1].x)) + player.RADIUS + 1.0
	phase = Phase.EXIT
	_objective.text = tr("通过拱门离开庭院")


func _on_foot_moved(from: Vector2, to: Vector2) -> void:
	if phase != Phase.EXIT or not is_running():
		return
	var threshold := stage.exit_threshold
	var contact: Variant = Geometry2D.segment_intersects_segment(from, to, threshold[0], threshold[1])
	if contact != null:
		player.position = contact
		stage._sync_hero(0.0)
		_show_room_result()


func _show_room_result() -> void:
	phase = Phase.COMPLETE
	_begin_ending()
	_run_state = RunState.ENDED
	Audio.music("victory")
	hud.show_result("victory", tr(room_name), tr("冻石庭院已通过。"), _finish_run(true), player)


func _spawn_chest() -> void:
	var chest := Chest.new()
	chest.player = player
	var threshold := stage.exit_threshold
	var gate_center := threshold[0].lerp(threshold[1], 0.5)
	chest.position = Vector2(CLOSED_EDGE - 90.0, gate_center.y)
	chest.hide()
	add_child(chest)
	var sprite := Sprite3D.new()
	sprite.texture = Chest.CLOSED
	sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sprite.position = stage.world_at(chest.position) + Vector3.UP * 0.35
	sprite.pixel_size = 0.025
	stage.add_child(sprite)
	chest.opened.connect(func() -> void:
		sprite.texture = Chest.OPEN
		_drop_gear(chest.position))


func _exit_tree() -> void:
	RoomCollision.obstacles.clear()
	bounds = Rect2()
	view_bounds = Rect2()
