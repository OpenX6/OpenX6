package main

import (
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestDispatchPathThroughNativeVerification(t *testing.T) {
	payload := []byte("MWFI: synthetic verified transport copy")
	file := filepath.Join(t.TempDir(), "package.bin")
	if err := os.WriteFile(file, payload, 0600); err != nil {
		t.Fatal(err)
	}
	for _, backend := range []string{"data", "sd"} {
		for attempt := 0; attempt < 2; attempt++ {
			s := InstallCopy{Token: strings.Repeat("a", 32), Boot: "current", Backend: backend, Digest: fmt.Sprintf("%x", sha256.Sum256(payload)), Size: int64(len(payload))}
			selected := packagePath
			open := func(path string) (*os.File, error) {
				if path != selected {
					t.Fatalf("wrong selected path %s", path)
				}
				return os.Open(file)
			}
			for _, stage := range []bool{false, true} {
				want := 0
				if stage {
					want = 10
				}
				code, e := verifySelectedInstallCopy(s, "current", selected, stage, open)
				if e != nil || code != want {
					t.Fatalf("%s attempt=%v version=%v: %d %v", backend, attempt, stage, code, e)
				}
			}
			for _, path := range []string{selected + ".evil", s.directory() + "/../package.bin", "/mnt/sdcard/.openx6-stage-" + strings.Repeat("b", 32) + "/package.bin"} {
				code, e := verifySelectedInstallCopy(s, "current", path, false, func(string) (*os.File, error) { t.Fatal("rejected path opened"); return nil, nil })
				if e == nil || code != 64 {
					t.Fatal(path, code, e)
				}
			}
			if code, e := verifySelectedInstallCopy(s, "previous", selected, false, open); e == nil || code != 64 {
				t.Fatal("stale boot allowed")
			}
			bad := s
			bad.Size++
			if code, e := verifySelectedInstallCopy(bad, "current", selected, false, open); e == nil || code != 64 {
				t.Fatal("wrong size allowed")
			}
			bad = s
			bad.Digest = strings.Repeat("0", 64)
			if code, e := verifySelectedInstallCopy(bad, "current", selected, false, open); e == nil || code != 64 {
				t.Fatal("wrong checksum allowed")
			}
		}
	}
}
