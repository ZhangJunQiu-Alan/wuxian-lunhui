class_name RoomCollision

const OBSTACLE_CELL := 128.0  # 碰撞查询的网格大小，要大于 最大碰撞半径 + 最大敌人半径
const FOOT := 20.0            # 角色的位置在身体中间，脚比位置低这么多；用脚去碰撞
## 格子坐标 -> 该格里的碰撞圆 Vector3(x, y, 半径)
static var obstacles := {}


static func add_obstacle(center: Vector2, r: float) -> void:
	var cell := Vector2i((center / OBSTACLE_CELL).floor())
	if not obstacles.has(cell):
		obstacles[cell] = []
	obstacles[cell].append(Vector3(center.x, center.y, r))


## 把一个半径 margin 的角色推出所有碰撞物，返回推完的位置
static func push_out(pos: Vector2, margin: float) -> Vector2:
	if obstacles.is_empty():
		return pos
	var foot := pos + Vector2(0, FOOT)
	for pass_index in 16:
		var moved := false
		var cell := Vector2i((foot / OBSTACLE_CELL).floor())
		for x in range(cell.x - 1, cell.x + 2):
			for y in range(cell.y - 1, cell.y + 2):
				for o: Vector3 in obstacles.get(Vector2i(x, y), []):
					var center := Vector2(o.x, o.y)
					var away := foot - center
					var min_dist := o.z + margin
					if away.length_squared() < min_dist * min_dist:
						foot = center + (away.normalized() if away != Vector2.ZERO else Vector2.DOWN) * (min_dist + 0.001)
						moved = true
		if not moved:
			break
	return foot - Vector2(0, FOOT)
