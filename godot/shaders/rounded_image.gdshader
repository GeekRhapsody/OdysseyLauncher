shader_type canvas_item;

// A profile's avatar (Ui/AvatarTile.cs, Screens/StatusBar.cs) with its corners rounded, as the tiles are: the built-in
// ones are drawn full-bleed (tools/avatars/), and an image from disk is its middle square (AvatarImages). The edge is
// smoothed over about a pixel, at whatever size it's drawn. The status indicators give it a rim in their own colour,
// as their icons' strokes and their text are drawn.

// The corners' radius as a share of the side.
uniform float radius = 0.14;

// The rim's width as a share of the side; 0 for none.
uniform float border = 0.0;

uniform vec4 border_colour : source_color = vec4(1.0);

void fragment() {
	vec2 corner = abs(UV - 0.5) - (0.5 - radius);
	float outside = length(max(corner, 0.0)) - radius;
	float edge = max(fwidth(outside), 1e-4);
	if (border > 0.0) {
		float rim = smoothstep(-border - edge, -border + edge, outside);
		COLOR.rgb = mix(COLOR.rgb, border_colour.rgb, rim * border_colour.a);
	}
	COLOR.a *= 1.0 - smoothstep(-edge, edge, outside);
}
