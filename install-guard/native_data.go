package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
)

// The native updater/recovery owns firmware compatibility, integrity, A/B
// selection and flashing. This hook only carries existing keys/preferences and
// replaceable programs into the new OpenX6 slot. Old release receipts, updater
// hashes, coordinator journals and numeric versions are not installation gates.
func collectNativeData(root string) (SourceEvidence, error) {
	s := SourceEvidence{Preserved: map[string]string{}}
	layout, e := effectiveSource(root)
	if e != nil {
		return s, e
	}
	s.RetainedHolder = layout == holderDir
	for _, path := range append(append([]string{}, preservedPaths...), "adb_keys") {
		from := path
		for _, role := range roles {
			if role == path {
				from = sourceKey(path, layout)
			}
		}
		h, e := checkedHash(root, from, true)
		if e != nil {
			return s, e
		}
		if h != "" {
			s.Preserved[path] = h
		}
	}
	s.OwnerPublicSHA256 = s.Preserved["ins/etc/x6_owner_update_ed25519.pub"]
	return s, nil
}
func nativeDataHandoff(root string, c Config, phase string) error {
	if phase != "pre" && phase != "post" && phase != "inspect" {
		return fmt.Errorf("unknown native handoff phase")
	}
	if os.Geteuid() != 0 && root == "/" {
		return fmt.Errorf("root required")
	}
	s, e := collectNativeData(root)
	if e != nil {
		return e
	}
	// Explicit migration path for every source version; never infer eligibility
	// from the installed updater, program layout or historical transaction.
	c.NativeInstallV2 = true
	evidence := Evidence{Source: s}
	if e = collectPrograms(root, c, &evidence); e != nil {
		return e
	}
	if phase == "inspect" {
		return nil
	}
	if e = inherit(root, c, evidence, phase == "post"); e != nil {
		return e
	}
	// Diagnostic receipt only. No existing file is parsed to allow a later attempt.
	path := filepath.Join(root, "tmp/openx6-native-data.json")
	if phase == "pre" {
		b, e := json.Marshal(map[string]string{"target_seed": c.TargetSeed, "source_data": sourceID(evidence)})
		if e != nil {
			return e
		}
		return os.WriteFile(path, b, 0600)
	}
	return nil
}
