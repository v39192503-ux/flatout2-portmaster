struct RoadWeight {
    const char *type;
    float mass;
    double restitution;
};

/* Body values from the supplied Ultimate Carnage 3.5 BED. */
static const struct RoadWeight uc35_weights[] = {
    {"lightpole_metal", 1500.0f, 0.4},
    {"metal_lightpole", 15000.0f, 0.003},
    {"racing_streetlight", 20000.0f, 0.99},
    {"metal_trafficlightpole", 14000.0f, 0.01},
    {"metal_electricpole", 17500.0f, 0.99},
    {"metal_electricpole_new", 17500.0f, 0.99},
    {"wood_electricpole", 20000.0f, 0.99},
    {"wood_electricpole_new", 20000.0f, 0.99},
    {"wood_Desert_Electricpole", 20000.0f, 0.99},
    {"metal_wirefence", 750.0f, 0.02},
    {"wood_fence", 400.0f, 0.2},
    {"sheetmetal_fence", 3750.0f, 0.1},
    {"fence_wood", 525.0f, 0.2},
    {"fence_metal", 750.0f, 0.2},
    {"wood_fence_leg_medium", 5200.0f, 0.99},
    {"wood_fence_leg_heavy", 6800.0f, 0.99},
    {"rock_light", 800.0f, 0.99},
    {"rock_obstacle", 10000.0f, 0.99},
    {"rock_heavy", 20000.0f, 0.99},
    {"metal_watertank", 10000.0f, 0.99},
    {"rubber_tire", 300.0f, 0.35},
    {"racing_rubber_tire", 300.0f, 0.3},
};

/* The shared types below are admitted only for v0.7.4's known pole models.
 * The source BED has two conflicting metal_light definitions. Those bodies
 * retain their v0.7.4 values. */
static const struct RoadWeight uc35_shared_poles[] = {
    {"metal_obstacle", 10000.0f, 0.1},
    {"metal_heavy", 20000.0f, 0.07},
    {"wood_heavy", 12000.0f, 0.12},
    {"metal_pipes", 2500.0f, 0.25},
};

static const struct RoadWeight *find_uc35_weight(const struct RoadWeight *weights, size_t count,
                                                  const char *type) {
    for (size_t i = 0; i < count; ++i) {
        if (strcmp(weights[i].type, type) == 0) return &weights[i];
    }
    return NULL;
}

static double apply_uc35_weight(uint32_t body, const char *type, const char *model,
                                 float *mass, double stock_restitution) {
    if (!body || !type || !isfinite(*mass) || *mass <= 0.0f) return stock_restitution;
    const int pole = is_road_pole_type(type) || is_road_pole_model(type, model);
    if (pole && !is_road_pole_body(body)) return stock_restitution;
    const struct RoadWeight *weight = find_uc35_weight(uc35_weights,
                                                       sizeof(uc35_weights) / sizeof(*uc35_weights), type);
    if (!weight && pole) {
        weight = find_uc35_weight(uc35_shared_poles,
                                  sizeof(uc35_shared_poles) / sizeof(*uc35_shared_poles), type);
    }
    if (!weight) return stock_restitution;
    *mass = weight->mass;
    return weight->restitution;
}
