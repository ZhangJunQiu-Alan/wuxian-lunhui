class_name SettingsPanel
extends Control
## 设置面板：标题画面、主神空间和暂停菜单共用。所有修改立即生效并保存，按 Esc 或「返回」关闭
## 切换语言后，打开它的界面要重新创建自己（Settings.language_changed），战斗中不能切换语言

signal closed

const PANEL_WIDTH := 560.0
const GOLD := UiKit.GOLD

var allow_language := true  # 战斗中关掉：局内很多文字是开局时生成的，中途换语言会中英混杂
var _window_size: OptionButton
var _fullscreen: CheckButton


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = UiKit.theme()  # 暂停菜单在 CanvasLayer 里，接不到根窗口的主题
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false

	add_child(UiKit.scrim())
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(center)

	var panel := UiKit.framed(28)
	panel.custom_minimum_size = Vector2(PANEL_WIDTH, 0)
	center.add_child(panel)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 14)
	panel.add_child(box)
	box.add_child(_title(tr("设置"), 28, GOLD))

	var grid: GridContainer
	if allow_language:
		grid = _grid(box)
		var codes: Array = Settings.LANGUAGES.keys()
		_option(grid, tr("语言"), codes.map(func(code: String) -> String: return Settings.LANGUAGES[code]), codes.find(Settings.current_language()),
			func(index: int) -> void: Settings.change("language", codes[index]))

	box.add_child(UiKit.heading(tr("声音")))
	grid = _grid(box)
	_slider(grid, tr("主音量"), "master_volume")
	_slider(grid, tr("音乐"), "music_volume")
	_slider(grid, tr("音效"), "sfx_volume")

	box.add_child(UiKit.heading(tr("画面")))
	grid = _grid(box)
	_window_size = _option(grid, tr("窗口大小"), Settings.WINDOW_SIZES.map(func(v: Vector2i) -> String: return "%d × %d" % [v.x, v.y]), Settings.window_size,
		func(index: int) -> void: Settings.change("window_size", index))
	_fullscreen = _toggle(grid, tr("全屏"), "fullscreen")
	_fullscreen.toggled.connect(func(on: bool) -> void: _window_size.disabled = on)
	_window_size.disabled = Settings.fullscreen  # 全屏时窗口大小不起作用
	_toggle(grid, tr("垂直同步"), "vsync")
	_toggle(grid, tr("显示帧率"), "show_fps")

	box.add_child(UiKit.heading(tr("战斗")))
	grid = _grid(box)
	_toggle(grid, tr("伤害数字"), "damage_numbers")
	_slider(grid, tr("屏幕震动"), "screen_shake")

	var back := UiKit.primary(tr("返回  [Esc]"), close, Vector2(200, 44))
	back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	box.add_child(back)


func open() -> void:
	# 玩家可能用系统的方式退出了全屏（macOS 的绿色按钮），按实际窗口刷新开关
	if DisplayServer.get_name() != "headless":
		var actual := DisplayServer.window_get_mode() in [DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN]
		if actual != Settings.fullscreen:
			Settings.change("fullscreen", actual)
	_fullscreen.set_pressed_no_signal(Settings.fullscreen)
	_window_size.disabled = Settings.fullscreen
	visible = true


func close() -> void:
	visible = false
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	var key := event as InputEventKey
	if key and key.pressed and not key.echo and key.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()  # 只关闭设置，不要让暂停菜单也收到这次 Esc
		close()


func _grid(parent: Control) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 10)
	parent.add_child(grid)
	return grid


## 滑块：0~100%，对应设置里的 0~1
func _slider(grid: GridContainer, text: String, key: String) -> void:
	grid.add_child(_row_label(text))
	var slider := HSlider.new()
	slider.min_value = 0
	slider.max_value = 100
	slider.step = 5
	slider.value = Settings.get(key) * 100.0
	slider.custom_minimum_size = Vector2(300, 24)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	grid.add_child(slider)
	var value := _row_label("%d%%" % slider.value)
	value.custom_minimum_size = Vector2(50, 0)
	grid.add_child(value)
	slider.value_changed.connect(func(v: float) -> void:
		value.text = "%d%%" % v
		Settings.change(key, v / 100.0))


func _toggle(grid: GridContainer, text: String, key: String) -> CheckButton:
	grid.add_child(_row_label(text))
	var check := CheckButton.new()
	check.button_pressed = Settings.get(key)
	check.focus_mode = Control.FOCUS_NONE
	check.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN  # 开关统一靠左
	check.toggled.connect(func(on: bool) -> void: Settings.change(key, on))
	grid.add_child(check)
	grid.add_child(Control.new())  # 占位，保持三列对齐
	return check


## 下拉选项：items 是显示的文字，selected 是当前选中的序号
func _option(grid: GridContainer, text: String, items: Array, selected: int, on_select: Callable) -> OptionButton:
	grid.add_child(_row_label(text))
	var option := OptionButton.new()
	option.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED  # 语言名用各自的文字显示
	for item: String in items:
		option.add_item(item)
	option.select(selected)
	option.focus_mode = Control.FOCUS_NONE
	option.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	option.item_selected.connect(on_select)
	grid.add_child(option)
	grid.add_child(Control.new())
	return option


func _row_label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.custom_minimum_size = Vector2(90, 0)
	label.add_theme_color_override("font_color", UiKit.IVORY)
	return label


func _title(text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.modulate = color
	return label
