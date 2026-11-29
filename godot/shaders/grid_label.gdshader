shader_type canvas_item;

// A grid with labels' titles (Screens/GridLabels.cs), drawn in the overlay over the 3D: hidden where the focused item
// and the one it left show, so an item that grows over a label draws over it, as it does over the other items. Only
// those two outgrow their cells. Each cover (ItemGrid.CoverOf) takes a screen point (shares of the screen from its top
// left) into its item's box, a unit box standing on its origin: _0 and _1 are the ray's point on the grid's plane per
// share across and down, _2 that point at the top left, _3 the camera; _0's w is the share down from which the item's
// own label shows, which it never covers (below 0 for no item). Four vec4s rather than a mat4: from C#, a Projection
// parameter allocates (Screens/GridLabels.cs sets them each frame the item moves).
uniform vec4 focused_cover_0 = vec4(0.0, 0.0, 0.0, -1.0);
uniform vec4 focused_cover_1;
uniform vec4 focused_cover_2;
uniform vec4 focused_cover_3;
uniform vec4 previous_cover_0 = vec4(0.0, 0.0, 0.0, -1.0);
uniform vec4 previous_cover_1;
uniform vec4 previous_cover_2;
uniform vec4 previous_cover_3;

// Whether the camera's ray through the point meets the item's box (a slab test).
bool covers(mat4 cover, vec2 uv) {
	if (uv.y >= cover[0].w) {
		return false;
	}
	vec3 origin = cover[3].xyz;
	vec3 direction = cover[0].xyz * uv.x + cover[1].xyz * uv.y + cover[2].xyz - origin;
	direction = mix(direction, vec3(1e-6), equal(direction, vec3(0.0)));
	vec3 t0 = (vec3(-0.5, 0.0, -0.5) - origin) / direction;
	vec3 t1 = (vec3(0.5, 1.0, 0.5) - origin) / direction;
	vec3 near = min(t0, t1);
	vec3 far = max(t0, t1);
	return min(min(far.x, far.y), far.z) >= max(max(max(near.x, near.y), near.z), 0.0);
}

void fragment() {
	if (covers(mat4(focused_cover_0, focused_cover_1, focused_cover_2, focused_cover_3), SCREEN_UV)
			|| covers(mat4(previous_cover_0, previous_cover_1, previous_cover_2, previous_cover_3), SCREEN_UV)) {
		discard;
	}
}
