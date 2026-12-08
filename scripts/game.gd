class_name Game
extends Node2D

signal enemy_killed(enemy: Enemy)
enum RunState { PLAYING, ENDING, ENDED }

static var bounds := Rect2()       # 可以活动的范围
static var view_bounds := Rect2()  # 镜头能看到的范围（活动范围再加四周的屏障带）


## 「房间内」的范围（大招等按房间计的效果用）：当前的活动范围；不在战斗场景里时退回镜头看到的范围
static func room_rect(node: CanvasItem) -> Rect2:
	if bounds.has_area():
		return bounds
	var viewport := node.get_viewport()
	return viewport.get_canvas_transform().affine_inverse() * viewport.get_visible_rect()

var player: Player
var hud: Hud
var level_up_panel: LevelUpPanel
var pause_menu: PauseMenu
var elapsed := 0.0
var kills := 0
var room_name := "芬布尔之冬 · 冻石庭院"
## 待选择的奖励，逐个弹出。kind：level 升级或宝箱（title 是面板标题）、god 选神、path 质变、awaken 觉醒、fusion 融合技
var _pending_rewards: Array[Dictionary] = []
var reward_points := 0   # 奖励点：局外货币（阶段 8 局外成长时使用）
var _run_recorded := false
var _run_state := RunState.PLAYING
var _codex := {"enemies": {}, "bosses": {}, "upgrades": {}}  # 本局的图鉴记录，见 _note()
var _run_result := {}
var loot: Array[String] = []  # 本局掉落的装备 id，结算时收进行囊

func _ready() -> void:
	Engine.time_scale = 1.0  # 万一上一局在顿帧中途退出

	RoomCollision.obstacles.clear()
	bounds = Rect2(-1600, -1200, 3200, 2400)
	view_bounds = bounds
	Enemy.crit_chance = 0.0
	GodPower.fusions.clear()
	add_child(FxLayer.new())
	player = Player.new()
	player.character_id = CharacterDB.selected()
	_setup_player()
	_setup_interface()
	_queue_reward.call_deferred({"kind": "god"})


func _setup_player() -> void:
	add_child(player)
	player.died.connect(_on_player_died)
	player.leveled_up.connect(_on_player_leveled_up)
	MetaDB.apply(player)
	if GearDB.active_set() != "":  # 穿齐了一套防具：套装效果
		var effects := SetEffects.new()
		effects.set_id = GearDB.active_set()
		player.add_child(effects)


func _setup_interface() -> void:
	hud = Hud.new()
	hud.character_id = player.character_id
	add_child(hud)
	player.hp_changed.connect(hud.set_hp)
	player.xp_changed.connect(hud.set_xp)
	player.ult_changed.connect(hud.set_ult)
	player.ult_cast.connect(hud.show_cutin)
	hud.set_hp(player.hp, player.max_hp)
	hud.set_xp(player.xp, player.xp_to_next, player.level)
	hud.set_ult(player.ult_energy, player.ult_cost)

	level_up_panel = LevelUpPanel.new()
	add_child(level_up_panel)
	level_up_panel.chosen.connect(_on_upgrade_chosen)
	level_up_panel.reroll_requested.connect(_on_reroll_requested)

	pause_menu = PauseMenu.new()
	pause_menu.game = self
	pause_menu.abandon_requested.connect(_on_abandon_requested)
	add_child(pause_menu)

func _process(delta: float) -> void:
	if not is_running():
		return
	elapsed += delta
	hud.set_kills(kills)


func _physics_process(_delta: float) -> void:
	if not is_running():
		return
	for node in get_tree().get_nodes_in_group("enemies"):  # 冲锋、击退都不能把敌人推出地图，也不能穿过长屋、岩石
		var enemy := node as Enemy
		var corrected := clamp_to_map(enemy.position, enemy.radius)
		corrected = RoomCollision.push_out(corrected, enemy.radius)
		if corrected != enemy.position:
			enemy.position = corrected


## 把位置限制在地图里，margin 是离边缘至少多远
static func clamp_to_map(pos: Vector2, margin: float = 0.0) -> Vector2:
	if not bounds.has_area():
		return pos
	return pos.clamp(bounds.position + Vector2.ONE * margin, bounds.end - Vector2.ONE * margin)

func spawn_enemy(type_id: String, pos: Vector2, elite: bool = false) -> Enemy:
	if not is_running():
		return null
	var enemy := _create_enemy(type_id)
	enemy.setup(type_id, 1.0, elite)
	enemy.target = player
	enemy.position = clamp_to_map(pos, enemy.radius)
	enemy.position = RoomCollision.push_out(enemy.position, enemy.radius)
	enemy.killed.connect(_on_enemy_killed)
	add_child(enemy)
	return enemy


## 关卡可以换成自己的敌人脚本（冻石庭院用 CourtFoe）
func _create_enemy(_type_id: String) -> Enemy:
	return Enemy.new()


func _on_enemy_killed(enemy: Enemy) -> void:
	_note("enemies", enemy.type_id, 1)
	if player.frenzy_time > 0.0:  # 狂野西部秀：击杀回血
		player.heal(1.0)
	kills += 1
	player.add_ult_energy(1.0)
	enemy_killed.emit(enemy)


## 不算击杀地移除一个敌人（例如逃走了），不掉经验
func despawn_enemy(enemy: Enemy) -> void:
	if enemy._dead:
		return
	enemy._dead = true
	enemy.remove_from_group("enemies")
	enemy.update_spatial_index()
	enemy.queue_free()


## 图鉴记录：本局遇到的东西，一局结束时写进存档
func _note(category: String, id: String, count: int) -> void:
	_codex[category][id] = _codex[category].get(id, 0) + count


func add_reward_points(amount: int) -> void:
	reward_points += amount


func _finish_run(cleared: bool) -> Dictionary:
	if _run_recorded:
		return _run_result
	_run_recorded = true
	Save.record_codex(_codex)
	Save.record_gear(loot)
	Save.record_run(reward_points, cleared, elapsed, kills)
	_run_result = {"elapsed": elapsed, "kills": kills, "level": player.level,
		"reward_points": reward_points, "reward_total": Save.reward_points, "loot": loot.duplicate()}
	return _run_result


## 清房宝箱：从这一关的套装里随机给一件还没有的部件（都有了就不掉）。结算时收进行囊，中途放弃、死亡也保留
func _drop_gear(at: Vector2) -> void:
	var pool: Array[String] = []
	for id in GearDB.items_of_level("midgard"):
		if not Save.gear.has(id) and not loot.has(id):
			pool.append(id)
	if pool.is_empty():
		return
	var id: String = pool.pick_random()
	loot.append(id)
	FxLayer.floating_text(at + Vector2(0, -84), tr("获得装备：%s") % tr(GearDB.piece(id).name), UiKit.GOLD_BRIGHT)
	hud.show_loot(id)


func _on_player_leveled_up(level: int) -> void:
	Audio.sfx("level_up")
	if UpgradeDB.GOD_LEVELS.has(level) and player.faith.size() < UpgradeDB.MAX_GODS:
		_queue_reward({"kind": "god"})  # 5、10、15 级：选一位新的神
	else:
		queue_reward("")


## 加入一次升级选择（宝箱也用它），title 是面板标题，空字符串 = 普通升级
func queue_reward(title: String) -> void:
	_queue_reward({"kind": "level", "title": title})


## 加入一次奖励选择。如果当前没有在选，就暂停游戏并弹出面板
func _queue_reward(entry: Dictionary) -> void:
	if not is_running():
		return
	_pending_rewards.append(entry)
	if _pending_rewards.size() == 1:
		get_tree().paused = true
		_open_reward()


func _open_reward() -> void:
	if not is_running() or _pending_rewards.is_empty():
		return
	var entry: Dictionary = _pending_rewards[0]
	level_up_panel.open(_offers(entry), player, entry)
	match entry.kind:  # 选神、质变、觉醒、融合技各有一段提示音，没有素材时借用升级音效
		"god", "path":
			Audio.sfx_or(entry.kind + "_choose", "level_up")
		"awaken", "fusion":
			Audio.sfx_or(entry.kind, "level_up")


func _offers(entry: Dictionary) -> Array[Dictionary]:
	if entry.has("fixed_offers"):
		var fixed: Array[Dictionary] = []
		fixed.assign(entry.fixed_offers)
		return fixed
	match entry.kind:
		"god":
			return UpgradeDB.god_choices(player, player.choice_count)
		"path":
			return UpgradeDB.path_choices(entry.god)
		"awaken":
			return UpgradeDB.awaken_choice(player.gods[entry.god].path)
		"fusion":
			return [{"id": "fusion_" + entry.fusion, "rarity": -1}]
	return UpgradeDB.get_choices(player, player.choice_count, elapsed / 60.0)


func _on_upgrade_chosen(offer: Dictionary) -> void:
	if not is_running() or _pending_rewards.is_empty():
		return
	UpgradeDB.apply(offer, player)
	_note("upgrades", offer.id, 1)
	_pending_rewards.pop_front()
	_check_faith()
	hud.set_faith(player)
	if not _pending_rewards.is_empty():
		_open_reward()
	else:
		get_tree().paused = false


## 信仰到 6 弹出质变、到 12 弹出觉醒；两位神都觉醒后弹出他们的融合技。插在其他奖励前面
func _check_faith() -> void:
	var at := 1 if level_up_panel.visible else 0  # 面板正开着时，排在当前这一次后面
	for god: String in player.faith:
		var power: GodPower = player.gods[god]
		var faith: int = player.faith[god]
		if faith >= UpgradeDB.FAITH_PATH and power.path == "" and not _is_pending("path", god):
			_pending_rewards.insert(at, {"kind": "path", "god": god})
			at += 1
		elif faith >= UpgradeDB.FAITH_AWAKEN and power.path != "" and not power.awakened and not _is_pending("awaken", god):
			_pending_rewards.insert(at, {"kind": "awaken", "god": god})
			at += 1
	var gods: Array = player.gods.keys()
	for i in gods.size():
		for j in range(i + 1, gods.size()):
			var fusion := Gods.fusion_between(gods[i], gods[j])
			if fusion == "" or GodPower.has_fusion(fusion) or _is_pending("fusion", fusion):
				continue
			if player.gods[gods[i]].awakened and player.gods[gods[j]].awakened:
				_pending_rewards.insert(at, {"kind": "fusion", "fusion": fusion})
				at += 1


func _is_pending(kind: String, key: String) -> bool:
	return _pending_rewards.any(func(e: Dictionary) -> bool: return e.kind == kind and (e.get("god", "") == key or e.get("fusion", "") == key))


func _on_reroll_requested() -> void:
	if not is_running() or _pending_rewards.is_empty() or not LevelUpPanel.can_reroll(player, _pending_rewards[0]):
		return
	player.rerolls -= 1
	_open_reward()


func is_running() -> bool:
	return _run_state == RunState.PLAYING


func _begin_ending() -> void:
	_run_state = RunState.ENDING
	get_tree().paused = true
	_pending_rewards.clear()
	level_up_panel.visible = false
	if is_instance_valid(pause_menu):
		pause_menu.close()
	if is_instance_valid(FxLayer.instance):
		FxLayer.instance.process_mode = Node.PROCESS_MODE_ALWAYS


func _on_abandon_requested() -> void:
	if not is_running():
		return
	_begin_ending()
	_run_state = RunState.ENDED
	hud.show_result("abandon", tr(room_name), "", _finish_run(false), player)


func _on_player_died() -> void:
	if not is_running():
		return
	if player.revives > 0:
		player.revive()
		hud.announce(tr("【主神】主神的眷顾：复活！"))
		return
	_begin_ending()
	player.play_death()  # 画面定格，只有玩家播完倒地动作再结算
	var delay := player.death_duration()
	Audio.music("defeat")
	if delay > 0.0:
		await get_tree().create_timer(delay + 0.4).timeout
	_run_state = RunState.ENDED
	hud.show_result("death", tr(room_name), "", _finish_run(false), player)
