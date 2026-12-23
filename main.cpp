#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr double kEarthRadiusKm = 6371.0088;

struct Unit {
    std::string id;
    double latitude;
    double longitude;
    double speed_kph;
    double prep_minutes;
    bool available;
    std::vector<std::string> capabilities;
};

struct Incident {
    std::string id;
    double latitude;
    double longitude;
    std::vector<std::string> required_capabilities;
};

struct Assignment {
    std::string unit_id;
    double distance_km;
    double eta_minutes;
};

void validate_coordinate(double value, double minimum, double maximum, const std::string& name) {
    if (!std::isfinite(value) || value < minimum || value > maximum) {
        throw std::invalid_argument(name + " is outside its valid range");
    }
}

double haversine_km(double lat_a, double lon_a, double lat_b, double lon_b) {
    validate_coordinate(lat_a, -90.0, 90.0, "latitude_a");
    validate_coordinate(lat_b, -90.0, 90.0, "latitude_b");
    validate_coordinate(lon_a, -180.0, 180.0, "longitude_a");
    validate_coordinate(lon_b, -180.0, 180.0, "longitude_b");

    const double radians = std::acos(-1.0) / 180.0;
    const double phi_a = lat_a * radians;
    const double phi_b = lat_b * radians;
    const double delta_phi = (lat_b - lat_a) * radians;
    const double delta_lambda = (lon_b - lon_a) * radians;
    const double hav = std::pow(std::sin(delta_phi / 2.0), 2.0)
        + std::cos(phi_a) * std::cos(phi_b)
        * std::pow(std::sin(delta_lambda / 2.0), 2.0);
    return 2.0 * kEarthRadiusKm * std::asin(std::sqrt(std::min(1.0, hav)));
}

std::optional<Assignment> select_unit(const Incident& incident, const std::vector<Unit>& units) {
    if (incident.id.empty()) {
        throw std::invalid_argument("incident id must not be empty");
    }
    validate_coordinate(incident.latitude, -90.0, 90.0, "incident latitude");
    validate_coordinate(incident.longitude, -180.0, 180.0, "incident longitude");

    std::optional<Assignment> best;
    for (const auto& unit : units) {
        if (unit.id.empty()) {
            throw std::invalid_argument("unit id must not be empty");
        }
        validate_coordinate(unit.latitude, -90.0, 90.0, "unit latitude");
        validate_coordinate(unit.longitude, -180.0, 180.0, "unit longitude");
        if (!std::isfinite(unit.speed_kph) || unit.speed_kph <= 0.0 || unit.speed_kph > 300.0) {
            throw std::invalid_argument("unit speed must be greater than 0 and no more than 300 km/h");
        }
        if (!std::isfinite(unit.prep_minutes) || unit.prep_minutes < 0.0
            || unit.prep_minutes > 1440.0) {
            throw std::invalid_argument("unit preparation time must be between 0 and 1440 minutes");
        }
        if (!unit.available) {
            continue;
        }
        const bool capable = std::all_of(
            incident.required_capabilities.begin(), incident.required_capabilities.end(),
            [&unit](const std::string& required) {
                return std::find(unit.capabilities.begin(), unit.capabilities.end(), required)
                    != unit.capabilities.end();
            }
        );
        if (!capable) {
            continue;
        }
        const double distance = haversine_km(
            incident.latitude, incident.longitude, unit.latitude, unit.longitude
        );
        const double eta = distance / unit.speed_kph * 60.0 + unit.prep_minutes;
        if (!best || eta < best->eta_minutes
            || (eta == best->eta_minutes && unit.id < best->unit_id)) {
            best = Assignment{unit.id, distance, eta};
        }
    }
    return best;
}

void run_self_tests() {
    const double distance = haversine_km(0.0, 0.0, 0.0, 1.0);
    if (distance < 111.0 || distance > 112.0) {
        throw std::runtime_error("haversine distance self-test failed");
    }
    const Incident incident{"INC-1", 26.8467, 80.9462, {"ambulance", "als"}};
    const std::vector<Unit> units{
        {"BUSY", 26.8468, 80.9462, 50.0, 0.0, false, {"ambulance", "als"}},
        {"FAR", 27.0, 81.0, 40.0, 0.0, true, {"ambulance", "als"}},
        {"NEAR", 26.8468, 80.9462, 40.0, 1.0, true, {"ambulance", "als"}},
        {"UNQUALIFIED", 26.8467, 80.9462, 40.0, 0.0, true, {"fire"}},
    };
    const auto selected = select_unit(incident, units);
    if (!selected || selected->unit_id != "NEAR") {
        throw std::runtime_error("capability and availability self-test failed");
    }
    bool rejected_coordinate = false;
    try {
        (void)haversine_km(91.0, 0.0, 0.0, 0.0);
    } catch (const std::invalid_argument&) {
        rejected_coordinate = true;
    }
    if (!rejected_coordinate) {
        throw std::runtime_error("coordinate validation self-test failed");
    }
    bool rejected_preparation_time = false;
    try {
        const std::vector<Unit> invalid_units{
            {"BAD-PREP", 26.8467, 80.9462, 40.0, 1441.0, true, {"ambulance", "als"}},
        };
        (void)select_unit(incident, invalid_units);
    } catch (const std::invalid_argument&) {
        rejected_preparation_time = true;
    }
    if (!rejected_preparation_time) {
        throw std::runtime_error("preparation-time validation self-test failed");
    }
}

void run_demo() {
    const Incident incident{"INC-1001", 26.8467, 80.9462, {"ambulance", "advanced_life_support"}};
    const std::vector<Unit> units{
        {"AMB-01", 26.8480, 80.9450, 42.0, 2.0, true,
            {"ambulance", "advanced_life_support"}},
        {"AMB-02", 26.8600, 80.9500, 40.0, 2.0, true, {"ambulance"}},
        {"FIRE-01", 26.8460, 80.9460, 35.0, 1.0, true, {"fire"}},
    };
    const auto selected = select_unit(incident, units);
    std::cout << "EDEN C++ dispatch reference\n";
    if (!selected) {
        std::cout << "No eligible unit available for " << incident.id << '\n';
        return;
    }
    std::cout << std::fixed << std::setprecision(2)
              << "Incident: " << incident.id << '\n'
              << "Selected unit: " << selected->unit_id << '\n'
              << "Distance (km): " << selected->distance_km << '\n'
              << "Estimated total minutes: " << selected->eta_minutes << '\n';
}
}  // namespace

int main(int argc, char* argv[]) {
    try {
        const std::string command = argc > 1 ? argv[1] : "demo";
        if (command == "--self-test") {
            run_self_tests();
            std::cout << "C++ self-tests passed.\n";
            return 0;
        }
        if (command == "demo") {
            run_demo();
            return 0;
        }
        std::cerr << "Usage: eden_cpp [demo|--self-test]\n";
        return 2;
    } catch (const std::exception& error) {
        std::cerr << "EDEN error: " << error.what() << '\n';
        return 2;
    }
}
