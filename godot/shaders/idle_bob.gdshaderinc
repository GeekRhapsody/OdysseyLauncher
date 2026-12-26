// The grid's idle bob, for the items (item.gdshaderinc) and the badges on them (badge.gdshader), so they move together.

// Its speed, in radians a second: whole cycles in the 3,600 s after which Godot starts TIME again, so nothing jumps then.
const float BOB_SPEED = TAU * 745.0 / 3600.0;

// How far an item has bobbed up, in its model's units.
float bob_height(float time, float phase) {
	return sin(time * BOB_SPEED + phase) * 0.012;
}
