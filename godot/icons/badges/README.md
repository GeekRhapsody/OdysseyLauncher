# Badge icons

These are the badges on games: a star on a favourite and a cloud on a game that's only on the RomM server (`src/Ui/BadgeIcons.cs`, `src/Grid/ItemGrid.Badges.cs`, `shaders/badge.gdshader`, and the list layout's titles in `src/Screens/TitleList.cs`). Like the status indicators' icons (`icons/status/`), they come from [Lucide](https://lucide.dev): `lucide-static` 1.49.0, from unpkg. The licence is ISC (see `LICENSE`).

Each file is unchanged except for its colours: `stroke="currentColor"` and `fill="none"` both become `#ffffff`, so the shape is solid (an outline is hard to read this small) and the app can tint it.

They're imported at 4× (96 px), with mipmaps.
