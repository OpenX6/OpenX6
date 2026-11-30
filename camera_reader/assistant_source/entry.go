// Desktop-only entry. Never linked into an installed firmware coordinator.
package main

import (
	"fmt"
	"os"
)

func assistantStatus(s string) { fmt.Println("ASSISTANT " + s) }

var assistantHandoff bool

func main() {
	if len(os.Args) == 5 && os.Args[1] == "assistant" {
		if e := assistantInstall(os.Args[2], os.Args[3], os.Args[4]); e != nil {
			if !assistantHandoff {
				assistantStatus("REJECTED")
			}
			fmt.Fprintln(os.Stderr, e)
			os.Exit(64)
		}
		return
	}
	verifierMain()
}
