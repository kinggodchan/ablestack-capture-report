package main

import (
	"errors"
	"os"
	"strings"
)

const consoleLanguageEnv = "ABLESTACK_CONSOLE_LANGUAGE"

var defaultConsoleLanguage = "ko"

func consoleLanguage() string {
	switch language := strings.ToLower(strings.TrimSpace(os.Getenv(consoleLanguageEnv))); language {
	case "en", "ko":
		return language
	default:
		return defaultConsoleLanguage
	}
}

func consoleText(korean, english string) string {
	if consoleLanguage() == "ko" {
		return korean
	}
	return english
}

func consoleError(korean, english string) error {
	return errors.New(consoleText(korean, english))
}
