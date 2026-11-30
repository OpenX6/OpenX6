package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// Run the actual pre/post data hook sequentially on one simulated /data.
// A release hash, program manifest, or old journal must not be an authorization gate.
func TestNativeForwardRoutesPreserveHolderAndSettings(t *testing.T) {
	c, root := stockConfig(t)
	os.MkdirAll(filepath.Join(root, "tmp"), 0700)
	os.MkdirAll(filepath.Join(root, "data/x6-owner-features"), 0700)
	os.MkdirAll(filepath.Join(root, "data/x6-sd-update"), 0700)
	os.WriteFile(filepath.Join(root, "data/x6-sd-update/state.json"), []byte("broken historical journal"), 0600)
	os.WriteFile(filepath.Join(root, "data/x6-owner-features/complete.json"), []byte("stale layout receipt"), 0600)
	for _, path := range featurePaths {
		p := filepath.Join(root, path)
		os.MkdirAll(filepath.Dir(p), 0700)
		os.WriteFile(p, []byte("user modified GUI/library: no known hash"), 0600)
	}
	for path, allowed := range featurePreferences {
		p := filepath.Join(root, path)
		os.MkdirAll(filepath.Dir(p), 0700)
		os.WriteFile(p, []byte{allowed[0]}, 0600)
	}
	snapshot := func() map[string][]byte {
		out := map[string][]byte{}
		for _, role := range roles {
			p := filepath.Join(root, holderDir, filepath.Base(role))
			b, e := os.ReadFile(p)
			if e != nil {
				t.Fatal(e)
			}
			out[p] = b
		}
		for path := range featurePreferences {
			p := filepath.Join(root, path)
			out[p], _ = os.ReadFile(p)
		}
		return out
	}
	// The installed Holder differs from the new package's enrollment defaults.
	files := map[string][]byte{}
	pins := map[string]string{}
	for role, b := range c.InitialKeys {
		b = bytes.Clone(b)
		if strings.HasSuffix(role, ".pub") {
			b[0] ^= 1
		}
		files[filepath.Base(role)] = b
		pins[filepath.Base(role)] = sumBytes(b)
	}
	files["pins.json"], _ = json.Marshal(pins)
	if e := publish(root, holderDir, files, false); e != nil {
		t.Fatal(e)
	}
	original := snapshot()
	for _, step := range []struct{ name, source, seed string }{
		{"1.0-to-current-via-desktop", "1.2.36 OpenX6 1.0", strings.Repeat("a", 64)},
		{"1.1-to-current", "1.2.36 OpenX6 1.1", strings.Repeat("a", 64)},
		{"current-to-current", "1.2.36 OpenX6 1.2", strings.Repeat("a", 64)},
		{"current-to-following", "1.2.36 OpenX6 1.2", strings.Repeat("b", 64)},
	} {
		t.Run(step.name, func(t *testing.T) {
			c.TargetSeed = step.seed
			c.NativeInstallV2 = true
			c.Sources = nil
			c.FeatureSets = nil
			os.WriteFile(filepath.Join(root, "ins/etc/version.txt"), []byte(step.source), 0600)
			os.WriteFile(filepath.Join(root, "usr/bin/ins_otad"), []byte("unknown updater for "+step.name), 0755)
			for _, phase := range []string{"inspect", "pre", "post"} {
				if e := nativeDataHandoff(root, c, phase); e != nil {
					t.Fatal(phase, e)
				}
			}
			if original == nil {
				original = snapshot()
			} else {
				for p, b := range original {
					got, e := os.ReadFile(p)
					if e != nil || !bytes.Equal(got, b) {
						t.Fatalf("identity/preference changed: %s", p)
					}
				}
			}
		})
	}
}
