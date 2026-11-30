package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestNativeDataIgnoresOldFirmwareAndCoordinator(t *testing.T) {
	for _, version := range []string{"0.8.825", "0.8.827", "1.2.36", "older-modified", "unknown-future", ""} {
		t.Run(version, func(t *testing.T) {
			c, root := stockConfig(t)
			os.MkdirAll(filepath.Join(root, "tmp"), 0700)
			os.WriteFile(filepath.Join(root, "ins/etc/version.txt"), []byte(version), 0600)
			os.WriteFile(filepath.Join(root, "usr/bin/ins_otad"), []byte("unrecognized updater"), 0755)
			os.MkdirAll(filepath.Join(root, "data/x6-sd-update"), 0700)
			os.WriteFile(filepath.Join(root, "data/x6-sd-update/state.json"), []byte("broken pending old coordinator"), 0600)
			os.MkdirAll(filepath.Join(root, "data/x6-owner-features"), 0700)
			os.WriteFile(filepath.Join(root, "data/x6-owner-features/complete.json"), []byte("incomplete old release"), 0600)
			for i, path := range featurePaths {
				if i%2 == 0 {
					continue
				}
				p := filepath.Join(root, path)
				os.MkdirAll(filepath.Dir(p), 0700)
				os.WriteFile(p, []byte("modified old program"), 0600)
			}
			for run := 0; run < 2; run++ {
				if e := nativeDataHandoff(root, c, "pre"); e != nil {
					t.Fatal(e)
				}
				if e := nativeDataHandoff(root, c, "post"); e != nil {
					t.Fatal(e)
				}
			}
			if b, _ := os.ReadFile(filepath.Join(root, "data/x6-sd-update/state.json")); string(b) != "broken pending old coordinator" {
				t.Fatal("old journal unexpectedly used")
			}
		})
	}
}
