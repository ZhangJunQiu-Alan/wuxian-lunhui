// 沿屏幕上的法线外扩，墨线宽度按像素算。
shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;

uniform float width_px = 1.0;
uniform vec3 ink_color = vec3(0.07, 0.06, 0.08);
uniform float ink_tint = 0.25;
uniform float depth_bias = 0.02;  // 沿视线往后推多少（模型本身的米）：网格小褶皱里的壳背面就藏到表面后面，不会露成细线
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;

void vertex() {
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	view.z -= depth_bias * length(MODEL_MATRIX[0].xyz);
	vec4 clip = PROJECTION_MATRIX * view;
	vec3 normal_view = MODELVIEW_NORMAL_MATRIX * NORMAL;
	vec2 dir = (PROJECTION_MATRIX * vec4(normal_view, 0.0)).xy * VIEWPORT_SIZE;  // 先换到像素空间再取方向，宽屏下斜边才不歪
	float len = length(dir);
	if (len > 0.000001) {
		clip.xy += (dir / len) * width_px * 2.0 / VIEWPORT_SIZE * clip.w;
	}
	POSITION = clip;
}

void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb;
	// 墨色也在线性空间里调。
	if (OUTPUT_IS_SRGB) {
		c = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThanEqual(c, vec3(0.04045)));
	}
	c = mix(ink_color, c * 0.25, ink_tint);
	if (OUTPUT_IS_SRGB) {
		c = mix(1.055 * pow(max(c, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThanEqual(c, vec3(0.0031308)));
	}
	ALBEDO = c;
}
