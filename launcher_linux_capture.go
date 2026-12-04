package main

import (
	"bufio"
	"os"
	"os/exec"
	"path/filepath"

	"golang.org/x/term"
)

func runLinux(input *bufio.Reader) (int, error) {
	executable, err := os.Executable()
	if err != nil {
		return 2, err
	}
	args := os.Args[1:]
	if len(args) == 0 {
		const config = "site.json"
		interactive := term.IsTerminal(int(os.Stdin.Fd()))
		existing, err := ensureSiteConfig(input, config, executionOptions{}, interactive)
		if err != nil {
			return 2, err
		}
		args = []string{config}
		if existing {
			settings, err := readSiteOptions(config, false)
			if err != nil {
				return 2, err
			}
			if settings.Operator == "" {
				prompt := siteSetup{input: input}
				operator := prompt.ask(consoleText("이번 보고서의 작업자", "Operator for this report"), "",
					consoleText("작업자를 50자 이하로 입력하세요.", "Enter an operator name of up to 50 characters."), textWithin(50))
				if prompt.err != nil {
					return 2, prompt.err
				}
				args = append(args, "--operator", operator)
			}
		}
	}
	script := filepath.Join(filepath.Dir(executable), "capture_report.py")
	command := exec.Command("/usr/bin/python3", append([]string{"-X", "utf8", "-B", script}, args...)...)
	return runCaptureCommand(command)
}
