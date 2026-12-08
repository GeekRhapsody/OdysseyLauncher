shader_type canvas_item;

// icon.sys-style background: one colour per screen corner. The colours are sRGB and interpolate
// in sRGB, as on the PS2. 2D rendering is sRGB here, so no conversion is needed.
uniform vec3 top_left = vec3(0.106, 0.122, 0.290);
uniform vec3 top_right = vec3(0.106, 0.122, 0.290);
uniform vec3 bottom_left = vec3(0.016, 0.016, 0.047);
uniform vec3 bottom_right = vec3(0.043, 0.043, 0.141);

// Up to two wallpapers over the gradient (A6 Background), cross-fading as the look does: (A's weight, B's weight,
// A's width over its height, B's), an aspect of 0 or less stretching the image to the screen. The weights never sum
// past 1, and each image's own alpha scales its weight, so a transparent one shows the gradient. Sampled raw: sRGB,
// as the gradient is. item.gdshader's backdrop() must stay the same, so items fade into exactly this.
uniform sampler2D wallpaper_a : filter_linear, repeat_disable;
uniform sampler2D wallpaper_b : filter_linear, repeat_disable;
uniform vec4 wallpaper_state = vec4(0.0);

// The Mobile renderer copies this layer into its 3D buffer (RGB10A2, linear, 0 to 2), one step of which is about 6
// sRGB codes near black: a dark gradient would show a few wide bands, and the project's debanding dithers too finely
// to hide them (A6, "Banding"). So the colour gets static noise of one step of that buffer, or of this layer's own
// 8 bits where they're coarser, which breaks the bands into grain too fine to see and averages to the colour.
const float BUFFER_STEP = 2.0 / 1023.0;

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 to_srgb(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

// A hash (Dave Hoskins' "hash without sine"): 0 to 1, static per pixel, with no visible pattern (interleaved gradient
// noise showed a diagonal weave).
float noise(vec2 pixel) {
	vec3 p = fract(pixel.xyx * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

vec3 dither(vec3 colour, vec2 pixel) {
	vec3 step_size = max(to_srgb(to_linear(colour) + BUFFER_STEP) - colour, vec3(1.0 / 255.0));
	// Two independent samples summed: a triangular distribution from -1 to 1, so the grain doesn't vary with the colour.
	float n = noise(pixel) + noise(pixel + vec2(1013.0, 409.0)) - 1.0;
	return colour + n * step_size;
}

// The image's UV for a screen UV: cropped evenly to cover the screen, or stretched over it.
vec2 cover(vec2 uv, float image_aspect, float screen_aspect) {
	if (image_aspect <= 0.0) {
		return uv;
	}
	return image_aspect > screen_aspect
		? vec2(0.5 + (uv.x - 0.5) * screen_aspect / image_aspect, uv.y)
		: vec2(uv.x, 0.5 + (uv.y - 0.5) * image_aspect / screen_aspect);
}

void fragment() {
	vec3 top = mix(top_left, top_right, UV.x);
	vec3 bottom = mix(bottom_left, bottom_right, UV.x);
	vec3 colour = mix(top, bottom, UV.y);
	if (wallpaper_state.x + wallpaper_state.y > 0.0) {
		float screen_aspect = SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x;
		vec4 a = textureLod(wallpaper_a, cover(UV, wallpaper_state.z, screen_aspect), 0.0);
		vec4 b = textureLod(wallpaper_b, cover(UV, wallpaper_state.w, screen_aspect), 0.0);
		float wa = a.a * wallpaper_state.x;
		float wb = b.a * wallpaper_state.y;
		colour = colour * (1.0 - wa - wb) + a.rgb * wa + b.rgb * wb;
	}
	COLOR = vec4(dither(colour, FRAGCOORD.xy), 1.0);
}
