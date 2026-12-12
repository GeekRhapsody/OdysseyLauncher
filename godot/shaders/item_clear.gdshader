shader_type spatial;
render_mode cull_back, depth_draw_opaque, blend_premul_alpha;

// The clear pass (ARCHITECTURE.md A7, "See-through materials"): a template's see-through materials, blended over what's
// behind them after every opaque item is drawn. The grid makes it the next pass of a template's item material only
// when the template has such a material (Grid/ItemGrid.cs), so no other template draws twice. Its code is the item
// shader's (item.gdshaderinc).
#define CLEAR_PASS
#include "res://shaders/item.gdshaderinc"
