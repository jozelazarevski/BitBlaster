# Bit Blaster 2.0 - Hard Rules

These rules are ABSOLUTE and must NEVER be violated.

## Text Rendering

- NEVER truncate text with "..." or any suffix. Always display the FULL text.
- NEVER clip text with `area=` parameter on blit, `set_clip()` tricks, or any other method that hides characters. If text does not fit, use a smaller font or stack it on multiple lines. Clipping IS truncation.
- If text overflows its container, use a smaller font size to fit. Font fallback chain: font_header(28) > font_body(22) > font_small(18) > font_tiny(15) > font_micro(13).
- If text still doesn't fit at font_micro, word-wrap it to the next line. `screen.set_clip()` is ONLY acceptable as a last-resort panel boundary guard, never as a way to hide text that should be visible.
- When a label+value pair does not fit on one line, STACK them: render label on its own line, then render value indented on the next line. Never let them overlap or clip each other.
- NEVER abbreviate or shorten titles, labels, or tab names. Always use the FULL name (e.g. "RESEARCH" not "RES", "WEAPONS" not "WEA"). If the full name doesn't fit, use a smaller font — never slice strings with `[:3]` or similar.
- Word-wrap (`ui.wrap_text`) is acceptable for multi-line description areas.
- The `truncate_text` method must NOT be called anywhere in the codebase.

## Element Overlap

- NEVER let UI elements overlap each other. Every label, badge, button, bar, and panel must have its own non-overlapping space.
- Before rendering an element, ensure it does not occupy pixels already used by another element in the same region.
- If elements would overlap, REFLOW: stack vertically, shrink, or remove the lower-priority element — never draw on top of another element.
- When adding new HUD elements, verify total width/height stays within the container bounds. If the sum of all element widths exceeds the row width, wrap to the next row or reduce element count.
- Footer buttons, bottom HUD sections, and side-panel badges must ALL have computed non-overlapping bounds.
- In list rows with right-side badges/sprites/status indicators, the text content (name, description, ability) must compute its maximum width by subtracting the reserved right-side area from the row width. Never hardcode a wrap width that ignores badges. Formula: `_text_max_w = row_width - text_start_offset - right_reserved_width - gap`.
- Disabled/empty-state UI elements (buttons with 0 charges, locked items) must still use readable text colors (minimum brightness ~(80, 90, 100) on dark backgrounds). "Disabled" means muted, NOT invisible.

## Performance

- NEVER create `pygame.Surface` objects inside per-frame render loops. Cache them as instance attributes and reuse.
- NEVER call `get_font()` inside draw/render methods that run every frame. Cache font references.
- Pre-render static text surfaces where possible; only re-render when content changes.

## UI / Style

- No emojis in code or UI text.
- Use bright, readable text colors on dark backgrounds.
- All detail panels must use `screen.set_clip()` to prevent vertical overflow beyond panel bounds. Always restore the previous clip after rendering.

### Approved Text & Border Colors (ui_theme.py CLR class)
These values have been user-tested and approved. Do NOT darken them:
- `CLR.TEXT` = `#eef2ff` — default readable text (near-white)
- `CLR.DIM` = `#a8b8d0` — labels, hints, disabled (visible silver)
- `CLR.DIM2` = `#607090` — faint dividers
- `CLR.BORDER` = `#263a58` — panel edges
- `CLR.BORDER2` = `#304868` — subtle internal dividers
- Non-selected text using `CLR.mix(color, alpha)` must use alpha >= 0.5 to remain readable.

## Code Conventions

- Use `_` prefixed variable names for temporary rendering variables to avoid collisions (e.g. `_arm_font`, `_syn_max`).
- Active game code lives in the root `Bit Blaster/` directory. Files in `_new design/` are backups — do not modify them.

## Gameplay Documentation Rule

- **ALL game changes MUST be documented in `GAMEPLAY_SYSTEMS.md`.** When any code change adds, removes, or modifies a gameplay mechanic (new items, changed stats, new systems, altered formulas, new save data fields, new UI tabs, etc.), the corresponding section in `GAMEPLAY_SYSTEMS.md` MUST be updated in the same work session.
- This includes but is not limited to: new research items, weapon balance changes, shop item additions/removals, new equipment or supply effects, boss changes, new discovery conditions, damage formula changes, new perk types, new currencies, and save data structure changes.
- If a new system is added that does not fit an existing section, add a new section to `GAMEPLAY_SYSTEMS.md`.
- Never leave documentation out of sync with code. If code changes and docs are not updated, the work is incomplete.

---

## UX Practices

### Visual Hierarchy
- Use the defined font size tiers consistently: FONT_TITLE(36) for screen titles, FONT_HEADER(28) for section headers, FONT_BODY(22) for primary content, FONT_SMALL(18) for descriptions, FONT_TINY(15) for badges/hints, FONT_MICRO(13) for tight detail panels only.
- Use the text color tiers from settings.py: TEXT_BRIGHT for headers/selected items, TEXT_NORMAL for readable body text, TEXT_HINT for labels/footers, TEXT_SECONDARY for inactive descriptions, TEXT_DISABLED for locked items.
- Semantic colors convey meaning instantly: CLR_SUCCESS (green) = affordable/unlocked, CLR_ERROR (red) = locked/unaffordable, CLR_WARNING (orange) = caution, CLR_INFO (blue) = informational, CLR_GOLD = currency/premium.
- Never use raw color tuples inline when a semantic constant exists. Add new constants to settings.py if a new meaning arises.
- All items in the same list/section must render at the SAME font size. When using font-size fallback, compute the smallest font needed across ALL items first, then render every item at that size. Never let individual items pick their own font independently.
- Section titles in detail panels must ALWAYS use a larger font than their content. Titles: font_small(18) minimum. Content: font_tiny(15) or smaller. Never render a title at the same or smaller size than its content.

### Layout
- All menu screens use the `Layout` class for proportional positioning. Never hardcode pixel positions for major UI elements.
- List+detail screens use `Layout.split_2col()` — left list panel (~38%) and right detail panel (~62%).
- Panel and column widths must be proportional to screen size (e.g. `int(L.content_w * 0.19)`), never hardcoded pixel values. Containers must be wide enough for their content — if text overflows or tabs overlap, the container is too narrow. Widen it.
- Maintain consistent padding: `Layout.margin` for outer edges, `Layout.pad` for inter-element gaps.
- Row heights adapt to item count via `Layout.row_height()` — never let rows clip or overlap.
- Scrollable lists must show a scroll indicator when content exceeds visible area. Always clamp scroll offsets to valid range on item count changes.

### Feedback & Responsiveness
- Every player input must have immediate visual feedback. Button presses, selection changes, purchases — all need a visible reaction within 1 frame.
- Use color transitions (hover highlights, selection glow) rather than abrupt state swaps for non-combat UI.
- Error states (insufficient credits, locked items) must show the reason clearly in the detail panel — never silently fail or show a generic "cannot do" message.
- Currency costs always display current balance alongside the price so the player can compare at a glance.
- Confirmation is required for irreversible or expensive actions (purchases, crafting). Show what will change before committing.

### Readability
- Minimum text size in gameplay HUD is FONT_TINY(15). Smaller FONT_MICRO(13) is acceptable only in menu detail panels where the player is stationary.
- Damage numbers, floating text ("IMMUNE", "WEAK!"), and pickup labels must be large enough to read mid-combat without pausing.
- Always contrast text against its background. Use dark panel backgrounds (CLR_PANEL_BG, CLR_PANEL_DARK) behind light text. Never place light text on light surfaces.
- Progress bars and stat bars use CLR_BAR_BG as the empty track to maintain contrast with fill colors.

### Navigation
- Footer hints must always show available controls (keys/buttons) for the current screen. Never leave the player guessing what inputs are valid.
- Tab bars use UI_ACCENT for the active tab and TAB_INACTIVE for others. Active tab must be visually distinct (underline, brighter color, or both).
- Back/escape behavior must be consistent: ESC always returns to the previous screen in the menu hierarchy.
- Scroll position resets when entering a new screen but persists within the same screen session.

---

## Game Design Practices

### Progression & Economy
- Boss defeat unlocks must feel rewarding — show the unlock clearly with a distinct visual callout, not buried in a list.
- Currency sinks (shop, lab, workshop) must stay balanced: the player should always have meaningful choices about what to spend on next, never hoarding with nothing worth buying or perpetually broke.
- Wave scaling (HP multipliers, spawn rates) must increase gradually. Sudden difficulty spikes break flow — ramp difficulty with visible indicators so the player understands why it got harder.
- New unlocks (weapons, chassis, copilots) should be immediately testable. Don't lock a fresh unlock behind another grind.

### Combat Feel
- Weapon fire must have distinct visual identity: unique projectile color, size, and speed per weapon. Players should recognize weapons by sight, not just name.
- Hit feedback is mandatory: screen shake, flash, particle burst, or damage number. Silent hits feel broken.
- Enemy resistance system (IMMUNE/WEAK) must display floating text on hit so the player learns the system through play, not just menus.
- Pickups (health, ammo, credits, materials) must be visually distinct and readable at combat speed. Use the defined pickup colors from settings.py.
- Boss fights must feel different from regular waves: unique behavior patterns, summoning, phase transitions. Never just a reskinned big enemy.

### Information Architecture
- Stats and effects in menus must match actual gameplay math exactly. Never show a "+10% speed" label that maps to a different internal value.
- Weapon descriptions have two parts: "desc" (what it does) and "when" (when to use it). Both must be shown in the detail panel to help the player make informed loadout decisions.
- Damage types (KINETIC, ENERGY, EXPLOSIVE, ELEMENTAL) and their resistance interactions must be visible in both the armory and the pre-combat loadout screen. The player should never be blindsided by immunity.
- Workshop recipes must clearly show required materials, current inventory counts, and the result before crafting. No hidden costs.

### Wave & Objective Flow
- Objective timers must be visible and prominent. Timed pressure is only fun if the player can see and react to the countdown.
- "PERFECT WAVE" and streak bonuses must display prominently on completion — the dopamine hit of bonus rewards keeps players pushing for clean play.
- Explore phases between combat waves provide pacing relief. Never skip or rush these — they are the breathing room that makes sustained play sessions enjoyable.
- Wave modifiers must be announced during the wave intro banner so the player can adapt their strategy, not discovered mid-fight.

### Difficulty & Fairness
- Difficulty multipliers affect enemy stats, not player controls. The player's ship should always feel responsive regardless of difficulty setting.
- "Hardlight Plate" (absorbs the first hit per wave, any damage) exists because one-shot deaths feel unfair. Any new mechanic that can instantly kill must have a counterplay option.
- Boss HP scaling (300 * hp_mult * diff_mult * wave_scale * cycle_mult; wave_scale caps at 8.0, cycle_mult caps at 2.0) must stay within beatable bounds. Test that max-cycle bosses are challenging but not mathematically impossible.
- Ammo scarcity between waves is intentional tension — but always ensure enough ammo pickups spawn that skilled play can sustain a loadout. Never create unwinnable ammo droughts.

---

## Professional UI Design — Hard Rules

### No Hardcoded Values — Ever

- NEVER hardcode pixel positions, sizes, offsets, or gaps anywhere in rendering code.
  BAD:  `pygame.draw.rect(screen, color, (10, 50, 200, 40))`
  GOOD: `pygame.draw.rect(screen, color, Layout.panel_rect("left"))`

- NEVER hardcode screen dimensions (800, 600) outside of settings.py. Always use `Layout.W` and `Layout.H`.

- NEVER hardcode column widths or row heights as integer literals. All proportions come from `Layout` methods or `settings.py` constants.

- NEVER hardcode animation durations, fade speeds, or pulse frequencies as inline numbers. Define them as named constants in settings.py (e.g. `ANIM_FADE_SPEED`, `ANIM_PULSE_PERIOD`).

- When a new UI measurement is needed, add it to settings.py FIRST, then reference it. Never introduce a one-off magic number.

### Dynamic Layout — Flex-First

- All panel dimensions are computed from screen size fractions, not fixed pixels:
  ```python
  panel_w = int(Layout.W * 0.38)   # ✅ proportional
  panel_w = 304                     # ❌ hardcoded
  ```

- `Layout.row_height(n_items, panel_h, min_h, max_h)` must be used for ALL list rows. Row height adapts to content count — never fixed.

- Panels that contain variable-length content (item lists, stat blocks, upgrade trees) must compute their own height from content, not the other way around. Content drives geometry.

- If a screen adds a new element (badge, icon, status tag), the surrounding layout must reflow to accommodate it — not overlap or clip it silently.

- Column splits (`Layout.split_2col`, `Layout.split_3col`) must be used for any multi-column screen. Never manually compute left/right panel x-positions.

### Spacing & Rhythm

- All spacing uses the Layout spacing scale — do not mix scales:
  - `Layout.margin` — outer screen edge padding
  - `Layout.pad` — between major sections
  - `Layout.gap` — between items within a section
  - `Layout.micro` — between label and value pairs, icon and text

- Vertical rhythm: every element on a screen must align to the same baseline grid. Elements that break the rhythm (overlapping, inconsistent gaps) must be fixed, not worked around with a one-off offset.

- Icon + label pairs always use `Layout.gap` between icon and text. Never eyeball the spacing.

### Component Reuse — No Copy-Paste UI

- If the same UI pattern appears in 2+ places (stat row, icon badge, cost display, progress bar), it MUST be extracted into a reusable `ui.draw_*` method.
  BAD:  duplicate rect+text rendering blocks across screens
  GOOD: `ui.draw_stat_row(surface, label, value, x, y, w)`

- Every reusable component takes `(surface, x, y, w, h)` as its first positional args so it can be placed anywhere without internal position assumptions.

- Components must NOT reference global screen dimensions internally. They receive their own bounding rect and render within it.

- If a component needs a color, it receives it as a parameter with a sensible default — never hardcodes a color internally.

### Animation & Polish

- All animated values (alpha fades, slide-ins, pulsing glows, scale pops) use a single `Animator` or `lerp()` helper — NEVER update raw values frame-by-frame with `+= 5` literals.
  BAD:  `self.alpha += 5`
  GOOD: `self.alpha = lerp(self.alpha, self.target_alpha, ANIM_FADE_SPEED)`

- Easing is mandatory for UI transitions. Linear movement feels mechanical. Use ease-out for panels entering, ease-in for panels leaving.

- Selection highlight transitions use a lerp'd position, not a jump. The highlight bar slides to the new item, it does not teleport.

- Screen-enter animations (slide, fade) must complete within 200ms at 60 FPS (≤12 frames). Longer intros block the player.

- Glow and pulse effects MUST use `math.sin(pygame.time.get_ticks() * PULSE_FREQ)` normalized to [0, 1] — never a hand-rolled counter.

### Panel & Card Design

- Every panel has exactly 4 visual layers in this order (bottom to top):
  1. Background fill (`CLR_PANEL_BG`)
  2. Border (`CLR_PANEL_BORDER`, 1–2px)
  3. Accent bar or header band (semantic color, top edge only)
  4. Content (text, icons, bars)

- Selected / hovered panels add a 5th layer: inner glow rect drawn with alpha surface — `UI_ACCENT` at low opacity (30–60).

- Panels NEVER have drop shadows implemented as pixel offsets. If a shadow effect is needed, use a darker background rect offset by `(2, 2)` using `CLR_SHADOW`.

- Card corners: use `pygame.draw.rect(..., border_radius=Layout.radius)` consistently. `Layout.radius` is the single source of truth for corner rounding. Never pass a raw integer radius.

- Badges (`ui.draw_badge`) use a rounded-square style with dark transparent fill and colored border — matching the tab bar aesthetic. Never solid colored pills with black text.

### Color Usage — Strict Discipline

- NEVER create a new color for a one-off use. Either reuse an existing semantic constant or add a named constant to settings.py.

- NEVER use `(r, g, b, a)` alpha tuples directly in draw calls outside of Surface blit operations. Alpha compositing belongs in dedicated overlay surfaces.

- Color meanings are fixed and global — do not repurpose a semantic color for a different meaning in a specific screen:
  - CLR_SUCCESS = only for success/affordable/unlocked states
  - CLR_ERROR = only for failure/locked/unaffordable states
  - CLR_GOLD = only for currency and premium rewards
  - UI_ACCENT = only for active selection, tab highlight, focus ring

- When adding a new UI state that needs a color (e.g. "crafting in progress", "cooldown active"), define it in settings.py with a name that describes the MEANING, not the color:
  BAD:  `CLR_ORANGE2 = (255, 140, 0)`
  GOOD: `CLR_COOLDOWN = (255, 140, 0)`

### HUD Design

- HUD elements NEVER overlap gameplay area in a way that obscures enemy positions or projectiles. HUD lives at screen edges.

- All HUD bars (health, ammo, shield, ult charge) use the same `ui.draw_bar(surface, x, y, w, h, value, max_val, fill_color)` component — never custom-drawn inline.

- HUD numeric readouts (wave number, score, timer) use `FONT_TINY` minimum. Never render HUD text smaller than FONT_TINY(15).

- HUD icon + value pairs always show the icon to the LEFT of the value. Consistent iconography lets the player scan without reading.

- Status effects on the player (frozen, shielded, overdrive) must display as HUD badges, not just visual effects on the ship sprite. The player must be able to read their status without decoding particle effects.

### Accessibility Minimums

- Every interactive element (list rows, tabs, buttons) must have 3 distinct visual states: default, hover/selected, disabled. Two-state UI (on/off) is not enough.

- Color alone must NEVER be the only differentiator between states. Always pair color with at least one of: brightness change, border, icon, text label.

- Minimum touch/click target size for any interactive element: `Layout.min_target` (defined in settings.py, minimum 32px). Never render clickable areas smaller than this.

- Text and background must maintain a minimum perceived contrast. Use TEXT_BRIGHT on CLR_PANEL_BG or darker. Never use TEXT_HINT on CLR_PANEL_BG for primary content.

---

## Physics & Combat Feel — Hard Rules

### Collision System
- All entity collisions use elastic impulse formula: `j = -(1+e) * relVel.dot(normal) / (1/m1 + 1/m2)`. NEVER use simple velocity swaps or position teleports.
- ALWAYS check the separating-velocity guard (`if relVel.dot(normal) <= 0: skip impulse`) before applying collision impulse. Without this guard, overlapping entities oscillate and stick together.
- Collision separation (pushing overlapping entities apart) MUST always run regardless of the impulse guard. Separation fixes overlap; impulse changes velocity. They are independent.
- Mass values are defined in settings.py (`PLAYER_MASS`, `ASTEROID_MASS_*`, `ENEMY_MASS`, `BULLET_MASS`). NEVER hardcode mass as a literal in collision code.
- Bullet-to-asteroid momentum transfer is capped at 0.4 velocity per hit. Without this cap, rapid-fire weapons launch asteroids like balloons.
- Explosion push on asteroids is capped at 1.5 velocity. Enemies have no cap.

### Weapon Recoil
- Recoil values live in `WEAPON_RECOIL` dict (settings.py), keyed by weapon ID. NEVER put recoil values inside the `WEAPONS` dict.
- Recoil applies TWO effects: (1) velocity kick `player_vel -= dir * recoil`, (2) visual offset `recoil_offset = -dir * min(4, recoil * 2)`.
- Visual offset decays at 0.6x per frame and zeroes out below 0.1 length. NEVER let recoil_offset accumulate without decay.
- Recoil offset is applied ONLY to the ship draw position, not to the actual `player_pos`. Gameplay collision uses real position; rendering uses offset position.
- Light weapons (Pulse Blaster, Twin Needles, Venom Spike) have 0 recoil. Only heavy weapons (Railgun, Nuke, Heavy Cannon, Siege Mortar, etc.) have recoil. Adding recoil to a fast-firing light weapon makes the ship uncontrollable.

### Floating Damage Numbers
- Damage text uses 3 font tiers based on `_dmg` value stored in the floating text dict. NEVER use keyword matching alone to determine font size — always prefer the numeric `_dmg` field.
- Tier thresholds: small (< 5), medium (5-14), large (15+). These thresholds must NOT be changed without rebalancing all weapon damage values.
- Scale-pop animation for large hits uses `pygame.transform.scale` on the rendered text surface. NEVER create a new Surface for the pop — scale the existing render.
- Every `floating_texts.append()` call in `apply_damage_logic` that displays a damage number MUST include `"_dmg": final_dmg` in the dict. Missing this field causes the text to always render small.

### Screen Shake & Flash
- `shake_dir` is a directional bias vector set at the point of impact. It adds `shake_dir * screen_shake * 0.5` to the random shake offset. NEVER replace random shake with purely directional — the random component prevents repetitive-feeling impacts.
- `shake_dir` decays alongside `screen_shake`. When `screen_shake` reaches 0, `shake_dir` is irrelevant. Do NOT add a separate decay timer for `shake_dir`.
- Micro-flash (`screen_flash = 2`) triggers on heavy hits (dmg >= 8) using the bullet's color. NEVER use white for all flashes — color-coded flashes let the player associate feedback with damage type.

### Particle System
- Particles are 4-element lists: `[pos_Vector2, vel_Vector2, life_int, color_tuple]`. NEVER add extra fields or use dicts for particles — the list format is optimized for the per-frame update loop.
- Collision spark particles spawn at the contact point between entities, NOT at either entity's center. The contact point is the midpoint along the collision normal.
- Bullet trail positions are stored in `b["trail"]` as a list of up to 5 `Vector2` copies. NEVER store references to the same Vector2 — always `pygame.Vector2(b["pos"])` to snapshot.

---

## Wave Environments — Hard Rules

- Environment selection happens at wave start (in the wave setup block). Boss waves (wave % 5 == 0) ALWAYS use `"normal"`. NEVER assign a special environment to a boss wave.
- `WAVE_ENVIRONMENTS` dict (settings.py) defines `ast_density` and `tint`. `WAVE_ENV_WEIGHTS` defines selection probability. To add a new environment, add entries to BOTH dicts.
- Asteroid density multiplier applies to both `ast_max` and `ast_chance`. It does NOT change `ast_interval` (spawn timer). Changing interval would affect spawn timing feel; density only affects quantity.
- Environment tint overlay reuses the existing `_fog_surf` surface. NEVER allocate a new Surface for the tint — `_fog_surf` is already WIDTH x HEIGHT with SRCALPHA.
- Solar flare pulse damages ALL entities (enemies, bosses, AND the player) for 1 HP every 300 frames. The player damage respects i-frames and shields. NEVER make solar flare damage bypass defensive mechanics.
- Environment name is announced in the wave intro banner alongside the wave modifier. If both a modifier AND a non-normal environment are active, both must be visible. NEVER hide one to show the other.
- `self.wave_env`, `self._env_ast_density`, and `self._env_tint` must be initialized in PlayingState.enter() with defaults ("normal", 1.0, None). NEVER leave them uninitialized — the first wave runs before any wave setup code.

---

## Boss Special Attacks — Hard Rules

- Boss specials are implemented in `Boss._boss_special()` (enemies.py), called from `update()` AFTER the main phase attacks and BEFORE summoning. NEVER mix special attack code into the main phase if/elif chain.
- Each boss name gets its own branch in `_boss_special`. NEVER add a generic "all bosses" special — the entire point is that each boss feels unique.
- Boss specials activate at phase 2+ (below 60% HP). Phase 1 uses only the shared aimed shots. This gives the player time to learn the base pattern before the boss reveals its identity.
- Ironclad's charge attack stores `_charge_target` and `_charge_timer` as temporary instance attributes (created with `hasattr` guard, deleted with `del` after use). NEVER pre-initialize these in `__init__` — they only exist during the charge.
- Hive Mind regen (1% max HP per 60 frames in phase 3+) is intentionally slow. It pressures sustained DPS without being unkillable. NEVER increase regen rate above 2% per 60 frames.
- Overlord's armor cycling rate changes in `_boss_special` (180 frames in phase 2+). The base Overlord armor cycling in the main `update()` method still runs — the special provides a FASTER override. Both can coexist because they write to `self.armor`.
- Boss special bullets use the same dict format as regular enemy bullets: `{"pos", "dir", "spd"}`. Optional keys like `"life"` and `"color"` are allowed. NEVER add boss-specific keys that the bullet update loop doesn't handle.

---

## Enemy AI — Hard Rules

### Flanking
- `_flank_side` is assigned randomly (-1 or 1) at Enemy creation. It determines which side of the player strafe enemies prefer during approach. NEVER reassign `_flank_side` during gameplay — the consistency creates recognizable flanking patterns.
- Flanking modifies ONLY the approach phase of strafe behavior. The strafe and retreat phases still use `self.flight_dir`. Flanking and flight direction are independent concepts.

### Low-HP Retreat
- Retreat triggers when HP drops below 25% for strafe, orbit, and snipe behaviors. It lasts 120 frames (2 seconds). NEVER make rush, swarm, bomb, or tank enemies retreat — their identity depends on aggressive engagement.
- During retreat, `max_speed` is set to 1.5x the type's base speed. After retreat ends, the enemy re-engages normally. NEVER permanently modify speed — read from `ENEMY_TYPES[self.type]["speed"]` each time.
- Retreat direction is away from player with a flank-side offset. NEVER make retreat purely backward — the offset prevents enemies from retreating into each other.

### Swarm Pack Coordination
- Swarm speed bonus (+20%) activates when 2+ swarm allies are within 100px. The check runs every frame in the update loop. NEVER cache the count across frames — swarm members die frequently and the count must be current.
- The speed bonus is multiplicative on the type's base speed, NOT on the current `max_speed`. This prevents compounding speed boosts from other modifiers.

### Formation Spawning
- Formation type is chosen per squad spawn (not per wave). V-formation requires 3+ units, line requires 2+. Scattered is the fallback.
- V-formation positions: center unit at `base_x`, wings at `base_x +/- i*50`, deeper y for outer wings (`-10 - abs(offset) * 25`). Line positions: evenly spaced at 60px intervals, same y depth.
- NEVER force formation-spawned enemies to maintain formation after spawn. They use individual AI immediately. Formations are a spawn pattern, not a movement constraint.

---

## Run Modifiers — Hard Rules

- Run modifiers are stored in `save_data["active_run_modifiers"]` as a list of string keys. Maximum 2 active. The list persists across game restarts until the player changes it.
- Modifier definitions live in `RUN_MODIFIERS` dict (settings.py). Each has `unlock_wave` — the `run_history.best_wave` needed to unlock it. NEVER change unlock thresholds without considering progression pacing.
- `_run_mod_dmg` is a single pre-computed multiplier applied in `fire_weapon()`. It combines ALL active modifier damage multipliers. NEVER apply each modifier's dmg_mult separately in the fire loop — pre-compute once in enter().
- Berserker stacks (`_run_mod_berserker_stacks`) increment on every enemy kill and reset to 0 when `damage_player()` deals actual HP damage. Shield absorbs, hardlight blocks, and damage reduction procs do NOT reset stacks — only real health loss does.
- Berserker damage formula: `1.0 + stacks * 0.01`. At 50 kills without being hit, that's +50% damage. The 1% per kill is intentionally small — high stacks require skill and the reset on hit is punishing. NEVER increase the per-kill bonus above 2%.
- Modifier HUD badges render below research badges in the left panel, using `CLR.ORANGE` with dark background. Berserker badge dynamically shows stack count (e.g. "BERSERKER x15"). NEVER hide active modifier badges — the player must always see what modifiers are affecting their run.
- The [M] key in MainMenuState cycles through available modifiers. It adds the next unlocked-but-not-active modifier, or clears all if all available are active. NEVER allow modifier selection during gameplay — modifiers are a pre-run commitment.
- `magnet_mult` and `crit_mult` from modifiers are applied at the point of use (magnet_range calculation and crit_chance calculation respectively), NOT pre-computed in enter(). This ensures they stack correctly with equipment and research bonuses that also modify these values at runtime.
