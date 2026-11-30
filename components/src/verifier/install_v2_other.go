//go:build !linux

package main

import "os"

func runCoordinator() error { return fail("target Linux required") }

func syncDir(path string) error {
	f, e := os.Open(path)
	if e != nil {
		return e
	}
	defer f.Close()
	return f.Sync()
}
