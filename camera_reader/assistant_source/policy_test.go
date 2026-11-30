package main

import "testing"

func TestAssistantOldCoordinatorDoesNotDecideNewInstall(t *testing.T) {
	for _, phase := range []string{"idle", "resident", "staged", "completed", "intent", "dispatched", "uncertain"} {
		for _, boot := range []string{"prior-boot", "current-boot"} {
			s := SDState{Version: 1, Phase: phase, Boot: boot}
			wantReject := false
			if err := assistantMayStart(s, "current-boot", true); (err != nil) != wantReject {
				t.Fatalf("%s/%s: %v", phase, boot, err)
			}
			if assistantMayStart(s, "current-boot", false) == nil {
				t.Fatal("must never interrupt active native upgrade")
			}
		}
	}
}
