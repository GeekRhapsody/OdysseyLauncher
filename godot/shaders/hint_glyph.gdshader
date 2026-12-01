shader_type canvas_item;

// A controls' hint's glyph (Ui/HintBar.cs) with an outline around its shape, inside its cut-out letter too, as the
// hint's words have one (their LabelSettings' outline): so it reads over a bright scene. The glyphs have room around
// their shape (tools/button-prompts/prepare.py), so the outline isn't cut off at the edge of the texture.
uniform vec4 outline_colour : source_color = vec4(0.0, 0.0, 0.0, 1.0);

// The outline's width as a share of the glyph's size.
uniform float radius = 0.06;

// The glyph's colour: the vertex colour, which has the item's modulate in it.
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 shape = texture(TEXTURE, UV);
	vec4 glyph = tint * shape;
	float around = 0.0;
	for (int i = 0; i < 16; i++) {
		float angle = TAU * float(i) / 16.0;
		vec2 offset = vec2(cos(angle), sin(angle));
		around = max(around, texture(TEXTURE, UV + offset * radius).a);
		around = max(around, texture(TEXTURE, UV + offset * radius * 0.5).a);
	}

	// Under the shape, none: so the glyph doesn't darken as the overlay fades.
	float outline = around * outline_colour.a * tint.a * (1.0 - shape.a);
	float alpha = glyph.a + outline;
	vec3 colour = (glyph.rgb * glyph.a + outline_colour.rgb * outline) / max(alpha, 1e-4);
	COLOR = vec4(colour, alpha);
}
