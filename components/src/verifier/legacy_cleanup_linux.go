//go:build linux

package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func cleanupLegacyConsumed(boot string) {
	if !nativeInstallIdle() || !otaHeld() {
		return
	}
	st, e := os.Lstat(sdJournal)
	if e != nil || !st.Mode().IsRegular() || st.Size() > 16384 {
		return
	}
	b, e := os.ReadFile(sdJournal)
	if e != nil {
		return
	}
	var s SDState
	if json.Unmarshal(b, &s) != nil {
		return
	}
	var cfg SDPolicy
	if json.Unmarshal(coordinatorPolicyBytes, &cfg) != nil {
		return
	}
	slot, e := currentSlot(cfg)
	if e != nil {
		return
	}
	release, e := readTrim("/usr/share/x6-release-id")
	if e != nil {
		return
	}
	_, card, _ := cardObservation("")
	paths, e := cleanupLegacyConsumedAt("/", s, boot, slot, release, card, packageRelease)
	if e != nil {
		fmt.Println("Legacy consumed cleanup deferred:", e)
	}
	for _, p := range paths {
		fmt.Println("Legacy consumed cleanup:", p)
	}
}
