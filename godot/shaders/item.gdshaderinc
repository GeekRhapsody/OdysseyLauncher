// The launcher's shader for grid items (ARCHITECTURE.md A3, A7), shared by its two passes: item.gdshader, opaque, one
// draw call per template MultiMesh and no variants, and item_clear.gdshader (CLEAR_PASS), which blends a template's
// see-through materials over it (A7 See-through materials) and is drawn only for a template that has any. Every model
// is remapped onto it (Models/ModelConverter.cs):
//   COLOR     = the square root of the material's base colour (linear), as it's stored in 8 bits, and roughness
//   UV        = the face's own UV (0..1 across a slot face, upright seen from outside)
//   UV2       = (face code, the face's width over its height; a see-through material's opacity), where the face code
//               is (media slot + 1) * 8 + (authored texture + 1), 0 meaning none in either part, plus CLEAR_CODE for a
//               see-through material (never a slot) and PART_CODE times the number of the moving part it's in (0 for
//               none), which is HIDDEN_PARTS more for a part hidden at rest
// Each instance carries INSTANCE_CUSTOM (or, drawn as its own node, node_custom: a per-game model, or a model playing a
// clip) =
//   r: the pool cell, which picks its row of slot_state and its place in the title atlas
//   g: the idle phase, or -1 when focused
//   b: 1 when an idle clip animates it, so it doesn't bob as well, or 2 plus its row of part_state when a clip moves
//      its parts
// and slot_state holds, per cell (y) and media slot (x): what the slot shows without media (1 generated,
// 0 authored; plus 2 when the art is drawn whole over that, and 4 more when it's a logo), the media's aspect (0 when
// none is wanted), its fade in, and its layer. PLAIN_COLUMN is the plain colour of a box with no art (or of a system
// card), sRGB: not in INSTANCE_CUSTOM, whose half floats on OpenGL can't hold it packed (2026-12-24). Two more columns
// per cell reshape a box to its game's art (A6 shape = "media"):
// SHAPE_COLUMN = (half the width's growth, the height's, half the depth's, the height where the top half starts; all 0
// for every other model), then (the front and back faces' aspect, the spine's, the front's slot: the cover, or a flat
// card's screenshot).
// (Godot 4 multiplies a MultiMesh's instance colour into COLOR, which carries the material data here.)

// Media slots, in Launcher.Core.Theming.MediaSlots order.
const int SLOT_COVER = 0;
const int SLOT_BACK = 1;
const int SLOT_SPINE = 2;
const int SLOT_LABEL = 4;
const int SHAPE_COLUMN = 8;
const int PLAIN_COLUMN = 10;

// A reshaped box's vertices this close to the middle of its depth stay there: a seam where its halves meet keeps its
// width (A7). In model units, the largest side being 1: the clamshells' seam is 0.0013 either side.
const float SHAPE_MIDDLE = 0.002;

// Added to a see-through material's face code. Each pass draws only its own triangles: it moves the other's corners to
// one point, so they cover no pixel.
const int CLEAR_CODE = 128;

// Moving parts (A7): what a face code counts them in, and what the number of one hidden at rest starts from. The mesh
// has such a part at the size its clip shows it, and at rest its corners are moved to one point, like the other pass's.
const int PART_CODE = 256;
const int HIDDEN_PARTS = 64;

#include "res://shaders/idle_bob.gdshaderinc"

// Media, one layer per pool cell and slot channel, BC7 with mips. The whole image is squeezed into the square and
// cropped here to the face. The cover's layers are 512²; every other slot's are 256² (Grid/SlotLayout.cs).
uniform sampler2DArray slots_large : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray slots_small : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D slot_state : filter_nearest, repeat_disable;

// Where a clip has the moving parts of the cells playing one (a row each): the three rows of each part's transform, from
// its place in the mesh (Grid/ItemGrid.Parts.cs).
uniform sampler2D part_state : filter_nearest, repeat_disable;

// The inspected game's art (R3), read again at 1024² (Textures/InspectTextures.cs): one cell's slots, faded in over the
// grid's layers. inspect_state = (the cell, or -1 for none; the fade in); inspect_layers_low and _high are slots 0-3's
// and 4-7's layers in slots_inspect (-1: that slot keeps the grid's layer).
uniform sampler2DArray slots_inspect : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 inspect_state = vec4(-1.0, 0.0, 0.0, 0.0);
uniform vec4 inspect_layers_low = vec4(-1.0);
uniform vec4 inspect_layers_high = vec4(-1.0);

// INSTANCE_CUSTOM for an item drawn as its own node (Grid/ItemGrid.cs); a MultiMesh leaves it at -1 and uses its own.
instance uniform vec4 node_custom = vec4(-1.0, 0.0, 0.0, 0.0);

// The template's own textures, as its materials were authored (a slot's last fallback, or a plain material's).
uniform sampler2D authored_1 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D authored_2 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D authored_3 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D authored_4 : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
// A system card's screen (its `video` material, A6 Card videos): its own picture, or its video while that plays. It
// doesn't repeat as the others do, or the screen's edges would show dots of the opposite edge's colours.
uniform sampler2D card_video : source_color, filter_linear_mipmap_anisotropic, repeat_disable;

// Titles, drawn by a SubViewport (Grid/TitleAtlas.cs): a square block per cell, and a strip per cell for spines.
// Only the alpha is used.
uniform sampler2D titles : filter_linear, repeat_disable;
uniform vec2 block_size = vec2(0.125);
uniform int block_columns = 8;
uniform vec2 spine_origin = vec2(0.6, 0.0);
uniform vec2 spine_size = vec2(0.2, 0.02);
uniform int spine_columns = 2;

// 0 = drawn normally, 1 = exactly the background behind it: transitions fade whole grids without blending.
uniform float grid_fade = 0.0;
// A system card's plain materials take its system's colour.
uniform bool tint_case = false;
// How far unfocused items bob, as a multiple of the launcher's own (the theme's [motion] idle_bob, A6 Motion).
uniform float idle_bob = 1.0;

// The focused game's video (A6 Game videos), shown on one cell's slot face in place of that slot's art:
// (the cell, the slot, the picture's width over its height, its fade in); a cell of -1 shows none. Drawn whole (fitted
// inside the face over its authored texture) when video_whole is set, as the slot's art is, else cropped to fill it.
uniform sampler2D video_frame : source_color, filter_linear, repeat_disable;
uniform vec4 video_state = vec4(-1.0, -1.0, 1.0, 0.0);
uniform bool video_whole = false;

// The four background corners, sRGB, as on the canvas layer behind the scene (they cross-fade with the look).
uniform vec3 bg_top_left = vec3(0.106, 0.122, 0.290);
uniform vec3 bg_top_right = vec3(0.106, 0.122, 0.290);
uniform vec3 bg_bottom_left = vec3(0.016, 0.016, 0.047);
uniform vec3 bg_bottom_right = vec3(0.043, 0.043, 0.141);
// The look's wallpapers over them, as on that layer (background_gradient.gdshader): read only while the grid fades.
uniform sampler2D bg_wallpaper_a : filter_linear, repeat_disable;
uniform sampler2D bg_wallpaper_b : filter_linear, repeat_disable;
uniform vec4 bg_wallpaper_state = vec4(0.0);

varying flat float v_cell;
varying flat int v_slot;
varying flat int v_tex;
varying flat vec4 v_state;
varying flat vec4 v_cover;
varying flat float v_focus;
varying flat vec3 v_plain;
varying flat vec3 v_dominant;
varying flat vec3 v_ink;
varying flat float v_face_aspect;
varying vec3 v_base; // Not flat: shade baked into vertex colours blends across a triangle (A7 Materials).
varying flat float v_roughness;
varying flat float v_alpha;

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

// This shader works in linear colour, as Mobile and Forward+ do. The Compatibility renderer, Godot's OpenGL fallback (A3),
// samples source_color textures as they're stored, sRGB, and takes ALBEDO and EMISSION as sRGB too, making them linear
// after fragment(). So there each texel is made linear as it's sampled and each colour sRGB as it's handed over. On the
// others both are nothing: their code is the same as without them.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
// The curve that renderer makes colours linear with, ((x * s + y) * s + z) * s: near black, up to 5 codes of 255 darker than
// sRGB's own.
const vec3 OUTPUT_CURVE = vec3(0.305306011, 0.682171111, 0.012522878);

vec4 linear_texel(vec4 texel) {
	return vec4(to_linear(texel.rgb), texel.a);
}

// That curve's inverse rather than sRGB's, so dark consoles aren't darker there and items fade into the background, not a
// darker one: a square root and one Newton step, within half a code.
vec3 output_colour(vec3 c) {
	vec3 s = sqrt(c);
	vec3 excess = ((OUTPUT_CURVE.x * s + OUTPUT_CURVE.y) * s + OUTPUT_CURVE.z) * s - c;
	return s - excess / ((3.0 * OUTPUT_CURVE.x * s + 2.0 * OUTPUT_CURVE.y) * s + OUTPUT_CURVE.z);
}
#else
#define linear_texel(texel) (texel)
#define output_colour(colour) (colour)
#endif

float luminance(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

// The most common colour of the cover, from its 4x4 mip: each texel scores the texels close to it, and saturated
// colours are preferred over greys, so a mostly white cover with a red logo still gives a red spine.
vec3 dominant_colour(float layer) {
	vec3 c[16];
	for (int i = 0; i < 16; i++) {
		vec2 uv = (vec2(float(i % 4), float(i / 4)) + 0.5) / 4.0;
		c[i] = sqrt(linear_texel(textureLod(slots_large, vec3(uv, layer), 7.0)).rgb);
	}
	vec3 best = c[0];
	float best_score = -1.0;
	for (int i = 0; i < 16; i++) {
		float score = 0.0;
		for (int j = 0; j < 16; j++) {
			score += max(0.0, 1.0 - distance(c[i], c[j]) * 4.0);
		}
		float saturation = max(c[i].r, max(c[i].g, c[i].b)) - min(c[i].r, min(c[i].g, c[i].b));
		score *= 0.6 + saturation;
		if (score > best_score) {
			best_score = score;
			best = c[i];
		}
	}
	return best * best;
}

// Moves a vertex with its part (from 1), where the clip in that row has it. The rows' cross products turn the normal, so it
// stays square to its face however the part is scaled.
void move_part(int part, int row, inout vec3 vertex, inout vec3 normal) {
	int column = (part - 1) * 3;
	vec4 x = texelFetch(part_state, ivec2(column, row), 0);
	vec4 y = texelFetch(part_state, ivec2(column + 1, row), 0);
	vec4 z = texelFetch(part_state, ivec2(column + 2, row), 0);
	vec4 place = vec4(vertex, 1.0);
	vertex = vec3(dot(x, place), dot(y, place), dot(z, place));
	vec3 turned = vec3(dot(cross(y.xyz, z.xyz), normal), dot(cross(z.xyz, x.xyz), normal), dot(cross(x.xyz, y.xyz), normal));
	normal = turned / max(length(turned), 1e-20);
}

void vertex() {
	vec4 custom = node_custom.r >= 0.0 ? node_custom : INSTANCE_CUSTOM;
	v_cell = floor(custom.r + 0.5);
	int cell = int(v_cell);
	int code = int(UV2.x + 0.5);
	int part = code / PART_CODE;
	code %= PART_CODE;
	bool clear = code >= CLEAR_CODE;
#ifdef CLEAR_PASS
	bool drawn = clear;
#else
	bool drawn = !clear;
#endif
	code -= clear ? CLEAR_CODE : 0;
	v_slot = code / 8 - 1;
	v_tex = code % 8 - 1;
	v_face_aspect = UV2.y;
	v_alpha = clear ? UV2.y : 1.0;
	v_state = v_slot >= 0 ? texelFetch(slot_state, ivec2(v_slot, cell), 0) : vec4(0.0);

	// A box shaped by its game's art: each half of the rest mesh moves out (or in) by the growth, so bevels and corners
	// keep their size and flat faces their normals, and the faces take the art's proportions, so it isn't cropped.
	vec4 shape = texelFetch(slot_state, ivec2(SHAPE_COLUMN, cell), 0);
	if (shape.w > 0.0) {
		VERTEX.x += sign(VERTEX.x) * shape.x;
		VERTEX.z += step(SHAPE_MIDDLE, abs(VERTEX.z)) * sign(VERTEX.z) * shape.z;
		VERTEX.y += step(shape.w, VERTEX.y) * shape.y;
		vec3 faces = texelFetch(slot_state, ivec2(SHAPE_COLUMN + 1, cell), 0).xyz;
		if (v_slot == int(faces.z + 0.5) || v_slot == SLOT_BACK) {
			v_face_aspect = faces.x;
		} else if (v_slot == SLOT_SPINE) {
			v_face_aspect = faces.y;
		}
	}
	v_cover = texelFetch(slot_state, ivec2(SLOT_COVER, cell), 0);
	v_focus = custom.g < 0.0 ? 1.0 : 0.0;
	float animated = custom.b;
	if (part > 0) {
		if (animated > 1.5) {
			move_part(part % HIDDEN_PARTS, int(animated - 1.5), VERTEX, NORMAL);
		} else if (part > HIDDEN_PARTS) {
			drawn = false;
		}
	}
	v_plain = to_linear(texelFetch(slot_state, ivec2(PLAIN_COLUMN, cell), 0).rgb);
	v_base = COLOR.rgb * COLOR.rgb;
	v_roughness = COLOR.a;

	// Unfocused items bob gently, unless an idle clip animates them (A7); it costs nothing on the CPU (A3). One whose
	// clip is blending back to rest does too, or it would jump when that ends.
	if (custom.g >= 0.0 && abs(animated - 1.0) > 0.5) {
		VERTEX.y += bob_height(TIME, custom.g) * idle_bob;
	}

	// A generated spine or back, or the generated backing of art drawn whole, takes its colour from the cover once the
	// cover's art is there.
	v_dominant = v_plain;
	if (drawn && (v_slot == SLOT_SPINE || v_slot == SLOT_BACK || v_state.x > 1.5) && mod(v_state.x, 2.0) > 0.5 && v_cover.y > 0.0 && v_cover.z > 0.0) {
		v_dominant = mix(v_plain, dominant_colour(v_cover.w), v_cover.z);
	}
	v_ink = luminance(v_dominant) > 0.3 ? vec3(0.02) : vec3(0.92);

	// The other pass draws it, or it's hidden: its three corners at one point cover no pixel.
	if (!drawn) {
		VERTEX = vec3(0.0);
	}
}

// Centre-crops art of aspect `art` to fill a face of aspect `face`.
vec2 crop(vec2 uv, float art, float face) {
	if (art > face) {
		uv.x = 0.5 + (uv.x - 0.5) * face / art;
	} else {
		uv.y = 0.5 + (uv.y - 0.5) * art / face;
	}
	return uv;
}

// The title block's coverage at a rectangle of the face: `rect` is (u0, v0, width in u); the block is square on the
// face, so its height in v is its width times the face's aspect.
float title_block(vec2 uv, vec3 rect, float face_aspect) {
	vec2 local = vec2((uv.x - rect.x) / rect.z, (uv.y - rect.y) / (rect.z * face_aspect));
	if (any(lessThan(local, vec2(0.0))) || any(greaterThan(local, vec2(1.0)))) {
		return 0.0;
	}
	int cell = int(v_cell);
	vec2 origin = vec2(float(cell % block_columns), float(cell / block_columns)) * block_size;
	return texture(titles, origin + local * block_size).a;
}

// The spine strip's coverage: the text reads top to bottom, with the tops of the letters towards the front; on a spine
// wider than high (a box's top or bottom), left to right, upright from the front.
float title_spine(vec2 uv, bool across) {
	vec2 local = across ? uv : vec2(uv.y, 1.0 - uv.x);
	int cell = int(v_cell);
	vec2 origin = spine_origin + vec2(float(cell % spine_columns), float(cell / spine_columns)) * spine_size;
	return texture(titles, origin + clamp(local, vec2(0.002), vec2(0.998)) * spine_size).a;
}

// A box with no art: the plain colour, lighter at the top, with a thin inset frame.
vec3 plain_face(vec2 uv, vec3 colour) {
	vec3 shaded = colour * mix(1.25, 0.7, uv.y);
	vec2 edge = min(uv, 1.0 - uv);
	float frame = step(0.035, edge.x) * step(0.035 * v_face_aspect, edge.y) * (1.0 - step(0.045, edge.x) * step(0.045 * v_face_aspect, edge.y));
	return mix(shaded, colour * 1.6 + 0.04, frame * 0.6);
}

// The material's own texture at a point: white for a material without one.
vec4 authored_texel(vec2 uv) {
	vec4 texel = vec4(1.0);
	if (v_tex == 0) {
		texel = linear_texel(texture(authored_1, uv));
	} else if (v_tex == 1) {
		texel = linear_texel(texture(authored_2, uv));
	} else if (v_tex == 2) {
		texel = linear_texel(texture(authored_3, uv));
	} else if (v_tex == 3) {
		texel = linear_texel(texture(authored_4, uv));
	} else if (v_tex == 4) {
		texel = linear_texel(texture(card_video, uv));
	}
	return texel;
}

// The material's own texture (or its base colour alone).
vec3 authored(vec2 uv) {
	return v_base * authored_texel(uv).rgb;
}

// The slot's media at a point of its square (its layer is coord.z): the grid's layer, or the inspected game's sharper
// art fading in over it.
vec4 slot_texel(vec3 coord) {
	vec4 texel = linear_texel(v_slot == SLOT_COVER ? texture(slots_large, coord) : texture(slots_small, coord));
	if (abs(v_cell - inspect_state.x) < 0.5) {
		float layer = v_slot < 4 ? inspect_layers_low[v_slot] : inspect_layers_high[v_slot - 4];
		if (layer >= 0.0) {
			texel = mix(texel, linear_texel(texture(slots_inspect, vec3(coord.xy, layer))), inspect_state.y);
		}
	}
	return texel;
}

// The slot's media, cropped to the face.
vec3 media(vec2 uv, float face_aspect) {
	return slot_texel(vec3(crop(uv, v_state.y, face_aspect), v_state.w)).rgb;
}

// Art drawn whole, fitted inside the face over the slot's fallback: its authored texture (a screen's black, say), or
// for a generated fallback the cover's colour darkened to a deep shade, since logos are made to sit on dark art (their
// light parts often have only a dark outline). A logo keeps a margin, and on a spine reads top to bottom like the
// spine's title (left to right on a spine wider than high); anything else (a screenshot on a screen whose template fits
// it whole) fills the face's width or height.
vec3 art_whole(vec2 uv, float face_aspect) {
	vec3 base = authored(uv);
	if (mod(v_state.x, 2.0) > 0.5) {
		base = v_dominant * min(0.9, 0.04 / max(luminance(v_dominant), 0.001));
	}

	// A logo within a margin: along a spine, at most 90% of its length and 76% of its depth; upright, 88% of the
	// face's width and 84% of its height (logos bring transparent margins of their own). `box` is that area's aspect,
	// in the art's own axes.
	bool logo = v_state.x > 3.5;
	bool spine = logo && v_slot == SLOT_SPINE;
	bool turned = spine && face_aspect < 1.0;
	vec2 fill = !logo ? vec2(1.0) : spine ? vec2(0.9, 0.76) : vec2(0.88, 0.84);
	vec2 p = ((turned ? vec2(uv.y, 1.0 - uv.x) : uv) - 0.5) / fill;
	float box = turned ? fill.x / (fill.y * face_aspect) : fill.x * face_aspect / fill.y;
	float art = max(v_state.y, 0.01);
	if (art > box) {
		p.y *= art / box;
	} else {
		p.x *= box / art;
	}
	p += 0.5;
	if (any(lessThan(p, vec2(0.0))) || any(greaterThan(p, vec2(1.0)))) {
		return base;
	}
	vec4 texel = slot_texel(vec3(p, v_state.w));
	return mix(base, texel.rgb, texel.a);
}

// The focused game's video on its slot's face: fitted whole over the material's own texture, or cropped to fill it.
vec3 video_picture(vec2 uv, float face_aspect) {
	float art = max(video_state.z, 0.01);
	if (!video_whole) {
		return linear_texel(texture(video_frame, crop(uv, art, face_aspect))).rgb;
	}
	vec2 p = uv - 0.5;
	if (art > face_aspect) {
		p.y *= art / face_aspect;
	} else {
		p.x *= face_aspect / art;
	}
	p += 0.5;
	if (any(lessThan(p, vec2(0.0))) || any(greaterThan(p, vec2(1.0)))) {
		return authored(uv);
	}
	return linear_texel(texture(video_frame, p)).rgb;
}

// The faces the launcher draws itself (M5): a title card for the cover (dim and untitled while its art loads), a spine
// and back in the cover's colour with the title, and a paper label with the title.
vec3 generated(vec2 uv, float face_aspect, bool loading, out float roughness) {
	roughness = v_roughness;
	if (v_slot == SLOT_COVER) {
		vec3 plain = plain_face(uv, v_plain);
		if (loading) {
			return plain * 0.6;
		}
		float ink = title_block(uv, vec3(0.1, 0.5 - 0.4 * face_aspect, 0.8), face_aspect);
		return mix(plain, vec3(0.95), ink);
	}
	if (v_slot == SLOT_SPINE) {
		// A spine wider than high is a box's top or bottom, read left to right.
		bool across = face_aspect > 1.0;
		vec3 base = v_dominant * 0.9;
		// A darker band at the top (on a box's top, the left), where a real spine carries the platform's logo.
		base *= (across ? uv.x : uv.y) < 0.1 ? 0.3 : 1.0;
		return mix(base, v_ink, title_spine(uv, across));
	}
	if (v_slot == SLOT_BACK) {
		vec3 base = v_dominant * mix(0.6, 0.3, uv.y);
		float ink = title_block(uv, vec3(0.15, 0.04, 0.7), face_aspect);
		vec3 back = mix(base, v_ink, ink);
		// A strip of the cover in the lower half, as a back's screenshots would be.
		vec4 strip = vec4(0.1, 0.56, 0.9, 0.92);
		if (v_cover.y > 0.0 && uv.x > strip.x && uv.x < strip.z && uv.y > strip.y && uv.y < strip.w) {
			vec2 local = (uv - strip.xy) / (strip.zw - strip.xy);
			float strip_aspect = (strip.z - strip.x) / ((strip.w - strip.y) / face_aspect);
			vec3 art = linear_texel(texture(slots_large, vec3(crop(local, v_cover.y, strip_aspect), v_cover.w))).rgb;
			back = mix(back, art, v_cover.z);
		}
		return back;
	}
	if (v_slot == SLOT_LABEL) {
		vec3 paper = mix(vec3(0.86, 0.87, 0.9), v_plain, 0.12);
		float ink = title_block(uv, vec3(0.06, 0.5 - 0.44 * face_aspect, 0.88), face_aspect);
		roughness = 0.6;
		return mix(paper, vec3(0.03, 0.035, 0.06), ink);
	}
	return authored(uv);
}

// The background behind a screen point, sRGB: the gradient and the wallpapers over it, exactly as
// background_gradient.gdshader draws them.
vec2 wallpaper_uv(vec2 uv, float image_aspect, float screen_aspect) {
	if (image_aspect <= 0.0) {
		return uv;
	}
	return image_aspect > screen_aspect
		? vec2(0.5 + (uv.x - 0.5) * screen_aspect / image_aspect, uv.y)
		: vec2(uv.x, 0.5 + (uv.y - 0.5) * image_aspect / screen_aspect);
}

vec3 backdrop(vec2 uv, float screen_aspect) {
	vec3 colour = mix(mix(bg_top_left, bg_top_right, uv.x), mix(bg_bottom_left, bg_bottom_right, uv.x), uv.y);
	if (bg_wallpaper_state.x + bg_wallpaper_state.y > 0.0) {
		vec4 a = textureLod(bg_wallpaper_a, wallpaper_uv(uv, bg_wallpaper_state.z, screen_aspect), 0.0);
		vec4 b = textureLod(bg_wallpaper_b, wallpaper_uv(uv, bg_wallpaper_state.w, screen_aspect), 0.0);
		float wa = a.a * bg_wallpaper_state.x;
		float wb = b.a * bg_wallpaper_state.y;
		colour = colour * (1.0 - wa - wb) + a.rgb * wa + b.rgb * wb;
	}
	return colour;
}

void fragment() {
	vec3 albedo;
	float roughness = v_roughness;
	vec2 uv = UV;
	float face_aspect = max(v_face_aspect, 0.01);

	if (v_slot < 0) {
		albedo = authored(uv);
		if (tint_case) {
			albedo = mix(albedo, v_plain, 0.85);
		}
	} else {
		bool wants_media = v_state.y > 0.0;
		vec3 fallback = mod(v_state.x, 2.0) > 0.5 ? generated(uv, face_aspect, wants_media, roughness) : authored(uv);
		// Opaque fallback-to-media fade inside the one shader (A3): no blending, no extra variant.
		if (wants_media) {
			vec3 shown = v_state.x > 1.5 ? art_whole(uv, face_aspect) : media(uv, face_aspect);
			albedo = mix(fallback, shown, v_state.z);
		} else {
			albedo = fallback;
		}
		if (v_slot == int(floor(video_state.y + 0.5)) && abs(v_cell - video_state.x) < 0.5) {
			albedo = mix(albedo, video_picture(uv, face_aspect), video_state.w);
		}
	}

	// The focused item glows a little, as the PS2 browser's selection does.
	vec3 emission = albedo * 0.18 * v_focus;

	// The background is worked out only while the grid fades (a uniform branch: nothing at rest).
	float fade = grid_fade;
	if (fade > 0.0) {
		emission = mix(emission, to_linear(backdrop(SCREEN_UV, VIEWPORT_SIZE.x / VIEWPORT_SIZE.y)), fade);
	}
	ALBEDO = output_colour(albedo * (1.0 - fade));
	ROUGHNESS = roughness;
	SPECULAR = 0.5 * (1.0 - fade);
	EMISSION = output_colour(emission);

#ifdef CLEAR_PASS
	// Premultiplied (render_mode blend_premul_alpha): what's behind shows through by 1 - ALPHA, the material's own
	// colour and glow by its opacity, and the lights' highlights whole, as on clear plastic. Seen at a glancing angle,
	// plastic shows less of what's behind it, so the sides of a clear case read as its edges. A face fading into the
	// background shows the backdrop by its opacity over things behind it that fade too, so the item fades as a whole.
	// The opacity comes after output_colour: the Compatibility renderer blends in sRGB, the others in linear colour.
	float alpha = v_alpha * authored_texel(uv).a;
	float glance = 1.0 - abs(dot(normalize(NORMAL), normalize(VIEW)));
	alpha = mix(alpha, 1.0, glance * glance * glance * glance * 0.6);
	ALBEDO *= alpha;
	EMISSION *= alpha;
	ALPHA = alpha;
#endif
}
