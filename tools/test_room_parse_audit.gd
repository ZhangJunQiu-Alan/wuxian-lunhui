extends SceneTree

func _initialize() -> void:
	call_deferred("_check_project")

func _check_project() -> void:
	var checks := 0
	var failed := 0
	var folders := ["res://scripts", "res://tools", "res://scenes"]
	while not folders.is_empty():
		var folder: String = folders.pop_back()
		for subdir in DirAccess.get_directories_at(folder):
			folders.append(folder.path_join(subdir))
		for file in DirAccess.get_files_at(folder):
			if file == "test_room_parse_audit.gd" or file.get_extension() not in ["gd", "tscn"]:
				continue
			checks += 1
			var item = load(folder.path_join(file))
			if not item or (item is GDScript and not item.can_instantiate()):
				failed += 1
				push_error(folder.path_join(file))
	print("PROJECT_PARSE_RESULT ", checks, " checks, ", failed, " failures")
	quit(int(failed > 0))
