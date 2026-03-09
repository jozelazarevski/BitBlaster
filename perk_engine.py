# -*- coding: utf-8 -*-
"""
Bit Blaster 2.0 - Perk Engine
Consumes the merged weapon_perk dict from get_research_bonuses() and provides
gameplay hooks. Called by PlayingState at fire, hit, kill, and tick events.

All values are pre-cached at init for zero-alloc per-frame performance.
"""


class PerkEngine:
    """Consumes aggregated weapon_perk dict and exposes typed gameplay hooks."""

    __slots__ = ('_p',
                 # --- Ammo bonuses ---
                 'railgun_ammo', 'shotgun_ammo', 'ricochet_disc_ammo',
                 'missile_pod_ammo', 'nuke_ammo', 'cryo_caster_ammo',
                 'frost_ray_ammo',
                 # --- Fire modifiers (per-shot) ---
                 'shotgun_extra_pellets', 'tesla_coil_extra_chains',
                 'ricochet_disc_extra_bounces', 'railgun_double_shot',
                 'railgun_pierce', 'railgun_dmg_bonus',
                 'railgun_ammo_cost_reduction', 'kinetic_pierce',
                 'kinetic_shatter_shards', 'kinetic_projectile_size',
                 'kinetic_penetration_all', 'shotgun_pellet_pierce',
                 'missile_pod_extra_missiles', 'missile_pod_tracking',
                 'missile_pod_track_speed', 'missile_pod_salvo_count',
                 'missile_pod_wide_spread',
                 'flak_cannon_extra_rounds', 'cluster_bomb_extra_bomblets',
                 'plasma_caster_extra_bounces', 'plasma_caster_burn',
                 'phase_laser_width', 'phase_laser_split_beams',
                 'phase_laser_ignore_armor',
                 'nuke_blast_radius_bonus', 'nuke_damage_mult',
                 'nuke_vaporize_asteroids', 'nuke_stun_survivors',
                 'gravity_bomb_pull_radius', 'gravity_bomb_hold_time',
                 'gravity_bomb_mines_on_detonate',
                 'napalm_pool_duration_mult', 'napalm_burn_bonus',
                 'cryo_caster_freeze_duration', 'cryo_caster_instant_freeze',
                 'frost_ray_freeze_spread', 'frost_ray_instant_freeze',
                 'frost_ray_shatter_aoe',
                 'nanite_swarm_growth_rate', 'nanite_swarm_jump_on_kill',
                 'nanite_swarm_no_decay', 'nanite_swarm_heal_on_kill',
                 'nanite_swarm_start_clouds',
                 'acid_pool_tick_dmg', 'acid_pool_radius',
                 'acid_pool_falls_above', 'acid_pool_linger_time',
                 'acid_pool_linger_radius', 'acid_pool_slow',
                 'ion_disruptor_stun_spread', 'ion_disruptor_stun_duration',
                 'lightning_chain_extra_targets', 'lightning_chain_range',
                 'gatling_permanent_duration', 'gatling_hp_bonus',
                 'gatling_turret_duration', 'gatling_turret_inherit_bonus',
                 'twin_needles_fire_rate', 'ram_driver_fire_rate',
                 'energy_overheat_rate', 'energy_ammo_consumption_reduction',
                 'pulse_blaster_dmg', 'command_pulse_dmg',
                 'flak_cannon_burst_count', 'flak_cannon_reload_speed',
                 'asteroid_drill_dmg_mult', 'asteroid_drill_guaranteed_material',
                 # --- Damage modifiers (per-hit) ---
                 'kinetic_vs_armored', 'kinetic_vs_unarmored',
                 'energy_vs_shielded', 'explosive_vs_armored',
                 'elemental_vs_swarm', 'kinetic_armor_ignore',
                 'elemental_ignore_shield_armor',
                 'all_vs_shielded', 'all_vs_armored', 'all_vs_swarm',
                 'dmg_vs_below_50_hp', 'dmg_vs_elite', 'dmg_vs_boss',
                 'dmg_vs_hp_above_20', 'dmg_vs_all_types',
                 'execute_below_20_hp_mult',
                 'below_30_hp_dmg_mult', 'below_30_hp_fire_rate_mult',
                 'below_2_hp_dmg_bonus', 'below_2_hp_speed_bonus',
                 'consecutive_hit_dmg_bonus',
                 'frozen_enemy_vulnerability', 'frozen_dmg_bonus',
                 'frozen_shatter_on_death',
                 'immune_takes_50_pct', 'immune_deals_25_pct',
                 'target_lock_hits', 'target_lock_dmg_bonus',
                 'elemental_apply_all_effects',
                 'lightning_chain_targets', 'lightning_chain_random_element',
                 # --- On-kill effects ---
                 'kill_heal_chance', 'kill_heal_amount',
                 'kill_heal_per_n_kills',
                 'ammo_recovery_from_kills', 'energy_kill_ammo_refund',
                 'energy_kill_stun_shockwave',
                 'explosive_kill_chain_chance', 'explosive_kill_mini_bombs',
                 'explosive_kill_double_blast_chance',
                 'kill_streak_dmg_per_kill_2s', 'kill_streak_dmg_max_stacks',
                 'rapid_kill_5_fire_rate_bonus', 'rapid_kill_5_duration',
                 'crit_chain_chance',
                 'kinetic_kill_counter_free_railgun',
                 'every_kill_heals', 'vampire_chassis_kill_heal',
                 'kills_drop_credits',
                 'combo_tier_credit_bonus',
                 'elite_kill_credit_bonus',
                 # --- Defense ---
                 'shield_points_per_wave', 'shield_regen_interval',
                 'collision_damage_reduction',
                 'fatal_blow_survive_once_per_wave',
                 'block_fatal_blow_per_wave',
                 'first_3_hits_damage_reduction',
                 'damage_taken_aoe_retaliate',
                 'regen_hp_interval', 'regen_hp_amount',
                 'stationary_2s_damage_reduction',
                 'damage_reflect_pct',
                 'survive_lethal_once_per_run',
                 'revive_on_death', 'revive_hp_pct', 'revive_invincibility',
                 'immortal_3s_after_damage', 'immortal_cooldown',
                 'flat_damage_reduction', 'projectile_jam_chance',
                 'shield_block_ult_refund',
                 'damage_direction_indicator', 'bullet_visualization_radius',
                 # --- Mobility ---
                 'strafe_speed', 'auto_dodge_chance', 'acceleration_rate',
                 'afterburner_speed_boost', 'afterburner_drains',
                 'dash_invulnerability_extended', 'dash_fire_trail',
                 'dash_fire_trail_duration', 'dash_fire_trail_dps',
                 'dash_distance', 'dash_backward_fire',
                 'speed_no_enemies_200px', 'dash_teleport', 'dash_range',
                 'phase_through_hit_chance', 'dash_damage',
                 'dash_no_cooldown', 'dash_ammo_cost',
                 'afterimages_shoot', 'backward_speed_pct',
                 'deceleration_rate', 'speed_below_30_hp',
                 # --- Drone ---
                 'drone_accuracy', 'drone_hp', 'drone_orbit_speed',
                 'drone_engagement_range', 'drone_dmg',
                 'shield_drone_block_interval', 'drone_heal_hp_interval',
                 'drone_fire_rate', 'drone_prioritize_low_hp',
                 'drone_focus_bonus_per_drone', 'drone_auto_collect_range',
                 'drone_explosive_charges', 'drone_invisible',
                 'drone_first_strike_mult', 'drone_inherit_synergy',
                 'drone_extra_count', 'drone_inherit_weapon_type',
                 'drone_auto_upgrade_per_5_waves',
                 'drone_kill_ammo_drop_chance',
                 'drone_focus_player_target',
                 # --- Ultimate ---
                 'kill_ult_charge_bonus', 'ult_recharge_start_sooner',
                 'fatal_damage_ult_charge', 'ult_effect_bonus',
                 'ult_second_pulse_power', 'ult_active_weapon_dmg_bonus',
                 'ult_vs_boss', 'combo_tier_3_ult_charge_per_tier',
                 'ult_kill_charge_refund', 'ult_linger_duration',
                 'ult_expire_aoe_burst', 'ult_expire_aoe_radius',
                 'ult_infinite_duration', 'ult_charge_rate_penalty',
                 'full_ult_passive_dps_all', 'damage_taken_ult_charge',
                 'dash_ult_charge',
                 'ult_kill_extend_duration', 'ult_kill_extend_max',
                 # --- Economy ---
                 'celestial_drop_rate', 'salvage_value',
                 'double_drop_chance', 'shop_discount',
                 'higher_tier_salvage', 'pickup_fly_speed',
                 'asteroid_material_drops', 'elite_guaranteed_material',
                 'all_drop_rates', 'material_transmute_3_to_1',
                 'boss_double_materials', 'lost_elements_bonus',
                 'all_resource_bonus',
                 # --- Combo ---
                 'combo_5_shield_point', 'combo_hud_display',
                 'combo_kill_dmg_bonus', 'combo_kill_dmg_max',
                 'combo_3_speed_per_tier', 'combo_5_heal_hp',
                 'combo_timer_full_reset_on_kill',
                 'combo_8_celestial_drop', 'combo_8_damage_immunity',
                 'combo_20_full_ult',
                 'combo_timer_never_expires_with_enemies',
                 'godlike_dmg_mult', 'godlike_speed_mult',
                 'godlike_regen_per_5s', 'first_kill_combo_starts_at',
                 'combo_tier_credit_bonus_pct',
                 # --- Specialist ---
                 'elite_hp_bar_visible', 'boss_telegraph_early',
                 'enemy_armor_type_display', 'boss_summon_weaker',
                 'vendetta_dmg_vs_last_killer',
                 'boss_phase_stun', 'boss_kill_clear_minions',
                 # --- Survival ---
                 'health_pickup_bonus_hp', 'free_shot_chance',
                 'ammo_regen_interval', 'ammo_regen_amount',
                 'health_pickup_damage_immunity',
                 'excess_heal_storage', 'auto_heal_on_damage',
                 'revive_once_per_run_hp',
                 # --- Copilot ---
                 'copilot_cooldown_reduction', 'copilot_invulnerable',
                 'copilot_orbit_closer', 'copilot_dmg',
                 'vex_strike_interval', 'mira_scrap_triple',
                 'jax_shield_radius_bonus', 'jax_shield_interval',
                 'kael_boss_dmg_bonus', 'kael_mark_weak_points',
                 'dual_copilot_ability_power',
                 'copilot_ability_double_trigger',
                 'copilot_fires_chassis_weapon',
                 # --- Chassis mastery ---
                 'ninja_dash_cooldown_halved',
                 'fury_chain_below_30_fire_rate',
                 'guardian_ray_dmg', 'fortress_reflect',
                 'phase_bolt_pierce', 'phase_shift_duration',
                 'command_pulse_tracking', 'swarm_strike_extra_drones',
                 'siege_mortar_blast_radius', 'orbital_cannon_dmg',
                 'void_fang_stealth_bonus', 'void_rift_pull_radius_mult',
                 'hellfire_lance_burn_duration', 'doomsday_pulse_fire_pools',
                 'loot_blaster_credit_drops', 'plunder_storm_rains_ammo',
                 'holy_lance_execute_threshold', 'divine_shield_duration',
                 'venom_spike_explode_stacks', 'venom_burst_chain_targets',
                 'venom_spike_stack_dmg',
                 'siege_breaker_dmg', 'meteor_strike_extra_rocks',
                 'glitch_shot_confusion_duration', 'mirror_image_extra_decoy',
                 'ram_driver_point_blank_mult', 'unstoppable_duration',
                 'tank_device_effectiveness', 'aegis_core_duration',
                 'death_blossom_range', 'blood_nova_radius',
                 'rage_mode_duration',
                 # --- Weapon masteries ---
                 'railgun_penetrate_all', 'railgun_armor_ignore',
                 'shotgun_point_blank_dmg',
                 'tesla_coil_no_chain_decay',
                 'phase_laser_heat_dps_per_sec',
                 'nuke_radiation_zone', 'nuke_radiation_dps',
                 'nuke_radiation_duration',
                 'plasma_cutter_range', 'plasma_cutter_asteroid_instant',
                 'ion_cannon_charge_speed', 'ion_cannon_full_charge_pierce',
                 'cluster_bomb_homing', 'napalm_fire_spread_on_death',
                 'plasma_caster_bounce_dmg_bonus',
                 'ricochet_disc_return',
                 'ion_disruptor_stun_vulnerability',
                 'gravity_bomb_pull', 'gravity_bomb_trapped_vulnerability',
                 # --- Exotic ---
                 'energy_explosive_cross_bonus',
                 'kinetic_hit_slow', 'elemental_penetration',
                 'shield_break_next_3_shots_bonus',
                 'dual_elemental_weapons_bonus',
                 'copilot_commands_drones',
                 'unique_material_dmg_bonus', 'unique_material_dmg_max',
                 'all_3_different_types_bonus',
                 'shield_deplete_aoe_dmg', 'shield_deplete_aoe_radius',
                 'perfect_wave_multiplier',
                 'all_bonuses_share_25_pct', 'random_bonus_every_30s',
                 'tier_1_2_bonuses_doubled',
                 'all_weapons_plus_1_tier', 'all_chassis_plus_1_stat',
                 'kills_pull_enemies_inward', 'all_research_permanently_active',
                 'weapon_swap_speed', 'weapon_swap_no_fire_penalty',
                 'credits_per_100_heal_1hp',
                 'passive_elemental_aura_dps', 'passive_elemental_aura_range',
                 'standard_no_weapon_type_restriction',
                 'thermite_burn_duration', 'thermite_burn_tick_dmg',
                 'glow_effect',
                 # --- Runtime state ---
                 '_kill_counter', '_streak_timer', '_streak_kills',
                 '_consecutive_hits', '_target_lock_id', '_target_lock_count',
                 )

    def __init__(self, weapon_perks):
        """Cache every perk value from the merged weapon_perk dict."""
        p = weapon_perks if weapon_perks else {}
        self._p = p

        # Bulk-load all known keys with defaults
        # This avoids per-frame dict lookups
        _g = p.get

        # --- Ammo bonuses ---
        self.railgun_ammo = int(_g("railgun_ammo", 0))
        self.shotgun_ammo = int(_g("shotgun_ammo", 0))
        self.ricochet_disc_ammo = int(_g("ricochet_disc_ammo", 0))
        self.missile_pod_ammo = int(_g("missile_pod_ammo", 0))
        self.nuke_ammo = int(_g("nuke_ammo", 0))
        self.cryo_caster_ammo = int(_g("cryo_caster_ammo", 0))
        self.frost_ray_ammo = int(_g("frost_ray_ammo", 0))

        # --- Fire modifiers ---
        self.shotgun_extra_pellets = int(_g("shotgun_extra_pellets", 0))
        self.tesla_coil_extra_chains = int(_g("tesla_coil_extra_chains", 0))
        self.ricochet_disc_extra_bounces = int(_g("ricochet_disc_extra_bounces", 0))
        self.railgun_double_shot = bool(_g("railgun_double_shot", False))
        self.railgun_pierce = int(_g("railgun_pierce", 0))
        self.railgun_dmg_bonus = float(_g("railgun_dmg_bonus", 0))
        self.railgun_ammo_cost_reduction = float(_g("railgun_ammo_cost_reduction", 0))
        self.kinetic_pierce = int(_g("kinetic_pierce", 0))
        self.kinetic_shatter_shards = int(_g("kinetic_shatter_shards", 0))
        self.kinetic_projectile_size = float(_g("kinetic_projectile_size", 0))
        self.kinetic_penetration_all = float(_g("kinetic_penetration_all", 0))
        self.shotgun_pellet_pierce = int(_g("shotgun_pellet_pierce", 0))
        self.missile_pod_extra_missiles = int(_g("missile_pod_extra_missiles", 0))
        self.missile_pod_tracking = float(_g("missile_pod_tracking", 0))
        self.missile_pod_track_speed = float(_g("missile_pod_track_speed", 0))
        self.missile_pod_salvo_count = int(_g("missile_pod_salvo_count", 0))
        self.missile_pod_wide_spread = bool(_g("missile_pod_wide_spread", False))
        self.flak_cannon_extra_rounds = int(_g("flak_cannon_extra_rounds", 0))
        self.cluster_bomb_extra_bomblets = int(_g("cluster_bomb_extra_bomblets", 0))
        self.plasma_caster_extra_bounces = int(_g("plasma_caster_extra_bounces", 0))
        self.plasma_caster_burn = bool(_g("plasma_caster_burn", False))
        self.phase_laser_width = float(_g("phase_laser_width", 0))
        self.phase_laser_split_beams = int(_g("phase_laser_split_beams", 0))
        self.phase_laser_ignore_armor = bool(_g("phase_laser_ignore_armor", False))
        self.nuke_blast_radius_bonus = int(_g("nuke_blast_radius_bonus", 0))
        self.nuke_damage_mult = float(_g("nuke_damage_mult", 0))
        self.nuke_vaporize_asteroids = bool(_g("nuke_vaporize_asteroids", False))
        self.nuke_stun_survivors = float(_g("nuke_stun_survivors", 0))
        self.gravity_bomb_pull_radius = float(_g("gravity_bomb_pull_radius", 0))
        self.gravity_bomb_hold_time = float(_g("gravity_bomb_hold_time", 0))
        self.gravity_bomb_mines_on_detonate = int(_g("gravity_bomb_mines_on_detonate", 0))
        self.napalm_pool_duration_mult = float(_g("napalm_pool_duration_mult", 0))
        self.napalm_burn_bonus = float(_g("napalm_burn_bonus", 0))
        self.cryo_caster_freeze_duration = float(_g("cryo_caster_freeze_duration", 0))
        self.cryo_caster_instant_freeze = bool(_g("cryo_caster_instant_freeze", False))
        self.frost_ray_freeze_spread = int(_g("frost_ray_freeze_spread", 0))
        self.frost_ray_instant_freeze = bool(_g("frost_ray_instant_freeze", False))
        self.frost_ray_shatter_aoe = bool(_g("frost_ray_shatter_aoe", False))
        self.nanite_swarm_growth_rate = float(_g("nanite_swarm_growth_rate", 0))
        self.nanite_swarm_jump_on_kill = int(_g("nanite_swarm_jump_on_kill", 0))
        self.nanite_swarm_no_decay = bool(_g("nanite_swarm_no_decay", False))
        self.nanite_swarm_heal_on_kill = int(_g("nanite_swarm_heal_on_kill", 0))
        self.nanite_swarm_start_clouds = int(_g("nanite_swarm_start_clouds", 0))
        self.acid_pool_tick_dmg = float(_g("acid_pool_tick_dmg", 0))
        self.acid_pool_radius = float(_g("acid_pool_radius", 0))
        self.acid_pool_falls_above = bool(_g("acid_pool_falls_above", False))
        self.acid_pool_linger_time = float(_g("acid_pool_linger_time", 0))
        self.acid_pool_linger_radius = int(_g("acid_pool_linger_radius", 0))
        self.acid_pool_slow = float(_g("acid_pool_slow", 0))
        self.ion_disruptor_stun_spread = int(_g("ion_disruptor_stun_spread", 0))
        self.ion_disruptor_stun_duration = float(_g("ion_disruptor_stun_duration", 0))
        self.lightning_chain_extra_targets = int(_g("lightning_chain_extra_targets", 0))
        self.lightning_chain_range = float(_g("lightning_chain_range", 0))
        self.gatling_permanent_duration = bool(_g("gatling_permanent_duration", False))
        self.gatling_hp_bonus = float(_g("gatling_hp_bonus", 0))
        self.gatling_turret_duration = int(_g("gatling_turret_duration", 0))
        self.gatling_turret_inherit_bonus = float(_g("gatling_turret_inherit_bonus", 0))
        self.twin_needles_fire_rate = float(_g("twin_needles_fire_rate", 0))
        self.ram_driver_fire_rate = float(_g("ram_driver_fire_rate", 0))
        self.energy_overheat_rate = float(_g("energy_overheat_rate", 0))
        self.energy_ammo_consumption_reduction = float(_g("energy_ammo_consumption_reduction", 0))
        self.pulse_blaster_dmg = float(_g("pulse_blaster_dmg", 0))
        self.command_pulse_dmg = float(_g("command_pulse_dmg", 0))
        self.flak_cannon_burst_count = int(_g("flak_cannon_burst_count", 0))
        self.flak_cannon_reload_speed = float(_g("flak_cannon_reload_speed", 0))
        self.asteroid_drill_dmg_mult = float(_g("asteroid_drill_dmg_mult", 0))
        self.asteroid_drill_guaranteed_material = bool(_g("asteroid_drill_guaranteed_material", False))

        # --- Damage modifiers ---
        self.kinetic_vs_armored = float(_g("kinetic_vs_armored", 0))
        self.kinetic_vs_unarmored = float(_g("kinetic_vs_unarmored", 0))
        self.energy_vs_shielded = float(_g("energy_vs_shielded", 0))
        self.explosive_vs_armored = float(_g("explosive_vs_armored", 0))
        self.elemental_vs_swarm = float(_g("elemental_vs_swarm", 0))
        self.kinetic_armor_ignore = float(_g("kinetic_armor_ignore", 0))
        self.elemental_ignore_shield_armor = float(_g("elemental_ignore_shield_armor", 0))
        self.all_vs_shielded = float(_g("all_vs_shielded", 0))
        self.all_vs_armored = float(_g("all_vs_armored", 0))
        self.all_vs_swarm = float(_g("all_vs_swarm", 0))
        self.dmg_vs_below_50_hp = float(_g("dmg_vs_below_50_hp", 0))
        self.dmg_vs_elite = float(_g("dmg_vs_elite", 0))
        self.dmg_vs_boss = float(_g("dmg_vs_boss", 0))
        self.dmg_vs_hp_above_20 = float(_g("dmg_vs_hp_above_20", 0))
        self.dmg_vs_all_types = float(_g("dmg_vs_all_types", 0))
        self.execute_below_20_hp_mult = float(_g("execute_below_20_hp_mult", 0))
        self.below_30_hp_dmg_mult = float(_g("below_30_hp_dmg_mult", 0))
        self.below_30_hp_fire_rate_mult = float(_g("below_30_hp_fire_rate_mult", 0))
        self.below_2_hp_dmg_bonus = float(_g("below_2_hp_dmg_bonus", 0))
        self.below_2_hp_speed_bonus = float(_g("below_2_hp_speed_bonus", 0))
        self.consecutive_hit_dmg_bonus = float(_g("consecutive_hit_dmg_bonus", 0))
        self.frozen_enemy_vulnerability = float(_g("frozen_enemy_vulnerability", 0))
        self.frozen_dmg_bonus = float(_g("frozen_dmg_bonus", 0))
        self.frozen_shatter_on_death = bool(_g("frozen_shatter_on_death", False))
        self.immune_takes_50_pct = bool(_g("immune_takes_50_pct", False))
        self.immune_deals_25_pct = bool(_g("immune_deals_25_pct", False))
        self.target_lock_hits = int(_g("target_lock_hits", 0))
        self.target_lock_dmg_bonus = float(_g("target_lock_dmg_bonus", 0))
        self.elemental_apply_all_effects = bool(_g("elemental_apply_all_effects", False))
        self.lightning_chain_targets = int(_g("lightning_chain_targets", 0))
        self.lightning_chain_random_element = bool(_g("lightning_chain_random_element", False))

        # --- On-kill effects ---
        self.kill_heal_chance = float(_g("kill_heal_chance", 0))
        self.kill_heal_amount = int(_g("kill_heal_amount", 0))
        self.kill_heal_per_n_kills = int(_g("kill_heal_per_n_kills", 0))
        self.ammo_recovery_from_kills = float(_g("ammo_recovery_from_kills", 0))
        self.energy_kill_ammo_refund = float(_g("energy_kill_ammo_refund", 0))
        self.energy_kill_stun_shockwave = float(_g("energy_kill_stun_shockwave", 0))
        self.explosive_kill_chain_chance = float(_g("explosive_kill_chain_chance", 0))
        self.explosive_kill_mini_bombs = int(_g("explosive_kill_mini_bombs", 0))
        self.explosive_kill_double_blast_chance = float(_g("explosive_kill_double_blast_chance", 0))
        self.kill_streak_dmg_per_kill_2s = float(_g("kill_streak_dmg_per_kill_2s", 0))
        self.kill_streak_dmg_max_stacks = int(_g("kill_streak_dmg_max_stacks", 0))
        self.rapid_kill_5_fire_rate_bonus = float(_g("rapid_kill_5_fire_rate_bonus", 0))
        self.rapid_kill_5_duration = float(_g("rapid_kill_5_duration", 0))
        self.crit_chain_chance = float(_g("crit_chain_chance", 0))
        self.kinetic_kill_counter_free_railgun = int(_g("kinetic_kill_counter_free_railgun", 0))
        self.every_kill_heals = int(_g("every_kill_heals", 0))
        self.vampire_chassis_kill_heal = int(_g("vampire_chassis_kill_heal", 0))
        self.kills_drop_credits = bool(_g("kills_drop_credits", False))
        self.combo_tier_credit_bonus = int(_g("combo_tier_credit_bonus", 0))
        self.elite_kill_credit_bonus = float(_g("elite_kill_credit_bonus", 0))

        # --- Defense ---
        self.shield_points_per_wave = int(_g("shield_points_per_wave", 0))
        self.shield_regen_interval = int(_g("shield_regen_interval", 0))
        self.collision_damage_reduction = float(_g("collision_damage_reduction", 0))
        self.fatal_blow_survive_once_per_wave = bool(_g("fatal_blow_survive_once_per_wave", False))
        self.block_fatal_blow_per_wave = int(_g("block_fatal_blow_per_wave", 0))
        self.first_3_hits_damage_reduction = float(_g("first_3_hits_damage_reduction", 0))
        self.damage_taken_aoe_retaliate = int(_g("damage_taken_aoe_retaliate", 0))
        self.regen_hp_interval = int(_g("regen_hp_interval", 0))
        self.regen_hp_amount = int(_g("regen_hp_amount", 0))
        self.stationary_2s_damage_reduction = float(_g("stationary_2s_damage_reduction", 0))
        self.damage_reflect_pct = float(_g("damage_reflect_pct", 0))
        self.survive_lethal_once_per_run = bool(_g("survive_lethal_once_per_run", False))
        self.revive_on_death = bool(_g("revive_on_death", False))
        self.revive_hp_pct = float(_g("revive_hp_pct", 0))
        self.revive_invincibility = float(_g("revive_invincibility", 0))
        self.immortal_3s_after_damage = bool(_g("immortal_3s_after_damage", False))
        self.immortal_cooldown = float(_g("immortal_cooldown", 0))
        self.flat_damage_reduction = int(_g("flat_damage_reduction", 0))
        self.projectile_jam_chance = float(_g("projectile_jam_chance", 0))
        self.shield_block_ult_refund = float(_g("shield_block_ult_refund", 0))
        self.damage_direction_indicator = bool(_g("damage_direction_indicator", False))
        self.bullet_visualization_radius = int(_g("bullet_visualization_radius", 0))

        # --- Mobility ---
        self.strafe_speed = float(_g("strafe_speed", 0))
        self.auto_dodge_chance = float(_g("auto_dodge_chance", 0))
        self.acceleration_rate = float(_g("acceleration_rate", 0))
        self.afterburner_speed_boost = float(_g("afterburner_speed_boost", 0))
        self.afterburner_drains = bool(_g("afterburner_drains", False))
        self.dash_invulnerability_extended = float(_g("dash_invulnerability_extended", 0))
        self.dash_fire_trail = bool(_g("dash_fire_trail", False))
        self.dash_fire_trail_duration = float(_g("dash_fire_trail_duration", 0))
        self.dash_fire_trail_dps = int(_g("dash_fire_trail_dps", 0))
        self.dash_distance = float(_g("dash_distance", 0))
        self.dash_backward_fire = bool(_g("dash_backward_fire", False))
        self.speed_no_enemies_200px = float(_g("speed_no_enemies_200px", 0))
        self.dash_teleport = bool(_g("dash_teleport", False))
        self.dash_range = float(_g("dash_range", 0))
        self.phase_through_hit_chance = float(_g("phase_through_hit_chance", 0))
        self.dash_damage = int(_g("dash_damage", 0))
        self.dash_no_cooldown = bool(_g("dash_no_cooldown", False))
        self.dash_ammo_cost = int(_g("dash_ammo_cost", 0))
        self.afterimages_shoot = bool(_g("afterimages_shoot", False))
        self.backward_speed_pct = float(_g("backward_speed_pct", 0))
        self.deceleration_rate = float(_g("deceleration_rate", 0))
        self.speed_below_30_hp = float(_g("speed_below_30_hp", 0))

        # --- Drone ---
        self.drone_accuracy = float(_g("drone_accuracy", 0))
        self.drone_hp = int(_g("drone_hp", 0))
        self.drone_orbit_speed = float(_g("drone_orbit_speed", 0))
        self.drone_engagement_range = int(_g("drone_engagement_range", 0))
        self.drone_dmg = float(_g("drone_dmg", 0))
        self.shield_drone_block_interval = int(_g("shield_drone_block_interval", 0))
        self.drone_heal_hp_interval = int(_g("drone_heal_hp_interval", 0))
        self.drone_fire_rate = float(_g("drone_fire_rate", 0))
        self.drone_prioritize_low_hp = bool(_g("drone_prioritize_low_hp", False))
        self.drone_focus_bonus_per_drone = float(_g("drone_focus_bonus_per_drone", 0))
        self.drone_auto_collect_range = int(_g("drone_auto_collect_range", 0))
        self.drone_explosive_charges = bool(_g("drone_explosive_charges", False))
        self.drone_invisible = bool(_g("drone_invisible", False))
        self.drone_first_strike_mult = float(_g("drone_first_strike_mult", 0))
        self.drone_inherit_synergy = bool(_g("drone_inherit_synergy", False))
        self.drone_extra_count = int(_g("drone_extra_count", 0))
        self.drone_inherit_weapon_type = bool(_g("drone_inherit_weapon_type", False))
        self.drone_auto_upgrade_per_5_waves = int(_g("drone_auto_upgrade_per_5_waves", 0))
        self.drone_kill_ammo_drop_chance = float(_g("drone_kill_ammo_drop_chance", 0))
        self.drone_focus_player_target = bool(_g("drone_focus_player_target", False))

        # --- Ultimate ---
        self.kill_ult_charge_bonus = float(_g("kill_ult_charge_bonus", 0))
        self.ult_recharge_start_sooner = float(_g("ult_recharge_start_sooner", 0))
        self.fatal_damage_ult_charge = float(_g("fatal_damage_ult_charge", 0))
        self.ult_effect_bonus = float(_g("ult_effect_bonus", 0))
        self.ult_second_pulse_power = float(_g("ult_second_pulse_power", 0))
        self.ult_active_weapon_dmg_bonus = float(_g("ult_active_weapon_dmg_bonus", 0))
        self.ult_vs_boss = float(_g("ult_vs_boss", 0))
        self.combo_tier_3_ult_charge_per_tier = float(_g("combo_tier_3_ult_charge_per_tier", 0))
        self.ult_kill_charge_refund = float(_g("ult_kill_charge_refund", 0))
        self.ult_linger_duration = float(_g("ult_linger_duration", 0))
        self.ult_expire_aoe_burst = bool(_g("ult_expire_aoe_burst", False))
        self.ult_expire_aoe_radius = int(_g("ult_expire_aoe_radius", 0))
        self.ult_infinite_duration = bool(_g("ult_infinite_duration", False))
        self.ult_charge_rate_penalty = float(_g("ult_charge_rate_penalty", 0))
        self.full_ult_passive_dps_all = float(_g("full_ult_passive_dps_all", 0))
        self.damage_taken_ult_charge = float(_g("damage_taken_ult_charge", 0))
        self.dash_ult_charge = float(_g("dash_ult_charge", 0))
        self.ult_kill_extend_duration = float(_g("ult_kill_extend_duration", 0))
        self.ult_kill_extend_max = float(_g("ult_kill_extend_max", 0))

        # --- Economy ---
        self.celestial_drop_rate = float(_g("celestial_drop_rate", 0))
        self.salvage_value = float(_g("salvage_value", 0))
        self.double_drop_chance = float(_g("double_drop_chance", 0))
        self.shop_discount = float(_g("shop_discount", 0))
        self.higher_tier_salvage = float(_g("higher_tier_salvage", 0))
        self.pickup_fly_speed = float(_g("pickup_fly_speed", 0))
        self.asteroid_material_drops = float(_g("asteroid_material_drops", 0))
        self.elite_guaranteed_material = bool(_g("elite_guaranteed_material", False))
        self.all_drop_rates = float(_g("all_drop_rates", 0))
        self.material_transmute_3_to_1 = bool(_g("material_transmute_3_to_1", False))
        self.boss_double_materials = bool(_g("boss_double_materials", False))
        self.lost_elements_bonus = float(_g("lost_elements_bonus", 0))
        self.all_resource_bonus = float(_g("all_resource_bonus", 0))

        # --- Combo ---
        self.combo_5_shield_point = int(_g("combo_5_shield_point", 0))
        self.combo_hud_display = bool(_g("combo_hud_display", False))
        self.combo_kill_dmg_bonus = float(_g("combo_kill_dmg_bonus", 0))
        self.combo_kill_dmg_max = float(_g("combo_kill_dmg_max", 0))
        self.combo_3_speed_per_tier = float(_g("combo_3_speed_per_tier", 0))
        self.combo_5_heal_hp = int(_g("combo_5_heal_hp", 0))
        self.combo_timer_full_reset_on_kill = bool(_g("combo_timer_full_reset_on_kill", False))
        self.combo_8_celestial_drop = bool(_g("combo_8_celestial_drop", False))
        self.combo_8_damage_immunity = bool(_g("combo_8_damage_immunity", False))
        self.combo_20_full_ult = bool(_g("combo_20_full_ult", False))
        self.combo_timer_never_expires_with_enemies = bool(_g("combo_timer_never_expires_with_enemies", False))
        self.godlike_dmg_mult = float(_g("godlike_dmg_mult", 0))
        self.godlike_speed_mult = float(_g("godlike_speed_mult", 0))
        self.godlike_regen_per_5s = int(_g("godlike_regen_per_5s", 0))
        self.first_kill_combo_starts_at = int(_g("first_kill_combo_starts_at", 0))
        self.combo_tier_credit_bonus_pct = float(_g("combo_tier_credit_bonus_pct", 0))

        # --- Specialist ---
        self.elite_hp_bar_visible = bool(_g("elite_hp_bar_visible", False))
        self.boss_telegraph_early = float(_g("boss_telegraph_early", 0))
        self.enemy_armor_type_display = bool(_g("enemy_armor_type_display", False))
        self.boss_summon_weaker = bool(_g("boss_summon_weaker", False))
        self.vendetta_dmg_vs_last_killer = float(_g("vendetta_dmg_vs_last_killer", 0))
        self.boss_phase_stun = float(_g("boss_phase_stun", 0))
        self.boss_kill_clear_minions = bool(_g("boss_kill_clear_minions", False))

        # --- Survival ---
        self.health_pickup_bonus_hp = int(_g("health_pickup_bonus_hp", 0))
        self.free_shot_chance = float(_g("free_shot_chance", 0))
        self.ammo_regen_interval = int(_g("ammo_regen_interval", 0))
        self.ammo_regen_amount = int(_g("ammo_regen_amount", 0))
        self.health_pickup_damage_immunity = float(_g("health_pickup_damage_immunity", 0))
        self.excess_heal_storage = int(_g("excess_heal_storage", 0))
        self.auto_heal_on_damage = bool(_g("auto_heal_on_damage", False))
        self.revive_once_per_run_hp = int(_g("revive_once_per_run_hp", 0))

        # --- Copilot ---
        self.copilot_cooldown_reduction = float(_g("copilot_cooldown_reduction", 0))
        self.copilot_invulnerable = bool(_g("copilot_invulnerable", False))
        self.copilot_orbit_closer = bool(_g("copilot_orbit_closer", False))
        self.copilot_dmg = float(_g("copilot_dmg", 0))
        self.vex_strike_interval = float(_g("vex_strike_interval", 0))
        self.mira_scrap_triple = bool(_g("mira_scrap_triple", False))
        self.jax_shield_radius_bonus = int(_g("jax_shield_radius_bonus", 0))
        self.jax_shield_interval = int(_g("jax_shield_interval", 0))
        self.kael_boss_dmg_bonus = float(_g("kael_boss_dmg_bonus", 0))
        self.kael_mark_weak_points = bool(_g("kael_mark_weak_points", False))
        self.dual_copilot_ability_power = float(_g("dual_copilot_ability_power", 0))
        self.copilot_ability_double_trigger = bool(_g("copilot_ability_double_trigger", False))
        self.copilot_fires_chassis_weapon = bool(_g("copilot_fires_chassis_weapon", False))

        # --- Chassis mastery ---
        self.ninja_dash_cooldown_halved = bool(_g("ninja_dash_cooldown_halved", False))
        self.fury_chain_below_30_fire_rate = float(_g("fury_chain_below_30_fire_rate", 0))
        self.guardian_ray_dmg = float(_g("guardian_ray_dmg", 0))
        self.fortress_reflect = float(_g("fortress_reflect", 0))
        self.phase_bolt_pierce = int(_g("phase_bolt_pierce", 0))
        self.phase_shift_duration = float(_g("phase_shift_duration", 0))
        self.command_pulse_tracking = float(_g("command_pulse_tracking", 0))
        self.swarm_strike_extra_drones = int(_g("swarm_strike_extra_drones", 0))
        self.siege_mortar_blast_radius = float(_g("siege_mortar_blast_radius", 0))
        self.orbital_cannon_dmg = float(_g("orbital_cannon_dmg", 0))
        self.void_fang_stealth_bonus = float(_g("void_fang_stealth_bonus", 0))
        self.void_rift_pull_radius_mult = float(_g("void_rift_pull_radius_mult", 0))
        self.hellfire_lance_burn_duration = float(_g("hellfire_lance_burn_duration", 0))
        self.doomsday_pulse_fire_pools = bool(_g("doomsday_pulse_fire_pools", False))
        self.loot_blaster_credit_drops = float(_g("loot_blaster_credit_drops", 0))
        self.plunder_storm_rains_ammo = bool(_g("plunder_storm_rains_ammo", False))
        self.holy_lance_execute_threshold = float(_g("holy_lance_execute_threshold", 0))
        self.divine_shield_duration = float(_g("divine_shield_duration", 0))
        self.venom_spike_explode_stacks = int(_g("venom_spike_explode_stacks", 0))
        self.venom_burst_chain_targets = int(_g("venom_burst_chain_targets", 0))
        self.venom_spike_stack_dmg = float(_g("venom_spike_stack_dmg", 0))
        self.siege_breaker_dmg = float(_g("siege_breaker_dmg", 0))
        self.meteor_strike_extra_rocks = int(_g("meteor_strike_extra_rocks", 0))
        self.glitch_shot_confusion_duration = float(_g("glitch_shot_confusion_duration", 0))
        self.mirror_image_extra_decoy = int(_g("mirror_image_extra_decoy", 0))
        self.ram_driver_point_blank_mult = float(_g("ram_driver_point_blank_mult", 0))
        self.unstoppable_duration = float(_g("unstoppable_duration", 0))
        self.tank_device_effectiveness = float(_g("tank_device_effectiveness", 0))
        self.aegis_core_duration = float(_g("aegis_core_duration", 0))
        self.death_blossom_range = float(_g("death_blossom_range", 0))
        self.blood_nova_radius = float(_g("blood_nova_radius", 0))
        self.rage_mode_duration = float(_g("rage_mode_duration", 0))

        # --- Weapon masteries ---
        self.railgun_penetrate_all = bool(_g("railgun_penetrate_all", False))
        self.railgun_armor_ignore = float(_g("railgun_armor_ignore", 0))
        self.shotgun_point_blank_dmg = float(_g("shotgun_point_blank_dmg", 0))
        self.tesla_coil_no_chain_decay = bool(_g("tesla_coil_no_chain_decay", False))
        self.phase_laser_heat_dps_per_sec = float(_g("phase_laser_heat_dps_per_sec", 0))
        self.nuke_radiation_zone = bool(_g("nuke_radiation_zone", False))
        self.nuke_radiation_dps = int(_g("nuke_radiation_dps", 0))
        self.nuke_radiation_duration = float(_g("nuke_radiation_duration", 0))
        self.plasma_cutter_range = float(_g("plasma_cutter_range", 0))
        self.plasma_cutter_asteroid_instant = bool(_g("plasma_cutter_asteroid_instant", False))
        self.ion_cannon_charge_speed = float(_g("ion_cannon_charge_speed", 0))
        self.ion_cannon_full_charge_pierce = bool(_g("ion_cannon_full_charge_pierce", False))
        self.cluster_bomb_homing = bool(_g("cluster_bomb_homing", False))
        self.napalm_fire_spread_on_death = bool(_g("napalm_fire_spread_on_death", False))
        self.plasma_caster_bounce_dmg_bonus = float(_g("plasma_caster_bounce_dmg_bonus", 0))
        self.ricochet_disc_return = bool(_g("ricochet_disc_return", False))
        self.ion_disruptor_stun_vulnerability = float(_g("ion_disruptor_stun_vulnerability", 0))
        self.gravity_bomb_pull = float(_g("gravity_bomb_pull", 0))
        self.gravity_bomb_trapped_vulnerability = float(_g("gravity_bomb_trapped_vulnerability", 0))

        # --- Exotic ---
        self.energy_explosive_cross_bonus = float(_g("energy_explosive_cross_bonus", 0))
        self.kinetic_hit_slow = float(_g("kinetic_hit_slow", 0))
        self.elemental_penetration = float(_g("elemental_penetration", 0))
        self.shield_break_next_3_shots_bonus = float(_g("shield_break_next_3_shots_bonus", 0))
        self.dual_elemental_weapons_bonus = float(_g("dual_elemental_weapons_bonus", 0))
        self.copilot_commands_drones = bool(_g("copilot_commands_drones", False))
        self.unique_material_dmg_bonus = float(_g("unique_material_dmg_bonus", 0))
        self.unique_material_dmg_max = float(_g("unique_material_dmg_max", 0))
        self.all_3_different_types_bonus = float(_g("all_3_different_types_bonus", 0))
        self.shield_deplete_aoe_dmg = int(_g("shield_deplete_aoe_dmg", 0))
        self.shield_deplete_aoe_radius = int(_g("shield_deplete_aoe_radius", 0))
        self.perfect_wave_multiplier = float(_g("perfect_wave_multiplier", 0))
        self.all_bonuses_share_25_pct = bool(_g("all_bonuses_share_25_pct", False))
        self.random_bonus_every_30s = bool(_g("random_bonus_every_30s", False))
        self.tier_1_2_bonuses_doubled = bool(_g("tier_1_2_bonuses_doubled", False))
        self.all_weapons_plus_1_tier = bool(_g("all_weapons_plus_1_tier", False))
        self.all_chassis_plus_1_stat = bool(_g("all_chassis_plus_1_stat", False))
        self.kills_pull_enemies_inward = bool(_g("kills_pull_enemies_inward", False))
        self.all_research_permanently_active = bool(_g("all_research_permanently_active", False))
        self.weapon_swap_speed = float(_g("weapon_swap_speed", 0))
        self.weapon_swap_no_fire_penalty = bool(_g("weapon_swap_no_fire_penalty", False))
        self.credits_per_100_heal_1hp = bool(_g("credits_per_100_heal_1hp", False))
        self.passive_elemental_aura_dps = float(_g("passive_elemental_aura_dps", 0))
        self.passive_elemental_aura_range = int(_g("passive_elemental_aura_range", 0))
        self.standard_no_weapon_type_restriction = bool(_g("standard_no_weapon_type_restriction", False))
        self.thermite_burn_duration = float(_g("elemental_hit_burn", 0))
        self.thermite_burn_tick_dmg = int(_g("elemental_burn_tick_dmg", 0))
        self.glow_effect = bool(_g("glow_effect", False))

        # --- Runtime state (mutable, tracked per-run) ---
        self._kill_counter = 0
        self._streak_timer = 0
        self._streak_kills = 0
        self._consecutive_hits = 0
        self._target_lock_id = None
        self._target_lock_count = 0

    # =========================================================================
    # AMMO BONUSES — called once at PlayingState init for each weapon
    # =========================================================================

    def get_bonus_ammo(self, w_id):
        """Return bonus ammo count for a specific weapon ID."""
        _map = {
            10: self.railgun_ammo, 11: self.shotgun_ammo,
            21: self.ricochet_disc_ammo,
            14: self.missile_pod_ammo, 15: self.nuke_ammo,
            16: self.cryo_caster_ammo, 36: self.frost_ray_ammo,
        }
        return _map.get(w_id, 0)

    # =========================================================================
    # FIRE MODIFIERS — called per-shot in fire_weapon()
    # =========================================================================

    def get_extra_pellets(self, w_id):
        """Extra pellets/projectiles for spread weapons."""
        if w_id == 11:  # Shotgun
            return self.shotgun_extra_pellets
        if w_id == 19:  # Flak Cannon
            return self.flak_cannon_extra_rounds
        if w_id == 14:  # Missile Pod
            return self.missile_pod_extra_missiles
        return 0

    def get_extra_chains(self, w_id):
        """Extra chain targets for chain weapons (Tesla Coil, Lightning Chain)."""
        if w_id == 12:  # Tesla Coil
            return self.tesla_coil_extra_chains
        if w_id == 37:  # Lightning Chain
            return self.lightning_chain_extra_targets
        return 0

    def get_extra_bounces(self, w_id):
        """Extra bounces for bounce weapons."""
        if w_id == 21:  # Ricochet Disc
            return self.ricochet_disc_extra_bounces
        if w_id == 20:  # Plasma Caster
            return self.plasma_caster_extra_bounces
        return 0

    def get_extra_pierce(self, w_id, w_type):
        """Extra pierce for projectiles."""
        _p = 0
        if w_type == "KINETIC":
            _p += self.kinetic_pierce
        if w_id == 10:  # Railgun
            _p += self.railgun_pierce
        if w_id == 11 and self.shotgun_pellet_pierce:  # Shotgun
            _p += self.shotgun_pellet_pierce
        if w_id == 7:  # Phase Bolt (Wraith chassis)
            _p += self.phase_bolt_pierce
        return _p

    def get_weapon_dmg_mult(self, w_id):
        """Per-weapon damage multiplier from research perks."""
        _m = 1.0
        if w_id == 10 and self.railgun_dmg_bonus:  # Railgun
            _m += self.railgun_dmg_bonus
        if w_id == 15 and self.nuke_damage_mult:  # Nuke
            _m *= (1.0 + self.nuke_damage_mult)
        if w_id == 1 and self.pulse_blaster_dmg:  # Pulse Blaster
            _m += self.pulse_blaster_dmg
        if w_id == 8 and self.command_pulse_dmg:  # Command Pulse
            _m += self.command_pulse_dmg
        if w_id == 29 and self.siege_breaker_dmg:  # Siege Breaker
            _m += self.siege_breaker_dmg
        if w_id == 39 and self.asteroid_drill_dmg_mult:  # Asteroid Drill
            _m *= (1.0 + self.asteroid_drill_dmg_mult)
        return _m

    def get_aoe_bonus(self, w_id):
        """Extra AoE radius for specific weapons."""
        if w_id == 15:  # Nuke
            return self.nuke_blast_radius_bonus
        if w_id == 9 and self.siege_mortar_blast_radius:  # Siege Mortar
            return int(100 * self.siege_mortar_blast_radius)
        return 0

    def get_cooldown_mult(self, w_id):
        """Per-weapon fire rate adjustments."""
        _m = 1.0
        if w_id == 3 and self.twin_needles_fire_rate:  # Twin Needles
            _m *= 1.0 / (1.0 + self.twin_needles_fire_rate)
        if w_id == 31 and self.ram_driver_fire_rate:  # Ram Driver
            _m *= 1.0 / (1.0 + self.ram_driver_fire_rate)
        if w_id == 19 and self.flak_cannon_reload_speed:  # Flak Cannon
            _m *= 1.0 / (1.0 + self.flak_cannon_reload_speed)
        return _m

    # =========================================================================
    # DAMAGE MODIFIERS — called per-hit in apply_damage_logic()
    # =========================================================================

    def get_armor_damage_mult(self, dmg_type, armor_type):
        """Bonus damage multiplier based on damage type vs armor type."""
        _m = 0.0
        # Type-specific vs armor
        if dmg_type == "KINETIC":
            if armor_type == "ARMORED":
                _m += self.kinetic_vs_armored
            elif armor_type == "UNARMORED":
                _m += self.kinetic_vs_unarmored
        elif dmg_type == "ENERGY":
            if armor_type == "SHIELDED":
                _m += self.energy_vs_shielded
        elif dmg_type == "EXPLOSIVE":
            if armor_type == "ARMORED":
                _m += self.explosive_vs_armored
        elif dmg_type == "ELEMENTAL":
            if armor_type == "SWARM":
                _m += self.elemental_vs_swarm
        # Universal vs armor
        if armor_type == "SHIELDED":
            _m += self.all_vs_shielded
        elif armor_type == "ARMORED":
            _m += self.all_vs_armored
        elif armor_type == "SWARM":
            _m += self.all_vs_swarm
        # Generic bonus vs all types
        _m += self.dmg_vs_all_types
        return _m

    def get_resistance_bypass(self, dmg_type, base_mult):
        """Modify resistance multiplier (allow partial damage through immunity)."""
        if base_mult <= 0:
            # Immune: check if perks allow partial damage
            if self.immune_takes_50_pct:
                return 0.50
            if self.immune_deals_25_pct:
                return 0.25
            return base_mult
        if base_mult < 1.0:
            # Resist: check armor ignore perks
            _ignore = 0.0
            if dmg_type == "KINETIC":
                _ignore += self.kinetic_armor_ignore
            if dmg_type == "ELEMENTAL":
                _ignore += self.elemental_ignore_shield_armor
            if _ignore > 0:
                return base_mult + (1.0 - base_mult) * min(_ignore, 1.0)
        return base_mult

    def get_conditional_dmg_mult(self, target_hp_pct, is_elite, is_boss,
                                  player_hp_pct, is_frozen=False):
        """Conditional damage multipliers based on target/player state."""
        _m = 1.0
        # Target HP-based
        if target_hp_pct < 0.5 and self.dmg_vs_below_50_hp:
            _m += self.dmg_vs_below_50_hp
        if target_hp_pct > 0.8 and self.dmg_vs_hp_above_20:
            _m += self.dmg_vs_hp_above_20
        if target_hp_pct < 0.2 and self.execute_below_20_hp_mult:
            _m *= self.execute_below_20_hp_mult
        # Target type-based
        if is_elite and self.dmg_vs_elite:
            _m += self.dmg_vs_elite
        if is_boss and self.dmg_vs_boss:
            _m += self.dmg_vs_boss
        # Player HP-based
        if player_hp_pct < 0.3 and self.below_30_hp_dmg_mult:
            _m *= self.below_30_hp_dmg_mult
        if player_hp_pct <= 0.2 and self.below_2_hp_dmg_bonus:
            _m += self.below_2_hp_dmg_bonus
        # Frozen target
        if is_frozen:
            if self.frozen_enemy_vulnerability:
                _m += self.frozen_enemy_vulnerability
            if self.frozen_dmg_bonus:
                _m += self.frozen_dmg_bonus
        # Consecutive hit bonus
        if self.consecutive_hit_dmg_bonus and self._consecutive_hits > 0:
            _m += min(self.consecutive_hit_dmg_bonus * self._consecutive_hits, 1.0)
        return _m

    # =========================================================================
    # ON-KILL EFFECTS — called when an enemy dies
    # =========================================================================

    def on_kill(self, dmg_type, is_elite, is_boss):
        """Process kill and return list of effect dicts to apply.

        Returns list of dicts like:
            {"type": "heal", "amount": 1}
            {"type": "ammo", "amount": 5}
            {"type": "credits", "amount": 10}
            {"type": "ult_charge", "amount": 0.05}
            {"type": "stun_shockwave", "radius": 100}
        """
        import random as _rng
        effects = []
        self._kill_counter += 1

        # Vampiric healing
        if self.every_kill_heals:
            effects.append({"type": "heal", "amount": self.every_kill_heals})
        if self.kill_heal_chance and _rng.random() < self.kill_heal_chance:
            effects.append({"type": "heal", "amount": max(1, self.kill_heal_amount)})
        if self.kill_heal_per_n_kills and self._kill_counter % self.kill_heal_per_n_kills == 0:
            effects.append({"type": "heal", "amount": max(1, self.kill_heal_amount)})

        # Ammo recovery
        if self.ammo_recovery_from_kills and _rng.random() < self.ammo_recovery_from_kills:
            effects.append({"type": "ammo", "amount": 1})
        if dmg_type == "ENERGY" and self.energy_kill_ammo_refund:
            if _rng.random() < self.energy_kill_ammo_refund:
                effects.append({"type": "ammo", "amount": 1})

        # Credit drops
        if self.kills_drop_credits:
            effects.append({"type": "credits", "amount": 1})
        if is_elite and self.elite_kill_credit_bonus:
            effects.append({"type": "credits", "amount": int(50 * self.elite_kill_credit_bonus)})

        # Ult charge on kill
        if self.kill_ult_charge_bonus:
            effects.append({"type": "ult_charge", "amount": self.kill_ult_charge_bonus})
        if self.ult_kill_charge_refund:
            effects.append({"type": "ult_charge", "amount": self.ult_kill_charge_refund})

        # Energy kill stun shockwave
        if dmg_type == "ENERGY" and self.energy_kill_stun_shockwave:
            effects.append({"type": "stun_shockwave", "radius": int(100 * self.energy_kill_stun_shockwave)})

        # Explosive kill chain
        if dmg_type == "EXPLOSIVE" and self.explosive_kill_chain_chance:
            if _rng.random() < self.explosive_kill_chain_chance:
                effects.append({"type": "chain_explosion", "radius": 80})

        # Nanite heal on kill
        if self.nanite_swarm_heal_on_kill:
            effects.append({"type": "heal", "amount": self.nanite_swarm_heal_on_kill})

        return effects

    # =========================================================================
    # RUNTIME STATE — update kill streak tracking
    # =========================================================================

    def register_hit(self, target_id):
        """Track consecutive hits on same target for target_lock and combo."""
        if self._target_lock_id == target_id:
            self._target_lock_count += 1
            self._consecutive_hits += 1
        else:
            self._target_lock_id = target_id
            self._target_lock_count = 1
            self._consecutive_hits = 1

    def reset_consecutive(self):
        """Reset consecutive hit counter on miss."""
        self._consecutive_hits = 0

    def has_free_shot(self):
        """Check if this shot should be free (not consume ammo)."""
        if self.free_shot_chance > 0:
            import random as _rng
            return _rng.random() < self.free_shot_chance
        return False
