package main

import (
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

// Discover by type: thermal zone indices vary between camera revisions.
func cpuThermalPaths(root string) []string {
	paths := []string{}
	zones, _ := filepath.Glob(filepath.Join(root, "thermal_zone*", "type"))
	for _, p := range zones {
		b, err := os.ReadFile(p)
		name := strings.TrimSpace(string(b))
		if err == nil && (strings.HasPrefix(name, "cpu-") || strings.HasPrefix(name, "cpuss-")) {
			paths = append(paths, filepath.Join(filepath.Dir(p), "temp"))
		}
	}
	return paths
}

func readCPUHotspot(paths []string) string {
	max := -999.0
	for _, p := range paths {
		b, err := os.ReadFile(p)
		if err != nil {
			continue
		}
		v, err := strconv.ParseFloat(strings.TrimSpace(string(b)), 64)
		v /= 1000
		if err == nil && v > -20 && v < 150 && v > max {
			max = v
		}
	}
	return socDegrees(max)
}
