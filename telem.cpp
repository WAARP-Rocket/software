#include <iostream>
#include <fstream>
#include <string>
#include <thread>
#include <chrono>
#include <sstream>

using namespace std;

// Read an integer from a file
bool readIntFromFile(const string &path, long &value) {
    ifstream file(path);
    if (!file.is_open()) return false;
    file >> value;
    return true;
}

// Get CPU temperature (°C)
double getCPUTemperature() {
    long temp_milli;
    if (readIntFromFile("/sys/class/thermal/thermal_zone0/temp", temp_milli)) {
        return temp_milli / 1000.0;
    }
    return -1;
}

// Get CPU usage percentage
double getCPUUsage() {
    static long lastIdle = 0, lastTotal = 0;

    ifstream file("/proc/stat");
    string cpu;
    long user, nice, system, idle, iowait, irq, softirq, steal;
    file >> cpu >> user >> nice >> system >> idle >> iowait >> irq >> softirq >> steal;

    long idleTime = idle + iowait;
    long totalTime = user + nice + system + idle + iowait + irq + softirq + steal;

    long diffIdle = idleTime - lastIdle;
    long diffTotal = totalTime - lastTotal;

    lastIdle = idleTime;
    lastTotal = totalTime;

    if (diffTotal == 0) return 0.0;

    return (1.0 - (double)diffIdle / diffTotal) * 100.0;
}

// Get memory usage percent
double getMemoryUsage() {
    ifstream file("/proc/meminfo");
    string key;
    long value;
    long memTotal = 0, memAvail = 0;

    while (file >> key >> value) {
        if (key == "MemTotal:") memTotal = value;
        if (key == "MemAvailable:") memAvail = value;
        if (memTotal && memAvail) break;
    }

    if (memTotal == 0) return -1;

    return (1.0 - (double)memAvail / memTotal) * 100.0;
}

int main() {
    ofstream log("telemetry_log.csv", ios::app);

    if (!log.is_open()) {
        cerr << "Error: could not open log file." << endl;
        return 1;
    }

    // Write CSV header if file is empty
    log.seekp(0, ios::end);
    if (log.tellp() == 0) {
        log << "Timestamp,CPU_Temp_C,CPU_Usage_Percent,Memory_Usage_Percent\n";
    }

    cout << "Starting telemetry logging... Press Ctrl+C to stop." << endl;

    while (true) {
        double temp = getCPUTemperature();
        double cpu = getCPUUsage();
        double mem = getMemoryUsage();

        // Timestamp
        auto now = chrono::system_clock::to_time_t(chrono::system_clock::now());
        string timeStr = string(ctime(&now));
        timeStr.pop_back();  // remove newline

        // Log to file
        log << timeStr << "," << temp << "," << cpu << "," << mem << "\n";
        log.flush();

        cout << "Logged: Temp=" << temp << "°C, CPU=" << cpu
             << "%, Mem=" << mem << "%" << endl;

        this_thread::sleep_for(chrono::seconds(1));
    }

    return 0;
}
