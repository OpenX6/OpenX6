package main

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"os"
	"path/filepath"
)

// Cleanup only: an old receipt never grants permission to install or prevents
// a new install. Require a different boot/slot and the package's release to be
// the running release, then hash the exact consumed bytes before removing them.
func legacyCleanupEligible(s SDState, boot, slot, release, card string) bool {
	return s.Version == 1 && s.Native && validID(s.Digest) && validID(release) &&
		s.Boot != "" && s.Boot != boot && (s.SourceSlot == "_a" || s.SourceSlot == "_b") && s.SourceSlot != slot &&
		(slot == "_a" || slot == "_b") && card != "" && card == s.Card &&
		(s.Phase == "intent" || s.Phase == "dispatched" || s.Phase == "completed" || s.Phase == "uncertain")
}
func cleanupLegacyConsumedAt(root string, s SDState, boot, slot, release, card string, identify func(*os.File) (string, error)) ([]string, error) {
	if !legacyCleanupEligible(s, boot, slot, release, card) {
		return nil, nil
	}
	var removed []string
	for _, rel := range []string{"mnt/sdcard/.x6-owner-package.bin", "data/x6-owner-update/package.bin"} {
		path := filepath.Join(root, rel)
		st, e := os.Lstat(path)
		if os.IsNotExist(e) {
			continue
		}
		if e != nil {
			return removed, e
		}
		if !st.Mode().IsRegular() {
			return removed, fmt.Errorf("unsafe legacy consumed file")
		}
		f, e := os.Open(path)
		if e != nil {
			return removed, e
		}
		id, e := identify(f)
		f.Close()
		if e != nil || id != release {
			continue
		}
		if e = deleteCopyFile(path, s.Digest); e != nil {
			return removed, e
		}
		removed = append(removed, rel)
	}
	return removed, nil
}

func deleteCopyFile(path, digest string) error {
	f, e := os.Open(path)
	if os.IsNotExist(e) {
		return nil
	}
	if e != nil {
		return e
	}
	defer f.Close()
	st, e := f.Stat()
	if e != nil || !st.Mode().IsRegular() {
		return fail("unexpected consumed input")
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return e
	}
	now, e := os.Lstat(path)
	if e != nil || !os.SameFile(st, now) || hex.EncodeToString(h.Sum(nil)) != digest {
		return fail("consumed input changed; retained")
	}
	if e = os.Remove(path); e != nil {
		return e
	}
	return syncDir(filepath.Dir(path))
}
