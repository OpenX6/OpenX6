package main

import (
	"fmt"
	"golang.org/x/sys/unix"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"syscall"
)

const assistantUnit = "x6-owner-sd-update.service"

var assistantSource = regexp.MustCompile(`^/mnt/sdcard/\.openx6-transfer-[0-9a-f]{32}/verified\.mwfi$`)

// Fresh root-side installer. No old state, release, version, Holder or installed
// updater digest participates in deciding whether this request may proceed.
func assistantInstall(source, digest, expectedBoot string) (err error) {
	if runtime.GOARCH != "arm64" || os.Geteuid() != 0 || !assistantSource.MatchString(source) || !validID(digest) {
		return fail("invalid root installation request")
	}
	boot, e := readTrim("/proc/sys/kernel/random/boot_id")
	if e != nil || boot != expectedBoot {
		return fail("camera rebooted during transfer")
	}
	if !nativeInstallIdle() {
		return fail("camera or native updater is busy")
	}
	if e = noUSBExport(); e != nil {
		return e
	}
	fd, e := syscall.Open(source, syscall.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_CLOEXEC, 0)
	if e != nil {
		return e
	}
	f := os.NewFile(uintptr(fd), source)
	defer f.Close()
	h, e := readAt(f, 0, 104)
	if e != nil || string(h[:4]) != "MWFI" || u32(h, 96) != 0 {
		return fail("assistant requires plaintext MWFI")
	}
	// Stop only the old coordinator, never ask it to interpret the new package.
	// A missing unit is fine on stock/older firmware.
	_, _ = localCommand(10, "/bin/systemctl", "mask", "--runtime", assistantUnit)
	_, _ = localCommand(15, "/bin/systemctl", "stop", assistantUnit)
	lock, e := installMutex()
	if e != nil {
		return e
	}
	defer lock.Close()
	if e = holdIdleNative(); e != nil {
		return e
	}
	self, e := os.Executable()
	if e != nil {
		return e
	}
	helper := "/usr/local/sbin/x6-owner-update-check"
	fresh := filepath.Join(filepath.Dir(self), "native-updater")
	helperMounted, updaterMounted, directoryMounted := false, false, false
	defer func() {
		if !assistantHandoff && nativeInstallIdle() {
			_ = holdIdleNative()
			if updaterMounted {
				_ = unix.Unmount("/usr/bin/ins_otad", 0)
			}
			if helperMounted {
				_ = unix.Unmount(helper, 0)
			}
			if directoryMounted {
				_ = unix.Unmount(filepath.Dir(helper), 0)
				_ = unix.Unmount(filepath.Join(filepath.Dir(self), "original-helpers"), 0)
			}
		}
	}()
	if _, e = os.Lstat(helper); os.IsNotExist(e) {
		if e = assistantHelperDirectory(filepath.Dir(self), helper); e != nil {
			return e
		}
		directoryMounted = true
	} else if e != nil {
		return e
	}
	if e = unix.Mount(self, helper, "", unix.MS_BIND, ""); e != nil {
		return e
	}
	helperMounted = true
	if st, x := os.Stat(fresh); x == nil && st.Mode().IsRegular() {
		if e = unix.Mount(fresh, "/usr/bin/ins_otad", "", unix.MS_BIND, ""); e != nil {
			return e
		}
		updaterMounted = true
	}
	return installNativeFile(f, digest, boot, func(s string) {
		if s == "INTENT" {
			assistantHandoff = true
		}
		assistantStatus(s)
	})
}
func assistantHelperDirectory(base, helper string) (err error) {
	dir := filepath.Dir(helper)
	entries, e := os.ReadDir(dir)
	if e != nil {
		return fmt.Errorf("helper directory unavailable: %w", e)
	}
	overlay := filepath.Join(base, "helper-directory")
	if e = os.Mkdir(overlay, 0700); e != nil {
		return e
	}
	// Keep existing commands available through a private bind of the old dir.
	original := filepath.Join(base, "original-helpers")
	if e = os.Mkdir(original, 0700); e != nil {
		return e
	}
	if e = unix.Mount(dir, original, "", unix.MS_BIND, ""); e != nil {
		return e
	}
	defer func() {
		if err != nil {
			_ = unix.Unmount(original, 0)
		}
	}()
	if e = unix.Mount("", original, "", unix.MS_PRIVATE, ""); e != nil {
		return e
	}
	for _, ent := range entries {
		if strings.Contains(ent.Name(), "/") {
			return fail("unexpected helper name")
		}
		if e = os.Symlink(filepath.Join(original, ent.Name()), filepath.Join(overlay, ent.Name())); e != nil {
			return e
		}
	}
	if e = os.WriteFile(filepath.Join(overlay, filepath.Base(helper)), nil, 0600); e != nil {
		return e
	}
	return unix.Mount(overlay, dir, "", unix.MS_BIND, "")
}
