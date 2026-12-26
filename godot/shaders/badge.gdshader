shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

// The badges on the games' items (Grid/ItemGrid.Badges.cs): a row of discs, BADGES wide, whose right end is at the
// item's top right front corner. Drawn after the items, tested against their depth, so an item in front hides them.
// INSTANCE_CUSTOM = (which badges, 1 the star and 2 the cloud; the item's idle phase, or -1 when it doesn't bob; the
// item's scale over the badge's, which the bob is multiplied by; the badges' opacity).
#include "res://shaders/idle_bob.gdshaderinc"

const float BADGES = 2.0;

// The icon's share of its disc, and the disc's opacity.
const float ICON = 0.64;
const float DISC = 0.78;

uniform sampler2D star : filter_linear_mipmap, repeat_disable;
uniform sampler2D cloud : filter_linear_mipmap, repeat_disable;
uniform vec3 star_colour : source_color;
uniform vec3 cloud_colour : source_color;
uniform vec3 disc_colour : source_color;
uniform float grid_fade = 0.0;
uniform float idle_bob = 1.0;

varying flat int v_badges;
varying flat float v_opacity;

void vertex() {
	v_badges = int(INSTANCE_CUSTOM.r + 0.5);
	v_opacity = INSTANCE_CUSTOM.a * (1.0 - grid_fade);
	if (INSTANCE_CUSTOM.g >= 0.0) {
		VERTEX.y += bob_height(TIME, INSTANCE_CUSTOM.g) * INSTANCE_CUSTOM.b * idle_bob;
	}
}

void fragment() {
	// The first badge is at the right end; the cloud is second only beside a star.
	float place = (1.0 - UV.x) * BADGES;
	bool second = place >= 1.0;
	bool is_star = !second && (v_badges & 1) != 0;
	bool is_cloud = (v_badges & 2) != 0 && second == ((v_badges & 1) != 0);

	vec2 local = vec2(0.5 - fract(place), UV.y - 0.5);
	float edge = fwidth(UV.y);
	float disc = (is_star || is_cloud) ? 1.0 - smoothstep(0.5 - edge * 1.5, 0.5, length(local)) : 0.0;
	vec2 icon_uv = local / ICON + 0.5;
	float icon = is_star ? texture(star, icon_uv).a : texture(cloud, icon_uv).a;
	// Past its texture, the edge's texels would be drawn out into streaks.
	icon *= step(max(abs(local.x), abs(local.y)), ICON / 2.0);
	ALBEDO = mix(disc_colour, is_star ? star_colour : cloud_colour, icon);
	ALPHA = disc * mix(DISC, 1.0, icon) * v_opacity;
}
