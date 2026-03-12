# -*- coding: utf-8 -*-
"""
Bit Blaster 2.0 - Research Effects
Maps every research item to its concrete numeric gameplay effect(s).
Provides aggregation function and weapon research gate requirements.
"""

# =============================================================================
# RESEARCH_EFFECTS - maps research name -> dict of effect keys
# =============================================================================

RESEARCH_EFFECTS = {

    # =========================================================================
    # KINETIC (20 + 4 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Rifled Barrels": {
        "kinetic_dmg": 0.08,
    },
    "Tungsten Tips": {
        "kinetic_velocity": 0.15,
    },
    "Extended Magazine": {
        "weapon_perk": {"railgun_ammo": 10, "shotgun_ammo": 10, "ricochet_disc_ammo": 10},
    },
    "Stabilized Recoil": {
        "kinetic_accuracy": 0.12,
    },
    "Hardened Slugs": {
        "weapon_perk": {"kinetic_vs_armored": 0.20},
    },

    # -- Tier 2 --
    "Hollow Points": {
        "weapon_perk": {"kinetic_vs_unarmored": 0.25},
    },
    "Fragmentation Tips": {
        "weapon_perk": {"shotgun_extra_pellets": 2},
    },
    "Magnetic Accelerator": {
        "weapon_perk": {"railgun_dmg_bonus": 0.30, "railgun_pierce": 1},
    },
    "Ricochet Enhancement": {
        "weapon_perk": {"ricochet_disc_extra_bounces": 3},
    },
    "Armor Piercing Core": {
        "weapon_perk": {"kinetic_armor_ignore": 0.25},
    },
    "Rapid Loader": {
        "kinetic_fire_rate": 0.15,
    },

    # -- Tier 3 --
    "Splitter Rounds": {
        "weapon_perk": {"kinetic_shatter_shards": 3},
    },
    "Railgun Overdrive": {
        "weapon_perk": {"railgun_double_shot": True, "railgun_ammo_cost_reduction": 0.50},
    },
    "Piercing Rounds": {
        "weapon_perk": {"kinetic_pierce": 1},
    },

    # -- Tier 4 --
    "Kinetic Storm": {
        "weapon_perk": {"kinetic_kill_counter_free_railgun": 5},
    },
    "Gatling Supremacy": {
        "weapon_perk": {"gatling_permanent_duration": True, "gatling_hp_bonus": 0.50},
    },

    # -- KINETIC additions --
    "Sabot Rounds": {
        "weapon_perk": {"kinetic_penetration_all": 0.10},
    },
    "Twin-Linked Barrels": {
        "weapon_perk": {"twin_needles_fire_rate": 0.20, "ram_driver_fire_rate": 0.20},
    },
    "Flechette Storm": {
        "weapon_perk": {"shotgun_pellet_pierce": 1},
    },
    "Mass Driver Array": {
        "weapon_perk": {"kinetic_projectile_size": 0.20},
    },

    # =========================================================================
    # ENERGY (20 + 4 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Focused Emitters": {
        "energy_dmg": 0.08,
    },
    "Capacitor Banks": {
        "energy_fire_rate": 0.10,
    },
    "Shield Bypass": {
        "weapon_perk": {"energy_vs_shielded": 0.15},
    },
    "Plasma Conduits": {
        "energy_velocity": 0.20,
    },
    "Beam Stabilizer": {
        "weapon_perk": {"phase_laser_accuracy": 0.12, "tesla_coil_accuracy": 0.12},
    },

    # -- Tier 2 --
    "Overloaded Capacitors": {
        "energy_dmg": 0.20,
        "weapon_perk": {"energy_overheat_rate": 0.05},
    },
    "Chain Conductor": {
        "weapon_perk": {"tesla_coil_extra_chains": 2},
    },
    "Photon Amplifier": {
        "weapon_perk": {"phase_laser_width": 0.40},
    },
    "Ion Cascade": {
        "weapon_perk": {"ion_disruptor_stun_spread": 2},
    },
    "Plasma Ignition": {
        "weapon_perk": {"plasma_caster_extra_bounces": 2, "plasma_caster_burn": True},
    },
    "Energy Recycler": {
        "weapon_perk": {"energy_kill_ammo_refund": 0.05},
    },

    # -- Tier 3 --
    "Chain Lightning": {
        "weapon_perk": {"energy_hit_chain_arc": 3},
    },
    "Quantum Beam": {
        "weapon_perk": {"phase_laser_ignore_armor": True},
    },
    "EMP Surge": {
        "weapon_perk": {"energy_kill_stun_shockwave": 1.0},
    },

    # -- Tier 4 --
    "Stellar Beam": {
        "weapon_perk": {"phase_laser_damage_triple_2s": True},
    },
    "Tesla Dominion": {
        "weapon_perk": {"tesla_coil_chain_all_400px": True},
    },

    # -- ENERGY additions --
    "Superconductive Coils": {
        "weapon_perk": {"energy_ammo_consumption_reduction": 0.10},
    },
    "Pulse Modulator": {
        "weapon_perk": {"pulse_blaster_dmg": 0.25, "command_pulse_dmg": 0.25},
    },
    "Beam Splitter": {
        "weapon_perk": {"phase_laser_split_beams": 2},
    },
    "Charged Particles": {
        "energy_crit_chance": 0.08,
    },

    # =========================================================================
    # EXPLOSIVE (20 + 4 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Blast Compound": {
        "explosive_dmg": 0.08,
    },
    "Expanded Warheads": {
        "explosive_blast_radius": 0.15,
    },
    "Guided Fins": {
        "weapon_perk": {"missile_pod_tracking": 0.25},
    },
    "Shaped Charges": {
        "weapon_perk": {"explosive_vs_armored": 0.20},
    },
    "Quick Fuse": {
        "explosive_fire_rate": 0.10,
    },

    # -- Tier 2 --
    "Cluster Payload": {
        "weapon_perk": {"cluster_bomb_extra_bomblets": 3},
    },
    "Homing Warheads": {
        "weapon_perk": {"missile_pod_extra_missiles": 2, "missile_pod_track_speed": 0.30},
    },
    "Napalm Gel": {
        "weapon_perk": {"napalm_pool_duration_mult": 2.0, "napalm_burn_bonus": 0.25},
    },
    "Chain Detonation": {
        "weapon_perk": {"explosive_kill_chain_chance": 0.30},
    },
    "Gravity Well Charge": {
        "weapon_perk": {"gravity_bomb_pull_radius": 0.50, "gravity_bomb_hold_time": 1.0},
    },
    "Flak Barrage": {
        "weapon_perk": {"flak_cannon_extra_rounds": 2},
    },

    # -- Tier 3 --
    "Shrapnel Storm": {
        "weapon_perk": {"explosive_kill_mini_bombs": 4},
    },
    "Thermobaric Warheads": {
        "weapon_perk": {"nuke_blast_radius_bonus": 100, "nuke_ignite_survivors": True},
    },
    "Proximity Fuse": {
        "weapon_perk": {"explosive_auto_detonate_near": True},
    },

    # -- Tier 4 --
    "Antimatter Payload": {
        "weapon_perk": {"nuke_damage_mult": 2.0, "nuke_vaporize_asteroids": True},
    },
    "Carpet Bombing": {
        "weapon_perk": {"missile_pod_salvo_count": 8, "missile_pod_wide_spread": True},
    },

    # -- EXPLOSIVE additions --
    "Blast Shielding": {
        "weapon_perk": {"explosive_self_damage_immune": True},
    },
    "Mortar Calibration": {
        "weapon_perk": {"siege_mortar_accuracy": 0.25, "heavy_cannon_accuracy": 0.25},
    },
    "Minefield Protocol": {
        "weapon_perk": {"gravity_bomb_mines_on_detonate": 3, "gravity_bomb_mine_duration": 10},
    },
    "Volatile Payload": {
        "weapon_perk": {"explosive_kill_double_blast_chance": 0.15},
    },

    # =========================================================================
    # ELEMENTAL (20 + 4 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Reactive Coating": {
        "elemental_dmg": 0.08,
    },
    "Freeze Compound": {
        "weapon_perk": {"cryo_caster_freeze_duration": 0.5},
    },
    "Acid Catalyst": {
        "weapon_perk": {"acid_pool_tick_dmg": 0.20},
    },
    "Nanite Seeds": {
        "weapon_perk": {"nanite_swarm_growth_rate": 0.15},
    },
    "Toxin Amplifier": {
        "weapon_perk": {"elemental_vs_swarm": 0.15},
    },

    # -- Tier 2 --
    "Deep Freeze": {
        "weapon_perk": {"frozen_enemy_vulnerability": 0.50},
    },
    "Plague Vector": {
        "weapon_perk": {"nanite_swarm_jump_on_kill": 2},
    },
    "Acid Rain": {
        "weapon_perk": {"acid_pool_radius": 0.40, "acid_pool_falls_above": True},
    },
    "Thermite Coating": {
        "weapon_perk": {"elemental_hit_burn": 3.0, "elemental_burn_tick_dmg": 2},
    },
    "Frost Chain": {
        "weapon_perk": {"frost_ray_freeze_spread": 2},
    },
    "Bio-Corrosion": {
        "weapon_perk": {"elemental_ignore_shield_armor": 0.30},
    },

    # -- Tier 3 --
    "Absolute Zero": {
        "weapon_perk": {"cryo_caster_instant_freeze": True, "frozen_shatter_on_death": True},
    },
    "Pandemic": {
        "weapon_perk": {"nanite_swarm_no_decay": True, "nanite_swarm_persist_waves": True},
    },
    "Acid Pools": {
        "weapon_perk": {"elemental_kill_acid_pool": True, "acid_pool_linger_time": 3.0, "acid_pool_linger_radius": 150},
    },

    # -- Tier 4 --
    "Elemental Mastery": {
        "weapon_perk": {"elemental_apply_all_effects": True},
    },
    "Primal Storm": {
        "weapon_perk": {"lightning_chain_targets": 12, "lightning_chain_random_element": True},
    },

    # -- ELEMENTAL additions --
    "Cryo Shards": {
        "weapon_perk": {"cryo_caster_ammo": 15, "frost_ray_ammo": 15},
    },
    "Venom Synthesis": {
        "weapon_perk": {"venom_spike_stack_dmg": 0.20},
    },
    "Spore Cloud": {
        "weapon_perk": {"nanite_swarm_heal_on_kill": 1},
    },
    "Corrosive Mist": {
        "weapon_perk": {"passive_elemental_aura_dps": 0.5, "passive_elemental_aura_range": 60},
    },

    # =========================================================================
    # OFFENSE (22 + 2 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Sharpened Sights": {
        "accuracy": 0.05,
    },
    "Power Coupling": {
        "all_dmg": 0.05,
    },
    "Quick Draw": {
        "weapon_perk": {"weapon_swap_speed": 0.30},
    },
    "Critical Eye": {
        "crit_chance": 0.03,
    },
    "Overclock Primer": {
        "fire_rate": 0.05,
    },
    "Bullet Velocity": {
        "bullet_velocity": 0.10,
    },

    # -- Tier 2 --
    "Overclock": {
        "fire_rate": 0.20,
    },
    "Heavy Caliber": {
        "all_dmg": 0.25,
        "bullet_velocity": -0.15,
    },
    "Precision Core": {
        "crit_chance": 0.05,
        "crit_dmg": 0.25,
    },
    "Weak Point Analysis": {
        "weapon_perk": {"dmg_vs_below_50_hp": 0.15},
    },
    "Multi-Kill Bonus": {
        "weapon_perk": {"kill_streak_dmg_per_kill_2s": 0.03, "kill_streak_dmg_max_stacks": 10},
    },
    "Damage Ramp": {
        "weapon_perk": {"consecutive_hit_dmg_bonus": 0.05},
    },

    # -- Tier 3 --
    "Execution Protocol": {
        "weapon_perk": {"execute_below_20_hp_mult": 3.0},
    },
    "Glass Cannon": {
        "all_dmg": 0.40,
        "max_health": -2,
    },
    "Adrenaline Rush": {
        "weapon_perk": {"rapid_kill_5_fire_rate_bonus": 0.30, "rapid_kill_5_duration": 5.0},
    },
    "Critical Cascade": {
        "weapon_perk": {"crit_chain_chance": 0.30},
    },

    # -- Tier 4 --
    "Annihilation Protocol": {
        "all_dmg": 0.15,
        "fire_rate": 0.15,
        "crit_chance": 0.10,
    },
    "Berserker Fury": {
        "weapon_perk": {"below_30_hp_dmg_mult": 2.0, "below_30_hp_fire_rate_mult": 2.0},
    },

    # -- OFFENSE additions --
    "Target Lock": {
        "weapon_perk": {"target_lock_hits": 5, "target_lock_dmg_bonus": 0.30},
    },
    "War Machine": {
        "weapon_perk": {"weapon_swap_no_fire_penalty": True},
    },

    # =========================================================================
    # DEFENSE (22 + 2 additions = 24)
    # =========================================================================

    # -- Tier 1 --
    "Reinforced Plating": {
        "max_health": 1,
    },
    "Impact Absorber": {
        "weapon_perk": {"collision_damage_reduction": 0.15},
    },
    "Emergency Bulkheads": {
        "weapon_perk": {"fatal_blow_survive_once_per_wave": True},
    },
    "Shield Capacitor": {
        "weapon_perk": {"shield_points_per_wave": 1},
    },
    "Damage Report": {
        "weapon_perk": {"damage_direction_indicator": True},
    },
    "Titanium Frame": {
        "damage_reduction": 0.05,
    },

    # -- Tier 2 --
    "Ablative Coating": {
        "weapon_perk": {"first_3_hits_damage_reduction": 0.50},
    },
    "Shield Generator": {
        "weapon_perk": {"shield_points_per_wave": 1, "shield_regen_interval": 30},
    },
    "Reactive Armor": {
        "weapon_perk": {"damage_taken_aoe_retaliate": 2},
    },
    "Hardlight Plating": {
        "weapon_perk": {"block_fatal_blow_per_wave": 1},
    },
    "Threat Matrix": {
        "weapon_perk": {"bullet_visualization_radius": 100},
    },
    "Nano Repair": {
        "weapon_perk": {"regen_hp_interval": 45, "regen_hp_amount": 1},
    },

    # -- Tier 3 --
    "Fortress Mode": {
        "weapon_perk": {"stationary_2s_damage_reduction": 0.50},
    },
    "Energy Absorption": {
        "weapon_perk": {"shield_block_ult_refund": 0.10},
    },
    "Damage Reflection": {
        "weapon_perk": {"damage_reflect_pct": 0.20},
    },
    "Last Stand": {
        "weapon_perk": {"survive_lethal_once_per_run": True},
    },

    # -- Tier 4 --
    "Phoenix Protocol": {
        "weapon_perk": {"revive_on_death": True, "revive_hp_pct": 0.50, "revive_invincibility": 5.0},
    },
    "Immortal Hull": {
        "weapon_perk": {"immortal_3s_after_damage": True, "immortal_cooldown": 20.0},
    },

    # -- DEFENSE additions --
    "Hull Integrity": {
        "weapon_perk": {"flat_damage_reduction": 1},
    },
    "Countermeasures": {
        "weapon_perk": {"projectile_jam_chance": 0.08},
    },

    # =========================================================================
    # MOBILITY (18 + 2 additions = 20)
    # =========================================================================

    # -- Tier 1 --
    "Thruster Boost": {
        "speed": 0.08,
    },
    "Quick Thrusters": {
        "weapon_perk": {"strafe_speed": 0.15},
    },
    "Dash Capacitor": {
        "dash_cooldown": -0.15,
    },
    "Evasive Maneuvers": {
        "weapon_perk": {"auto_dodge_chance": 0.05},
    },
    "Acceleration Gel": {
        "weapon_perk": {"acceleration_rate": 0.20},
    },

    # -- Tier 2 --
    "Afterburner": {
        "weapon_perk": {"afterburner_speed_boost": 0.50, "afterburner_drains": True},
    },
    "Phase Dash": {
        "weapon_perk": {"dash_invulnerability_extended": 0.50},
    },
    "Engine Trail": {
        "weapon_perk": {"dash_fire_trail": True, "dash_fire_trail_duration": 2.0, "dash_fire_trail_dps": 3},
    },
    "Combat Roll": {
        "weapon_perk": {"dash_distance": 0.30, "dash_backward_fire": True},
    },
    "Slipstream": {
        "weapon_perk": {"speed_no_enemies_200px": 0.20},
    },

    # -- Tier 3 --
    "Warp Drive": {
        "weapon_perk": {"dash_teleport": True, "dash_range": 0.80},
    },
    "Temporal Dodge": {
        "weapon_perk": {"phase_through_hit_chance": 0.10},
    },
    "Dash Strike": {
        "weapon_perk": {"dash_damage": 5},
    },

    # -- Tier 4 --
    "Quantum Tunneling": {
        "weapon_perk": {"dash_no_cooldown": True, "dash_ammo_cost": 5},
    },
    "Lightspeed": {
        "speed": 0.40,
        "weapon_perk": {"afterimages_shoot": True},
    },

    # -- MOBILITY additions --
    "Drift Control": {
        "weapon_perk": {"deceleration_rate": 0.30},
    },
    "Retreat Thrusters": {
        "weapon_perk": {"backward_speed_pct": 0.80},
    },

    # =========================================================================
    # DRONE (18 + 1 addition = 19)
    # =========================================================================

    # -- Tier 1 --
    "Drone Targeting": {
        "weapon_perk": {"drone_accuracy": 0.20},
    },
    "Drone Armor": {
        "weapon_perk": {"drone_hp": 2},
    },
    "Drone Speed": {
        "weapon_perk": {"drone_orbit_speed": 0.25},
    },
    "Drone Range": {
        "weapon_perk": {"drone_engagement_range": 100},
    },
    "Drone Damage": {
        "weapon_perk": {"drone_dmg": 0.20},
    },

    # -- Tier 2 --
    "Shield Drones": {
        "weapon_perk": {"shield_drone_block_interval": 15},
    },
    "Healing Drones": {
        "weapon_perk": {"drone_heal_hp_interval": 60},
    },
    "Assault Protocol": {
        "weapon_perk": {"drone_fire_rate": 0.30, "drone_prioritize_low_hp": True},
    },
    "Drone Swarm Tactics": {
        "weapon_perk": {"drone_focus_bonus_per_drone": 0.10},
    },
    "Salvage Drones": {
        "weapon_perk": {"drone_auto_collect_range": 80},
    },

    # -- Tier 3 --
    "Bomber Drones": {
        "weapon_perk": {"drone_explosive_charges": True},
    },
    "Stealth Drones": {
        "weapon_perk": {"drone_invisible": True, "drone_first_strike_mult": 2.0},
    },
    "Drone Commander Link": {
        "weapon_perk": {"drone_inherit_synergy": True},
    },

    # -- Tier 4 --
    "Autonomous Fleet": {
        "weapon_perk": {"drone_extra_count": 3, "drone_inherit_weapon_type": True},
    },
    "Hive Intelligence": {
        "weapon_perk": {"drone_auto_upgrade_per_5_waves": 1},
    },

    # -- DRONE additions --
    "Drone Recycler": {
        "weapon_perk": {"drone_kill_ammo_drop_chance": 0.10},
    },

    # =========================================================================
    # ULTIMATE (18 + 1 addition = 19)
    # =========================================================================

    # -- Tier 1 --
    "Ult Capacitor": {
        "ult_charge": 0.10,
    },
    "Ult Efficiency": {
        "ult_duration": 0.15,
    },
    "Kill Charger": {
        "weapon_perk": {"kill_ult_charge_bonus": 0.02},
    },
    "Ult Cooldown": {
        "weapon_perk": {"ult_recharge_start_sooner": 0.20},
    },
    "Emergency Ult": {
        "weapon_perk": {"fatal_damage_ult_charge": 0.25},
    },

    # -- Tier 2 --
    "Ult Overcharge": {
        "weapon_perk": {"ult_effect_bonus": 0.25},
    },
    "Double Cast": {
        "weapon_perk": {"ult_second_pulse_power": 0.50},
    },
    "Ult Synergy": {
        "weapon_perk": {"ult_active_weapon_dmg_bonus": 0.20},
    },
    "Boss Killer Charge": {
        "weapon_perk": {"ult_vs_boss": 0.50},
    },
    "Combo Charger": {
        "weapon_perk": {"combo_tier_3_ult_charge_per_tier": 0.05},
    },

    # -- Tier 3 --
    "Cascade Ult": {
        "weapon_perk": {"ult_kill_charge_refund": 0.20},
    },
    "Resonance Field": {
        "weapon_perk": {"ult_linger_duration": 3.0},
    },
    "Ult Nova": {
        "weapon_perk": {"ult_expire_aoe_burst": True, "ult_expire_aoe_radius": 200},
    },

    # -- Tier 4 --
    "Singularity Core": {
        "weapon_perk": {"ult_infinite_duration": True, "ult_charge_rate_penalty": -0.50},
    },
    "Transcendence": {
        "weapon_perk": {"full_ult_passive_dps_all": 2.0},
    },

    # -- ULTIMATE additions --
    "Ult Absorb": {
        "weapon_perk": {"damage_taken_ult_charge": 0.03},
    },

    # =========================================================================
    # ECONOMY (18)
    # =========================================================================

    # -- Tier 1 --
    "Scrap Collector": {
        "scrap_mult": 0.10,
    },
    "Credit Booster": {
        "credit_mult": 0.10,
    },
    "Material Scanner": {
        "weapon_perk": {"celestial_drop_rate": 0.10},
    },
    "Pickup Magnet": {
        "pickup_range": 0.30,
    },
    "Salvage Efficiency": {
        "weapon_perk": {"salvage_value": 0.15},
    },

    # -- Tier 2 --
    "Double Drop": {
        "weapon_perk": {"double_drop_chance": 0.10},
    },
    "Trade Routes": {
        "credit_mult": 0.20,
        "weapon_perk": {"shop_discount": 0.05},
    },
    "Rare Finder": {
        "weapon_perk": {"higher_tier_salvage": 0.15},
    },
    "Graviton Pull": {
        "pickup_range": 200,
        "weapon_perk": {"pickup_fly_speed": 0.20},
    },
    "Asteroid Prospector": {
        "weapon_perk": {"asteroid_material_drops": 0.25},
    },

    # -- Tier 3 --
    "Treasure Hunter": {
        "weapon_perk": {"elite_guaranteed_material": True},
    },
    "Cosmic Fortune": {
        "weapon_perk": {"all_drop_rates": 0.25, "shop_discount": 0.10},
    },
    "Material Converter": {
        "weapon_perk": {"material_transmute_3_to_1": True},
    },

    # -- Tier 4 --
    "Midas Touch": {
        "weapon_perk": {"kills_drop_credits": True, "all_resource_bonus": 0.50},
    },
    "Void Harvester": {
        "weapon_perk": {"boss_double_materials": True, "lost_elements_bonus": 0.50},
    },

    # =========================================================================
    # SURVIVAL (18 + 1 addition = 19)
    # =========================================================================

    # -- Tier 1 --
    "First Aid Kit": {
        "weapon_perk": {"health_pickup_bonus_hp": 1},
    },
    "Ammo Scavenger": {
        "weapon_perk": {"ammo_recovery_from_kills": 0.05},
    },
    "Hull Patch": {
        "weapon_perk": {"regen_hp_interval": 60, "regen_hp_amount": 1},
    },
    "Vampirism Primer": {
        "weapon_perk": {"kill_heal_chance": 0.03, "kill_heal_amount": 1},
    },
    "Survival Instinct": {
        "weapon_perk": {"speed_below_30_hp": 0.15},
    },

    # -- Tier 2 --
    "Vampirism": {
        "weapon_perk": {"kill_heal_per_n_kills": 15, "kill_heal_amount": 1},
    },
    "Nanobots": {
        "weapon_perk": {"regen_hp_interval": 45, "regen_hp_amount": 1},
    },
    "Ammo Fabricator": {
        "weapon_perk": {"ammo_regen_interval": 8, "ammo_regen_amount": 1},
    },
    "Combat Medic": {
        "weapon_perk": {"health_pickup_damage_immunity": 3.0},
    },
    "Desperation": {
        "weapon_perk": {"below_2_hp_dmg_bonus": 0.30, "below_2_hp_speed_bonus": 0.20},
    },

    # -- Tier 3 --
    "Blood Bank": {
        "weapon_perk": {"excess_heal_storage": 5, "auto_heal_on_damage": True},
    },
    "Regeneration Matrix": {
        "weapon_perk": {"regen_hp_interval": 20, "regen_hp_amount": 1},
    },
    "Ammo Infinity": {
        "weapon_perk": {"free_shot_chance": 0.15},
    },

    # -- Tier 4 --
    "Undying": {
        "weapon_perk": {"regen_hp_interval": 15, "regen_hp_amount": 1, "revive_once_per_run_hp": 3},
    },
    "Eternal Hunger": {
        "weapon_perk": {"every_kill_heals": 1, "vampire_chassis_kill_heal": 2},
    },

    # -- SURVIVAL additions --
    "Emergency Rations": {
        "start_items": ["health"],
    },

    # =========================================================================
    # COMBO (16 + 1 addition = 17)
    # =========================================================================

    # -- Tier 1 --
    "Combo Window": {
        "combo_decay": -0.50,
    },
    "Combo Credits": {
        "weapon_perk": {"combo_tier_credit_bonus": 25},
    },
    "Streak Shield": {
        "weapon_perk": {"combo_5_shield_point": 1},
    },
    "Multi-Kill Tracker": {
        "weapon_perk": {"combo_hud_display": True},
    },

    # -- Tier 2 --
    "Combo Damage": {
        "weapon_perk": {"combo_kill_dmg_bonus": 0.02, "combo_kill_dmg_max": 0.30},
    },
    "Combo Speed": {
        "weapon_perk": {"combo_3_speed_per_tier": 0.10},
    },
    "Combo Heal": {
        "weapon_perk": {"combo_5_heal_hp": 1},
    },
    "Combo Extension": {
        "weapon_perk": {"combo_timer_full_reset_on_kill": True},
    },
    "Bounty Combo": {
        "weapon_perk": {"combo_8_celestial_drop": True},
    },

    # -- Tier 3 --
    "Unstoppable Momentum": {
        "weapon_perk": {"combo_8_damage_immunity": True},
    },
    "Combo Ult Charge": {
        "weapon_perk": {"combo_20_full_ult": True},
    },

    # -- Tier 4 --
    "Combo Infinity": {
        "weapon_perk": {"combo_timer_never_expires_with_enemies": True},
    },
    "Godlike Ascension": {
        "weapon_perk": {"godlike_dmg_mult": 2.0, "godlike_speed_mult": 1.5, "godlike_regen_per_5s": 1},
    },

    # -- COMBO additions --
    "Combo Starter": {
        "weapon_perk": {"first_kill_combo_starts_at": 2},
    },

    # =========================================================================
    # SPECIALIST (16 + 1 addition = 17)
    # =========================================================================

    # -- Tier 1 --
    "Elite Scanner": {
        "weapon_perk": {"elite_hp_bar_visible": True},
    },
    "Boss Tracker": {
        "weapon_perk": {"boss_telegraph_early": 0.5},
    },
    "Armor Analyzer": {
        "weapon_perk": {"enemy_armor_type_display": True},
    },
    "Bounty Hunter": {
        "weapon_perk": {"elite_kill_credit_bonus": 0.50},
    },

    # -- Tier 2 --
    "Elite Slayer": {
        "weapon_perk": {"dmg_vs_elite": 0.25},
    },
    "Boss Breaker": {
        "weapon_perk": {"dmg_vs_boss": 0.20, "boss_summon_weaker": True},
    },
    "Shield Cracker": {
        "weapon_perk": {"all_vs_shielded": 0.15},
    },
    "Armor Breaker": {
        "weapon_perk": {"all_vs_armored": 0.15},
    },
    "Swarm Thinner": {
        "weapon_perk": {"all_vs_swarm": 0.20},
    },

    # -- Tier 3 --
    "Nemesis Protocol": {
        "weapon_perk": {"vendetta_dmg_vs_last_killer": 0.40},
    },
    "Titan Slayer": {
        "weapon_perk": {"dmg_vs_hp_above_20": 0.50, "boss_phase_stun": 2.0},
    },

    # -- Tier 4 --
    "Extinction Protocol": {
        "weapon_perk": {"dmg_vs_all_types": 0.30, "immune_takes_50_pct": True},
    },
    "Omega Hunter": {
        "weapon_perk": {"boss_kill_clear_minions": True},
    },

    # -- SPECIALIST additions --
    "Weak Spot Finder": {
        "weapon_perk": {"immune_deals_25_pct": True},
    },

    # =========================================================================
    # COPILOT (12)
    # =========================================================================

    # -- Tier 1 --
    "Copilot Link": {
        "weapon_perk": {"copilot_cooldown_reduction": 0.15},
    },
    "Copilot Armor": {
        "weapon_perk": {"copilot_invulnerable": True, "copilot_orbit_closer": True},
    },
    "Copilot Synergy": {
        "weapon_perk": {"copilot_dmg": 0.20},
    },

    # -- Tier 2 --
    "Vex Overdrive": {
        "weapon_perk": {"vex_strike_interval": 1.5},
    },
    "Mira Enhancement": {
        "weapon_perk": {"mira_scrap_triple": True},
    },
    "Jax Fortification": {
        "weapon_perk": {"jax_shield_radius_bonus": 50, "jax_shield_interval": 8},
    },
    "Kael Wrath": {
        "weapon_perk": {"kael_boss_dmg_bonus": 0.75, "kael_mark_weak_points": True},
    },
    "Dual Copilot Sync": {
        "weapon_perk": {"dual_copilot_ability_power": 0.25},
    },

    # -- Tier 3 --
    "Neural Overlink": {
        "weapon_perk": {"copilot_ability_double_trigger": True},
    },
    "Copilot Arsenal": {
        "weapon_perk": {"copilot_fires_chassis_weapon": True},
    },

    # =========================================================================
    # CHASSIS (17)
    # =========================================================================

    "Standard Mastery": {
        "weapon_perk": {"standard_no_weapon_type_restriction": True},
    },
    "Tank Mastery": {
        "weapon_perk": {"tank_device_effectiveness": 0.25, "aegis_core_duration": 3.0},
    },
    "Ninja Mastery": {
        "weapon_perk": {"ninja_dash_cooldown_halved": True, "death_blossom_range": 0.50},
    },
    "Vampire Mastery": {
        "weapon_perk": {"vampire_heal_per_n_kills": 10, "blood_nova_radius": 0.30},
    },
    "Berserker Mastery": {
        "weapon_perk": {"fury_chain_below_30_fire_rate": 0.50, "rage_mode_duration": 3.0},
    },
    "Sentinel Mastery": {
        "weapon_perk": {"guardian_ray_dmg": 0.30, "fortress_reflect": 0.50},
    },
    "Wraith Mastery": {
        "weapon_perk": {"phase_bolt_pierce": 2, "phase_shift_duration": 2.0},
    },
    "Commander Mastery": {
        "weapon_perk": {"command_pulse_tracking": 0.40, "swarm_strike_extra_drones": 3},
    },
    "Titan Mastery": {
        "weapon_perk": {"siege_mortar_blast_radius": 0.50, "orbital_cannon_dmg": 0.40},
    },
    "Phantom Mastery": {
        "weapon_perk": {"void_fang_stealth_bonus": 0.50, "void_rift_pull_radius_mult": 2.0},
    },
    "Harbinger Mastery": {
        "weapon_perk": {"hellfire_lance_burn_duration": 2.0, "doomsday_pulse_fire_pools": True},
    },
    "Corsair Mastery": {
        "weapon_perk": {"loot_blaster_credit_drops": 0.50, "plunder_storm_rains_ammo": True},
    },
    "Valkyrie Mastery": {
        "weapon_perk": {"holy_lance_execute_threshold": 0.60, "divine_shield_duration": 2.0},
    },
    "Scorpion Mastery": {
        "weapon_perk": {"venom_spike_explode_stacks": 4, "venom_burst_chain_targets": 3},
    },
    "Colossus Mastery": {
        "weapon_perk": {"siege_breaker_dmg": 0.30, "meteor_strike_extra_rocks": 2},
    },
    "Specter Mastery": {
        "weapon_perk": {"glitch_shot_confusion_duration": 2.0, "mirror_image_extra_decoy": 1},
    },
    "Juggernaut Mastery": {
        "weapon_perk": {"ram_driver_point_blank_mult": 4.0, "unstoppable_duration": 3.0},
    },

    # =========================================================================
    # MASTERY (22)
    # =========================================================================

    "Railgun Mastery": {
        "weapon_perk": {"railgun_penetrate_all": True, "railgun_armor_ignore": 0.30},
    },
    "Shotgun Mastery": {
        "weapon_perk": {"shotgun_extra_pellets": 3, "shotgun_point_blank_dmg": 0.50},
    },
    "Tesla Coil Mastery": {
        "weapon_perk": {"tesla_coil_extra_chains": 3, "tesla_coil_no_chain_decay": True},
    },
    "Phase Laser Mastery": {
        "weapon_perk": {"phase_laser_heat_dps_per_sec": 0.10},
    },
    "Missile Pod Mastery": {
        "weapon_perk": {"missile_pod_extra_missiles": 1, "missile_pod_track_speed": 0.30},
    },
    "Nuke Mastery": {
        "weapon_perk": {"nuke_radiation_zone": True, "nuke_radiation_dps": 3, "nuke_radiation_duration": 5.0, "nuke_stun_survivors": 2.0},
    },
    "Cryo-Caster Mastery": {
        "weapon_perk": {"cryo_caster_freeze_duration": 1.0, "frozen_dmg_bonus": 0.30},
    },
    "Nanite Swarm Mastery": {
        "weapon_perk": {"nanite_swarm_start_clouds": 2, "nanite_swarm_growth_rate": 0.25},
    },
    "Acid Pool Mastery": {
        "weapon_perk": {"acid_pool_radius": 0.30, "acid_pool_slow": 0.20},
    },
    "Flak Cannon Mastery": {
        "weapon_perk": {"flak_cannon_burst_count": 5, "flak_cannon_reload_speed": 0.25},
    },
    "Plasma Caster Mastery": {
        "weapon_perk": {"plasma_caster_extra_bounces": 2, "plasma_caster_bounce_dmg_bonus": 0.10},
    },
    "Ricochet Disc Mastery": {
        "weapon_perk": {"ricochet_disc_extra_bounces": 2, "ricochet_disc_return": True},
    },
    "Ion Disruptor Mastery": {
        "weapon_perk": {"ion_disruptor_stun_duration": 1.0, "ion_disruptor_stun_vulnerability": 0.20},
    },
    "Gravity Bomb Mastery": {
        "weapon_perk": {"gravity_bomb_pull": 0.40, "gravity_bomb_trapped_vulnerability": 0.25},
    },
    "Plasma Cutter Mastery": {
        "weapon_perk": {"plasma_cutter_range": 0.50, "plasma_cutter_asteroid_instant": True},
    },
    "Ion Cannon Mastery": {
        "weapon_perk": {"ion_cannon_charge_speed": 0.30, "ion_cannon_full_charge_pierce": True},
    },
    "Cluster Bomb Mastery": {
        "weapon_perk": {"cluster_bomb_extra_bomblets": 3, "cluster_bomb_homing": True},
    },
    "Napalm Mastery": {
        "weapon_perk": {"napalm_pool_duration_mult": 2.0, "napalm_fire_spread_on_death": True},
    },
    "Frost Ray Mastery": {
        "weapon_perk": {"frost_ray_instant_freeze": True, "frost_ray_shatter_aoe": True},
    },
    "Lightning Chain Mastery": {
        "weapon_perk": {"lightning_chain_extra_targets": 4, "lightning_chain_range": 0.50},
    },
    "Gatling Turret Mastery": {
        "weapon_perk": {"gatling_turret_duration": 15, "gatling_turret_inherit_bonus": 0.50},
    },
    "Asteroid Drill Mastery": {
        "weapon_perk": {"asteroid_drill_dmg_mult": 4.0, "asteroid_drill_guaranteed_material": True},
    },

    # =========================================================================
    # EXOTIC (21)
    # =========================================================================

    # -- Tier 2 --
    "Fusion Core": {
        "weapon_perk": {"energy_explosive_cross_bonus": 0.10},
    },
    "Kinetic-Elemental Bridge": {
        "weapon_perk": {"kinetic_hit_slow": 1.0, "elemental_penetration": 0.10},
    },
    "Scavenger Instinct": {
        "weapon_perk": {"credits_per_100_heal_1hp": True},
    },
    "Drone-Weapon Sync": {
        "weapon_perk": {"drone_focus_player_target": True, "drone_dmg": 0.15},
    },
    "Ult-Dash Link": {
        "weapon_perk": {"dash_ult_charge": 0.05},
    },
    "Shield-Weapon Cycle": {
        "weapon_perk": {"shield_break_next_3_shots_bonus": 0.50},
    },
    "Combo-Economy Loop": {
        "weapon_perk": {"combo_tier_credit_bonus_pct": 0.10},
    },

    # -- Tier 3 --
    "Elemental Fusion": {
        "weapon_perk": {"dual_elemental_weapons_bonus": 0.30},
    },
    "Copilot-Drone Network": {
        "weapon_perk": {"copilot_commands_drones": True},
    },
    "Material Resonance": {
        "weapon_perk": {"unique_material_dmg_bonus": 0.03, "unique_material_dmg_max": 0.15},
    },
    "Kill Chain Reactor": {
        "weapon_perk": {"ult_kill_extend_duration": 0.3, "ult_kill_extend_max": 5.0},
    },
    "Weapon Type Mastery": {
        "weapon_perk": {"all_3_different_types_bonus": 0.20},
    },
    "Volatile Shields": {
        "weapon_perk": {"shield_deplete_aoe_dmg": 8, "shield_deplete_aoe_radius": 200},
    },
    "Perfect Wave Engine": {
        "weapon_perk": {"perfect_wave_multiplier": 5.0},
    },

    # -- Tier 4 --
    "Quantum Entanglement": {
        "weapon_perk": {"all_bonuses_share_25_pct": True},
    },
    "Entropy Engine": {
        "weapon_perk": {"random_bonus_every_30s": True},
    },
    "Cosmic Convergence": {
        "weapon_perk": {"tier_1_2_bonuses_doubled": True},
    },
    "Omega Protocol": {
        "weapon_perk": {"all_weapons_plus_1_tier": True, "all_chassis_plus_1_stat": True},
    },
    "Singularity Drive": {
        "weapon_perk": {"kills_pull_enemies_inward": True},
    },
    "Ascendant Form": {
        "max_health_mult": 2.0,
        "all_dmg": 0.25,
        "weapon_perk": {"glow_effect": True},
    },
    "The Final Theorem": {
        "weapon_perk": {"all_research_permanently_active": True},
    },

    # =============================================
    # SUPER HULL RESEARCH CHAIN EFFECTS
    # =============================================

    # --- SIEGE TITAN chain ---
    "Hull Reinforcement Fundamentals": {
        "max_health": 1,
    },
    "Gravitonic Field Theory": {
        "weapon_perk": {"damage_reduction": 0.03},
    },
    "Mass Singularity Engine": {
        "pickup_range": 0.30,
    },
    "Titan Protocols": {
        "weapon_perk": {"super_hull_unlock": "Titan"},
    },

    # --- WAR JUGGERNAUT chain ---
    "Impact Dynamics": {
        "weapon_perk": {"collision_dmg": 0.10},
    },
    "Kinetic Amplification Matrix": {
        "weapon_perk": {"ram_dmg": 0.15},
    },
    "Shockwave Resonator": {
        "weapon_perk": {"ram_shockwave": True, "ram_shockwave_radius": 30, "ram_shockwave_dmg": 1},
    },
    "Juggernaut Protocols": {
        "weapon_perk": {"super_hull_unlock": "Juggernaut"},
    },

    # --- SWARM ADMIRAL chain ---
    "Drone Firmware Alpha": {
        "weapon_perk": {"drone_fire_rate": 0.10},
    },
    "Neural Swarm Link": {
        "weapon_perk": {"drone_shared_targeting": True},
    },
    "Hive Detonation Protocol": {
        "weapon_perk": {"drone_death_explode": True, "drone_death_explode_dmg": 5},
    },
    "Swarm Protocols": {
        "weapon_perk": {"super_hull_unlock": "Drone Commander"},
    },

    # --- INFERNAL HARBINGER chain ---
    "Thermal Containment Basics": {
        "weapon_perk": {"burn_aura_dmg": 0.10},
    },
    "Plasma Ignition System": {
        "weapon_perk": {"burn_duration": 0.20},
    },
    "Inferno Catalyst": {
        "weapon_perk": {"burn_spread": True, "burn_spread_radius": 50},
    },
    "Harbinger Protocols": {
        "weapon_perk": {"super_hull_unlock": "Harbinger"},
    },

    # --- VOID WRAITH chain ---
    "Phase Frequency Analysis": {
        "weapon_perk": {"phase_duration": 0.5},
    },
    "Dimensional Echo Theory": {
        "weapon_perk": {"dash_afterimage": True, "dash_afterimage_dmg": 2},
    },
    "Void Projection Engine": {
        "weapon_perk": {"phase_exit_burst": True},
    },
    "Wraith Protocols": {
        "weapon_perk": {"super_hull_unlock": "Wraith"},
    },

    # --- GUIDED LASER ARRAY chain ---
    "Beam Focus Optics": {
        "weapon_perk": {"energy_accuracy": 0.05},
    },
    "Target Lock Algorithms": {
        "weapon_perk": {"tracked_target_dmg": 0.08},
    },
    "Guided Beam Prototype": {
        "weapon_perk": {"guided_laser_unlocked": True},
    },

    # --- Deployable Device Research Effects ---
    "Warhead Guidance Systems": {
        "weapon_perk": {"explosive_accuracy": 0.08},
    },
    "Missile Battery Blueprint": {
        "weapon_perk": {"missile_battery_unlocked": True},
    },
    "Arc Conductor Theory": {
        "weapon_perk": {"energy_chain_range": 0.08},
    },
    "Tesla Pylon Blueprint": {
        "weapon_perk": {"tesla_pylon_unlocked": True},
    },
    "Defensive Drone Protocols": {
        "weapon_perk": {"shield_recharge_rate": 0.05},
    },
    "Shield Drone Blueprint": {
        "weapon_perk": {"shield_drone_unlocked": True},
    },
    "Thermal Projector Design": {
        "weapon_perk": {"burn_damage": 0.08},
    },
    "Flame Sentry Blueprint": {
        "weapon_perk": {"flame_sentry_unlocked": True},
    },
}


# =============================================================================
# AGGREGATION FUNCTION
# =============================================================================

def get_research_bonuses(researched_items):
    """
    Given a list/set of researched item names, aggregate all their effects
    into a single bonus dict.

    Returns a dict with:
      - Simple numeric keys summed (e.g. kinetic_dmg, fire_rate, crit_chance)
      - 'weapon_perk' merged into one dict (later values override earlier for booleans;
        numeric values are summed if same key appears)
      - 'start_items' merged into one list
      - 'max_health' summed as int
      - 'max_health_mult' multiplied together

    Example usage:
        bonuses = get_research_bonuses(save_data["researched"])
        kinetic_bonus = bonuses.get("kinetic_dmg", 0)
        perks = bonuses.get("weapon_perk", {})
    """
    # Summable float/int keys
    SUMMABLE_KEYS = {
        "kinetic_dmg", "energy_dmg", "explosive_dmg", "elemental_dmg",
        "all_dmg",
        "kinetic_fire_rate", "energy_fire_rate", "explosive_fire_rate",
        "fire_rate",
        "kinetic_velocity", "energy_velocity",
        "kinetic_accuracy", "energy_crit_chance",
        "bullet_velocity",
        "accuracy",
        "crit_chance", "crit_dmg",
        "max_health",
        "shield_duration", "damage_reduction",
        "speed",
        "dash_cooldown",
        "pickup_range",
        "ult_charge", "ult_duration",
        "combo_decay",
        "scrap_mult", "credit_mult",
        "ammo_bonus",
        "explosive_blast_radius",
    }

    result = {}
    merged_perks = {}
    merged_start_items = []
    max_health_mults = []

    for item_name in researched_items:
        effects = RESEARCH_EFFECTS.get(item_name)
        if effects is None:
            continue

        for key, value in effects.items():
            if key == "weapon_perk":
                # Merge weapon perks
                for perk_key, perk_val in value.items():
                    if isinstance(perk_val, bool):
                        merged_perks[perk_key] = perk_val
                    elif isinstance(perk_val, (int, float)):
                        merged_perks[perk_key] = merged_perks.get(perk_key, 0) + perk_val
                    else:
                        merged_perks[perk_key] = perk_val

            elif key == "start_items":
                merged_start_items.extend(value)

            elif key == "max_health_mult":
                max_health_mults.append(value)

            elif key in SUMMABLE_KEYS:
                result[key] = result.get(key, 0) + value
                # Keep max_health as int if it was int
                if key == "max_health":
                    result[key] = int(result[key])

            else:
                # Unknown key -- still sum if numeric, else store
                if isinstance(value, (int, float)):
                    result[key] = result.get(key, 0) + value
                else:
                    result[key] = value

    if merged_perks:
        result["weapon_perk"] = merged_perks

    if merged_start_items:
        result["start_items"] = merged_start_items

    if max_health_mults:
        combined = 1.0
        for m in max_health_mults:
            combined *= m
        result["max_health_mult"] = combined

    return result


# =============================================================================
# RESEARCH SUMMARY FORMATTER — for in-game HUD display
# =============================================================================

# Category colours: (r, g, b) — matches CLR constants in ui_theme.py
_CAT_DAMAGE  = (255, 23, 68)     # red
_CAT_DEFENSE = (68, 138, 255)    # blue
_CAT_MOVE    = (0, 230, 118)     # green
_CAT_ECON    = (255, 215, 64)    # gold
_CAT_COMBAT  = (0, 229, 255)     # cyan
_CAT_ULT     = (206, 147, 216)   # purple

# Map bonus keys to (display_label, category_color, is_percent)
_BONUS_DISPLAY = {
    "kinetic_dmg":         ("Kinetic Damage",    _CAT_DAMAGE, True),
    "energy_dmg":          ("Energy Damage",     _CAT_DAMAGE, True),
    "explosive_dmg":       ("Explosive Damage",  _CAT_DAMAGE, True),
    "elemental_dmg":       ("Elemental Damage",  _CAT_DAMAGE, True),
    "all_dmg":             ("All Damage",        _CAT_DAMAGE, True),
    "fire_rate":           ("Fire Rate",         _CAT_COMBAT, True),
    "kinetic_fire_rate":   ("Kinetic Fire Rate", _CAT_COMBAT, True),
    "energy_fire_rate":    ("Energy Fire Rate",  _CAT_COMBAT, True),
    "explosive_fire_rate": ("Explosive Fire Rate", _CAT_COMBAT, True),
    "bullet_velocity":     ("Bullet Velocity",   _CAT_COMBAT, True),
    "kinetic_velocity":    ("Kinetic Velocity",  _CAT_COMBAT, True),
    "energy_velocity":     ("Energy Velocity",   _CAT_COMBAT, True),
    "crit_chance":         ("Crit Chance",       _CAT_DAMAGE, True),
    "crit_dmg":            ("Crit Damage",       _CAT_DAMAGE, True),
    "energy_crit_chance":  ("Energy Crit",       _CAT_DAMAGE, True),
    "max_health":          ("Max Health",        _CAT_DEFENSE, False),
    "max_health_mult":     ("Health Multiplier", _CAT_DEFENSE, True),
    "shield_duration":     ("Shield Duration",   _CAT_DEFENSE, True),
    "damage_reduction":    ("Damage Reduction",  _CAT_DEFENSE, True),
    "speed":               ("Movement Speed",    _CAT_MOVE, True),
    "dash_cooldown":       ("Dash Cooldown",     _CAT_MOVE, True),
    "pickup_range":        ("Pickup Range",      _CAT_MOVE, True),
    "ammo_bonus":          ("Ammo Capacity",     _CAT_COMBAT, False),
    "explosive_blast_radius": ("Blast Radius",   _CAT_COMBAT, True),
    "ult_charge":          ("Ult Charge Rate",   _CAT_ULT, True),
    "ult_duration":        ("Ult Duration",      _CAT_ULT, True),
    "combo_decay":         ("Combo Duration",    _CAT_ECON, True),
    "scrap_mult":          ("Scrap Bonus",       _CAT_ECON, True),
    "credit_mult":         ("Credit Bonus",      _CAT_ECON, True),
    "kinetic_accuracy":    ("Kinetic Accuracy",  _CAT_COMBAT, True),
    "accuracy":            ("Accuracy",          _CAT_COMBAT, True),
}


def format_research_summary(r_bonus):
    """Convert r_bonus dict to displayable (label, color) lines for HUD.
    Returns list of (text_string, (r,g,b)) tuples, sorted by magnitude."""
    lines = []
    for key, value in r_bonus.items():
        if key in ("weapon_perk", "start_items"):
            continue
        if key == "max_health_mult" and value <= 1.0:
            continue
        if isinstance(value, (int, float)) and value == 0:
            continue
        info = _BONUS_DISPLAY.get(key)
        if info is None:
            continue
        label, color, is_pct = info
        if is_pct:
            if key == "max_health_mult":
                pct = int((value - 1.0) * 100)
            else:
                pct = int(value * 100)
            if pct == 0:
                continue
            text = f"+{pct}% {label}"
        else:
            iv = int(value)
            if iv == 0:
                continue
            text = f"+{iv} {label}"
        lines.append((text, color, abs(value)))
    # Sort by magnitude descending so biggest bonuses show first
    lines.sort(key=lambda x: x[2], reverse=True)
    return [(text, color) for text, color, _ in lines]


def format_research_badges(r_bonus):
    """Return short badge labels for HUD display (max 6).
    Returns list of (short_label, (r,g,b)) tuples."""
    _SHORT = {
        "kinetic_dmg": "KIN", "energy_dmg": "NRG", "explosive_dmg": "EXP",
        "elemental_dmg": "ELM", "all_dmg": "DMG",
        "fire_rate": "ROF", "kinetic_fire_rate": "K.ROF", "energy_fire_rate": "E.ROF",
        "crit_chance": "CRIT", "crit_dmg": "C.DMG",
        "max_health": "HP", "damage_reduction": "DR",
        "shield_duration": "SHLD", "speed": "SPD", "dash_cooldown": "DASH",
        "pickup_range": "RNG", "ammo_bonus": "AMMO",
        "ult_charge": "ULT", "ult_duration": "ULT.D",
        "combo_decay": "COMBO", "scrap_mult": "SCRAP", "credit_mult": "CRED",
        "bullet_velocity": "VEL", "explosive_blast_radius": "AOE",
    }
    badges = []
    for key, value in r_bonus.items():
        if key in ("weapon_perk", "start_items", "max_health_mult"):
            continue
        if not isinstance(value, (int, float)) or value == 0:
            continue
        short = _SHORT.get(key)
        if short is None:
            continue
        info = _BONUS_DISPLAY.get(key)
        color = info[1] if info else _CAT_COMBAT
        is_pct = info[2] if info else True
        if is_pct:
            pct = int(value * 100)
            if pct == 0:
                continue
            label = f"+{pct}% {short}"
        else:
            iv = int(value)
            if iv == 0:
                continue
            label = f"+{iv} {short}"
        badges.append((label, color, abs(value)))
    badges.sort(key=lambda x: x[2], reverse=True)
    return [(label, color) for label, color, _ in badges[:6]]


# =============================================================================
# WEAPON_RESEARCH_GATES
# Maps shared weapon IDs to research items required at upgrade tiers.
# L0->L1: No research (credits only, accessibility)
# L1->L2: T1 from own weapon type
# L2->L3: T2 from own type (existing)
# L3->L4: T1 from DIFFERENT type (cross-type dependency)
# L4->L5: T3 from own type (existing)
# L5->L6: dict {"primary": T4 own-type, "cross": T1 from another type} = MK2 Evolution
# mastery: MASTERY category research
#
# Cross-type L4 mapping:
#   KINETIC  -> DEFENSE T1  (armor knowledge -> better bullets)
#   ENERGY   -> OFFENSE T1  (combat knowledge -> better beams)
#   EXPLOSIVE-> MOBILITY T1 (movement knowledge -> better targeting)
#   ELEMENTAL-> SURVIVAL T1 (biology knowledge -> better elements)
#
# Cross-type L6 mapping:
#   KINETIC  -> ENERGY T1    ENERGY   -> ELEMENTAL T1
#   EXPLOSIVE-> KINETIC T1   ELEMENTAL-> EXPLOSIVE T1
# =============================================================================

WEAPON_RESEARCH_GATES = {

    # --- KINETIC weapons ---

    10: {  # Railgun
        "lv2": "Rifled Barrels",
        "lv3": "Magnetic Accelerator",
        "lv4": "Reinforced Plating",
        "lv5": "Railgun Overdrive",
        "lv6": {"primary": "Kinetic Storm", "cross": "Focused Emitters"},
        "mastery": "Railgun Mastery",
    },
    11: {  # Shotgun
        "lv2": "Hardened Slugs",
        "lv3": "Fragmentation Tips",
        "lv4": "Impact Absorber",
        "lv5": "Flechette Storm",
        "lv6": {"primary": "Kinetic Storm", "cross": "Capacitor Banks"},
        "mastery": "Shotgun Mastery",
    },
    21: {  # Ricochet Disc
        "lv2": "Tungsten Tips",
        "lv3": "Ricochet Enhancement",
        "lv4": "Emergency Bulkheads",
        "lv5": "Piercing Rounds",
        "lv6": {"primary": "Kinetic Storm", "cross": "Shield Bypass"},
        "mastery": "Ricochet Disc Mastery",
    },
    19: {  # Flak Cannon
        "lv2": "Stabilized Recoil",
        "lv3": "Flak Barrage",
        "lv4": "Shield Capacitor",
        "lv5": "Splitter Rounds",
        "lv6": {"primary": "Gatling Supremacy", "cross": "Plasma Conduits"},
        "mastery": "Flak Cannon Mastery",
    },
    38: {  # Gatling Turret
        "lv2": "Extended Magazine",
        "lv3": "Rapid Loader",
        "lv4": "Titanium Frame",
        "lv5": "Gatling Supremacy",
        "lv6": {"primary": "Kinetic Storm", "cross": "Beam Stabilizer"},
        "mastery": "Gatling Turret Mastery",
    },
    39: {  # Asteroid Drill
        "lv2": "Tungsten Tips",
        "lv3": "Armor Piercing Core",
        "lv4": "Damage Report",
        "lv5": "Piercing Rounds",
        "lv6": {"primary": "Gatling Supremacy", "cross": "Focused Emitters"},
        "mastery": "Asteroid Drill Mastery",
    },

    # --- ENERGY weapons ---

    12: {  # Tesla Coil
        "lv2": "Focused Emitters",
        "lv3": "Chain Conductor",
        "lv4": "Sharpened Sights",
        "lv5": "Chain Lightning",
        "lv6": {"primary": "Tesla Dominion", "cross": "Reactive Coating"},
        "mastery": "Tesla Coil Mastery",
    },
    13: {  # Phase Laser
        "lv2": "Beam Stabilizer",
        "lv3": "Photon Amplifier",
        "lv4": "Power Coupling",
        "lv5": "Quantum Beam",
        "lv6": {"primary": "Stellar Beam", "cross": "Freeze Compound"},
        "mastery": "Phase Laser Mastery",
    },
    20: {  # Plasma Caster
        "lv2": "Plasma Conduits",
        "lv3": "Plasma Ignition",
        "lv4": "Quick Draw",
        "lv5": "Chain Lightning",
        "lv6": {"primary": "Tesla Dominion", "cross": "Acid Catalyst"},
        "mastery": "Plasma Caster Mastery",
    },
    22: {  # Ion Disruptor
        "lv2": "Capacitor Banks",
        "lv3": "Ion Cascade",
        "lv4": "Critical Eye",
        "lv5": "EMP Surge",
        "lv6": {"primary": "Tesla Dominion", "cross": "Toxin Amplifier"},
        "mastery": "Ion Disruptor Mastery",
    },
    32: {  # Plasma Cutter
        "lv2": "Shield Bypass",
        "lv3": "Overloaded Capacitors",
        "lv4": "Overclock Primer",
        "lv5": "Quantum Beam",
        "lv6": {"primary": "Stellar Beam", "cross": "Nanite Seeds"},
        "mastery": "Plasma Cutter Mastery",
    },
    33: {  # Ion Cannon
        "lv2": "Focused Emitters",
        "lv3": "Overloaded Capacitors",
        "lv4": "Bullet Velocity",
        "lv5": "EMP Surge",
        "lv6": {"primary": "Tesla Dominion", "cross": "Reactive Coating"},
        "mastery": "Ion Cannon Mastery",
    },
    37: {  # Lightning Chain
        "lv2": "Plasma Conduits",
        "lv3": "Chain Conductor",
        "lv4": "Sharpened Sights",
        "lv5": "Chain Lightning",
        "lv6": {"primary": "Tesla Dominion", "cross": "Nanite Seeds"},
        "mastery": "Lightning Chain Mastery",
    },

    # --- EXPLOSIVE weapons ---

    14: {  # Missile Pod
        "lv2": "Guided Fins",
        "lv3": "Homing Warheads",
        "lv4": "Thruster Boost",
        "lv5": "Shrapnel Storm",
        "lv6": {"primary": "Carpet Bombing", "cross": "Rifled Barrels"},
        "mastery": "Missile Pod Mastery",
    },
    15: {  # Nuke
        "lv2": "Blast Compound",
        "lv3": "Napalm Gel",
        "lv4": "Evasive Maneuvers",
        "lv5": "Thermobaric Warheads",
        "lv6": {"primary": "Antimatter Payload", "cross": "Hardened Slugs"},
        "mastery": "Nuke Mastery",
    },
    23: {  # Gravity Bomb
        "lv2": "Shaped Charges",
        "lv3": "Gravity Well Charge",
        "lv4": "Quick Thrusters",
        "lv5": "Shrapnel Storm",
        "lv6": {"primary": "Antimatter Payload", "cross": "Stabilized Recoil"},
        "mastery": "Gravity Bomb Mastery",
    },
    34: {  # Cluster Bomb
        "lv2": "Expanded Warheads",
        "lv3": "Cluster Payload",
        "lv4": "Dash Capacitor",
        "lv5": "Proximity Fuse",
        "lv6": {"primary": "Carpet Bombing", "cross": "Tungsten Tips"},
        "mastery": "Cluster Bomb Mastery",
    },
    35: {  # Napalm Launcher
        "lv2": "Quick Fuse",
        "lv3": "Napalm Gel",
        "lv4": "Acceleration Gel",
        "lv5": "Thermobaric Warheads",
        "lv6": {"primary": "Antimatter Payload", "cross": "Extended Magazine"},
        "mastery": "Napalm Mastery",
    },

    # --- ELEMENTAL weapons ---

    16: {  # Cryo-Caster
        "lv2": "Freeze Compound",
        "lv3": "Deep Freeze",
        "lv4": "First Aid Kit",
        "lv5": "Absolute Zero",
        "lv6": {"primary": "Elemental Mastery", "cross": "Blast Compound"},
        "mastery": "Cryo-Caster Mastery",
    },
    17: {  # Nanite Swarm
        "lv2": "Nanite Seeds",
        "lv3": "Plague Vector",
        "lv4": "Ammo Scavenger",
        "lv5": "Pandemic",
        "lv6": {"primary": "Primal Storm", "cross": "Guided Fins"},
        "mastery": "Nanite Swarm Mastery",
    },
    18: {  # Acid Pool
        "lv2": "Acid Catalyst",
        "lv3": "Acid Rain",
        "lv4": "Hull Patch",
        "lv5": "Acid Pools",
        "lv6": {"primary": "Elemental Mastery", "cross": "Shaped Charges"},
        "mastery": "Acid Pool Mastery",
    },
    36: {  # Frost Ray
        "lv2": "Reactive Coating",
        "lv3": "Frost Chain",
        "lv4": "Survival Instinct",
        "lv5": "Absolute Zero",
        "lv6": {"primary": "Elemental Mastery", "cross": "Expanded Warheads"},
        "mastery": "Frost Ray Mastery",
    },
}

# ===================================================================
# WEAPON PURCHASE GATES
# Maps shared weapon IDs (>= 10) to the research item required before
# the weapon can be PURCHASED in the Armory. Derived from each weapon's
# "lv2" gate (always a T1 item from the weapon's own damage type).
# ===================================================================
WEAPON_PURCHASE_GATES = {w_id: gates["lv2"] for w_id, gates in WEAPON_RESEARCH_GATES.items() if "lv2" in gates}
