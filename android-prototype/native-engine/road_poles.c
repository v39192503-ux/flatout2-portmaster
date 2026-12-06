#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static pthread_mutex_t pole_bodies_lock = PTHREAD_MUTEX_INITIALIZER;
static uint32_t *pole_bodies;
static size_t pole_body_count;
static size_t pole_body_capacity;

static int is_road_pole_type(const char *type) {
    static const char *const names[] = {
        "lightpole_metal", "metal_lightpole", "racing_streetlight",
        "metal_trafficlightpole", "metal_electricpole", "metal_electricpole_new",
        "wood_electricpole", "wood_electricpole_new", "wood_Desert_Electricpole",
    };
    if (!type) return 0;
    for (size_t i = 0; i < sizeof(names) / sizeof(*names); ++i) {
        if (strcmp(type, names[i]) == 0) return 1;
    }
    return 0;
}

static int matches_numbered_model(const char *model, const char *prefix) {
    const size_t prefix_length = strlen(prefix);
    if (strncmp(model, prefix, prefix_length) != 0) return 0;
    const char *suffix = model + prefix_length;
    return suffix[strspn(suffix, "0123456789")] == '\0';
}

static int is_road_pole_model(const char *type, const char *model) {
    static const struct { const char *type; const char *prefix; } models[] = {
        {"metal_obstacle", "dyn_trafficlightpole_a_i_"},
        {"metal_obstacle", "dyn_streetlight_largepole_"},
        {"metal_obstacle", "dyn_lampost_cheap_"},
        {"metal_light", "dyn_trafficlightpole_a_ii_"},
        {"metal_light", "dyn_trafficlightpole_a_iii_"},
        {"metal_light", "dyn_trafficlightpole_a_iv_"},
        {"metal_light", "dyn_trafficlightpole_a_v_"},
        {"metal_light", "dyn_traficlightpole_d_i_traffictraficlightpole_"},
        {"metal_light", "dyn_traficlightpole_d_ii_traffictraficlightpole_"},
        {"metal_light", "dyn_lightpole_a_i_wide_"},
        {"metal_heavy", "dyn_lightpole_a_i_wide_"},
        {"wood_heavy", "dyn_lightpoleb_"},
        {"metal_pipes", "dyn_lightpole_"},
    };
    if (!type || !model) return 0;
    for (size_t i = 0; i < sizeof(models) / sizeof(*models); ++i) {
        if (strcmp(type, models[i].type) == 0 && matches_numbered_model(model, models[i].prefix)) return 1;
    }
    return 0;
}

static size_t find_pole_body(uint32_t body) {
    size_t i = 0;
    while (i < pole_body_count && pole_bodies[i] != body) ++i;
    return i;
}

void forget_road_pole_body(uint32_t body) {
    pthread_mutex_lock(&pole_bodies_lock);
    const size_t i = find_pole_body(body);
    if (i < pole_body_count) pole_bodies[i] = pole_bodies[--pole_body_count];
    pthread_mutex_unlock(&pole_bodies_lock);
}

int is_road_pole_body(uint32_t body) {
    if (!body) return 0;
    pthread_mutex_lock(&pole_bodies_lock);
    const int found = find_pole_body(body) < pole_body_count;
    pthread_mutex_unlock(&pole_bodies_lock);
    return found;
}

double road_pole_mass(uint32_t body, const char *type, const char *model, double stock_mass) {
    const int is_pole = is_road_pole_type(type) || is_road_pole_model(type, model);
    if (!body || !is_pole || !isfinite(stock_mass) || stock_mass <= 0.0) {
        forget_road_pole_body(body);
        return stock_mass;
    }
    pthread_mutex_lock(&pole_bodies_lock);
    int tracked = find_pole_body(body) < pole_body_count;
    if (!tracked && pole_body_count == pole_body_capacity && pole_body_capacity <= SIZE_MAX / 8) {
        const size_t new_capacity = pole_body_capacity ? pole_body_capacity * 2 : 64;
        uint32_t *grown = realloc(pole_bodies, new_capacity * sizeof(*pole_bodies));
        if (grown) {
            pole_bodies = grown;
            pole_body_capacity = new_capacity;
        }
    }
    if (!tracked && pole_body_count < pole_body_capacity) {
        pole_bodies[pole_body_count++] = body;
        tracked = 1;
    }
    pthread_mutex_unlock(&pole_bodies_lock);
    return tracked ? stock_mass * 1.3 : stock_mass;
}
