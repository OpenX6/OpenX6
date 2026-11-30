package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"syscall"
)

// This is a copy/cleanup receipt, never authorization to install and never a
// prerequisite for the next installation. No version, Holder, slot or release.
const installV2Dir = "/data/x6-install-v2"
const installV2Active = "/run/x6-owner/install-copy.json"

var consumedV2 = regexp.MustCompile(`^/(mnt/sdcard|data/ins)/\.openx6-consumed-[0-9a-f]{32}\.bin$`)
var installToken = regexp.MustCompile(`^[0-9a-f]{32}$`)

type InstallCopy struct {
	Token, Boot, Backend, Digest, Source, Card string
	Size                                       int64
}

func (s InstallCopy) directory() string {
	base := "/data"
	if s.Backend == "sd" {
		base = "/mnt/sdcard"
	}
	return filepath.Join(base, ".openx6-stage-"+s.Token)
}
func (s InstallCopy) valid() bool {
	return installToken.MatchString(s.Token) && s.Boot != "" && validID(s.Digest) && s.Size >= 4 &&
		(s.Backend == "data" || s.Backend == "sd") &&
		(s.Source == "" || s.Source == consumedCardPath || consumedV2.MatchString(s.Source))
}
func writeInstallJSON(path string, value any) error {
	b, e := json.Marshal(value)
	if e != nil {
		return e
	}
	if e = os.MkdirAll(filepath.Dir(path), 0700); e != nil {
		return e
	}
	f, e := os.CreateTemp(filepath.Dir(path), ".install-")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	defer f.Close()
	if e = f.Chmod(0600); e != nil {
		return e
	}
	if _, e = f.Write(b); e != nil {
		return e
	}
	if e = f.Sync(); e != nil {
		return e
	}
	if e = f.Close(); e != nil {
		return e
	}
	if e = os.Rename(f.Name(), path); e != nil {
		return e
	}
	return syncDir(filepath.Dir(path))
}
func readInstallCopy(path string) (InstallCopy, error) {
	var s InstallCopy
	f, e := os.Open(path)
	if e != nil {
		return s, e
	}
	defer f.Close()
	b, e := io.ReadAll(io.LimitReader(f, 4097))
	if e != nil {
		return s, e
	}
	if len(b) > 4096 {
		return s, fail("oversize install receipt")
	}
	if e = json.Unmarshal(b, &s); e != nil {
		return s, e
	}
	if !s.valid() {
		return s, fail("invalid install copy receipt")
	}
	return s, nil
}

// Native package/model/integrity checks remain in ins_otad. This hook only
// checks the selected transport copy; it never consults old installation state.
func verifyInstallCopy(path, version string, versionStage bool) (int, error) {
	s, e := readInstallCopy(installV2Active)
	if os.IsNotExist(e) {
		return verify(productionPolicy(), path, version, versionStage)
	}
	if e != nil {
		return 64, e
	}
	boot, e := readTrim("/proc/sys/kernel/random/boot_id")
	if e != nil {
		return 64, e
	}
	return verifySelectedInstallCopy(s, boot, path, versionStage, os.Open)
}

// Both native gates use the fixed import backed by the current verified copy.
// Historical package checks and target-version layouts are not consulted.
func verifySelectedInstallCopy(s InstallCopy, boot, path string, versionStage bool, open func(string) (*os.File, error)) (int, error) {
	if !s.valid() || boot != s.Boot || path != packagePath {
		return 64, fail("install copy not active in this boot")
	}
	f, e := open(path)
	if e != nil {
		return 64, e
	}
	defer f.Close()
	st, e := f.Stat()
	if e != nil || !st.Mode().IsRegular() || st.Size() != s.Size {
		return 64, fail("install copy size changed")
	}
	h := sha256.New()
	if _, e = io.Copy(h, f); e != nil {
		return 64, e
	}
	if hex.EncodeToString(h.Sum(nil)) != s.Digest {
		return 64, fail("install copy checksum changed")
	}
	if versionStage {
		return 10, nil
	}
	return 0, nil
}

// Unit-testable ordering of one attempt, with no persisted-state input. The
// mutex belongs to the caller. After handoff begins, cleanup never cancels OTA.
type InstallActions struct {
	Idle             func() bool
	Prepare, Publish func() error
	Dispatch         func(markHandoff func()) error
	Release          func()
}

func performInstall(a InstallActions) error {
	if !a.Idle() {
		return fail("native updater or camera is busy")
	}
	sent := false
	defer func() {
		if !sent && a.Release != nil {
			a.Release()
		}
	}()
	if e := a.Prepare(); e != nil {
		return e
	}
	if !a.Idle() {
		return fail("native updater or camera became busy")
	}
	if e := a.Publish(); e != nil {
		return e
	}
	return a.Dispatch(func() { sent = true })
}
func chooseInstallStorage(size int64, dataFree, sdFree uint64) (string, error) {
	if size < 4 {
		return "", fail("incomplete package")
	}
	// Leave the same /data headroom required by the native updater after the
	// package copy. SD staging does not consume /data; retain its copy margin.
	dataNeed := uint64(size) + (200 << 20)
	sdNeed := uint64(size) + (16 << 20)
	if dataFree >= dataNeed {
		return "data", nil
	}
	if sdFree >= sdNeed {
		return "sd", nil
	}
	return "", fmt.Errorf("need %d bytes on data or %d bytes on SD for installation copy", dataNeed, sdNeed)
}

// Shared by the native-flow SD path and its fault tests. Plain packages need no
// factory warning; encrypted packages cannot reach staging without BOTH answers.
func allowInstallInput(factory bool, key string, consent *stockDecision, ask func(byte) bool) bool {
	if !factory {
		return true
	}
	if consent == nil || ask == nil {
		return false
	}
	return consent.allow(key, ask)
}

// Access time changes when we hash a card file; it must not retrigger a warning
// after cancellation. Identity, size and modification time define a new input.
func installInputKey(st os.FileInfo) string {
	v := st.Sys().(*syscall.Stat_t)
	return fmt.Sprintf("%d:%d:%d:%d", v.Dev, v.Ino, st.Size(), st.ModTime().UnixNano())
}
