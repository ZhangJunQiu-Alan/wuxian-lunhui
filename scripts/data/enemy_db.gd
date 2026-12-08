class_name EnemyDB

const ALL := {
	"draugr": {"name": "尸鬼", "hp": 10.0, "speed": 70.0, "damage": 8.0, "radius": 13.0, "xp": 1,
		"color": Color(0.45, 0.62, 0.5)},
	"ice_spirit": {"name": "冰霜精魂", "hp": 8.0, "speed": 85.0, "damage": 4.0, "radius": 11.0, "xp": 2,
		"color": Color(0.55, 0.85, 1.0), "behavior": "ranged",
		"shoot_range": 320.0, "shoot_cooldown": 2.5, "projectile_damage": 7.0, "gait": "float"},

}

## 精英怪的属性倍率
const ELITE_HP := 6.0
const ELITE_SIZE := 1.4    # 碰撞半径和影子
const ELITE_VISUAL := 1.2  # 画面上比普通怪大多少（像素画平时只按整数倍放大，精英怪单独再放大）
const ELITE_SPEED := 1.2
const ELITE_DAMAGE := 1.5
const ELITE_XP := 15
