extends SceneTree

const ROOM := "res://scenes/fimbulwinter_courtyard.tscn"
const HUB := "res://scenes/hub.tscn"

var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(message)


func _press(label: String) -> bool:
	for button: Button in current_scene.find_children("*", "Button", true, false):
		if button.is_visible_in_tree() and button.text == label:
			button.pressed.emit()
			return true
	_check(false, "Missing visible button " + label)
	quit(1)
	return false


func _fight(room: Node) -> void:
	for foe: Node2D in get_nodes_in_group("enemies"):
		for swing in 8:
			if not is_instance_valid(foe) or foe.is_queued_for_deletion():
				break
			room.player.position = foe.position - Vector2(42, 0)
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.position = room.stage.camera.unproject_position(room.stage.world_at(foe.position))
			click.pressed = true
			root.push_input(click, true)
			click = click.duplicate()
			click.pressed = false
			root.push_input(click, true)
			await create_timer(0.52).timeout
	_check(get_node_count_in_group("enemies") == 0, "sword strikes clear the encounter")


func _run() -> void:
	var save = root.get_node("Save")
	var settings = root.get_node("Settings")
	if save.path == save.DEFAULT_PATH or settings.path == "user://settings.cfg":
		quit(2)
		return
	create_timer(80.0).timeout.connect(func() -> void:
		push_error("Room run did not complete within 80 seconds")
		quit(1))
	settings.change("language", "zh")
	save.reset()
	var legacy := FileAccess.open(save.path, FileAccess.WRITE)
	legacy.store_string(JSON.stringify({"version": 5, "selected_level": "vigrid",
		"cleared_levels": ["midgard", "helheim", "unknown"], "fates": {"vigrid": {}},
		"meta": {"reroll": 1}, "reward_points": 42, "swordsman_weapon": "muramasa", "selected_character": "mage",
		"codex": {"bosses": {"skoll": 2}}}))
	legacy.close()
	save.load_game()
	_check(save.codex_count("bosses", "skoll") == 2 and save.replay_chapters.size() == 3,
		"legacy codex and chapter replay access survive migration")
	change_scene_to_file("res://scenes/title.tscn")
	await scene_changed
	if not _press(tr("开始游戏")): return
	await scene_changed
	_check(current_scene.scene_file_path == HUB, "Start Game opens the hub")
	current_scene._start.pressed.emit()
	await scene_changed
	_check(current_scene.scene_file_path == "res://scenes/chapter_intro.tscn" and current_scene.level_id == "midgard", "first departure opens Fimbulwinter")
	if not _press(tr("跳过 [Esc]")): return
	await scene_changed
	var room := current_scene
	_check(room.scene_file_path == ROOM and room.player.character_id == "swordsman" and room.player.swordsman_weapon.kit_id == "katana", "courtyard loads the fixed swordsman kit")
	room.player.immune_time = 100.0
	room.player.position = Vector2(room.APPROACH_TRIGGER + 4.0, 0)
	await process_frame
	await process_frame
	_check(get_node_count_in_group("enemies") == 3, "approach encounter starts")
	await _fight(room)
	room.player.position = Vector2(room.ENCOUNTER_X + 4.0, room.ENTRANCE.y)
	await process_frame
	await process_frame
	_check(get_node_count_in_group("enemies") == 4, "courtyard encounter starts")
	await _fight(room)
	for frame in 240:
		if paused: break
		await physics_frame
	_check(paused and room.level_up_panel.visible, "room reward opens")
	_check(room.player.rerolls == 1 and not room.level_up_panel._reroll.visible, "fixed blessing hides the purchased reroll")
	var key := InputEventKey.new()
	key.keycode = KEY_R
	key.pressed = true
	root.push_input(key, true)
	room._on_reroll_requested()
	_check(room.player.rerolls == 1, "keyboard and direct requests preserve the reroll")
	room.level_up_panel.choose(0)
	var chest_script = load("res://scripts/entities/chest.gd")
	var chest = room.find_children("*", "Node2D", false, false).filter(func(n): return n.get_script() == chest_script)
	_check(chest.size() == 1, "one clear chest spawns")
	if chest.size() != 1:
		quit(1)
		return
	room.player.position = chest[0].position
	await process_frame
	await process_frame
	_check(room.loot.size() == 1, "opening the chest awards a piece of equipment")
	var threshold: PackedVector2Array = room.stage.exit_threshold
	var center := threshold[0].lerp(threshold[1], 0.5)
	room.player.position = center - Vector2(5, 0)
	Input.action_press("ui_right")
	for frame in 45:
		await physics_frame
		if paused: break
	Input.action_release("ui_right")
	_check(paused and room.phase == room.Phase.COMPLETE, "crossing the gate displays the result")
	room._finish_run(true)
	_check(save.stats.runs == 1 and save.gear.size() == 1, "repeated settlement does not duplicate rewards")
	if not _press(tr("返回主神空间")): return
	await scene_changed
	save.load_game()
	_check(current_scene.scene_file_path == HUB and not paused, "result button returns to playable hub")
	_check(save.stats.runs == 1 and save.stats.clears == 1 and save.stats.total_kills == 7, "one complete run saved")
	_check(save.reward_points == 42 and save.gear.size() == 1 and save.codex_count("enemies", "draugr") == 5, "currency, chest loot and codex survive reload")
	var gear_db = load("res://scripts/data/gear_db.gd")
	for slot in gear_db.SLOTS:
		save.gear[gear_db.item_id("valhalla", slot)] = true
	save.equip_set("valhalla")
	current_scene._start.pressed.emit()
	await scene_changed
	await process_frame
	var effects = load("res://scripts/gear/set_effects.gd").active
	_check(is_instance_valid(effects) and effects.set_id == "valhalla" and
		is_instance_valid(effects._guardian) and not effects._guardian.is_visible_in_tree(),
		"hub equipment activates in the courtyard with its 2D guardian hidden")
	_check(current_scene.scene_file_path == ROOM, "second departure bypasses the seen intro")
	current_scene.queue_free()
	await process_frame
	await process_frame
	var audio_script = load("res://scripts/core/audio.gd")
	var audio = audio_script._instance
	if is_instance_valid(audio):
		for tween in audio._tweens.values():
			tween.kill()
		for stream in audio.get_children():
			stream.stop()
			stream.stream = null
		audio._streams.clear()
		audio.free()
		audio_script._instance = null
	await create_timer(0.2).timeout
	print("ROOM_RUN_FLOW_RESULT ", checks, " checks, ", failures, " failures")
	quit(int(failures > 0))
