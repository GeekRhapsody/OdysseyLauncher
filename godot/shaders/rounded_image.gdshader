shader_type canvas_item;

// A profile's avatar (Ui/AvatarTile.cs) with its corners rounded, as the tiles are: the built-in ones are drawn
// full-bleed (tools/avatars/), and an image from disk is its middle square (AvatarImages). The edge is smoothed over
// about a pixel, at whatever size the tile is drawn.

// The corners' radius as a share of the side.
uniform float radius = 0.14;

void fragment() {
	vec2 corner = abs(UV - 0.5) - (0.5 - radius);
	float outside = length(max(corner, 0.0)) - radius;
	float edge = max(fwidth(outside), 1e-4);
	COLOR.a *= 1.0 - smoothstep(-edge, edge, outside);
}
