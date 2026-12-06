"""Apply half the supplied variant 2 changes over the v0.7.14 UC baseline."""
from hashlib import sha256

INPUTS = {'recomp_0708.c': "93dc6ea8415cb03165830415ffa9d17e18a46ffce59d186a8c2a81e0a2f85891"}
VARIANT_BED_SHA256 = "391fa6ad05b8cd282679b078d8c687c805861cce54d2d96ea54b32dd8081301e"
VARIANT_BFS_SHA256 = "92ff2d3a7649a7d58924c2e4e06cf18104969d603b10c6557c4c01666e88aba9"
STOCK_UC_BED_SHA256 = "d4754491009999bc4f2e7372827ae34cd788ee8cd670c63d97a2646ea06ae683"
MIX = 0.50
# (type, UC stock, effective variant); top-level reassignment replaces the table.
MASS = (
    ('Basketball', 100.0, 1000.0),
    ('Bowlingball', 500.0, 5000.0),
    ('Breakdown_area_A', 100.0, 1000.0),
    ('Breakdown_area_B', 100.0, 1000.0),
    ('Breakdown_area_C', 100.0, 1000.0),
    ('Breakdown_area_D', 100.0, 1000.0),
    ('Breakdown_area_E', 100.0, 1000.0),
    ('Bridge_Covered_a_pillar_tilt_a', 600.0, 6000.0),
    ('Burning_ring', 500.0, 5000.0),
    ('Card_clubs_ace', 5000.0, 50000.0),
    ('Card_clubs_eight', 5000.0, 50000.0),
    ('Card_clubs_five', 5000.0, 50000.0),
    ('Card_clubs_four', 5000.0, 50000.0),
    ('Card_clubs_jack', 5000.0, 50000.0),
    ('Card_clubs_king', 5000.0, 50000.0),
    ('Card_clubs_nine', 5000.0, 50000.0),
    ('Card_clubs_queen', 5000.0, 50000.0),
    ('Card_clubs_seven', 5000.0, 50000.0),
    ('Card_clubs_six', 5000.0, 50000.0),
    ('Card_clubs_ten', 5000.0, 50000.0),
    ('Card_clubs_three', 5000.0, 50000.0),
    ('Card_clubs_two', 5000.0, 50000.0),
    ('Card_diamonds_ace', 5000.0, 50000.0),
    ('Card_diamonds_eight', 5000.0, 50000.0),
    ('Card_diamonds_five', 5000.0, 50000.0),
    ('Card_diamonds_four', 5000.0, 50000.0),
    ('Card_diamonds_jack', 5000.0, 50000.0),
    ('Card_diamonds_king', 5000.0, 50000.0),
    ('Card_diamonds_nine', 5000.0, 50000.0),
    ('Card_diamonds_queen', 5000.0, 50000.0),
    ('Card_diamonds_seven', 5000.0, 50000.0),
    ('Card_diamonds_six', 5000.0, 50000.0),
    ('Card_diamonds_ten', 5000.0, 50000.0),
    ('Card_diamonds_three', 5000.0, 50000.0),
    ('Card_diamonds_two', 5000.0, 50000.0),
    ('Card_hearts_ace', 5000.0, 50000.0),
    ('Card_hearts_eight', 5000.0, 50000.0),
    ('Card_hearts_five', 5000.0, 50000.0),
    ('Card_hearts_four', 5000.0, 50000.0),
    ('Card_hearts_jack', 5000.0, 50000.0),
    ('Card_hearts_king', 5000.0, 50000.0),
    ('Card_hearts_nine', 5000.0, 50000.0),
    ('Card_hearts_queen', 5000.0, 50000.0),
    ('Card_hearts_seven', 5000.0, 50000.0),
    ('Card_hearts_six', 5000.0, 50000.0),
    ('Card_hearts_ten', 5000.0, 50000.0),
    ('Card_hearts_three', 5000.0, 50000.0),
    ('Card_hearts_two', 5000.0, 50000.0),
    ('Card_joker', 5000.0, 50000.0),
    ('Card_spades_ace', 5000.0, 50000.0),
    ('Card_spades_eight', 5000.0, 50000.0),
    ('Card_spades_five', 5000.0, 50000.0),
    ('Card_spades_four', 5000.0, 50000.0),
    ('Card_spades_jack', 5000.0, 50000.0),
    ('Card_spades_king', 5000.0, 50000.0),
    ('Card_spades_nine', 5000.0, 50000.0),
    ('Card_spades_queen', 5000.0, 50000.0),
    ('Card_spades_seven', 5000.0, 50000.0),
    ('Card_spades_six', 5000.0, 50000.0),
    ('Card_spades_ten', 5000.0, 50000.0),
    ('Card_spades_three', 5000.0, 50000.0),
    ('Card_spades_two', 5000.0, 50000.0),
    ('Launch_bar', 300.0, 3000.0),
    ('Launch_sign', 1000.0, 10000.0),
    ('Mattress', 100.0, 1000.0),
    ('Mattress_gate_180', 100.0, 1000.0),
    ('Moving_player', 1200.0, 12000.0),
    ('Soccerball', 50.0, 500.0),
    ('Static_player', 1750.0, 17500.0),
    ('ad_sign_larger', 500.0, 850.0),
    ('ad_sign_smaller', 250.0, 2500.0),
    ('advert_wood', 80.0, 700.0),
    ('barrel_show', 250.0, 2500.0),
    ('basketball_plate', 3500.0, 35000.0),
    ('bowling_pin', 200.0, 2000.0),
    ('bridge_metal', 100.0, 1000.0),
    ('bridge_metal_2', 100.0, 1000.0),
    ('canal_box', 120.0, 150.0),
    ('cardboard_box', 100.0, 150.0),
    ('carwash_brush', 640.0, 6000.0),
    ('concrete_block_superheavy', 1000.0, 10000.0),
    ('curling_disk_A', 80.0, 800.0),
    ('curling_disk_B', 80.0, 800.0),
    ('curling_disk_C', 80.0, 800.0),
    ('curling_disk_D', 80.0, 800.0),
    ('curling_disk_E', 80.0, 800.0),
    ('curling_disk_F', 80.0, 800.0),
    ('curling_disk_G', 80.0, 800.0),
    ('curling_disk_H', 80.0, 800.0),
    ('dartboard', 400.0, 4000.0),
    ('doll_part', 3500.0, 35000.0),
    ('exploding_gasbottle', 180.0, 1800.0),
    ('exploding_medium_gasbottle', 180.0, 1800.0),
    ('exploding_mild_gasbottle', 180.0, 1800.0),
    ('exploding_weak_gasbottle', 180.0, 1800.0),
    ('exploding_weak_gasbottle_physic', 180.0, 1800.0),
    ('explosive_cropduster', 2000.0, 20000.0),
    ('explosive_gaspump', 1000.0, 10000.0),
    ('fence_metal', 100.0, 900.0),
    ('fence_wood', 80.0, 700.0),
    ('fighter_hull', 6000.0, 240000.0),
    ('firestarter', 500.0, 7500.0),
    ('gasbottle_explosion', 180.0, 1800.0),
    ('gasbottle_explosion_physic', 180.0, 1800.0),
    ('glass_racing_pit', 10.0, 80.0),
    ('hay_bale', 640.0, 2400.0),
    ('hay_box', 50.0, 200.0),
    ('lightpole_metal', 100.0, 1500.0),
    ('mesa_rock_medium', 180.0, 1000.0),
    ('metal_barrel_explosive', 180.0, 1800.0),
    ('metal_car', 2500.0, 5000.0),
    ('metal_car_stationwagon', 120.0, 4800.0),
    ('metal_container', 1000.0, 10.0),
    ('metal_electricpole', 1500.0, 17500.0),
    ('metal_electricpole_new', 1500.0, 17500.0),
    ('metal_barrel', 180.0, 200.0),
    ('metal_gate_180', 100.0, 1000.0),
    ('metal_light', 100.0, 1800.0),
    ('metal_heavy', 2000.0, 20000.0),
    ('metal_lightpole', 500.0, 15000.0),
    ('metal_medium', 450.0, 4500.0),
    ('metal_obstacle', 1000.0, 10000.0),
    ('metal_oiltank', 3000.0, 30000.0),
    ('metal_pipes', 100.0, 2500.0),
    ('metal_structure_tilt', 100.0, 1000.0),
    ('metal_trafficlightpole', 1400.0, 14000.0),
    ('metal_trailerhome', 9000.0, 20000.0),
    ('metal_watertank', 1000.0, 10000.0),
    ('metal_wirefence', 100.0, 1000.0),
    ('plastic_heavy', 700.0, 7000.0),
    ('plastic_light', 80.0, 150.0),
    ('plastic_medium', 350.0, 250.0),
    ('plastic_obstacle', 180.0, 200.0),
    ('plastic_toilet', 250.0, 2250.0),
    ('pofout', 400.0, 4000.0),
    ('rac_boulder', 2500.0, 25000.0),
    ('rac_boulder_medium', 1200.0, 12000.0),
    ('rac_boulder_small', 900.0, 9000.0),
    ('racing_ads', 1000.0, 11000.0),
    ('racing_crane', 700.0, 7000.0),
    ('racing_overroadad', 500.0, 5000.0),
    ('rock_heavy', 2000.0, 20000.0),
    ('rock_light', 80.0, 800.0),
    ('rock_obstacle', 1000.0, 10000.0),
    ('rock_sculpture', 1100.0, 11000.0),
    ('rolling_stones', 800.0, 8000.0),
    ('rubber_cone', 20.0, 50.0),
    ('rubber_tire', 50.0, 400.0),
    ('sheetmetal_fence', 500.0, 5000.0),
    ('silent_box', 120.0, 140.0),
    ('ski', 5000.0, 50000.0),
    ('survey_car', 180.0, 12800.0),
    ('wood_Desert_Electricpole', 1500.0, 20000.0),
    ('wood_barrel', 220.0, 2200.0),
    ('wood_electricpole', 1500.0, 20000.0),
    ('wood_electricpole_crossbar', 10.0, 1851.0),
    ('wood_electricpole_new', 1500.0, 20000.0),
    ('wood_fence', 50.0, 400.0),
    ('wood_fence_leg_heavy', 170.0, 6800.0),
    ('wood_fence_leg_medium', 130.0, 5200.0),
    ('wood_fence_pole_long', 120.0, 4800.0),
    ('wood_fence_pole_short', 90.0, 3600.0),
    ('wood_firelog_small', 40.0, 1600.0),
    ('wood_gate_180', 230.0, 2000.0),
    ('wood_heavy', 1200.0, 12000.0),
    ('wood_light', 80.0, 500.0),
    ('wood_obstacle', 200.0, 1000.0),
    ('wooden_log', 400.0, 4000.0),
    ('loglifter_crane', 400.0, 4000.0),
    ('racing_streetlight', 500.0, 20000.0),
)
RESTITUTION = (
    ('ad_sign_smaller', 0.08, 2.0),
    ('canal_box', 0.08, 0.04),
    ('cardboard_box', 0.1, 0.01),
    ('fighter_hull', 0.2, 0.9),
    ('glass_racing_pit', 0.1, 0.18),
    ('lightpole_metal', 0.2, 0.4),
    ('metal_car', 0.07, 0.99),
    ('metal_car_stationwagon', 0.15, 0.99),
    ('metal_electricpole', 0.01, 0.99),
    ('metal_electricpole_new', 0.01, 0.99),
    ('metal_light', 0.2, 0.9),
    ('metal_trailerhome', 0.07, 0.99),
    ('plastic_light', 0.35, 0.3),
    ('racing_streetlight', 0.1, 0.99),
    ('rubber_tire', 0.35, 0.2),
    ('silent_box', 0.08, 0.04),
    ('wood_Desert_Electricpole', 0.01, 0.99),
    ('wood_electricpole', 0.01, 0.99),
    ('wood_electricpole_new', 0.01, 0.99),
    ('wood_fence_leg_heavy', 0.15, 0.99),
    ('wood_fence_leg_medium', 0.15, 0.99),
    ('wood_fence_pole_long', 0.15, 0.44),
    ('wood_fence_pole_short', 0.15, 0.4),
    ('wood_firelog_small', 0.25, 0.99),
)

NAME = '(MEM32(esp + 0x3C) ? (const char*)ADDR(MEM32(esp + 0x3C)) : NULL)'
MASS_ANCHOR = '    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x54) = _v; } /* 0x0059110B: fstp dword ptr [esp + 0x54] */\n'
REST_ANCHOR = '    { float _v = (float)fp_pop(); *(float*)ADDR(esp + 0x44) = _v; } /* 0x00591119: fstp dword ptr [esp + 0x44] */\n'
WAKE_ANCHOR = '    { float _v = (float)fp_pop(); *(float*)ADDR(ebp + 0x194) = _v; } /* 0x00591166: fstp dword ptr [ebp + 0x194] */\n'
STREETLIGHT_WAKEUP = (10.0, 1.25)


def blend(stock, variant):
    return stock + (variant - stock) * MIX


def float_literal(number):
    value = f'{number:.9g}'
    return value + ('f' if '.' in value or 'e' in value else '.0f')

def helper():
    def emit(name, rows):
        lines = [f'static double {name}(const char *type, double value) {{',
                 '    static const struct { const char *type; float old_value, new_value; } rows[] = {']
        lines += [f'        {{"{type_}", {float_literal(stock)}, {float_literal(blend(stock, variant))}}},'
                  for type_, stock, variant in rows]
        lines += ['    };', '    if (!type) return value;',
                  '    for (size_t i = 0; i < sizeof(rows) / sizeof(rows[0]); ++i) {',
                  '        if ((float)value == rows[i].old_value && strcmp(type, rows[i].type) == 0) {',
                  '            return rows[i].new_value;', '        }', '    }',
                  '    return value;', '}']
        return "\n".join(lines) + "\n"
    return emit('uc_variant2_mass', MASS) + emit('uc_variant2_restitution', RESTITUTION)

def update_unit(name, source):
    if name not in INPUTS or sha256(source.encode()).hexdigest() != INPUTS[name]:
        raise ValueError('Unexpected v0.7.14 source for ' + name)
    helper_anchor = 'static int uc_object_is(const char *type, const char *name) {'
    for anchor in (helper_anchor, MASS_ANCHOR, REST_ANCHOR, WAKE_ANCHOR):
        if source.count(anchor) != 1:
            raise ValueError('Unexpected variant 2 anchor')
    source = source.replace(helper_anchor, helper() + helper_anchor, 1)
    source = source.replace(MASS_ANCHOR, '    _st[0] = uc_variant2_mass(' + NAME + ', _st[0]);\n' + MASS_ANCHOR, 1)
    source = source.replace(REST_ANCHOR, '    _st[0] = uc_variant2_restitution(' + NAME + ', _st[0]);\n' + REST_ANCHOR, 1)
    stock, _ = STREETLIGHT_WAKEUP
    wake = blend(*STREETLIGHT_WAKEUP)
    return source.replace(WAKE_ANCHOR,
                          f'    if (uc_object_is({NAME}, "racing_streetlight") && _st[0] == {stock}) _st[0] = {wake};\n'
                          + WAKE_ANCHOR, 1)
