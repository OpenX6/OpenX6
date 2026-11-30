package main

// Kept for old caller/test compatibility. History has no installation authority.
func assistantMayStart(_ SDState, _ string, nativeIdle bool) error {
	if !nativeIdle {
		return fail("native updater is busy; no interruption")
	}
	return nil
}
