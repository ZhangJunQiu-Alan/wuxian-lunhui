extends SceneTree
const DT := 1.0 / 60.0

var _checks := 0
var _failures := 0
var _log: Array[Dictionary] = []
var _section := ""
var _game: Node
var _player: Node2D
var _output := "user://room_test_reports"


func _initialize() -> void:
	call_deferred("_run")


func _check(ok: bool, message: String) -> void:
	_checks += 1
	_log.append({"section": _section, "check": message, "pass": ok})
	if not ok:
		_failures += 1
		push_error(message)


func _begin(section: String) -> void:
	_section = section


func _pass() -> void:
	var failed := _log.filter(func(c: Dictionary) -> bool: return c.section == _section and not c.pass).size()
	print(("PASS " if failed == 0 else "FAIL ") + _section)


func _new_game() -> void:
	paused = false
	if is_instance_valid(_game):
		await process_frame  # 先让上一局 call_deferred 加的宝石、英灵进场景树，再一起释放，不留孤儿节点
		_game.queue_free()
		await process_frame
	_game = load("res://scripts/game.gd").new()
	root.add_child(_game)
	current_scene = _game
	_game.process_mode = Node.PROCESS_MODE_DISABLED
	await process_frame
	_game.level_up_panel.choose(0)  # 开局选神
	paused = false
	_player = _game.player
	for power in _player.gods.values():
		power.free()
	_player.gods.clear()
	_player.faith.clear()
	_player.position = Vector2.ZERO


func _test_cleanup() -> void:
	_begin("cleanup")
	_game.queue_free()
	await process_frame
	await process_frame
	_check(load("res://scripts/entities/enemy.gd").query_radius(Vector2.ZERO, 100000.0).is_empty(), "spatial index cleared")
	var audio_script = load("res://scripts/core/audio.gd")
	var audio = audio_script._instance
	if is_instance_valid(audio):
		for tween in audio._tweens.values():
			tween.kill()
		for child in audio.get_children():
			if child is AudioStreamPlayer:
				child.stop()
				child.stream = null
		audio._streams.clear()
		audio.free()
		audio_script._instance = null
	await process_frame
	await process_frame
	await create_timer(0.15).timeout
	_pass()
