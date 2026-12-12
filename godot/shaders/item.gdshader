shader_type spatial;
render_mode cull_back, depth_draw_opaque;

// The launcher's one shader for grid items (ARCHITECTURE.md A3, A7): every model's materials but the see-through ones,
// opaque, one draw call per template MultiMesh. Its code is item.gdshaderinc, which the clear pass shares.
#include "res://shaders/item.gdshaderinc"
