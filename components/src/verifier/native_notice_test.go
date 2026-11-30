package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func TestNativeFirstReadNotice(t *testing.T) {
	for _, bad := range []bool{false, true} {
		t.Run(map[bool]string{false: "success", true: "invalid_input"}[bad], func(t *testing.T) {
			dir := t.TempDir()
			input := filepath.Join(dir, "input.bin")
			notice := filepath.Join(dir, "notice")
			b := bytes.Repeat([]byte{0}, 2<<20)
			if !bad {
				copy(b, "MWFI")
			}
			if e := os.WriteFile(input, b, 0600); e != nil {
				t.Fatal(e)
			}
			f, e := os.Open(input)
			if e != nil {
				t.Fatal(e)
			}
			defer f.Close()
			woke := false
			_, e = checkNativeCardInput(f, notice, func() {
				woke = true
				p, x := os.ReadFile(notice)
				if x != nil || len(p) != 2 || p[0] != noticeChecking || p[1] != 0 {
					t.Fatalf("notice must precede hash/wake: %v %v", p, x)
				}
			})
			if !woke || (e != nil) != bad {
				t.Fatal(woke, e)
			}
			p, e := os.ReadFile(notice)
			if e != nil {
				t.Fatal(e)
			}
			if !bad && (p[0] != noticeChecking || p[1] != 101) {
				t.Fatalf("missing completed first-read progress: %v", p)
			}
			// Both successful read and rejected input release the notice before consent.
			held, e := holdSDNotice(notice)
			if e != nil {
				t.Fatal("notice leaked", e)
			}
			held.Close()
		})
	}
}
func TestNativeFirstReadWithoutDisplayStillChecks(t *testing.T) {
	dir := t.TempDir()
	input := filepath.Join(dir, "input.bin")
	os.WriteFile(input, []byte("MWFIabcd"), 0600)
	f, e := os.Open(input)
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	_, e = checkNativeCardInput(f, filepath.Join(dir, "missing/notice"), func() { t.Fatal("wake without notice") })
	if e != nil {
		t.Fatal(e)
	}
}
