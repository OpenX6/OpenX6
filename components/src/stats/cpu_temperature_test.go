package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestCPUHotspotSources(t *testing.T) {
	root := t.TempDir()
	for name, v := range map[string][2]string{
		"thermal_zone9": {"cpu-1-2-1", "96200"},
		"thermal_zone3": {"cpuss-0", "87000"},
		"thermal_zone8": {"soc-chip-therm", "120000"},
		"thermal_zone4": {"cpu-2-1-0", "bad"},
		"thermal_zone5": {"cpu-2-2-0", "999999"},
	} {
		p := filepath.Join(root, name)
		os.Mkdir(p, 0700)
		os.WriteFile(filepath.Join(p, "type"), []byte(v[0]), 0600)
		os.WriteFile(filepath.Join(p, "temp"), []byte(v[1]), 0600)
	}
	paths := cpuThermalPaths(root)
	if len(paths) != 4 || readCPUHotspot(paths) != "96" {
		t.Fatal(paths, readCPUHotspot(paths))
	}
	if readCPUHotspot(nil) != "--" {
		t.Fatal("missing sensor fabricated a reading")
	}
	os.RemoveAll(root)
	if readCPUHotspot(paths) != "--" {
		t.Fatal("failed reads retained stale temperature")
	}
}
