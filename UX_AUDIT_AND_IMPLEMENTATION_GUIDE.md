# UX Audit & Production-Ready Implementation Guide

## Game UI System — Terminal Sci-Fi Aesthetic

**Screens Audited:** Synergy Lab, Chassis Garage, Co-Pilot Recruitment
**Severity Scale:** 🔴 Critical (blocks usability) | 🟡 Major (degrades experience) | 🟢 Minor (polish)

---

## PART 1: CRITICAL UX PROBLEMS

### 1.1 Information Architecture Failures

#### 🔴 Truncated Descriptions Everywhere
**Problem:** Nearly every item description is cut off with `...` — "Illegal overclocking firmware that pushes weapon cyclers past s...", "Fragmentation payload for kinetic rounds. Bullets shatter on im...", "Ghost-class interceptor stripped to bare metal. Blazin...". The player cannot make informed decisions without reading the full text.

**Fix:**
- The left-panel list items must show a **2-line description minimum** with proper text wrapping, not single-line truncation.
- Increase row height from ~40px to ~56-64px to accommodate two wrapped lines.
- Use CSS `line-clamp: 2` with `-webkit-box` display for graceful multi-line truncation only when truly necessary.
- The detail panel on the right already shows full text — but players shouldn't NEED to navigate to every single item just to read what it does.

```
BEFORE (broken):
┌─────────────────────────────────────────────────┐
│ KINETIC Splitter                        CRAFTED │
│ Fragmentation payload for kinetic rounds. Bu... │
└─────────────────────────────────────────────────┘

AFTER (fixed):
┌─────────────────────────────────────────────────┐
│ KINETIC  Splitter                       CRAFTED │
│ Fragmentation payload for kinetic rounds.       │
│ Bullets shatter on impact into sub-munitions.   │
│ KTN                                     300S 2C │
└─────────────────────────────────────────────────┘
```

#### 🔴 No Visual Differentiation Between States
**Problem:** "LOCKED", "CRAFTED", "ACTIVE", level indicators, and costs all compete for the same visual space in the right column with no consistent pattern. On the Synergy Lab, some items show "CRAFTED", some show cost "300S 2C", some show nothing. There is no scan-path logic — the eye doesn't know where to look.

**Fix:**
- Establish a **strict visual hierarchy** for item status badges:
  - **Top-right corner:** Status badge (LOCKED / CRAFTED / RESEARCHED / ACTIVE) — use colored pill badges with consistent sizing
  - **Bottom-right of row:** Cost display (e.g., "300S 2C") — always present, grayed out if already owned
  - **Left edge:** Type tag (KINETIC, ENERGY, EXPLOSIVE, ELEMENTAL, PASSIVE) — keep as colored label
- Status badges should use these exact colors:
  - `LOCKED` → `#FF4444` background, white text
  - `CRAFTED` / `RESEARCHED` → `#44FF44` background, black text
  - `ACTIVE` → `#00CCFF` background, black text
  - `AVAILABLE` → `#888888` border, no fill

#### 🔴 Stat Bars Without Values (Chassis Garage)
**Problem:** HP, Speed, and Dash bars show colored bars with "0" values. The bars appear full (green, blue, yellow) but the number says 0. This is deeply confusing — are the bars relative? Absolute? Is 0 the actual value or a placeholder? This breaks trust in the entire stat system.

**Fix:**
- Show **actual numeric values** next to the stat name: `HP: 450 / 600`
- Stat bars must be **proportional to the value** — a bar at 0 should be empty, a bar at max should be full
- Add a subtle max-value ghost bar behind the fill bar so players understand the scale
- Add **comparison indicators** when browsing: show +/- delta vs currently equipped chassis

```
STATS
─────────────────────────────────────
HP:    ████████████░░░░  450 / 600
Speed: ██████████████░░  700 / 800
Dash:  ██████░░░░░░░░░░  300 / 800

vs. Current (Ninja):
HP:    +200  Speed: -150  Dash: -100
```

#### 🟡 Co-Pilot "None" Selection is Confusing
**Problem:** "None" is listed as a selectable co-pilot with flavor text "The void answers to no one. Fly solo, trust your instincts." and shows "OWNED" status. The detail panel says "No Ability" and "SOLO MODE". This makes "no co-pilot" look like an intentional choice on par with actual co-pilots, which buries the real options.

**Fix:**
- Move "None / Solo Mode" to a **toggle or separate UI element** above the list — a simple switch: `[SOLO] ←→ [CO-PILOT]`
- When in co-pilot mode, show only actual co-pilots in the list
- When "Solo" is selected, collapse or gray out the co-pilot list and show a brief "Flying solo — no co-pilot bonuses active" message

---

### 1.2 Navigation & Interaction Problems

#### 🔴 No Keyboard Shortcut Visibility for Actions
**Problem:** The bottom bar shows `[UP/DOWN] Navigate [ENTER] Research [ESC] Back` but these are buried. On Chassis Garage, it shows `[UP/DOWN] Navigate [ENTER] Select [U] Upgrade [L/R] Tab [ESC] Back`. These action bars are inconsistent in format and easy to miss.

**Fix:**
- Create a **persistent action bar component** with consistent layout:
  - Left section: Navigation keys (always same position)
  - Center section: Primary action (ENTER — highlighted/accented)
  - Right section: Secondary actions + Back
- Use a subtle background color (`rgba(0, 255, 255, 0.05)`) to visually separate from content
- **Highlight the primary action** (ENTER) with the accent color
- Keep maximum 5 actions visible; overflow into a `[?] Help` tooltip

```
┌─────────────────────────────────────────────────────────────────┐
│  ↑↓ Navigate    │  ⏎ RESEARCH  │  U Upgrade  L/R Tab  ESC Back │
│  (always here)  │  (primary)   │  (secondary actions)          │
└─────────────────────────────────────────────────────────────────┘
```

#### 🟡 Tab Navigation (Chassis Garage) is Unclear
**Problem:** The top tabs `CHASSIS | MODS | DEVICES` with `[L/R]` are barely visible. The currently selected tab ("CHASSIS") has a slightly different background but it's hard to distinguish. The `Owned:` label bleeds into the tab area.

**Fix:**
- Active tab: bright accent border-bottom (`#00FFCC`), full opacity text
- Inactive tabs: 40% opacity text, no border
- Add a clear visual separator line between tabs and content
- Move `Owned:` / `Credits:` to a fixed header row ABOVE the tabs

#### 🟡 Scrollbar / List Position Indicator is Cryptic
**Problem:** Synergy Lab shows `1-10 of 15` in tiny text crammed between item names and costs. This is nearly invisible and the format is non-standard for a terminal UI.

**Fix:**
- Move the scroll indicator to a **dedicated position** — either:
  - A thin scrollbar track on the right edge of the list panel (terminal-style: use `█` and `░` characters)
  - Or a footer below the list: `── 10/15 ──`
- Use the accent color for the scroll thumb position

---

### 1.3 Visual Design & Readability

#### 🔴 Color-Coded Type Tags Are Inconsistent and Hard to Parse
**Problem:** Type labels (KINETIC, ENERGY, EXPLOSIVE, ELEMENTAL, PASSIVE, ALL) use different background colors but the tags themselves are tiny, inconsistently sized, and some use abbreviations below (KTN, ENR, EXP, ELE, PSV, ALL) that are barely readable.

**Fix:**
- Standardize ALL type tags to the same dimensions: **min-width 80px, height 20px, centered text**
- Use a consistent color system with enough contrast:

| Type       | Background | Text    | Abbrev |
|-----------|-----------|---------|--------|
| KINETIC   | `#FF6B35` | `#000`  | KIN    |
| ENERGY    | `#00BFFF` | `#000`  | ENR    |
| EXPLOSIVE | `#FF2D2D` | `#FFF`  | EXP    |
| ELEMENTAL | `#FFD700` | `#000`  | ELE    |
| PASSIVE   | `#888888` | `#FFF`  | PSV    |
| ALL       | `#FFFFFF` | `#000`  | ALL    |
| DPS       | `#FF4444` | `#FFF`  | DPS    |
| SUPPORT   | `#44FF44` | `#000`  | SUP    |
| DEFENSE   | `#4488FF` | `#FFF`  | DEF    |
| HUNTER    | `#FF8800` | `#000`  | HNT    |
| NONE      | `#333333` | `#888`  | ---    |

- Remove the small abbreviation badges below descriptions — they're redundant when the type tag is already on the row
- OR if the abbreviation serves as a "type icon", make it **larger and placed left of the item name** as the primary identifier

#### 🟡 Cyan-on-Dark Readability Issues
**Problem:** The primary text color appears to be a light cyan/white on dark navy. While this works for the terminal aesthetic, secondary information (descriptions, flavor text) uses a dimmer shade that becomes hard to read, especially on the truncated descriptions.

**Fix:**
- Primary text (names, headings): `#E0E0E0` (high contrast)
- Secondary text (descriptions): `#A0B0B8` (medium contrast — NOT lower than this)
- Tertiary text (metadata, costs when locked): `#607080`
- Accent text (values, active items): `#00FFCC`
- Warning/cost text: `#FFD700`
- Error/locked text: `#FF4444`
- WCAG AA minimum: 4.5:1 contrast ratio against the background (`~#0A1628`)

#### 🟡 Detail Panel Right-Side Layout is Wasteful
**Problem:** The right detail panel on all screens uses a single-column centered layout that wastes horizontal space. "EFFECT", "AFFECTS", "RESEARCH COST" are stacked with excessive vertical gaps between sparse content, while "ACTIVE LOADOUT" at the bottom shows two empty slots with no visual affordance.

**Fix:**
- Use a **structured card layout** for the detail panel:

```
┌─ THERMITE ──────────────────────────────────────┐
│ LOCKED  ELEMENTAL                               │
│                                                  │
│ EFFECT                                          │
│ Incendiary coating for elemental projectiles.   │
│ Hits apply searing burn damage over time.       │
│                                                  │
│ AFFECTS          │ RESEARCH COST                 │
│ ELEMENTAL wpns   │ 300 Scrap  2 Cores           │
│ On-hit trigger   │                               │
│                                                  │
│ ═══════════════════════════════════════════════  │
│                                                  │
│ SYNERGY PREVIEW (show what this pairs with)     │
│ → Pairs with: Chain Lightning, Shrapnel         │
│ → Conflict: None                                │
│                                                  │
│ ┌──────────────────────────────────────────┐    │
│ │          [ENTER] RESEARCH                │    │
│ └──────────────────────────────────────────┘    │
│                                                  │
│ ACTIVE LOADOUT                                  │
│ Slot 1: [ ─── empty ─── ]  ← drag or press 1  │
│ Slot 2: [ ─── empty ─── ]  ← drag or press 2  │
└─────────────────────────────────────────────────┘
```

- Add a **synergy preview** showing what the selected mod pairs with — this is a "Synergy Lab" after all
- The empty loadout slots should have a pulsing border or subtle animation to indicate they're interactive
- The "[ENTER] RESEARCH" button should have a hover/focus state (brighter green glow)

---

## PART 2: COMPONENT SPECIFICATIONS

### 2.1 Master Layout Grid

All screens share a **two-panel layout**: list (left) + detail (right). Standardize this.

```
IMPLEMENTATION:

┌── Header Bar (fixed, 48px) ─────────────────────────────────┐
│ > Screen Title    │ Currency/Resources          │ Meta Info  │
├── Content Area ─────────────────────────────────────────────┤
│                   │                                          │
│   LIST PANEL      │       DETAIL PANEL                      │
│   width: 40%      │       width: 60%                        │
│   min: 400px      │       min: 500px                        │
│                   │                                          │
│   - Scrollable    │       - Fixed (no scroll)               │
│   - Keyboard nav  │       - Updates on selection            │
│                   │                                          │
├── Action Bar (fixed, 40px) ─────────────────────────────────┤
│  ↑↓ Navigate  │  ⏎ PRIMARY ACTION  │  Secondary  ESC Back  │
└─────────────────────────────────────────────────────────────┘
```

**CSS Variables (define once, use everywhere):**

```css
:root {
  /* Background layers */
  --bg-deep:        #060E1A;
  --bg-panel:       #0A1628;
  --bg-card:        #0F1F35;
  --bg-hover:       #142842;
  --bg-selected:    #1A3355;

  /* Borders */
  --border-subtle:  #1A3050;
  --border-default: #234060;
  --border-accent:  #00FFCC;
  --border-warning: #FFD700;
  --border-danger:  #FF4444;

  /* Text */
  --text-primary:   #E0E8F0;
  --text-secondary: #8FA8B8;
  --text-tertiary:  #506878;
  --text-accent:    #00FFCC;
  --text-warning:   #FFD700;
  --text-danger:    #FF4444;
  --text-success:   #44FF88;

  /* Type colors */
  --type-kinetic:   #FF6B35;
  --type-energy:    #00BFFF;
  --type-explosive: #FF2D2D;
  --type-elemental: #FFD700;
  --type-passive:   #7088A0;
  --type-all:       #FFFFFF;
  --type-dps:       #FF4444;
  --type-support:   #44FF44;
  --type-defense:   #4488FF;
  --type-hunter:    #FF8800;

  /* Typography */
  --font-mono:      'JetBrains Mono', 'Fira Code', 'Cascadia Code', monospace;
  --font-display:   'Orbitron', 'Rajdhani', var(--font-mono);
  --font-size-xs:   11px;
  --font-size-sm:   13px;
  --font-size-md:   15px;
  --font-size-lg:   20px;
  --font-size-xl:   28px;

  /* Spacing */
  --space-xs:  4px;
  --space-sm:  8px;
  --space-md:  16px;
  --space-lg:  24px;
  --space-xl:  32px;

  /* Effects */
  --glow-accent:    0 0 10px rgba(0, 255, 204, 0.3);
  --glow-danger:    0 0 10px rgba(255, 68, 68, 0.3);
  --glow-warning:   0 0 10px rgba(255, 215, 0, 0.2);
  --scanline:       repeating-linear-gradient(
                      0deg,
                      transparent,
                      transparent 2px,
                      rgba(0, 0, 0, 0.03) 2px,
                      rgba(0, 0, 0, 0.03) 4px
                    );
}
```

### 2.2 List Item Component

Every list row across all screens (mods, chassis, co-pilots) must follow this structure:

```
┌─[TypeTag]─ Name ──────────────────── [StatusBadge] ─┐
│            Description line 1 that wraps properly    │
│            and goes to line 2 if needed.             │
│            [MetaInfo: cost, level, etc.]             │
└──────────────────────────────────────────────────────┘

STATES:
- Default:    bg-panel, border-subtle
- Hover:      bg-hover, border-default
- Selected:   bg-selected, border-accent (left: 3px solid accent)
- Locked:     opacity 0.6, border-danger dashed
- Active:     border-accent solid, subtle glow
```

**Implementation Rules:**
- Row min-height: `72px` (accommodates 2-line descriptions)
- Padding: `12px 16px`
- Type tag: inline-block, left-aligned, `font-size: 11px`, `font-weight: 700`, `letter-spacing: 0.5px`, `padding: 2px 8px`, `border-radius: 2px`
- Name: `font-size: 15px`, `font-weight: 600`, `font-family: var(--font-display)`
- Description: `font-size: 13px`, `color: var(--text-secondary)`, `line-height: 1.4`, `max-lines: 2`
- Status badge: absolute positioned top-right, `font-size: 11px`, `padding: 2px 10px`
- Cost/meta: absolute positioned bottom-right, `font-size: 12px`, `color: var(--text-warning)`
- Selected indicator: `3px solid var(--border-accent)` on left edge, with subtle `box-shadow: var(--glow-accent)`
- Transition: `background 150ms ease, border-color 150ms ease`
- Locked items: apply `filter: saturate(0.4)` and `opacity: 0.65`

### 2.3 Detail Panel Component

```
STRUCTURE:
─────────────────────────────────
[Name]                    large, font-display
[StatusBadge] [TypeTag]   inline, below name

── SECTION: Primary Info ──────
[Effect/Description]      full text, text-secondary
                          line-height: 1.6

── SECTION: Metadata Grid ─────
Left Column    │ Right Column
Affects:       │ Cost:
[value]        │ [value]

── SECTION: Synergy/Stats ─────
(Screen-specific content)

── SECTION: Action ────────────
[Primary Action Button]   full-width, accent color

── SECTION: Equipped/Loadout ──
[Slot indicators]
```

**Implementation Rules:**
- Panel padding: `24px`
- Section spacing: `20px` between sections
- Section headers: `font-size: 11px`, `letter-spacing: 2px`, `text-transform: uppercase`, `color: var(--text-tertiary)`, bottom border `1px solid var(--border-subtle)`
- Primary action button: `height: 44px`, `background: linear-gradient(135deg, #00CC99, #00FFCC)`, `color: #000`, `font-weight: 700`, `font-size: 14px`, `letter-spacing: 1px`
- Button disabled state: `background: var(--bg-card)`, `color: var(--text-tertiary)`, `border: 1px solid var(--border-subtle)`
- Button hover: increase glow intensity, slight scale `transform: scale(1.01)`
- "INSUFFICIENT" state (from Co-Pilot screen): `background: rgba(255, 68, 68, 0.15)`, `color: var(--text-danger)`, `border: 1px solid var(--border-danger)`

### 2.4 Stat Bar Component (Chassis Garage)

```
STRUCTURE:
Label    Value / Max    [======████████░░░░░░░░░░░]    Delta

EXAMPLE:
HP       450 / 600     [══════████████████░░░░░░░]    +200 ↑
Speed    700 / 800     [════════████████████████░░]    -150 ↓
Dash     300 / 800     [══████████░░░░░░░░░░░░░░░]    -100 ↓
```

**Implementation Rules:**
- Bar container: `height: 16px`, `border-radius: 2px`, `background: var(--bg-deep)`
- Bar fill: `border-radius: 2px`, `transition: width 300ms ease-out`
- Bar colors per stat: HP → `#44FF88`, Speed → `#00BFFF`, Dash → `#FFD700`
- Ghost bar (max potential): same color at `opacity: 0.15`
- Comparison delta: green text with `↑` for positive, red text with `↓` for negative, positioned right of bar
- Numeric value: `font-family: var(--font-mono)`, `font-size: 13px`, `color: var(--text-primary)`
- Label: `width: 60px`, `font-size: 13px`, `color: var(--text-secondary)`
- Include a tooltip on hover showing: base value, modifiers, final value

### 2.5 Action Bar Component

```
STRUCTURE:
┌─────────────────────────────────────────────────────────────┐
│  ↑↓ Navigate  │  ⏎ [PRIMARY]  │  [Key] Action  │  ESC Back │
└─────────────────────────────────────────────────────────────┘
```

**Implementation Rules:**
- Height: `40px`, fixed to bottom
- Background: `var(--bg-deep)` with `border-top: 1px solid var(--border-subtle)`
- Layout: `display: flex`, `justify-content: center`, `align-items: center`, `gap: 32px`
- Key indicators: `display: inline-block`, `padding: 1px 6px`, `border: 1px solid var(--border-default)`, `border-radius: 3px`, `font-size: 11px`, `font-family: var(--font-mono)`, `color: var(--text-accent)`
- Action labels: `font-size: 13px`, `color: var(--text-secondary)`
- Primary action: key badge uses `border-color: var(--border-accent)`, label uses `color: var(--text-accent)`, `font-weight: 600`
- Separator: `1px solid var(--border-subtle)`, `height: 20px`

### 2.6 Header Bar Component

```
STRUCTURE:
┌────────────────────────────────────────────────────────────┐
│ > SCREEN TITLE     │ 💰 39,528 Scrap  ◆ 441 Cores        │
│                    │ Researched: 1/15   Equipped: 0/2     │
└────────────────────────────────────────────────────────────┘
```

**Implementation Rules:**
- Height: `56px`
- Screen title: `font-family: var(--font-display)`, `font-size: 22px`, `font-weight: 700`, `color: var(--text-accent)`
- The `>` cursor: `color: var(--text-accent)`, blinking animation `opacity 1s ease-in-out infinite`
- Resource displays: `font-family: var(--font-mono)`, `font-size: 14px`
- Resource values: `color: var(--text-warning)` for currencies, `color: var(--text-primary)` for counts
- Layout: `display: flex`, `justify-content: space-between`
- Progress indicators (Researched, Equipped): show as mini progress bars or `X/Y` with subtle fill indicator

---

## PART 3: SCREEN-SPECIFIC FIXES

### 3.1 Synergy Lab — Complete Redesign Spec

**Current Problems Summary:**
1. Descriptions truncated to one unreadable line
2. No synergy information shown (ironic for a "Synergy Lab")
3. Type abbreviation badges below descriptions are redundant noise
4. ACTIVE LOADOUT slots have zero visual affordance
5. No filtering or sorting capability for 15+ items
6. "Researched: 1/15" gives no sense of progression

**Required Changes:**

**A) Add Filter Tabs or Toggle Row Above the List:**
```
[ALL] [KINETIC] [ENERGY] [EXPLOSIVE] [ELEMENTAL] [PASSIVE]
```
- Each tab shows count: `KINETIC (3)`
- Active tab: accent underline
- Allows quick filtering in a 15-item list

**B) Show Synergy Connections in Detail Panel:**
- When an item is selected, show which OTHER researched items it synergizes with
- Use a simple `SYNERGIES` section:
  ```
  SYNERGIES
  ✦ Overclock — Fire rate boost applies to this weapon type
  ✦ Splitter  — Kinetic fragmentation + elemental burn = AoE combo
  ```
- If no synergies, show: `No known synergies with current research`

**C) Active Loadout Slots Must Show:**
- Slot number label
- If empty: pulsing dashed border, "Press [1] or [2] to equip" hint
- If filled: item name, type tag, and a [X] to unequip
- Show a "0/2 Equipped" counter that updates

**D) Research Progress:**
- Replace `Researched: 1/15` with a visual progress bar in the header
- Show which tier of research is unlocked (if tiered)

### 3.2 Chassis Garage — Complete Redesign Spec

**Current Problems Summary:**
1. Stat bars show "0" with full colored bars — broken/misleading
2. Level display is scattered (some in list, some at bottom)
3. "EQUIPMENT SLOTS" section is just text with no visual structure
4. Upgrade path (Level 1-5) at bottom is barely interactive
5. No comparison between current chassis and browsed chassis
6. Tab navigation between CHASSIS/MODS/DEVICES is too subtle

**Required Changes:**

**A) Fix Stat Bars (CRITICAL — see component spec §2.4):**
- Show actual values with proportional fill
- Add comparison deltas vs. active chassis
- Color-code deltas (green = better, red = worse)

**B) Equipment Slots as Visual Grid:**
```
EQUIPMENT SLOTS
┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐
│ Weapon 1│ │ Weapon 2│ │  Mod 1  │ │  Mod 2  │
│ [empty] │ │ [empty] │ │ [empty] │ │ [empty] │
└─────────┘ └─────────┘ └─────────┘ └─────────┘
                    ┌─────────┐
                    │Copilot 1│
                    │ [empty] │
                    └─────────┘
```
- Show as a grid of cards, not as a line of text "Weapons:2 Mods:2 Devices:0 Copilots:1"
- Each slot shows type icon, name if filled, "empty" if not
- Locked slots (Devices: 0) should be grayed out with a lock icon

**C) Level/Upgrade Path:**
- Show upgrade path as a **horizontal stepper** with clear progression:
```
◉ Lv.1 ──── ○ Lv.2 ──── ○ Lv.3 ──── ○ Lv.4 ──── ○ Lv.5
 CURRENT     500cr       1200cr       2500cr       5000cr
```
- Current level: filled circle with glow
- Next available: outlined circle with cost
- Future locked: dimmed circle
- Show what unlocks at next level (e.g., "+1 Weapon Slot", "+50 HP")

**D) Chassis List Improvements:**
- Show a **mini stat comparison preview** in each list row (3 tiny colored bars) so the player can scan without clicking each one
- Active chassis: persistent green left border + "ACTIVE" badge
- Level shown as dots: `●●●○○` = Level 3/5

**E) ULT Ability Display:**
- "Chronos Sphere" is shown as plain text — it should be a **featured card** with:
  - Ability name in accent color
  - Brief description of what it does
  - Cooldown/cost if applicable

### 3.3 Co-Pilot Recruitment — Complete Redesign Spec

**Current Problems Summary:**
1. "None" as a co-pilot clutters the list
2. Ability descriptions are truncated in the list
3. Co-pilot icons/avatars are tiny and hard to see
4. "INSUFFICIENT" button gives no information about WHAT is insufficient
5. No ability comparison between co-pilots
6. CREW section at bottom shows only a red bar with "S1: Vex"

**Required Changes:**

**A) Remove "None" from List (see §1.1 fix above):**
- Add a `[SOLO MODE]` toggle in the header instead
- List starts with actual co-pilots only

**B) Ability Preview in List Rows:**
- Each co-pilot row should show:
  - Name + Type tag (DPS/SUPPORT/DEFENSE/HUNTER)
  - One-line ability summary
  - Ability name in accent color below description
  - Cost (if not owned)
  - Small avatar/icon (at least 40x40px)

**C) Fix "INSUFFICIENT" State:**
```
BEFORE:  [        INSUFFICIENT        ]

AFTER:   [  RECRUIT — 500 Scrap, 3 Neutroni  ]
         You have: 500 Scrap ✓, 1 Neutroni ✗ (need 2 more)
```
- Show the full cost
- Highlight which resource is missing in red
- Show player's current resources vs. required

**D) Crew Display at Bottom:**
- Show crew slots as cards (same as equipment slot pattern):
```
CREW
┌──────────────────┐  ┌──────────────────┐
│ S1: Vex          │  │ S2: [locked]     │
│ DPS — Lightning  │  │ Unlock at Lv.3   │
│ Strike           │  │                  │
└──────────────────┘  └──────────────────┘
```

**E) Ability Comparison:**
- When browsing a co-pilot, show a comparison vs. currently equipped:
```
CURRENT: Vex (DPS)           vs.  SELECTED: Mira (SUPPORT)
Lightning Strike                  Healing Aura
Auto-target highest HP            Doubles scrap drops
+DPS focus                        +Survivability
```

---

## PART 4: ANIMATION & POLISH SPECIFICATIONS

### 4.1 Transitions

| Element              | Property     | Duration | Easing              |
|---------------------|-------------|----------|---------------------|
| List item hover     | background  | 150ms    | ease                |
| List item select    | border, bg  | 200ms    | ease-out            |
| Detail panel swap   | opacity     | 150ms    | ease-in-out (crossfade) |
| Stat bar fill       | width       | 300ms    | ease-out            |
| Button hover        | box-shadow  | 200ms    | ease                |
| Panel slide-in      | transform   | 250ms    | cubic-bezier(0.4,0,0.2,1) |
| Badge pulse (empty) | border-color| 2000ms   | ease-in-out (loop)  |

### 4.2 Ambient Effects (Terminal Aesthetic)

- **Scanline overlay**: CSS pseudo-element with `var(--scanline)` gradient, `pointer-events: none`, `opacity: 0.4`
- **CRT vignette**: `box-shadow: inset 0 0 100px rgba(0,0,0,0.5)` on the main container
- **Blinking cursor** on screen title `>`: `animation: blink 1s step-end infinite`
- **Subtle screen flicker**: occasional `opacity: 0.98` flash every 8-10 seconds (CSS keyframe, very subtle)
- **Glow on accent elements**: `text-shadow: 0 0 8px rgba(0, 255, 204, 0.5)` on active/accent text
- **Selection sound hint**: brief highlight flash on selection change (200ms accent border flash)
- Keep ALL ambient effects lightweight — they should enhance the terminal feel without distracting from gameplay decisions

### 4.3 Accessibility Requirements

- All interactive elements must have visible focus indicators (accent border)
- Minimum contrast ratio: 4.5:1 for text, 3:1 for UI elements
- Color is never the ONLY indicator of state — always pair with text/icon
- Keyboard navigation must work for ALL interactions (already partially there)
- Screen reader: add `aria-label` to status badges and type tags
- Reduced motion: wrap ambient animations in `@media (prefers-reduced-motion: reduce)` and disable

---

## PART 5: IMPLEMENTATION PRIORITY

### Phase 1 — Critical Fixes (do these FIRST)
1. Fix list item truncation → 2-line descriptions with proper wrapping
2. Fix stat bars → show real values with proportional fill
3. Fix status badge consistency → standardized pill badges
4. Fix "INSUFFICIENT" → show actual resource breakdown
5. Implement CSS variable system → consistent theming

### Phase 2 — Structural Improvements
6. Implement standard action bar component
7. Redesign detail panel layout (metadata grid, sections)
8. Add equipment slots as visual grid
9. Fix chassis level/upgrade path display
10. Add synergy connections to Synergy Lab detail panel

### Phase 3 — Polish & Enhancement
11. Add filter tabs to Synergy Lab
12. Add chassis stat comparison deltas
13. Add co-pilot ability comparison
14. Move "None" to solo mode toggle
15. Implement ambient terminal effects (scanlines, glow, blink)

### Phase 4 — Advanced
16. Add tooltip system for stat details
17. Implement scroll position indicators
18. Add progression visualization (research tree, upgrade path)
19. Sound design hooks (optional, mark with `// TODO: sound`)
20. Controller/gamepad input mapping (if applicable)

---

## APPENDIX: COMPONENT CHECKLIST

Before shipping any screen, verify:

- [ ] No text truncated to single line where 2+ lines are available
- [ ] All stat bars show numeric values AND proportional visual fill
- [ ] All status badges use consistent sizing, colors, and positioning
- [ ] All action buttons show clear enabled/disabled/insufficient states
- [ ] Resource costs show player's current amount vs. required
- [ ] Detail panel updates smoothly on selection change (no flash/jump)
- [ ] Keyboard navigation works for all interactions
- [ ] Color contrast meets 4.5:1 minimum
- [ ] All CSS uses variables from the design token system
- [ ] Ambient effects are gated behind `prefers-reduced-motion`
- [ ] Empty/locked slots have clear visual affordance
- [ ] Active/equipped items are immediately identifiable in lists
- [ ] Header shows all relevant resource counts
- [ ] Action bar is consistent across screens
- [ ] No orphaned abbreviations or cryptic codes without explanation
