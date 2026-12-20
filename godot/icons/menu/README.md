# Menu icons

These are the settings screen's icons: its heading, the tabs down its left side and the chevron on a row that opens a choice or a page (`src/Ui/MenuIcons.cs`). Like the status indicators' icons (`icons/status/`), they come from [Lucide](https://lucide.dev): `lucide-static` 1.49.0, from unpkg. The licence is ISC (see `LICENSE`).

Each file is unchanged except for `stroke="currentColor"`, which becomes `#ffffff` so the app can tint the icon with `Modulate`.

They're imported at 4× (96 px), with mipmaps.

To add an icon, follow `icons/status/README.md`, then add it to `MenuIcons`.
