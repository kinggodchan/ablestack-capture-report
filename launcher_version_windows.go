package main

import "golang.org/x/sys/windows"

func init() {
	// LANGID stores the primary language in its low 10 bits.
	userUILanguage := windows.NewLazySystemDLL("kernel32.dll").NewProc("GetUserDefaultUILanguage")
	language, _, _ := userUILanguage.Call()
	if language&0x03ff != 0x12 { // LANG_KOREAN
		defaultConsoleLanguage = "en"
	}

	version := windows.RtlGetVersion()
	const workstation = 1 // VER_NT_WORKSTATION
	// Windows 10 and 11 both report NT 10.0. Windows 11 starts at build 22000.
	if version.ProductType == workstation && version.MajorVersion == 10 &&
		version.MinorVersion == 0 && version.BuildNumber >= 10240 {
		detectedWindowsVersion = "10"
		if version.BuildNumber >= 22000 {
			detectedWindowsVersion = "11"
		}
	}
}
