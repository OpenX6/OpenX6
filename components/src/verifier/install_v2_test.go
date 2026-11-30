package main

import (
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"
)

func TestInstallV2Faults(t *testing.T) {
	for _, point := range []string{"busy", "prepare", "became-busy", "publish", "before-event", "after-event", "success"} {
		t.Run(point, func(t *testing.T) {
			var got []string
			checks := 0
			boom := errors.New("injected " + point)
			step := func(name string) error {
				got = append(got, name)
				if point == name {
					return boom
				}
				return nil
			}
			err := performInstall(InstallActions{
				Idle:    func() bool { checks++; return point != "busy" && (point != "became-busy" || checks < 2) },
				Prepare: func() error { return step("prepare") }, Publish: func() error { return step("publish") },
				Dispatch: func(mark func()) error {
					if e := step("before-event"); e != nil {
						return e
					}
					mark()
					return step("after-event")
				},
				Release: func() { got = append(got, "release") },
			})
			want := map[string][]string{"busy": nil, "prepare": {"prepare", "release"}, "became-busy": {"prepare", "release"}, "publish": {"prepare", "publish", "release"}, "before-event": {"prepare", "publish", "before-event", "release"}, "after-event": {"prepare", "publish", "before-event", "after-event"}, "success": {"prepare", "publish", "before-event", "after-event"}}[point]
			if !reflect.DeepEqual(got, want) {
				t.Fatalf("%v != %v", got, want)
			}
			if (err == nil) != (point == "success") {
				t.Fatal(err)
			}
		})
	}
}
func TestInstallV2DataHeadroomAndSDFallback(t *testing.T) {
	size := int64(1 << 30)
	dataNeed := uint64(size) + (200 << 20)
	sdNeed := uint64(size) + (16 << 20)
	for _, x := range []struct {
		data, sd uint64
		want     string
	}{
		{dataNeed, 0, "data"}, {dataNeed, sdNeed, "data"},
		{dataNeed - 1, sdNeed, "sd"}, {sdNeed, sdNeed, "sd"},
		{0, sdNeed, "sd"}, {dataNeed - 1, sdNeed - 1, ""}, {0, 0, ""},
	} {
		got, e := chooseInstallStorage(size, x.data, x.sd)
		if got != x.want || (e != nil) != (x.want == "") {
			t.Fatal(x, got, e)
		}
	}
	if _, e := chooseInstallStorage(3, dataNeed, sdNeed); e == nil {
		t.Fatal("short input")
	}
}

func TestInstallV2ReceiptIsolation(t *testing.T) {
	s := InstallCopy{Token: strings.Repeat("a", 32), Boot: "boot", Backend: "sd", Digest: strings.Repeat("b", 64), Size: 4096, Source: "/mnt/sdcard/.openx6-consumed-" + strings.Repeat("a", 32) + ".bin"}
	if !s.valid() {
		t.Fatal("valid receipt rejected")
	}
	p := filepath.Join(t.TempDir(), "cleanup.json")
	if e := writeInstallJSON(p, s); e != nil {
		t.Fatal(e)
	}
	got, e := readInstallCopy(p)
	if e != nil || got != s {
		t.Fatal(got, e)
	}
	// Broken old receipts cannot be used as deletion targets. They are not inputs
	// to performInstall, so neither corruption nor past failure authorizes/blocks it.
	for _, source := range []string{"/mnt/sdcard/DCIM/video.insv", "/data/x6-holder-v1", "/mnt/sdcard/../media", "/mnt/sdcard/Insta360X6FW.bin"} {
		bad := s
		bad.Source = source
		if bad.valid() {
			t.Fatal(source)
		}
	}
	os.WriteFile(p, []byte("broken old state"), 0600)
	if _, e = readInstallCopy(p); e == nil {
		t.Fatal("bad receipt accepted")
	}
}

func TestInstallV2FactoryConsent(t *testing.T) {
	for _, denied := range []byte{0, 1, 2} {
		d := stockDecision{}
		calls := []byte{}
		installs := 0
		attempt := func(key string) {
			if allowInstallInput(true, key, &d, func(p byte) bool { calls = append(calls, p); return p != denied }) {
				installs++
			}
		}
		attempt("digest-a")
		if denied == 0 {
			if installs != 1 || !reflect.DeepEqual(calls, []byte{1, 2}) {
				t.Fatal(installs, calls)
			}
			continue
		}
		attempt("digest-a") // unchanged rejected input must not pop up repeatedly
		if installs != 0 || len(calls) != int(denied) {
			t.Fatal(installs, calls)
		}
		attempt("digest-b") // a different file requires new consent, not cached approval
		if installs != 0 || len(calls) != 2*int(denied) {
			t.Fatal(installs, calls)
		}
	}
	if allowInstallInput(true, "x", nil, nil) {
		t.Fatal("encrypted input bypassed missing UI")
	}
	if !allowInstallInput(false, "x", nil, nil) {
		t.Fatal("plaintext gained a factory gate")
	}
	d := stockDecision{}
	if allowInstallInput(true, "x", &d, func(p byte) bool { return p == 1 }) {
		t.Fatal("second-screen timeout/changed input allowed")
	}
}

func TestInstallV2ReadingDoesNotRepeatCancelledPrompt(t *testing.T) {
	p := filepath.Join(t.TempDir(), "firmware.bin")
	os.WriteFile(p, []byte("MWFI"), 0600)
	before, _ := os.Stat(p)
	if e := os.Chtimes(p, time.Now().Add(time.Hour), before.ModTime()); e != nil {
		t.Fatal(e)
	}
	after, _ := os.Stat(p)
	if installInputKey(before) != installInputKey(after) {
		t.Fatal("access time changed input identity")
	}
	os.WriteFile(p, []byte("MWFInew"), 0600)
	changed, _ := os.Stat(p)
	if installInputKey(before) == installInputKey(changed) {
		t.Fatal("changed input not detected")
	}
}
