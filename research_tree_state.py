"""
Unified Research Tree — consolidates Lab, Armory, Workshop into one screen.
Visual tech tree layout inspired by sv_research_screen.py from new UI.

Groups:  RESEARCH (lab items)  |  WEAPONS (armory)  |  CRAFTING (workshop)
Layout:  Left sidebar (groups + categories) | Center tree | Right detail
"""
import pygame
import math
from settings import *
from fonts import get_font
from research_lab import (RESEARCH_LAB, LAB_TAG_COLORS)
from research_effects import RESEARCH_EFFECTS, WEAPON_RESEARCH_GATES
from ui_theme import CLR, FONT as TF, Layout as TL, UI as TUI, draw_panel as t_draw_panel, draw_bar as t_draw_bar, draw_badge as t_draw_badge, draw_section_label as t_draw_section, lerp as t_lerp
from ui_components import draw_resource_bar as t_res_bar, draw_screen_header as t_header, draw_footer as t_footer, draw_list_item as t_list_item, draw_stat_row as t_stat_row

# Group definitions — 3 top-level tabs (RESEARCH removed, merged into WEAPONS/CHASSIS)
GROUPS = ["WEAPONS", "CHASSIS", "CRAFTING"]
GROUP_COLORS = {
    "WEAPONS": CLR.ORANGE,
    "CHASSIS": CLR.CYAN,
    "CRAFTING": CLR.PURPLE,
}

# Weapon tab categories (weapon-type research + weapon upgrades + combat research)
WEAPON_CATS = ["KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL", "COMBAT"]
WEAPON_TYPE_COLORS = {
    "KINETIC": KINETIC_COLOR, "ENERGY": ENERGY_COLOR,
    "EXPLOSIVE": EXPLOSIVE_COLOR, "ELEMENTAL": ELEMENTAL_COLOR,
    "COMBAT": (255, 120, 40),
}

# Chassis tab categories (ship component research)
CHASSIS_CATS = ["DEFENSE", "SURVIVAL", "MOBILITY", "DRONE", "ULTIMATE", "SUPPORT", "ECONOMY"]

# Craft categories (WEAPONS removed — weapon recipes moved to WEAPONS tab)
CRAFT_CATS = ["DEVICES", "BLUEPRINTS", "MASTERY"]
CRAFT_CAT_COLORS = {
    "DEVICES": (100, 220, 255),
    "BLUEPRINTS": (200, 180, 255),
    "MASTERY": (255, 200, 80),
}

# Unified gate labels used in both UNLOCKS and REQUIREMENTS sections
GATE_LABELS = {"lv2": "Lv2", "lv3": "Lv3", "lv4": "Lv4", "lv5": "Lv5", "lv6": "MK2 Evolution", "mastery": "Mastery"}

# Build reverse lookup: research_name -> list of (weapon_name, gate_type)
_GATE_REVERSE = {}
for _wid, _gates in WEAPON_RESEARCH_GATES.items():
    _wname = WEAPONS.get(_wid, {}).get("name", f"W{_wid}")
    for _gtype, _rname in _gates.items():
        if isinstance(_rname, dict):
            # L6 dict format: {"primary": "...", "cross": "..."}
            for _dk, _dv in _rname.items():
                if _dv:
                    _GATE_REVERSE.setdefault(_dv, []).append((_wname, _gtype))
        elif _rname:
            _GATE_REVERSE.setdefault(_rname, []).append((_wname, _gtype))

# Build reverse lookup: research_name -> list of shop item keys
_SHOP_GATE_REVERSE = {}
for _sk, _rname in SHOP_RESEARCH_GATES.items():
    _SHOP_GATE_REVERSE.setdefault(_rname, []).append(_sk)

# Readable effect label mapping
_EFFECT_LABELS = {
    "kinetic_dmg": "Kinetic DMG", "energy_dmg": "Energy DMG",
    "explosive_dmg": "Explosive DMG", "elemental_dmg": "Elemental DMG",
    "all_dmg": "All DMG", "fire_rate": "Fire Rate", "crit_chance": "Crit Chance",
    "crit_dmg": "Crit DMG", "max_health": "Max Health", "shield_duration": "Shield Duration",
    "damage_reduction": "Damage Reduction", "speed": "Movement Speed",
    "dash_cooldown": "Dash Cooldown", "pickup_range": "Pickup Range",
    "ult_charge": "Ultimate Charge", "ult_duration": "Ultimate Duration",
    "combo_decay": "Combo Duration", "scrap_mult": "Scrap Bonus",
    "credit_mult": "Credit Bonus", "ammo_bonus": "Bonus Ammo",
    "accuracy": "Accuracy", "bullet_velocity": "Bullet Speed",
    "kinetic_fire_rate": "Kinetic Fire Rate", "energy_fire_rate": "Energy Fire Rate",
    "explosive_fire_rate": "Explosive Fire Rate", "kinetic_velocity": "Kinetic Velocity",
    "energy_velocity": "Energy Velocity", "kinetic_accuracy": "Kinetic Accuracy",
    "energy_crit_chance": "Energy Crit Chance", "explosive_blast_radius": "Blast Radius",
}

def _effect_lines(name):
    """Return list of (label, value_str, color) for a research item's effects."""
    effects = RESEARCH_EFFECTS.get(name, {})
    lines = []
    for key, val in effects.items():
        if key == "weapon_perk":
            for pk, pv in val.items():
                label = pk.replace("_", " ").title()
                if isinstance(pv, bool):
                    lines.append((label, "Active", (100, 220, 255)))
                elif isinstance(pv, float):
                    lines.append((label, f"+{pv*100:.0f}%" if pv < 2 else f"x{pv:.1f}", (100, 220, 255)))
                else:
                    lines.append((label, f"+{pv}", (100, 220, 255)))
        elif key == "start_items":
            for item in val:
                lines.append(("Start Item", item.title(), (0, 255, 100)))
        elif key == "max_health_mult":
            lines.append(("Health Multiplier", f"x{val:.1f}", (0, 255, 100)))
        else:
            label = _EFFECT_LABELS.get(key, key.replace("_", " ").title())
            if isinstance(val, float):
                if val > 0:
                    lines.append((label, f"+{val*100:.0f}%", (0, 255, 100)))
                else:
                    lines.append((label, f"{val*100:.0f}%", (255, 80, 80)))
            else:
                lines.append((label, f"+{val}" if val > 0 else str(val), (0, 255, 100) if val > 0 else (255, 80, 80)))
    return lines

# Status colors
_STATUS_COLORS = {
    "done": CLR.GREEN,
    "available": CLR.BLUE,
    "locked": CLR.DIM,
    "owned": CLR.GREEN,
    "max": CLR.GOLD,
    "crafted": CLR.GOLD,
}


class ResearchTreeState:
    """Unified research screen replacing Lab + Armory + Workshop."""

    def __init__(self, app):
        self.app = app

    def enter(self, **kwargs):
        self.group = 0           # 0=WEAPONS, 1=CHASSIS, 2=CRAFTING
        self.cat_cursor = 0      # category within group
        self.node_cursor = 0     # node within category
        self.scroll = 0          # tree horizontal scroll
        self._max_scroll = 0     # upper bound for scroll (computed in draw)
        self.zone = 0            # 0=groups, 1=categories, 2=tree
        self.msg = ""
        self.msg_timer = 0
        self._group_rects = {}   # group_idx -> Rect
        self._cat_rects = {}     # cat_idx -> Rect
        self._node_rects = {}    # node_idx -> Rect
        self._action_rect = None # action button rect
        self._footer_rects = []
        # Recommendation system — cached, recomputed after each action
        self._recommendations = []
        self._rec_border_surf = pygame.Surface((204, 58), pygame.SRCALPHA)
        self._build_nodes()
        self._compute_recommendations()

    def exit(self):
        self.app.save_game()

    def _build_nodes(self):
        """Build node lists for current group + category."""
        g = GROUPS[self.group]
        if g == "WEAPONS":
            _w_cats = self._get_categories()
            cat = _w_cats[min(self.cat_cursor, len(_w_cats) - 1)]
            self.nodes = []
            sd = self.app.save_data
            researched = sd.get("researched_items", [])

            # 1) Research nodes (from RESEARCH_LAB where tag == cat, T1-T4 only)
            for name, data in sorted(RESEARCH_LAB.items(), key=lambda x: (x[1]["tier"], x[0])):
                if data["tag"] != cat:
                    continue
                if data["tier"] >= 5:
                    continue  # T5 mastery items shown in CRAFTING tab
                status = "done" if name in researched else "available"
                if data["prereq"] and data["prereq"] not in researched:
                    status = "locked"
                # Check chassis/weapon prereqs for redistributed mastery items
                _req_ch = data.get("prereq_chassis")
                if _req_ch and _req_ch not in sd.get("unlocked_chassis", []):
                    status = "locked"
                _req_wp = data.get("prereq_weapon")
                if _req_wp and _req_wp not in sd.get("unlocked_weapons", []):
                    status = "locked"
                self.nodes.append({
                    "name": name, "tier": data["tier"], "status": status,
                    "cost_label": f'{data["scrap"]}s {data["cores"]}c',
                    "desc": data["desc"], "prereq": data.get("prereq"),
                    "tag": data["tag"], "slot": data.get("slot", False),
                    "data": data, "group": "RESEARCH",
                })

            # 2) Weapon upgrade cards (only for KINETIC/ENERGY/EXPLOSIVE/ELEMENTAL cats)
            if cat in ("KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"):
                unlocked = sd.get("unlocked_weapons", [])
                levels = sd.get("weapon_levels", {})
                evolved = sd.get("evolved_weapons", [])
                for wid, wdata in sorted(WEAPONS.items(), key=lambda x: (x[1].get("tier", 1), x[1].get("cost", 0))):
                    if wid < 10:
                        continue  # skip chassis weapons
                    if wdata.get("type", "") != cat:
                        continue
                    is_owned = wid in unlocked
                    cur_lvl = levels.get(str(wid), 0)
                    is_evolved = wid in evolved
                    if is_evolved:
                        status = "max"
                    elif is_owned:
                        status = "owned"
                    else:
                        status = "locked"
                    cost_label = f'{wdata["cost"]}cr' if not is_owned else f'Lv{cur_lvl}/{WEAPON_MAX_LEVEL}'
                    self.nodes.append({
                        "name": wdata["name"], "tier": 6,  # virtual tier: after T5 mastery
                        "status": status, "cost_label": cost_label,
                        "desc": wdata.get("desc", ""), "prereq": None,
                        "tag": wdata.get("type", ""), "slot": False,
                        "data": wdata, "wid": wid, "group": "WEAPONS",
                        "level": cur_lvl, "evolved": is_evolved,
                    })

                # 3) Workshop weapon recipes (moved from CRAFTING)
                crafted = sd.get("crafted_items", [])
                inv = sd.get("celestial_inventory", {})
                for name, recipe in WORKSHOP_RECIPES.items():
                    if recipe.get("type") != "weapon":
                        continue
                    _unlock_wid = recipe.get("unlock_weapon")
                    if _unlock_wid:
                        _wtype = WEAPONS.get(_unlock_wid, {}).get("type", "")
                        if _wtype != cat:
                            continue
                    is_crafted = name in crafted
                    can_craft = all(inv.get(mat, 0) >= amt for mat, amt in recipe["mats"].items())
                    status = "crafted" if is_crafted else ("available" if can_craft else "locked")
                    mats_str = "  ".join(f'{amt} {mat}' for mat, amt in recipe["mats"].items())
                    self.nodes.append({
                        "name": name, "tier": 7,  # virtual tier: after weapons
                        "status": status, "cost_label": mats_str if not is_crafted else "DONE",
                        "desc": recipe.get("desc", ""), "prereq": None,
                        "tag": cat, "slot": False,
                        "data": recipe, "group": "CRAFTING",
                    })

        elif g == "CHASSIS":
            _c_cats = self._get_categories()
            cat = _c_cats[min(self.cat_cursor, len(_c_cats) - 1)]
            self.nodes = []
            sd = self.app.save_data
            researched = sd.get("researched_items", [])

            # Research nodes for chassis categories (T1-T4 only)
            for name, data in sorted(RESEARCH_LAB.items(), key=lambda x: (x[1]["tier"], x[0])):
                if data["tag"] != cat:
                    continue
                if data["tier"] >= 5:
                    continue  # T5 mastery items shown in CRAFTING tab
                status = "done" if name in researched else "available"
                if data["prereq"] and data["prereq"] not in researched:
                    status = "locked"
                _req_ch = data.get("prereq_chassis")
                if _req_ch and _req_ch not in sd.get("unlocked_chassis", []):
                    status = "locked"
                _req_wp = data.get("prereq_weapon")
                if _req_wp and _req_wp not in sd.get("unlocked_weapons", []):
                    status = "locked"
                self.nodes.append({
                    "name": name, "tier": data["tier"], "status": status,
                    "cost_label": f'{data["scrap"]}s {data["cores"]}c',
                    "desc": data["desc"], "prereq": data.get("prereq"),
                    "tag": data["tag"], "slot": data.get("slot", False),
                    "data": data, "group": "RESEARCH",
                })

        elif g == "CRAFTING":
            cats = CRAFT_CATS
            cat = cats[min(self.cat_cursor, len(cats) - 1)]
            self.nodes = []
            sd = self.app.save_data
            crafted = sd.get("crafted_items", [])
            inv = sd.get("celestial_inventory", {})

            if cat == "MASTERY":
                # T5 mastery items from RESEARCH_LAB, displayed in crafting tab
                researched = sd.get("researched_items", [])
                for name, data in sorted(RESEARCH_LAB.items(), key=lambda x: (x[1]["tier"], x[0])):
                    if data["tier"] < 5:
                        continue
                    status = "done" if name in researched else "available"
                    if data["prereq"] and data["prereq"] not in researched:
                        status = "locked"
                    _req_ch = data.get("prereq_chassis")
                    if _req_ch and _req_ch not in sd.get("unlocked_chassis", []):
                        status = "locked"
                    _req_wp = data.get("prereq_weapon")
                    if _req_wp and _req_wp not in sd.get("unlocked_weapons", []):
                        status = "locked"
                    self.nodes.append({
                        "name": name, "tier": data["tier"], "status": status,
                        "cost_label": f'{data["scrap"]}s {data["cores"]}c',
                        "desc": data["desc"], "prereq": data.get("prereq"),
                        "tag": data["tag"], "slot": data.get("slot", False),
                        "data": data, "group": "RESEARCH",
                    })
            else:
                # Regular crafting recipes (DEVICES, BLUEPRINTS)
                for name, recipe in WORKSHOP_RECIPES.items():
                    rtype = recipe.get("type", "")
                    if cat == "DEVICES" and not rtype.startswith("device_"):
                        continue
                    elif cat == "BLUEPRINTS" and rtype != "blueprint":
                        continue
                    is_crafted = name in crafted
                    can_craft = all(inv.get(mat, 0) >= amt for mat, amt in recipe["mats"].items())
                    status = "crafted" if is_crafted else ("available" if can_craft else "locked")
                    mats_str = "  ".join(f'{amt} {mat}' for mat, amt in recipe["mats"].items())
                    self.nodes.append({
                        "name": name, "tier": 1, "status": status,
                        "cost_label": mats_str if not is_crafted else "DONE",
                        "desc": recipe.get("desc", ""), "prereq": None,
                        "tag": cat, "slot": False,
                        "data": recipe, "group": "CRAFTING",
                    })

    def _get_categories(self):
        g = GROUPS[self.group]
        if g == "WEAPONS":
            return WEAPON_CATS
        elif g == "CHASSIS":
            return CHASSIS_CATS
        elif g == "CRAFTING":
            return CRAFT_CATS
        return []

    def _get_cat_color(self):
        cats = self._get_categories()
        cat = cats[min(self.cat_cursor, len(cats) - 1)] if cats else ""
        return self._cat_color(cat)

    def _compute_recommendations(self):
        """Score un-researched items and return top 3 recommendations."""
        sd = self.app.save_data
        researched = sd.get("researched_items", [])
        _scraps = sd.get("scraps", 0)
        _cores = sd.get("data_cores", 0)
        _inv = sd.get("celestial_inventory", {})
        _unlocked_chassis = sd.get("unlocked_chassis", [])
        _unlocked_weapons = sd.get("unlocked_weapons", [])
        candidates = []
        for name, data in RESEARCH_LAB.items():
            if name in researched:
                continue
            # Must have prereq met (available, not locked)
            if data["prereq"] and data["prereq"] not in researched:
                continue
            if data.get("prereq_chassis") and data["prereq_chassis"] not in _unlocked_chassis:
                continue
            if data.get("prereq_weapon") and data["prereq_weapon"] not in _unlocked_weapons:
                continue
            score = 0.0
            reasons = []
            # 1. GATE VALUE: items that unlock shop upgrades
            _shop_gate_count = sum(1 for v in SHOP_RESEARCH_GATES.values() if v == name)
            if _shop_gate_count > 0:
                score += 30 * _shop_gate_count
                reasons.append(f"Unlocks {_shop_gate_count} shop upgrade(s)")
            # 2. GATE VALUE: items that unlock weapon tiers
            _weapon_gates = _GATE_REVERSE.get(name, [])
            if _weapon_gates:
                score += 25 * len(_weapon_gates)
                reasons.append(f"Unlocks {len(_weapon_gates)} weapon tier(s)")
            # 3. AFFORDABILITY
            _can_scraps = _scraps >= data["scrap"]
            _can_cores = _cores >= data["cores"]
            _mat_cost = data.get("mats", {})
            _can_mats = all(_inv.get(m, 0) >= a for m, a in _mat_cost.items()) if _mat_cost else True
            _affordable = _can_scraps and _can_cores and _can_mats
            if _affordable:
                score += 20
                reasons.append("Affordable now")
            elif _can_scraps and _can_cores:
                score += 10
            # 4. TIER PREFERENCE
            _tier_bonus = {1: 15, 2: 10, 3: 5, 4: 2, 5: 1}
            score += _tier_bonus.get(data["tier"], 0)
            # 5. SLOT-FREE BONUS
            if not data.get("slot", False):
                score += 8
            # 6. CHAIN VALUE: prereq for other un-researched items
            _downstream = sum(1 for d2 in RESEARCH_LAB.values()
                             if d2.get("prereq") == name and d2["prereq"] not in researched)
            if _downstream > 0:
                score += 5 * _downstream
                if not reasons:
                    reasons.append(f"Prereq for {_downstream} item(s)")
            candidates.append({
                "name": name, "tag": data["tag"], "tier": data["tier"],
                "score": score, "reason": reasons[0] if reasons else "General progression",
                "affordable": _affordable,
            })
        candidates.sort(key=lambda c: (-c["score"], c["tier"]))
        self._recommendations = candidates[:3]

    def _do_action(self):
        """Execute action on selected node (research/buy/upgrade/craft)."""
        if not self.nodes or self.node_cursor >= len(self.nodes):
            return
        node = self.nodes[self.node_cursor]
        sd = self.app.save_data
        g = node["group"]

        if g == "RESEARCH":
            data = node["data"]
            name = node["name"]
            researched = sd.get("researched_items", [])
            if name in researched:
                self.msg = "ALREADY RESEARCHED"; self.msg_timer = 90; return
            if data["prereq"] and data["prereq"] not in researched:
                self.msg = f'REQUIRES: {data["prereq"]}'; self.msg_timer = 90; return
            # Check chassis prerequisite (CHASSIS category)
            _req_chassis = data.get("prereq_chassis")
            if _req_chassis and _req_chassis not in sd.get("unlocked_chassis", []):
                self.msg = f'REQUIRES CHASSIS: {_req_chassis}'; self.msg_timer = 90; return
            # Check weapon prerequisite (MASTERY category)
            _req_weapon = data.get("prereq_weapon")
            if _req_weapon and _req_weapon not in sd.get("unlocked_weapons", []):
                from settings import WEAPONS
                _wname = WEAPONS.get(_req_weapon, {}).get("name", f"Weapon #{_req_weapon}")
                self.msg = f'REQUIRES WEAPON: {_wname}'; self.msg_timer = 90; return
            # Check scrap + core costs
            if sd["scraps"] < data["scrap"] or sd["data_cores"] < data["cores"]:
                needs = []
                ds = data["scrap"] - sd["scraps"]
                if ds > 0: needs.append(f"{ds} Scraps")
                dc = data["cores"] - sd["data_cores"]
                if dc > 0: needs.append(f"{dc} Cores")
                self.msg = f'NEED: {", ".join(needs)}'; self.msg_timer = 90; return
            # Check celestial material costs
            _mats_cost = data.get("mats", {})
            _inv = sd.get("celestial_inventory", {})
            _mat_missing = []
            for _mk, _mv in _mats_cost.items():
                if _inv.get(_mk, 0) < _mv:
                    _mat_missing.append(f"{_mv - _inv.get(_mk, 0)} {_mk}")
            if _mat_missing:
                self.msg = f'NEED: {", ".join(_mat_missing)}'; self.msg_timer = 90; return
            # Deduct all costs
            sd["scraps"] -= data["scrap"]
            sd["data_cores"] -= data["cores"]
            for _mk, _mv in _mats_cost.items():
                _inv[_mk] = _inv.get(_mk, 0) - _mv
            sd.setdefault("researched_items", []).append(name)
            self.msg = f'RESEARCHED: {name}'; self.msg_timer = 120
            self.app.save_game()
            self._build_nodes()
            self._compute_recommendations()

        elif g == "WEAPONS":
            wid = node.get("wid")
            if wid is None:
                return
            unlocked = sd.get("unlocked_weapons", [])
            levels = sd.get("weapon_levels", {})
            evolved = sd.get("evolved_weapons", [])
            wdata = node["data"]
            if wid not in unlocked:
                # Buy weapon (L0)
                cost = wdata.get("cost", 0)
                if sd["credits"] < cost:
                    self.msg = f'NEED {cost - sd["credits"]} MORE CREDITS'; self.msg_timer = 90; return
                sd["credits"] -= cost
                unlocked.append(wid)
                self.msg = f'UNLOCKED: {wdata["name"]}'; self.msg_timer = 120
            elif wid in evolved:
                self.msg = "FULLY EVOLVED"; self.msg_timer = 90; return
            else:
                cur_lvl = levels.get(str(wid), 0)
                gate = WEAPON_RESEARCH_GATES.get(wid, {})
                researched = sd.get("researched_items", [])
                if cur_lvl < WEAPON_MAX_LEVEL:
                    next_lvl = cur_lvl + 1
                    # Check research gates for each level threshold
                    _gate_key = f"lv{next_lvl}"
                    _gate_val = gate.get(_gate_key)
                    if _gate_val:
                        if isinstance(_gate_val, dict):
                            # L6 dual requirement: primary + cross
                            _missing = []
                            if _gate_val.get("primary") and _gate_val["primary"] not in researched:
                                _missing.append(_gate_val["primary"])
                            if _gate_val.get("cross") and _gate_val["cross"] not in researched:
                                _missing.append(_gate_val["cross"])
                            if _missing:
                                self.msg = f'REQUIRES: {", ".join(_missing)}'; self.msg_timer = 120; return
                        elif _gate_val not in researched:
                            self.msg = f'REQUIRES RESEARCH: {_gate_val}'; self.msg_timer = 120; return
                    # Determine cost: L6 uses WEAPON_EVOLVE_COST, others use scaling formula
                    if next_lvl == WEAPON_MAX_LEVEL:
                        cost = WEAPON_EVOLVE_COST
                    else:
                        cost = WEAPON_UPGRADE_COST * next_lvl
                    if sd["credits"] < cost:
                        self.msg = f'NEED {cost - sd["credits"]} MORE CREDITS'; self.msg_timer = 90; return
                    sd["credits"] -= cost
                    levels[str(wid)] = next_lvl
                    # L6 = MK2 Evolution
                    if next_lvl == WEAPON_MAX_LEVEL and wid in EVOLVED_WEAPONS:
                        evolved.append(wid)
                        evo_name = EVOLVED_WEAPONS[wid]["name"]
                        self.msg = f'EVOLVED: {evo_name}!'; self.msg_timer = 120
                    else:
                        bonus = next_lvl * 15
                        self.msg = f'UPGRADED: Lv{next_lvl} (+{bonus}% DMG)'; self.msg_timer = 120
                else:
                    self.msg = "MAX LEVEL"; self.msg_timer = 90; return
            self.app.save_game()
            self._build_nodes()
            self._compute_recommendations()

        elif g == "CRAFTING":
            name = node["name"]
            recipe = node["data"]
            crafted = sd.get("crafted_items", [])
            inv = sd.get("celestial_inventory", {})
            if name in crafted:
                self.msg = "ALREADY CRAFTED"; self.msg_timer = 90; return
            needs = [f"{amt - inv.get(mat, 0)} {mat}" for mat, amt in recipe["mats"].items() if inv.get(mat, 0) < amt]
            if needs:
                self.msg = f'NEED: {", ".join(needs)}'; self.msg_timer = 90; return
            # Deduct materials
            for mat, amt in recipe["mats"].items():
                inv[mat] = inv.get(mat, 0) - amt
            crafted.append(name)
            # Special unlocks
            if recipe.get("type") == "weapon" and "unlock_weapon" in recipe:
                uw = recipe["unlock_weapon"]
                if uw not in sd.get("unlocked_weapons", []):
                    sd.setdefault("unlocked_weapons", []).append(uw)
            if recipe.get("type") == "blueprint":
                from settings import BLUEPRINT_UNLOCKS
                _syn_name = BLUEPRINT_UNLOCKS.get(name, "")
                if _syn_name and _syn_name not in sd.get("unlocked_synergies", []):
                    sd.setdefault("unlocked_synergies", []).append(_syn_name)
            self.msg = f'CRAFTED: {name}!'; self.msg_timer = 120
            self.app.save_game()
            self._build_nodes()
            self._compute_recommendations()

    def handle_events(self, event):
        # Mouse support
        if event.type == pygame.MOUSEMOTION:
            mx, my = self.app.mouse_pos()
            if self.zone == 2:
                for ni, r in self._node_rects.items():
                    if r.collidepoint(mx, my): self.node_cursor = ni; break
            elif self.zone == 1:
                for ci, r in self._cat_rects.items():
                    if r.collidepoint(mx, my) and ci != self.cat_cursor:
                        self.cat_cursor = ci; self.node_cursor = 0; self.scroll = 0
                        self._build_nodes(); break
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = self.app.mouse_pos()
            for gi, r in self._group_rects.items():
                if r.collidepoint(mx, my):
                    if self.group != gi:
                        self.group = gi; self.cat_cursor = 0; self.node_cursor = 0; self.scroll = 0; self._build_nodes()
                    self.zone = 0; return
            for ci, r in self._cat_rects.items():
                if r.collidepoint(mx, my):
                    if self.cat_cursor != ci:
                        self.cat_cursor = ci; self.node_cursor = 0; self.scroll = 0; self._build_nodes()
                    self.zone = 1; return
            for ni, r in self._node_rects.items():
                if r.collidepoint(mx, my):
                    self.zone = 2; self.node_cursor = ni; return
            if self._action_rect and self._action_rect.collidepoint(mx, my):
                self._do_action(); return
            # Footer clicks
            _footer_key_map = {"ESC": pygame.K_ESCAPE, "ENTER": pygame.K_RETURN,
                               "TAB": pygame.K_TAB, "L/R": pygame.K_RIGHT}
            for _fk, _fa, _fr in self._footer_rects:
                if _fr.collidepoint(mx, my):
                    _mapped = _footer_key_map.get(_fk)
                    if _mapped:
                        self.handle_events(pygame.event.Event(pygame.KEYDOWN, key=_mapped))
                    return
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 4:  # scroll up
            if self.zone == 2: self.scroll = max(0, self.scroll - 60); return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 5:  # scroll down
            if self.zone == 2: self.scroll = min(self._max_scroll, self.scroll + 60); return
        if event.type != pygame.KEYDOWN:
            return
        cats = self._get_categories()
        n_cats = len(cats)
        n_nodes = len(self.nodes)

        if event.key == pygame.K_ESCAPE:
            if self.zone > 0:
                self.zone -= 1
            else:
                self.app.change_state("MENU")
            return

        if event.key == pygame.K_TAB:
            self.zone = (self.zone + 1) % 3
            if self.zone == 2 and n_nodes == 0:
                self.zone = 0
            return

        if self.zone == 0:  # Group selection
            if event.key in (pygame.K_UP, pygame.K_LEFT):
                self.group = (self.group - 1) % len(GROUPS)
                self.cat_cursor = 0; self.node_cursor = 0; self.scroll = 0
                self._build_nodes()
            elif event.key in (pygame.K_DOWN, pygame.K_RIGHT):
                self.group = (self.group + 1) % len(GROUPS)
                self.cat_cursor = 0; self.node_cursor = 0; self.scroll = 0
                self._build_nodes()
            elif event.key == pygame.K_RETURN:
                self.zone = 1

        elif self.zone == 1:  # Category selection
            if event.key == pygame.K_UP:
                self.cat_cursor = (self.cat_cursor - 1) % n_cats
                self.node_cursor = 0; self.scroll = 0; self._build_nodes()
            elif event.key == pygame.K_DOWN:
                self.cat_cursor = (self.cat_cursor + 1) % n_cats
                self.node_cursor = 0; self.scroll = 0; self._build_nodes()
            elif event.key == pygame.K_RETURN:
                if n_nodes > 0:
                    self.zone = 2

        elif self.zone == 2:  # Node selection
            if event.key == pygame.K_UP:
                self.node_cursor = max(0, self.node_cursor - 1)
            elif event.key == pygame.K_DOWN:
                self.node_cursor = min(n_nodes - 1, self.node_cursor + 1)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                d = -120 if event.key == pygame.K_LEFT else 120
                self.scroll = max(0, min(self._max_scroll, self.scroll + d))
            elif event.key == pygame.K_RETURN:
                self._do_action()
            elif event.key == pygame.K_PAGEUP:
                self.node_cursor = max(0, self.node_cursor - 6)
            elif event.key == pygame.K_PAGEDOWN:
                self.node_cursor = min(n_nodes - 1, self.node_cursor + 6)

    def update(self):
        if self.msg_timer > 0:
            self.msg_timer -= 1

    def draw(self, screen):
        sd = self.app.save_data
        t = pygame.time.get_ticks() / 1000.0

        # Header
        group_name = GROUPS[self.group]
        group_col = GROUP_COLORS[group_name]
        t_res_bar(screen, sd)
        t_header(screen, "RESEARCH LABORATORY", group_col)
        _cr = TL.content_rect()

        # === LEFT SIDEBAR (proportional) ===
        sidebar_w = max(240, int(_cr.w * 0.19))
        sidebar_x = _cr.x + TL.MARGIN
        top_y = _cr.y
        sidebar_h = _cr.h

        t_draw_panel(screen, pygame.Rect(sidebar_x, top_y, sidebar_w, sidebar_h), accent_color=group_col)

        # Group tabs (horizontal row)
        gy = top_y + 6
        gw = (sidebar_w - 12) // len(GROUPS)
        for i, grp in enumerate(GROUPS):
            gx = sidebar_x + 4 + i * gw
            gc = GROUP_COLORS[grp]
            is_sel = (i == self.group)
            is_foc = (self.zone == 0 and i == self.group)
            _bg = CLR.mix(gc, 0.16) if is_sel else CLR.PANEL2
            _bc = CLR.CYAN if is_foc else (gc if is_sel else CLR.BORDER2)
            _gtw = gw - 2
            if not hasattr(self, '_grp_tab_surf') or self._grp_tab_surf.get_width() != _gtw:
                self._grp_tab_surf = pygame.Surface((_gtw, 20), pygame.SRCALPHA)
            self._grp_tab_surf.fill((0, 0, 0, 0))
            pygame.draw.rect(self._grp_tab_surf, _bg + (220,), (0, 0, _gtw, 20), 0, 3)
            screen.blit(self._grp_tab_surf, (gx, gy))
            _bw = 2 if is_foc else 1
            pygame.draw.rect(screen, _bc, (gx, gy, gw - 2, 20), _bw, 3)
            _fs = TF.BODY_MICRO.render(grp, True, gc if is_sel else CLR.DIM)
            screen.blit(_fs, (gx + (gw - 2) // 2 - _fs.get_width() // 2, gy + 3))
            self._group_rects[i] = pygame.Rect(gx, gy, gw - 2, 20)

        # Category list (clean rows, no super-group headers)
        self._cat_rects = {}
        cats = self._get_categories()
        cat_y = gy + 28
        _cat_row_h = 36
        for ci, cat in enumerate(cats):
            if cat_y + _cat_row_h > top_y + sidebar_h - 4:
                break
            is_sel = (ci == self.cat_cursor and self.zone >= 1)
            is_foc = (self.zone == 1 and ci == self.cat_cursor)
            _cc = self._cat_color(cat)
            _bg = CLR.mix(_cc, 0.06) if is_sel else CLR.PANEL2
            pygame.draw.rect(screen, _bg, (sidebar_x + 4, cat_y, sidebar_w - 8, 32))
            if is_sel:
                pygame.draw.rect(screen, _cc, (sidebar_x + 4, cat_y, 4, 32))
            if is_foc:
                pygame.draw.rect(screen, CLR.CYAN, (sidebar_x + 4, cat_y, sidebar_w - 8, 32), 2)
            _cs = TF.BODY_XS.render(cat, True, _cc if is_sel else CLR.DIM)
            screen.blit(_cs, (sidebar_x + 14, cat_y + 4))
            # Count badge
            count = self._cat_count(cat)
            if count:
                _cnt_s = TF.BODY_MICRO.render(count, True, CLR.DIM)
                screen.blit(_cnt_s, (sidebar_x + sidebar_w - 12 - _cnt_s.get_width(), cat_y + 10))
            self._cat_rects[ci] = pygame.Rect(sidebar_x + 4, cat_y, sidebar_w - 8, 32)
            cat_y += _cat_row_h

        # === CENTER: Tree View ===
        tree_x = sidebar_x + sidebar_w + 8
        _detail_reserve = max(380, int(_cr.w * 0.31))
        tree_w = _cr.w - sidebar_w - _detail_reserve - TL.MARGIN * 2
        tree_h = sidebar_h
        tree_y = top_y

        cat_col = self._get_cat_color()
        t_draw_panel(screen, pygame.Rect(tree_x, tree_y, tree_w, tree_h), accent_color=CLR.BORDER2)

        # Layout nodes by tier
        if self.nodes:
            tier_groups = {}
            for ni, nd in enumerate(self.nodes):
                tier_groups.setdefault(nd["tier"], []).append((ni, nd))

            node_w = 200
            node_h = 54
            tier_spacing = node_w + 30
            min_tier = min(tier_groups.keys()) if tier_groups else 1
            max_tier = max(tier_groups.keys()) if tier_groups else 1

            # Compute horizontal offset to center the tier range in the tree area
            _tier_span = (max_tier - min_tier) * tier_spacing + node_w
            if _tier_span <= tree_w - 20:
                # All tiers fit — center them
                _tier_x_offset = (tree_w - _tier_span) // 2
            else:
                # Wider than tree — use standard left-aligned with scroll
                _tier_x_offset = 10

            # Clip to tree area
            clip = pygame.Rect(tree_x + 2, tree_y + 22, tree_w - 4, tree_h - 26)
            _prev_tree_clip = screen.get_clip()
            screen.set_clip(clip)

            # Build position map
            positions = {}
            for tier, items in tier_groups.items():
                for j, (ni, nd) in enumerate(items):
                    nx = tree_x + _tier_x_offset + (tier - min_tier) * tier_spacing - self.scroll
                    total_h = len(items) * (node_h + 8)
                    avail_h = tree_h - 30
                    start_y = tree_y + 24 + max(0, (avail_h - total_h) // 2)
                    ny = start_y + j * (node_h + 8)
                    positions[ni] = (nx, ny)

            # Draw prereq connections
            for ni, nd in enumerate(self.nodes):
                if ni not in positions or not nd.get("prereq"):
                    continue
                # Find prereq node index
                for pi, pnd in enumerate(self.nodes):
                    if pnd["name"] == nd["prereq"] and pi in positions:
                        sx, sy = positions[pi]
                        ex, ey = positions[ni]
                        scx = sx + node_w
                        scy = sy + node_h // 2
                        ecx = ex
                        ecy = ey + node_h // 2
                        lc = cat_col if nd["status"] != "locked" else CLR.DIM2
                        lw = 2 if nd["status"] != "locked" else 1
                        # Bezier curve with 16 segments for smoothness
                        mid_x = (scx + ecx) // 2
                        pts = []
                        for step in range(16):
                            t2 = step / 15
                            py2 = scy + (ecy - scy) * t2
                            px2 = int(scx * (1 - t2) ** 2 + mid_x * 2 * (1 - t2) * t2 + ecx * t2 ** 2)
                            pts.append((px2, int(py2)))
                        if len(pts) > 1:
                            if nd["status"] != "locked":
                                # Glow behind active connections
                                glow_c = (lc[0] // 4, lc[1] // 4, lc[2] // 4)
                                pygame.draw.lines(screen, glow_c, False, pts, lw + 3)
                            pygame.draw.lines(screen, lc, False, pts, lw)
                        break

            # Draw nodes
            self._node_rects = {}
            for ni, nd in enumerate(self.nodes):
                if ni not in positions:
                    continue
                nx, ny = positions[ni]
                if nx + node_w < tree_x or nx > tree_x + tree_w:
                    continue

                is_sel = (self.zone == 2 and ni == self.node_cursor)
                st = nd["status"]

                # Node background
                if st == "done" or st == "crafted" or st == "max":
                    _bg = CLR.mix(CLR.GREEN, 0.06) if not is_sel else CLR.mix(CLR.GREEN, 0.10)
                    _bc = CLR.GREEN if is_sel else CLR.mix(CLR.GREEN, 0.30)
                elif st == "owned":
                    _bg = CLR.mix(cat_col, 0.05) if not is_sel else CLR.mix(cat_col, 0.10)
                    _bc = cat_col if is_sel else CLR.mix(cat_col, 0.30)
                elif st == "available":
                    _bg = CLR.mix(CLR.CYAN, 0.04) if not is_sel else CLR.mix(CLR.CYAN, 0.10)
                    _bc = CLR.CYAN if is_sel else CLR.mix(cat_col, 0.30)
                else:  # locked
                    _bg = CLR.mix(CLR.DIM, 0.03) if not is_sel else CLR.mix(CLR.DIM, 0.06)
                    _bc = CLR.DIM if is_sel else CLR.mix(CLR.DIM, 0.20)

                if not hasattr(self, '_node_panel_surf') or self._node_panel_surf.get_size() != (node_w, node_h):
                    self._node_panel_surf = pygame.Surface((node_w, node_h), pygame.SRCALPHA)
                    self._node_hl_surf = pygame.Surface((node_w - 4, node_h // 3), pygame.SRCALPHA)
                    self._node_hl_surf.fill((255, 255, 255, 10))
                self._node_panel_surf.fill((0, 0, 0, 0))
                pygame.draw.rect(self._node_panel_surf, _bg + (230,), (0, 0, node_w, node_h), 0, 5)
                if is_sel:
                    self._node_panel_surf.blit(self._node_hl_surf, (2, 2))
                screen.blit(self._node_panel_surf, (nx, ny))
                _bw = 2 if is_sel else 1
                pygame.draw.rect(screen, _bc, (nx, ny, node_w, node_h), _bw, 5)
                if is_sel:
                    # Bright top accent line
                    pygame.draw.rect(screen, _bc, (nx + 6, ny, node_w - 12, 2), 0, 1)
                # Pulsing gold border for recommended nodes
                _rec_names = {r["name"] for r in self._recommendations}
                if nd["name"] in _rec_names and st == "available":
                    _ft = pygame.time.get_ticks()
                    _pulse = (math.sin(_ft * 0.004) + 1.0) / 2.0
                    _rec_alpha = int(80 + 120 * _pulse)
                    self._rec_border_surf.fill((0, 0, 0, 0))
                    pygame.draw.rect(self._rec_border_surf, CLR.GOLD + (_rec_alpha,), (0, 0, 204, 58), 2, 6)
                    screen.blit(self._rec_border_surf, (nx - 2, ny - 2))
                self._node_rects[ni] = pygame.Rect(nx, ny, node_w, node_h)

                # Status icon
                _icon_cols = {"done": CLR.GREEN, "crafted": CLR.GOLD, "max": CLR.GOLD,
                              "owned": CLR.GREEN, "available": cat_col, "locked": CLR.DIM}
                _icc = _icon_cols.get(st, CLR.DIM)
                if st in ("done", "crafted", "max"):
                    # Filled triangle (pointing up)
                    ix, iy = nx + 6, ny + 5
                    pygame.draw.polygon(screen, _icc, [(ix + 5, iy), (ix + 10, iy + 10), (ix, iy + 10)])
                else:
                    _icons = {"owned": "+", "available": "o", "locked": "X"}
                    _ic = _icons.get(st, "?")
                    _ics = TF.BODY_SM.render(_ic, True, _icc)
                    screen.blit(_ics, (nx + 6, ny + 4))

                # Tier dots
                for ti in range(nd["tier"]):
                    _tc = cat_col if st != "locked" else CLR.DIM
                    pygame.draw.rect(screen, _tc, (nx + 22 + ti * 9, ny + 7, 6, 3))

                # Weapon gate indicator (small key/lock icon on right side)
                if nd["group"] == "RESEARCH" and nd["name"] in _GATE_REVERSE:
                    _gate_col = CLR.GOLD if st == "done" else CLR.mix(CLR.GOLD, 0.30)
                    gix = nx + node_w - 16; giy = ny + 5
                    pygame.draw.rect(screen, _gate_col, (gix, giy, 10, 7), 0, 2)
                    pygame.draw.rect(screen, _gate_col, (gix + 2, giy - 3, 6, 5), 1, 2)

                # Name
                _ncol = CLR.TEXT if st != "locked" else CLR.DIM
                _nf = TF.BODY_XS if TF.BODY_XS.size(nd["name"])[0] <= node_w - 16 else TF.BODY_MICRO
                screen.blit(_nf.render(nd["name"], True, _ncol), (nx + 6, ny + 22))

                # Cost with small inline resource dots
                cost_y = ny + 39
                cx_off = nx + 6
                _ng = nd["group"]
                if _ng == "RESEARCH":
                    _data = nd["data"]
                    pygame.draw.circle(screen, SCRAP_COLOR, (cx_off + 4, cost_y + 5), 3)
                    _ts = TF.BODY_MICRO.render(str(_data.get("scrap", 0)), True, CLR.DIM)
                    screen.blit(_ts, (cx_off + 10, cost_y))
                    cx_off += 10 + _ts.get_width() + 6
                    pygame.draw.circle(screen, DATA_CORE_COLOR, (cx_off + 4, cost_y + 5), 3)
                    _ts2 = TF.BODY_MICRO.render(str(_data.get("cores", 0)), True, CLR.DIM)
                    screen.blit(_ts2, (cx_off + 10, cost_y))
                elif _ng == "WEAPONS":
                    _cost_s = TF.BODY_MICRO.render(nd["cost_label"], True, CLR.DIM)
                    if "cr" in nd["cost_label"]:
                        pygame.draw.circle(screen, CLR.GOLD, (cx_off + 4, cost_y + 5), 3)
                        screen.blit(_cost_s, (cx_off + 10, cost_y))
                    else:
                        screen.blit(_cost_s, (cx_off, cost_y))
                elif _ng == "CRAFTING":
                    _recipe = nd["data"]
                    for mat, amt in _recipe.get("mats", {}).items():
                        mc = CELESTIAL_MATERIALS.get(mat, {}).get("color", (180, 180, 200))
                        pygame.draw.circle(screen, mc, (cx_off + 4, cost_y + 5), 3)
                        _ts = TF.BODY_MICRO.render(str(amt), True, CLR.DIM)
                        screen.blit(_ts, (cx_off + 10, cost_y))
                        cx_off += 10 + _ts.get_width() + 6
                else:
                    _cost_s = TF.BODY_MICRO.render(nd["cost_label"], True, CLR.DIM)
                    screen.blit(_cost_s, (cx_off, cost_y))

            screen.set_clip(_prev_tree_clip)

            # Scroll arrow hints
            arrow_col = CLR.BLUE
            mid_y = tree_y + tree_h // 2
            if self.scroll > 0:
                ax = tree_x + 8
                pygame.draw.polygon(screen, arrow_col, [(ax + 8, mid_y - 8), (ax, mid_y), (ax + 8, mid_y + 8)])
            max_scroll = max(0, _tier_x_offset + (max_tier - min_tier) * tier_spacing + node_w - tree_w + 10)
            self._max_scroll = max_scroll
            self.scroll = min(self.scroll, max_scroll)  # clamp during render
            if self.scroll < max_scroll:
                ax = tree_x + tree_w - 16
                pygame.draw.polygon(screen, arrow_col, [(ax, mid_y - 8), (ax + 8, mid_y), (ax, mid_y + 8)])
        else:
            _es = TF.BODY_MD.render("No items in this category", True, CLR.DIM)
            screen.blit(_es, (tree_x + tree_w // 2 - _es.get_width() // 2, tree_y + tree_h // 2))

        # === RIGHT: Detail Panel ===
        dp_x = tree_x + tree_w + 8
        dp_w = _cr.x + _cr.w - dp_x - TL.MARGIN
        dp_h = sidebar_h
        dp_y = top_y

        t_draw_panel(screen, pygame.Rect(dp_x, dp_y, dp_w, dp_h), accent_color=cat_col)

        _prev_clip = screen.get_clip()
        screen.set_clip(pygame.Rect(dp_x, dp_y, dp_w, dp_h))
        if self.nodes and 0 <= self.node_cursor < len(self.nodes):
            nd = self.nodes[self.node_cursor]
            self._draw_detail(screen, dp_x, dp_y, dp_w, dp_h, nd, cat_col, t)
        else:
            _es = TF.BODY_MD.render("Select a node", True, CLR.DIM)
            screen.blit(_es, (dp_x + dp_w // 2 - _es.get_width() // 2, dp_y + dp_h // 2))
        screen.set_clip(_prev_clip)

        # Message popup
        if self.msg_timer > 0:
            _mc = CLR.GREEN if any(k in self.msg for k in ("RESEARCHED", "UNLOCKED", "CRAFTED", "UPGRADED", "EVOLVED")) else CLR.RED
            _ms = TF.BODY_MD.render(self.msg, True, _mc)
            _mw = _ms.get_width() + TL.PAD * 2
            _mh = _ms.get_height() + TL.PAD
            _mx = (TL.W - _mw) // 2
            _my = TL.H - TL.FOOTER_H - _mh - TL.PAD
            pygame.draw.rect(screen, CLR.mix(CLR.BG, 0.97), (_mx, _my, _mw, _mh), border_radius=4)
            pygame.draw.rect(screen, _mc, (_mx, _my, _mw, _mh), 2, border_radius=4)
            screen.blit(_ms, (_mx + TL.PAD, _my + TL.PAD // 2))

        # Footer
        if self.zone == 2:
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Action"), ("L/R", "Scroll"), ("TAB", "Zone"), ("ESC", "Back")])
        else:
            self._footer_rects = t_footer(screen, [("UP/DN", "Navigate"), ("ENTER", "Select"), ("TAB", "Zone"), ("ESC", "Back")])

    def _draw_detail(self, screen, dx, dy, dw, dh, nd, cat_col, t):
        """Draw the detail panel for a selected node."""
        st = nd["status"]
        _ncol = cat_col if st != "locked" else CLR.DIM

        # Header with status badge
        _labels = {"done": "RESEARCHED", "available": "AVAILABLE", "locked": "LOCKED",
                   "owned": "OWNED", "max": "EVOLVED", "crafted": "CRAFTED"}
        _status_label = _labels.get(st, st.upper())
        _status_col = _STATUS_COLORS.get(st, CLR.DIM)
        # Top accent strip
        pygame.draw.rect(screen, _ncol, (dx, dy, dw, 3))
        _ry = dy + 8
        # Name
        _nf = TF.BODY_MD if TF.BODY_MD.size(nd["name"])[0] <= dw - 100 else (TF.BODY_SM if TF.BODY_SM.size(nd["name"])[0] <= dw - 100 else TF.BODY_XS)
        _ns = _nf.render(nd["name"], True, _ncol)
        screen.blit(_ns, (dx + 12, _ry))
        # Status badge
        t_draw_badge(screen, _status_label, TF.BODY_MICRO, _status_col, _status_col, dx + dw - TF.BODY_MICRO.size(_status_label)[0] - 30, _ry)
        _ry += max(_ns.get_height(), 20) + 8

        # Tier + tag
        _tag_s = TF.BODY_MICRO.render(f'Tier {nd["tier"]}  |  {nd["tag"]}', True, CLR.DIM)
        screen.blit(_tag_s, (dx + 12, _ry))
        _ry += 20

        # Description
        _ds = TF.BODY_SM.render("DESCRIPTION", True, CLR.DIM)
        screen.blit(_ds, (dx + 12, _ry))
        _ry += TF.BODY_SM.get_height() + 2
        _lines = self.app.ui.wrap_text(TF.BODY_XS, nd["desc"], dw - 28)
        for _line in _lines:
            _ls = TF.BODY_XS.render(_line, True, CLR.TEXT)
            screen.blit(_ls, (dx + 12, _ry))
            _ry += TF.BODY_XS.get_height() + 2
        _ry += 8

        # Group-specific details
        _g = nd["group"]
        sd = self.app.save_data

        if _g == "RESEARCH":
            _data = nd["data"]
            if _data.get("slot"):
                _ss = TF.BODY_SM.render("REQUIRES MOD SLOT", True, CLR.ORANGE)
                screen.blit(_ss, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 4
            if _data.get("prereq"):
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _ps = TF.BODY_SM.render("PREREQUISITE", True, CLR.DIM)
                screen.blit(_ps, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                _researched = sd.get("researched_items", [])
                _done = _data["prereq"] in _researched
                _ic_col = CLR.GREEN if _done else CLR.RED
                if _done:
                    # Filled checkmark triangle
                    ix, iy = dx + 18, _ry + 4
                    pygame.draw.polygon(screen, _ic_col, [(ix, iy + 5), (ix + 4, iy + 10), (ix + 10, iy)])
                else:
                    # X mark
                    ix, iy = dx + 18, _ry + 3
                    pygame.draw.line(screen, _ic_col, (ix, iy), (ix + 8, iy + 8), 2)
                    pygame.draw.line(screen, _ic_col, (ix + 8, iy), (ix, iy + 8), 2)
                _p_font = TF.BODY_XS if TF.BODY_XS.size(_data["prereq"])[0] <= dw - 48 else TF.BODY_MICRO
                _ps2 = _p_font.render(_data["prereq"], True, _ic_col)
                screen.blit(_ps2, (dx + 32, _ry)); _ry += 24
            # Chassis prerequisite
            if _data.get("prereq_chassis"):
                _req_ch = _data["prereq_chassis"]
                _ch_done = _req_ch in sd.get("unlocked_chassis", [])
                _ch_col = CLR.GREEN if _ch_done else CLR.RED
                _ch_icon_x, _ch_icon_y = dx + 18, _ry + 3
                if _ch_done:
                    pygame.draw.polygon(screen, _ch_col, [(_ch_icon_x, _ch_icon_y + 5), (_ch_icon_x + 4, _ch_icon_y + 10), (_ch_icon_x + 10, _ch_icon_y)])
                else:
                    pygame.draw.line(screen, _ch_col, (_ch_icon_x, _ch_icon_y), (_ch_icon_x + 8, _ch_icon_y + 8), 2)
                    pygame.draw.line(screen, _ch_col, (_ch_icon_x + 8, _ch_icon_y), (_ch_icon_x, _ch_icon_y + 8), 2)
                _ch_txt = f'Own {_req_ch} Chassis'
                _ch_font = TF.BODY_XS if TF.BODY_XS.size(_ch_txt)[0] <= dw - 48 else TF.BODY_MICRO
                screen.blit(_ch_font.render(_ch_txt, True, _ch_col), (dx + 32, _ry)); _ry += 24
            # Weapon prerequisite
            if _data.get("prereq_weapon"):
                from settings import WEAPONS
                _req_wid = _data["prereq_weapon"]
                _w_done = _req_wid in sd.get("unlocked_weapons", [])
                _w_col = CLR.GREEN if _w_done else CLR.RED
                _w_name = WEAPONS.get(_req_wid, {}).get("name", f"Weapon #{_req_wid}")
                _w_icon_x, _w_icon_y = dx + 18, _ry + 3
                if _w_done:
                    pygame.draw.polygon(screen, _w_col, [(_w_icon_x, _w_icon_y + 5), (_w_icon_x + 4, _w_icon_y + 10), (_w_icon_x + 10, _w_icon_y)])
                else:
                    pygame.draw.line(screen, _w_col, (_w_icon_x, _w_icon_y), (_w_icon_x + 8, _w_icon_y + 8), 2)
                    pygame.draw.line(screen, _w_col, (_w_icon_x + 8, _w_icon_y), (_w_icon_x, _w_icon_y + 8), 2)
                _wn_txt = f'Own {_w_name}'
                _wn_font = TF.BODY_XS if TF.BODY_XS.size(_wn_txt)[0] <= dw - 48 else TF.BODY_MICRO
                screen.blit(_wn_font.render(_wn_txt, True, _w_col), (dx + 32, _ry)); _ry += 24

            # Cost
            if st != "done":
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _cs = TF.BODY_SM.render("COST", True, CLR.DIM)
                screen.blit(_cs, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                _scraps = sd.get("scraps", 0)
                _cores = sd.get("data_cores", 0)
                _sc_col = CLR.GREEN if _scraps >= _data["scrap"] else CLR.RED
                _cc_col = CLR.GREEN if _cores >= _data["cores"] else CLR.RED
                # Scraps with icon
                pygame.draw.circle(screen, SCRAP_COLOR, (dx + 18, _ry + 8), 5)
                screen.blit(TF.BODY_XS.render(f'{_data["scrap"]} Scraps', True, _sc_col), (dx + 28, _ry))
                _ry += 20
                # Cores with icon
                pygame.draw.circle(screen, DATA_CORE_COLOR, (dx + 18, _ry + 8), 5)
                screen.blit(TF.BODY_XS.render(f'{_data["cores"]} Cores', True, _cc_col), (dx + 28, _ry))
                _ry += 20
                # Material costs (T3/T4 items)
                _mat_cost = _data.get("mats", {})
                _cel_inv = sd.get("celestial_inventory", {})
                for _mk, _mv in _mat_cost.items():
                    _mhave = _cel_inv.get(_mk, 0)
                    _mc_col = CLR.GREEN if _mhave >= _mv else CLR.RED
                    _MAT_ICON_COLS = {"Neutronium": (180, 200, 220), "Plasma Shard": (100, 180, 255), "Void Dust": (180, 130, 255), "Cryo Core": (100, 220, 255), "Solar Ember": (255, 180, 80)}
                    _mic = _MAT_ICON_COLS.get(_mk, (200, 200, 200))
                    pygame.draw.polygon(screen, _mic, [(dx + 18, _ry + 3), (dx + 23, _ry + 13), (dx + 13, _ry + 13)])
                    _mat_txt = f'{_mv} {_mk}'
                    _mat_font = TF.BODY_XS if TF.BODY_XS.size(_mat_txt)[0] <= dw - 44 else TF.BODY_MICRO
                    screen.blit(_mat_font.render(_mat_txt, True, _mc_col), (dx + 28, _ry))
                    _ry += 20
                _ry += 4

            # Gameplay effect section
            _eff_lines = _effect_lines(nd["name"])
            if _eff_lines and _ry < dy + dh - 100:
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _es = TF.BODY_SM.render("GAMEPLAY EFFECT", True, CLR.CYAN)
                screen.blit(_es, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                _eff_avail = dw - 28
                for _elbl, _eval_str, _ecol in _eff_lines[:6]:  # Cap at 6 lines
                    if _ry > dy + dh - 80: break
                    _lbl_s = TF.BODY_MICRO.render(_elbl, True, CLR.DIM)
                    _val_s = TF.BODY_MICRO.render(_eval_str, True, _ecol)
                    if _lbl_s.get_width() + _val_s.get_width() + 8 <= _eff_avail:
                        # Both fit on one line
                        screen.blit(_lbl_s, (dx + 14, _ry))
                        screen.blit(_val_s, (dx + dw - 14 - _val_s.get_width(), _ry))
                        _ry += TF.BODY_MICRO.get_height() + 2
                    else:
                        # Stack: label on top, value indented below
                        screen.blit(_lbl_s, (dx + 14, _ry))
                        _ry += TF.BODY_MICRO.get_height() + 1
                        screen.blit(_val_s, (dx + 24, _ry))
                        _ry += TF.BODY_MICRO.get_height() + 2
                _ry += 4

            # Weapon gate info
            _gates = _GATE_REVERSE.get(nd["name"], [])
            if _gates and _ry < dy + dh - 80:
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _gs = TF.BODY_SM.render("UNLOCKS WEAPON UPGRADE", True, CLR.GOLD)
                screen.blit(_gs, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                _max_w = dw - 42
                # Pick smallest font needed across ALL gate items so sizes match
                _gate_font = TF.BODY_XS
                for _wname, _gtype in _gates[:4]:
                    _glbl = GATE_LABELS.get(_gtype, _gtype)
                    _gtxt = f"{_wname}  {_glbl}"
                    if _gate_font.size(_gtxt)[0] > _max_w:
                        _gate_font = TF.BODY_MICRO; break
                for _wname, _gtype in _gates[:4]:
                    if _ry > dy + dh - 60: break
                    _glbl = GATE_LABELS.get(_gtype, _gtype)
                    _gtxt = f"{_wname}  {_glbl}"
                    # Small weapon icon before text
                    pygame.draw.rect(screen, CLR.GOLD, (dx + 14, _ry + 4, 8, 8), 0, 2)
                    # If even BODY_MICRO overflows, wrap to two lines
                    if _gate_font.size(_gtxt)[0] > _max_w:
                        _glines = self.app.ui.wrap_text(TF.BODY_MICRO, _gtxt, _max_w)
                        for _gl in _glines[:2]:
                            screen.blit(TF.BODY_MICRO.render(_gl, True, CLR.GOLD), (dx + 26, _ry))
                            _ry += TF.BODY_MICRO.get_height() + 1
                        _ry += 2
                    else:
                        _gts = _gate_font.render(_gtxt, True, CLR.GOLD)
                        screen.blit(_gts, (dx + 26, _ry))
                        _ry += _gate_font.get_height() + 3
                _ry += 4

            # Shop unlock info (research -> shop cross-reference)
            _shop_unlocks = _SHOP_GATE_REVERSE.get(nd["name"], [])
            if _shop_unlocks and _ry < dy + dh - 80:
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _shs = TF.BODY_SM.render("UNLOCKS IN SHOP", True, CLR.GREEN)
                screen.blit(_shs, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                for _shop_key in _shop_unlocks[:4]:
                    if _ry > dy + dh - 60: break
                    _shop_label = _shop_key.replace("_", " ").title()
                    _sh_done = _shop_key in sd.get("researched_items", []) or nd["name"] in sd.get("researched_items", [])
                    _sh_col = CLR.GREEN if nd["name"] in sd.get("researched_items", []) else CLR.ORANGE
                    pygame.draw.circle(screen, _sh_col, (dx + 18, _ry + 8), 4)
                    _sh_font = TF.BODY_XS if TF.BODY_XS.size(_shop_label)[0] <= dw - 44 else TF.BODY_MICRO
                    screen.blit(_sh_font.render(_shop_label, True, _sh_col), (dx + 28, _ry))
                    _ry += _sh_font.get_height() + 3
                _ry += 4

        elif _g == "WEAPONS":
            _wid = nd.get("wid")
            if _wid and st in ("owned", "max"):
                _lvl = nd.get("level", 0)
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _ss = TF.BODY_SM.render("STATS", True, CLR.DIM)
                screen.blit(_ss, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                _ry = t_stat_row(screen, dx + 12, _ry, dw - 28, "Level", f"{_lvl}/{WEAPON_MAX_LEVEL}", value_color=CLR.TEXT)
                _dmg_bonus = _lvl * 15
                if nd.get("evolved"):
                    _dmg_bonus += 50
                _ry = t_stat_row(screen, dx + 12, _ry, dw - 28, "DMG Bonus", f"+{_dmg_bonus}%",
                                 value_color=CLR.GREEN if _dmg_bonus > 0 else CLR.TEXT)
                t_draw_bar(screen, pygame.Rect(dx + 12, _ry, dw - 28, 10), _lvl / WEAPON_MAX_LEVEL, 1.0, cat_col)
                _ry += 18
                if nd.get("evolved") and _wid in EVOLVED_WEAPONS:
                    _ry += 4
                    _ps = TF.BODY_SM.render("EVOLVED PERK", True, CLR.GOLD)
                    screen.blit(_ps, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                    _perk = EVOLVED_WEAPONS[_wid].get("perk", "")
                    _plines = self.app.ui.wrap_text(TF.BODY_MICRO, _perk, dw - 28)
                    for _pl in _plines:
                        screen.blit(TF.BODY_MICRO.render(_pl, True, CLR.GOLD), (dx + 12, _ry))
                        _ry += TF.BODY_MICRO.get_height() + 1
                    _ry += 4

            # Research requirements for weapon upgrades
            _w_gates = WEAPON_RESEARCH_GATES.get(_wid, {})
            if _w_gates and _ry < dy + dh - 80:
                _researched = sd.get("researched_items", [])
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _rqs = TF.BODY_SM.render("UPGRADE PATH", True, CLR.GOLD)
                screen.blit(_rqs, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                for _gkey in ("lv2", "lv3", "lv4", "lv5", "lv6", "mastery"):
                    _gate_val = _w_gates.get(_gkey)
                    if not _gate_val or _ry > dy + dh - 60:
                        continue
                    _glbl = GATE_LABELS.get(_gkey, _gkey)
                    if isinstance(_gate_val, dict):
                        # L6 dual requirement
                        for _rk, _rname in _gate_val.items():
                            if not _rname or _ry > dy + dh - 60:
                                continue
                            _done = _rname in _researched
                            _ic_col = CLR.GREEN if _done else CLR.ORANGE
                            ix, iy = dx + 14, _ry + 4
                            if _done:
                                pygame.draw.polygon(screen, _ic_col, [(ix, iy + 5), (ix + 4, iy + 10), (ix + 10, iy)])
                            else:
                                pygame.draw.line(screen, _ic_col, (ix, iy), (ix + 8, iy + 8), 2)
                                pygame.draw.line(screen, _ic_col, (ix + 8, iy), (ix, iy + 8), 2)
                            _cross_tag = " [CROSS]" if _rk == "cross" else ""
                            _gtxt = f"{_glbl}{_cross_tag}: {_rname}"
                            _up_max_w = dw - 44
                            _up_col = CLR.GREEN if _done else CLR.ORANGE
                            if TF.BODY_MICRO.size(_gtxt)[0] > _up_max_w:
                                _up_lines = self.app.ui.wrap_text(TF.BODY_MICRO, _gtxt, _up_max_w)
                                for _ul in _up_lines[:2]:
                                    screen.blit(TF.BODY_MICRO.render(_ul, True, _up_col), (dx + 28, _ry))
                                    _ry += TF.BODY_MICRO.get_height() + 1
                                _ry += 2
                            else:
                                screen.blit(TF.BODY_MICRO.render(_gtxt, True, _up_col), (dx + 28, _ry))
                                _ry += TF.BODY_MICRO.get_height() + 3
                    else:
                        # Single requirement
                        _done = _gate_val in _researched
                        _ic_col = CLR.GREEN if _done else CLR.ORANGE
                        ix, iy = dx + 14, _ry + 4
                        if _done:
                            pygame.draw.polygon(screen, _ic_col, [(ix, iy + 5), (ix + 4, iy + 10), (ix + 10, iy)])
                        else:
                            pygame.draw.line(screen, _ic_col, (ix, iy), (ix + 8, iy + 8), 2)
                            pygame.draw.line(screen, _ic_col, (ix + 8, iy), (ix, iy + 8), 2)
                        # Mark cross-type gates (lv4 is always cross-type)
                        _cross_tag = " [CROSS]" if _gkey == "lv4" else ""
                        _gtxt = f"{_glbl}{_cross_tag}: {_gate_val}"
                        _up_max_w = dw - 44
                        _up_col = CLR.GREEN if _done else CLR.ORANGE
                        if TF.BODY_MICRO.size(_gtxt)[0] > _up_max_w:
                            _up_lines = self.app.ui.wrap_text(TF.BODY_MICRO, _gtxt, _up_max_w)
                            for _ul in _up_lines[:2]:
                                screen.blit(TF.BODY_MICRO.render(_ul, True, _up_col), (dx + 28, _ry))
                                _ry += TF.BODY_MICRO.get_height() + 1
                            _ry += 2
                        else:
                            screen.blit(TF.BODY_MICRO.render(_gtxt, True, _up_col), (dx + 28, _ry))
                            _ry += TF.BODY_MICRO.get_height() + 3
                _ry += 4

        elif _g == "CRAFTING":
            _recipe = nd["data"]
            _inv = sd.get("celestial_inventory", {})
            if st != "crafted":
                pygame.draw.line(screen, CLR.BORDER2, (dx + 12, _ry), (dx + dw - 12, _ry), 1); _ry += 6
                _ms = TF.BODY_SM.render("MATERIALS", True, CLR.DIM)
                screen.blit(_ms, (dx + 12, _ry)); _ry += TF.BODY_SM.get_height() + 2
                for _mat, _amt in _recipe["mats"].items():
                    _have = _inv.get(_mat, 0)
                    _col = CLR.GREEN if _have >= _amt else CLR.RED
                    _mc = CELESTIAL_MATERIALS.get(_mat, {}).get("color", (180, 180, 200))
                    pygame.draw.circle(screen, _mc, (dx + 18, _ry + 9), 5)
                    _mat_txt = f'{_mat}  {_have}/{_amt}'
                    _cmat_font = TF.BODY_XS if TF.BODY_XS.size(_mat_txt)[0] <= dw - 44 else TF.BODY_MICRO
                    screen.blit(_cmat_font.render(_mat_txt, True, _col), (dx + 28, _ry))
                    _ry += 20

        # Action button
        _btn_y = dy + dh - 44
        self._action_rect = pygame.Rect(dx + 12, _btn_y, dw - 24, 36)
        if st == "done" or st == "crafted":
            _ss = TF.BODY_SM.render("COMPLETE", True, CLR.GREEN)
            screen.blit(_ss, (dx + dw // 2 - _ss.get_width() // 2, _btn_y + 8))
        elif st == "max":
            _ss = TF.BODY_SM.render("FULLY EVOLVED", True, CLR.GOLD)
            screen.blit(_ss, (dx + dw // 2 - _ss.get_width() // 2, _btn_y + 8))
        elif st == "locked":
            if _g == "WEAPONS":
                _cost = nd["data"].get("cost", 0)
                _btn_r = pygame.Rect(dx + 12, _btn_y, dw - 24, 36)
                _btn_bg = CLR.mix(CLR.BG, 0.04)
                pygame.draw.rect(screen, _btn_bg, _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.BORDER2, _btn_r, 1, border_radius=4)
                _btn_s = TF.BODY_SM.render(f"BUY ({_cost}cr)", True, CLR.DIM)
                screen.blit(_btn_s, (_btn_r.centerx - _btn_s.get_width() // 2, _btn_r.centery - _btn_s.get_height() // 2))
            else:
                _btn_r = pygame.Rect(dx + 12, _btn_y, dw - 24, 36)
                _btn_bg = CLR.mix(CLR.BG, 0.04)
                pygame.draw.rect(screen, _btn_bg, _btn_r, border_radius=4)
                pygame.draw.rect(screen, CLR.BORDER2, _btn_r, 1, border_radius=4)
                _btn_s = TF.BODY_SM.render("LOCKED", True, CLR.DIM)
                screen.blit(_btn_s, (_btn_r.centerx - _btn_s.get_width() // 2, _btn_r.centery - _btn_s.get_height() // 2))
        else:
            # Available / owned
            if _g == "RESEARCH":
                _label = "RESEARCH"
                _col = CLR.GREEN
            elif _g == "WEAPONS":
                _lvl = nd.get("level", 0)
                _wid = nd.get("wid")
                if not (nd.get("wid") in sd.get("unlocked_weapons", [])):
                    _label = f'BUY ({nd["data"].get("cost", 0)}cr)'
                    _col = CLR.BLUE
                elif _lvl < WEAPON_MAX_LEVEL:
                    _next_lvl = _lvl + 1
                    if _next_lvl == WEAPON_MAX_LEVEL:
                        _cost = WEAPON_EVOLVE_COST
                        _label = f"EVOLVE to MK2 ({_cost}cr)"
                        _col = CLR.GOLD
                    else:
                        _cost = WEAPON_UPGRADE_COST * _next_lvl
                        _label = f"UPGRADE to Lv{_next_lvl} ({_cost}cr)"
                        _col = CLR.BLUE
                else:
                    _label = "MAX LEVEL"
                    _col = CLR.GREEN
            elif _g == "CRAFTING":
                _label = "CRAFT"
                _col = CLR.GREEN
            else:
                _label = "ACTION"
                _col = CLR.BLUE
            # Pulse when focused
            _focused = self.zone == 2
            _btn_r = pygame.Rect(dx + 12, _btn_y, dw - 24, 36)
            _btn_bg = CLR.mix(_col, 0.08) if True else CLR.mix(CLR.BG, 0.04)
            _btn_bc = _col
            pygame.draw.rect(screen, _btn_bg, _btn_r, border_radius=4)
            pygame.draw.rect(screen, _btn_bc, _btn_r, 2 if _focused else 1, border_radius=4)
            _btn_s = TF.BODY_SM.render(_label, True, _col)
            screen.blit(_btn_s, (_btn_r.centerx - _btn_s.get_width() // 2, _btn_r.centery - _btn_s.get_height() // 2))

    def _cat_color(self, cat):
        g = GROUPS[self.group]
        if g == "WEAPONS":
            return WEAPON_TYPE_COLORS.get(cat, LAB_TAG_COLORS.get(cat, (200, 200, 200)))
        elif g == "CHASSIS":
            return LAB_TAG_COLORS.get(cat, (150, 200, 255))
        elif g == "CRAFTING":
            return CRAFT_CAT_COLORS.get(cat, (180, 180, 200))
        return (150, 150, 150)

    def _cat_count(self, cat):
        """Return 'done/total' string for a category."""
        g = GROUPS[self.group]
        sd = self.app.save_data
        if g == "WEAPONS":
            # Count T1-T4 research items + weapons in this category
            researched = sd.get("researched_items", [])
            _r_total = sum(1 for d in RESEARCH_LAB.values() if d["tag"] == cat and d["tier"] < 5)
            _r_done = sum(1 for name, d in RESEARCH_LAB.items() if d["tag"] == cat and d["tier"] < 5 and name in researched)
            if cat in ("KINETIC", "ENERGY", "EXPLOSIVE", "ELEMENTAL"):
                unlocked = sd.get("unlocked_weapons", [])
                _w_total = sum(1 for wid, w in WEAPONS.items() if wid >= 10 and w.get("type") == cat)
                _w_done = sum(1 for wid, w in WEAPONS.items() if wid >= 10 and w.get("type") == cat and wid in unlocked)
                return f"{_r_done + _w_done}/{_r_total + _w_total}"
            return f"{_r_done}/{_r_total}"
        elif g == "CHASSIS":
            researched = sd.get("researched_items", [])
            total = sum(1 for d in RESEARCH_LAB.values() if d["tag"] == cat and d["tier"] < 5)
            done = sum(1 for name, d in RESEARCH_LAB.items() if d["tag"] == cat and d["tier"] < 5 and name in researched)
            return f"{done}/{total}"
        elif g == "CRAFTING":
            if cat == "MASTERY":
                researched = sd.get("researched_items", [])
                total = sum(1 for d in RESEARCH_LAB.values() if d["tier"] >= 5)
                done = sum(1 for name, d in RESEARCH_LAB.items() if d["tier"] >= 5 and name in researched)
                return f"{done}/{total}"
            crafted = sd.get("crafted_items", [])
            if cat == "DEVICES":
                total = sum(1 for r in WORKSHOP_RECIPES.values() if r["type"].startswith("device_"))
                done = sum(1 for n, r in WORKSHOP_RECIPES.items() if r["type"].startswith("device_") and n in crafted)
            else:
                total = sum(1 for r in WORKSHOP_RECIPES.values() if r["type"] == "blueprint")
                done = sum(1 for n, r in WORKSHOP_RECIPES.items() if r["type"] == "blueprint" and n in crafted)
            return f"{done}/{total}"
        return ""
