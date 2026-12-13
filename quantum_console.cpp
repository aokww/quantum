#include <iostream>
#include <fstream>
#include <string>
#include <random>
#include <cstdlib>
#include <vector>
#include <filesystem>
#include <algorithm>

static const std::vector<std::string> COLORS = {
    "green", "red", "yellow", "blue", "cyan", "magenta", "white", "orange"
};

static std::filesystem::path locate_main_py(const char* argv0) {
    std::error_code ec;
    std::filesystem::path exe = std::filesystem::weakly_canonical(argv0, ec);
    if (ec) exe = std::filesystem::absolute(argv0, ec);
    std::vector<std::filesystem::path> candidates;
    if (!ec) {
        candidates.push_back(exe.parent_path() / "main.py");
        candidates.push_back(exe.parent_path() / "bin" / "main.py");
    }
    auto cwd = std::filesystem::current_path(ec);
    candidates.push_back(cwd / "main.py");
    candidates.push_back(cwd / "bin" / "main.py");
    for (auto& c : candidates) {
        std::error_code e2;
        if (std::filesystem::exists(c, e2) && !e2) return c;
    }
    return {};
}

static std::string gen_password(int n) {
    static const std::string charset =
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<int> dist(0, static_cast<int>(charset.size()) - 1);
    std::string s;
    s.reserve(n);
    for (int i = 0; i < n; ++i) s += charset[dist(gen)];
    return s;
}

static void print_usage() {
    std::cout << "Usage:\n"
              << "  quantum_console -data               show all entries\n"
              << "  quantum_console -color <name>       set theme color\n"
              << "  quantum_console -gp[N]              generate password of N chars (default 8)\n"
              << "  quantum_console -gp N               same as above\n"
              << "Colors: ";
    for (size_t i = 0; i < COLORS.size(); ++i) {
        if (i) std::cout << ", ";
        std::cout << COLORS[i];
    }
    std::cout << "\n";
}

int main(int argc, char** argv) {
    if (argc < 2) {
        print_usage();
        return 0;
    }

    auto main_py = locate_main_py(argv[0]);
    // data files (vault.dat, theme.cfg) live in the folder above bin/
    auto base = main_py.empty() ? std::filesystem::current_path() : main_py.parent_path();
    if (base.filename() == "bin") base = base.parent_path();

    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];

        if (a == "-data") {
            if (main_py.empty()) {
                std::cerr << "main.py not found (looked in ., bin/ next to the binary and in cwd)\n";
                continue;
            }
            std::string cmd = "python \"" + main_py.string() + "\" --data";
            int rc = std::system(cmd.c_str());
            if (rc != 0) std::cerr << "Failed to run python. Is it installed and in PATH?\n";
        }
        else if (a == "-color") {
            if (i + 1 >= argc) {
                std::cerr << "Missing color name\n";
                continue;
            }
            std::string name = argv[++i];
            bool valid = false;
            for (auto& c : COLORS) if (c == name) { valid = true; break; }
            if (!valid) {
                std::cerr << "Unknown color: " << name << "\n";
                continue;
            }
            std::ofstream f(base / "theme.cfg");
            if (!f) {
                std::cerr << "Cannot write theme.cfg\n";
                continue;
            }
            f << name << "\n";
            std::cout << "Theme set to " << name << "\n";
        }
        else if (a.rfind("-gp", 0) == 0) {
            int n = 8;
            std::string rest = a.substr(3);
            if (rest.empty() && i + 1 < argc) {
                std::string next = argv[i + 1];
                if (!next.empty() && std::all_of(next.begin(), next.end(), ::isdigit)) {
                    rest = next;
                    ++i;
                }
            }
            if (!rest.empty()) {
                try { n = std::stoi(rest); } catch (...) { n = 8; }
            }
            if (n < 1) n = 8;
            if (n > 256) n = 256;
            std::cout << gen_password(n) << "\n";
        }
        else {
            std::cerr << "Unknown option: " << a << "\n";
        }
    }
    return 0;
}