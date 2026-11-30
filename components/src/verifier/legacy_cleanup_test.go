package main

import (
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestLegacyConsumedCleanup(t *testing.T) {
	for _, kind := range []string{"valid", "same-boot", "same-slot", "wrong-card", "wrong-release", "wrong-digest", "new-state", "unrelated-visible"} {
		t.Run(kind, func(t *testing.T) {
			root := t.TempDir()
			os.MkdirAll(filepath.Join(root, "mnt/sdcard"), 0700)
			os.MkdirAll(filepath.Join(root, "data/x6-owner-update"), 0700)
			data := []byte("same package")
			digest := fmt.Sprintf("%x", sha256.Sum256(data))
			release := strings.Repeat("a", 64)
			s := SDState{Version: 1, Native: true, Phase: "dispatched", Boot: "old", SourceSlot: "_b", Digest: digest, Card: "card"}
			boot, slot, card := "new", "_a", "card"
			switch kind {
			case "same-boot":
				boot = "old"
			case "same-slot":
				slot = "_b"
			case "wrong-card":
				card = "other"
			case "wrong-digest":
				s.Digest = strings.Repeat("b", 64)
			case "new-state":
				s.Native = false
			}
			p := filepath.Join(root, "mnt/sdcard/.x6-owner-package.bin")
			os.WriteFile(p, data, 0600)
			visible := filepath.Join(root, "mnt/sdcard/Insta360X6FW.bin")
			os.WriteFile(visible, data, 0600)
			paths, _ := cleanupLegacyConsumedAt(root, s, boot, slot, release, card, func(*os.File) (string, error) {
				if kind == "wrong-release" {
					return strings.Repeat("c", 64), nil
				}
				return release, nil
			})
			want := kind == "valid" || kind == "unrelated-visible"
			if (len(paths) == 1) != want {
				t.Fatal(paths)
			}
			if b, e := os.ReadFile(visible); e != nil || string(b) != string(data) {
				t.Fatal("visible package touched")
			}
			if !want {
				if b, e := os.ReadFile(p); e != nil || string(b) != string(data) {
					t.Fatal("unverified package touched")
				}
			}
		})
	}
}
