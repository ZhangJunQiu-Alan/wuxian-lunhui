// 剑士的木版套色：两级明暗、木纹和纸纹。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float saturation = 1.0;
uniform vec3 paper_tint = vec3(0.98, 0.955, 0.9);
uniform vec3 light_color = vec3(1.0);
uniform vec3 shade_color = vec3(0.58, 0.62, 0.86);
uniform vec3 key_dir = vec3(-0.5237, 0.454, 0.7208);
uniform float threshold = 0.0;
uniform float softness = 0.02;
uniform float wood = 0.04;
uniform float mottle = 0.05;
uniform float grain = 0.03;
uniform float exposure = 1.0;

varying vec3 p;

float hash(vec3 x) {
	x = fract(x * 0.3183099 + 0.1);
	x *= 17.0;
	return fract(x.x * x.y * x.z * (x.x + x.y + x.z));
}

float noise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x),
			mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x),
			mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	p = VERTEX;
}

void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb;
	// 兼容渲染器读写 sRGB，套色要在线性空间里算。
	if (OUTPUT_IS_SRGB) {
		c = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThanEqual(c, vec3(0.04045)));
	}
	float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = mix(vec3(lum), c, saturation);
	c *= paper_tint;

	// 一个像素盖住的模型长度（米）。木纹、纸纹比像素还细时减弱，不然游戏里远看是闪烁的噪点
	float span = max(length(dFdx(p)), length(dFdy(p)));
	float m = noise(p * 4.0) * 0.65 + noise(p * 11.0) * 0.35;
	c *= 1.0 + (m - 0.5) * 2.0 * mottle;
	float ph = p.x * 60.0 + p.z * 60.0 + (noise(p * vec3(3.0, 0.6, 3.0)) - 0.5) * 8.0;
	float w = 0.5 + 0.5 * sin(ph);
	c *= 1.0 + (w - 0.5) * 2.0 * wood * (1.0 - smoothstep(0.2, 0.45, fwidth(ph) / 6.2832));  // 一个像素走过的木纹周期数
	float g = noise(p * 300.0);
	c *= 1.0 + (g - 0.5) * 2.0 * grain * (1.0 - smoothstep(0.25, 0.75, span * 300.0));

	vec3 l = normalize((VIEW_MATRIX * vec4(key_dir, 0.0)).xyz);
	float ndl = dot(NORMAL, l);
	float lit = smoothstep(threshold - softness, threshold + softness, ndl);
	c *= mix(shade_color, light_color, lit) * exposure;
	if (OUTPUT_IS_SRGB) {
		c = mix(1.055 * pow(max(c, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThanEqual(c, vec3(0.0031308)));
	}
	ALBEDO = c;
}
