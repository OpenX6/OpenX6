//go:build linux

package main

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"golang.org/x/sys/unix"
	"io"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"time"
)

func nativeInstallIdle() bool {
	if !mediaIdle() {
		return false
	}
	b, e := os.ReadFile("/run/x5-raw-mode/busy")
	if e == nil && strings.TrimSpace(string(b)) != "0" {
		return false
	}
	if e != nil && !os.IsNotExist(e) {
		return false
	}
	d, e := localQuery("otad")
	return e == nil && d["update_status"] == "Idle"
}
func holdIdleNative() error {
	if !nativeInstallIdle() {
		return fail("native updater or camera is busy")
	}
	if _, e := localCommand(15, "/bin/systemctl", "stop", "ins_otad.service"); e != nil {
		return e
	}
	for _, p := range []string{"/run/x6-owner/vendor-ota-enabled", "/run/x6-owner/validated-boot"} {
		if e := os.Remove(p); e != nil && !os.IsNotExist(e) {
			return e
		}
	}
	if !otaHeld() {
		return fail("native updater did not stop idle")
	}
	return nil
}
func installMutex() (*os.File, error) {
	if e := os.MkdirAll(filepath.Dir(sdJournal), 0700); e != nil {
		return nil, e
	}
	fd, e := syscall.Open(filepath.Join(filepath.Dir(sdJournal), "lock"), syscall.O_CREAT|syscall.O_RDWR|syscall.O_NOFOLLOW|syscall.O_CLOEXEC, 0600)
	if e != nil {
		return nil, e
	}
	f := os.NewFile(uintptr(fd), "native install lock")
	if e = syscall.Flock(fd, syscall.LOCK_EX|syscall.LOCK_NB); e != nil {
		f.Close()
		return nil, fail("another installer is active")
	}
	return f, nil
}

// Old journals are deliberately not read. Only real mounts need releasing.
// A damaged historical lease with no runtime mount is archived, not a veto.
func releaseLegacyInstallStage() error {
	ms, e := stageMounts()
	if e != nil {
		return e
	}
	mounted := false
	for _, m := range ms {
		if m.Point == filepath.Dir(packagePath) || strings.HasPrefix(m.Point, "/run/x6-sd-stage/") {
			mounted = true
		}
	}
	if e = recoverPrivateSD(SDState{Phase: "idle"}); e != nil {
		if mounted {
			return fmt.Errorf("release active staging mount: %w", e)
		}
		if _, x := os.Lstat(stageLeasePath); x == nil {
			if e = os.Rename(stageLeasePath, stageLeasePath+".obsolete-"+fmt.Sprint(time.Now().UnixNano())); e != nil {
				return e
			}
		}
	}
	return nil
}
func detachInstallStage() error {
	ms, e := stageMounts()
	if e != nil {
		return e
	}
	for _, m := range ms {
		if m.Point == filepath.Dir(packagePath) {
			if e = unix.Unmount(m.Point, 0); e != nil {
				return e
			}
		}
	}
	return nil
}
func retireInstallPath() error {
	if e := detachInstallStage(); e != nil {
		return e
	}
	dir := filepath.Dir(packagePath)
	if _, e := os.Lstat(dir); os.IsNotExist(e) {
		return nil
	} else if e != nil {
		return e
	}
	// This is the updater's scratch directory, not camera media/settings/keys.
	// Rename without parsing old receipts; no old state can block new staging.
	dest := dir + ".retired-" + fmt.Sprint(time.Now().UnixNano())
	if e := os.Rename(dir, dest); e != nil {
		return e
	}
	if e := os.RemoveAll(dest); e != nil {
		fmt.Println("Old install scratch cleanup:", e)
	}
	return nil
}
func cleanupInstallCopies(boot string) {
	if !nativeInstallIdle() || !otaHeld() {
		return
	}
	files, _ := filepath.Glob(installV2Dir + "/*.json")
	for _, path := range files {
		s, e := readInstallCopy(path)
		if e != nil {
			fmt.Println("Install cleanup receipt ignored:", e)
			continue
		}
		// This process calls cleanup only before a new attempt or on a new boot,
		// while holding the installation lock and with the native daemon stopped.
		if e = detachInstallStage(); e != nil {
			fmt.Println("Install cleanup deferred:", e)
			continue
		}
		if s.Backend == "sd" || s.Source != "" {
			_, card, _ := cardObservation("")
			if card != s.Card {
				continue
			}
		}
		if s.Source != "" {
			if e = deleteCopyFile(s.Source, s.Digest); e != nil {
				fmt.Println("Input cleanup:", e)
				continue
			}
		}
		if e = os.RemoveAll(s.directory()); e != nil {
			fmt.Println("Stage cleanup:", e)
			continue
		}
		_ = os.Remove(path)
	}
	_ = os.Remove(installV2Active)
}
func prepareInstallCopy(source *os.File, expected, boot, card string, notice *stageNotice) (s InstallCopy, err error) {
	st, e := source.Stat()
	if e != nil {
		return s, e
	}
	if !st.Mode().IsRegular() || st.Size() < 4 {
		return s, fail("invalid install file")
	}
	df, e := freeBytes("/data")
	if e != nil {
		return s, e
	}
	var sf uint64
	if card != "" {
		sf, _ = freeBytes("/mnt/sdcard")
	}
	backend, e := chooseInstallStorage(st.Size(), df, sf)
	if e != nil {
		return s, e
	}
	fmt.Printf("Install staging: backend=%s data_free=%d sd_free=%d package=%d\n", backend, df, sf, st.Size())
	b := make([]byte, 16)
	if _, e = rand.Read(b); e != nil {
		return s, e
	}
	s = InstallCopy{Token: hex.EncodeToString(b), Boot: boot, Backend: backend, Card: card, Size: st.Size()}
	if e = os.Mkdir(s.directory(), 0700); e != nil {
		return s, e
	}
	defer func() {
		if err != nil {
			_ = os.RemoveAll(s.directory())
		}
	}()
	out, e := os.OpenFile(s.directory()+"/package.bin", os.O_CREATE|os.O_EXCL|os.O_RDWR, 0600)
	if e != nil {
		return s, e
	}
	defer out.Close()
	h := sha256.New()
	n, e := copyProgress(io.MultiWriter(out, h), io.NewSectionReader(source, 0, st.Size()), st.Size(), notice, noticeCopy)
	if e != nil {
		return s, e
	}
	if n != st.Size() {
		return s, io.ErrUnexpectedEOF
	}
	s.Digest = hex.EncodeToString(h.Sum(nil))
	if expected != "" && s.Digest != expected {
		return s, fail("selected package changed")
	}
	if e = out.Sync(); e != nil {
		return s, e
	}
	notice.set(noticeVerifying)
	check := sha256.New()
	if _, e = io.Copy(check, io.NewSectionReader(out, 0, st.Size())); e != nil {
		return s, e
	}
	if hex.EncodeToString(check.Sum(nil)) != s.Digest {
		return s, fail("installation copy readback differs")
	}
	head, e := readAt(out, 0, 4)
	if e != nil || string(head) != "MWFI" {
		return s, fail("missing MWFI header")
	}
	if e = syncDir(s.directory()); e != nil {
		return s, e
	}
	return s, nil
}
func consumeInstallInput(f *os.File, s *InstallCopy) error {
	path := f.Name()
	// Anonymous phone files have no source pathname to consume.
	if path != cardInputPath && path != "/data/ins/Insta360X6FW.bin" && !strings.HasPrefix(path, "/mnt/sdcard/.openx6-transfer-") {
		return nil
	}
	st, e := f.Stat()
	if e != nil {
		return e
	}
	now, e := os.Lstat(path)
	if e != nil || !os.SameFile(st, now) {
		return fail("input replaced before handoff")
	}
	dest := filepath.Join(filepath.Dir(path), ".openx6-consumed-"+s.Token+".bin")
	// Transfer directories are already inert; use a predictable card-root cleanup location.
	if strings.HasPrefix(path, "/mnt/sdcard/.openx6-transfer-") {
		dest = "/mnt/sdcard/.openx6-consumed-" + s.Token + ".bin"
	}
	s.Source = dest
	if e = writeInstallJSON(installV2Dir+"/"+s.Token+".json", s); e != nil {
		return e
	}
	if e = os.Rename(path, dest); e != nil {
		return e
	}
	return syncDir(filepath.Dir(path))
}
func publishInstallCopy(s InstallCopy) error {
	var e error
	if e = retireInstallPath(); e != nil {
		return e
	}
	if e = os.Mkdir(filepath.Dir(packagePath), 0700); e != nil {
		return e
	}
	if e = unix.Mount(s.directory(), filepath.Dir(packagePath), "", unix.MS_BIND, ""); e != nil {
		return e
	}
	// No loop image, whole-card freeze, reader exclusion, or hidden-package archive.
	return writeInstallJSON(installV2Active, s)
}
func dispatchInstallCopy(path string, status func(string), markHandoff func()) error {
	var e error
	if !otaHeld() || !mediaIdle() {
		return fail("updater no longer held idle")
	}
	if e = os.MkdirAll("/run/x6-owner", 0700); e != nil {
		return e
	}
	if e = os.WriteFile("/run/x6-owner/vendor-ota-enabled", nil, 0600); e != nil {
		return e
	}
	if _, e = localCommand(15, "/bin/systemctl", "start", "ins_otad.service"); e != nil {
		return e
	}
	if e = waitOTA("Idle", true); e != nil {
		return e
	}
	b, e := localCommand(15, "/usr/bin/ins_ibus_cli", "--run", "call-method", "kCamera", "kOtad", "Upgrade", "UpgradeProcessFirmwarePath", path)
	if e != nil || !strings.Contains(string(b), path) {
		return fail("native path not confirmed")
	}
	markHandoff()
	if status != nil {
		status("INTENT")
	}
	if e = nativeEvent("OtaEventRecvSdFwRequest", "\"\""); e != nil {
		return e
	}
	if e = waitOTA("PreProcess", false); e != nil {
		return e
	}
	if e = nativeEvent("OtaEventStoragePkgFind", path); e != nil {
		return e
	}
	if status != nil {
		status("HANDED_OFF")
	}
	return nil
}
func installNativeFile(f *os.File, digest, boot string, status func(string)) error {
	var notice stageNotice
	notice.begin("/run/x6-sd-update-notice")
	defer notice.close()
	var s InstallCopy
	nativePath := packagePath
	return performInstall(InstallActions{
		Idle: nativeInstallIdle,
		Prepare: func() error {
			if e := holdIdleNative(); e != nil {
				return e
			}
			// V2 directory bind mounts have no old lease; release these first.
			if _, e := readInstallCopy(installV2Active); e == nil {
				if e = detachInstallStage(); e != nil {
					return e
				}
			}
			if e := releaseLegacyInstallStage(); e != nil {
				return e
			}
			cleanupLegacyConsumed(boot)
			cleanupInstallCopies(boot)
			if e := retireInstallPath(); e != nil {
				return e
			}
			_, card, _ := cardObservation("")
			if status != nil {
				status("STAGING")
			}
			var e error
			s, e = prepareInstallCopy(f, digest, boot, card, &notice)
			return e
		},
		Publish: func() error {
			if e := writeInstallJSON(installV2Dir+"/"+s.Token+".json", s); e != nil {
				return e
			}
			if e := consumeInstallInput(f, &s); e != nil {
				return e
			}
			if e := publishInstallCopy(s); e != nil {
				return e
			}
			if status != nil {
				status("PREPARED")
			}
			return nil
		},
		Dispatch: func(mark func()) error { notice.close(); return dispatchInstallCopy(nativePath, status, mark) },
		Release: func() {
			if !nativeInstallIdle() {
				return
			}
			_ = holdIdleNative()
			if e := detachInstallStage(); e != nil {
				return
			}
			_ = os.Remove(installV2Active)
			if s.Source != "" {
				if _, e := os.Lstat(f.Name()); !os.IsNotExist(e) {
					return
				}
				if e := os.Rename(s.Source, f.Name()); e != nil {
					return
				}
				_ = syncDir(filepath.Dir(f.Name()))
			}
			if installToken.MatchString(s.Token) {
				_ = os.RemoveAll(s.directory())
				_ = os.Remove(installV2Dir + "/" + s.Token + ".json")
			}
		},
	})
}
func runCoordinator() error {
	if runtime.GOARCH != "arm64" || os.Geteuid() != 0 {
		return fail("target ARM64 root required")
	}
	var cfg SDPolicy
	if e := json.Unmarshal(coordinatorPolicyBytes, &cfg); e != nil {
		return e
	}
	if !cfg.AutomaticEnabled {
		return fail("build not enabled for installation")
	}
	lock, e := installMutex()
	if e != nil {
		return e
	}
	defer lock.Close()
	boot, e := readTrim("/proc/sys/kernel/random/boot_id")
	if e != nil {
		return e
	}
	// Startup can precede camera readiness or SD mounting. Collect after the
	// first idle observation, and again when the mounted card changes.
	cleanupDone, cleanupCard := false, ""
	jobs := make(chan phoneJob)
	stop, e := startPhone(jobs, nativeInstallIdle)
	if e != nil {
		fmt.Println("Mobile endpoint:", e)
	} else {
		defer stop()
	}
	seen := ""
	var consent stockDecision
	for {
		select {
		case job := <-jobs:
			job.result <- installNativeFile(job.pkg.f, fmt.Sprintf("%x", job.pkg.digest), boot, nil)
		default:
			if !nativeInstallIdle() {
				time.Sleep(time.Second)
				continue
			}
			_, card, _ := cardObservation("")
			if !cleanupDone || card != cleanupCard {
				if e := holdIdleNative(); e != nil {
					time.Sleep(time.Second)
					continue
				}
				if e := releaseLegacyInstallStage(); e != nil {
					fmt.Println(e)
				}
				cleanupLegacyConsumed(boot)
				cleanupInstallCopies(boot)
				cleanupDone, cleanupCard = true, card
			}
			f, e := os.OpenFile(cardInputPath, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
			if os.IsNotExist(e) {
				seen = ""
				consent = stockDecision{}
				time.Sleep(time.Second)
				continue
			}
			if e != nil {
				time.Sleep(time.Second)
				continue
			}
			st, e := f.Stat()
			if e != nil || !st.Mode().IsRegular() {
				f.Close()
				time.Sleep(time.Second)
				continue
			}
			key := installInputKey(st)
			if key == seen {
				f.Close()
				time.Sleep(time.Second)
				continue
			}
			seen = key
			m, e := checkNativeCardInput(f, "/run/x6-sd-update-notice", func() {
				_, _ = localCommand(2, "/usr/bin/ins_ibus_cli", "--run", "call-method", "kCamera", "kBla", "Gui", "GuiSetScreenState", "ScreenBright", "GuiScreenStateChangeUnknown")
			})
			if e == nil && m.Factory {
				same := func() bool {
					now, e := os.Lstat(cardInputPath)
					return e == nil && os.SameFile(st, now) && st.Size() == now.Size() && st.ModTime() == now.ModTime()
				}
				if !allowInstallInput(m.Factory, key, &consent, func(phase byte) bool { return same() && stockQuestion(phase, same) && same() }) {
					f.Close()
					continue
				}
			}
			if e == nil {
				e = installNativeFile(f, fmt.Sprintf("%x", m.Digest), boot, nil)
			}
			f.Close()
			if e != nil {
				fmt.Println("Installation:", e)
			}
		}
		time.Sleep(time.Second)
	}
}
