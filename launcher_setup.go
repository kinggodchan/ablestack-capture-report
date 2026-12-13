package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"net/netip"
	"os"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"golang.org/x/term"
)

type siteConfig struct {
	executionOptions
	Project        string                 `json:"project"`
	Operator       string                 `json:"operator"`
	DeploymentType string                 `json:"deployment_type"`
	CaptureDetails bool                   `json:"capture_details"`
	MasterHost     string                 `json:"master_host,omitempty"`
	Accounts       map[string]siteAccount `json:"accounts"`
	Hosts          []siteTarget           `json:"hosts"`
	Services       map[string]siteTarget  `json:"services"`
}

type siteAccount struct {
	Username string `json:"username"`
	Password string `json:"password"`
}

type siteTarget struct {
	Name              string `json:"name"`
	IP                string `json:"ip,omitempty"`
	Port              int    `json:"port,omitempty"`
	Scheme            string `json:"scheme,omitempty"`
	Account           string `json:"account"`
	AllowUntrustedTLS bool   `json:"allow_untrusted_tls"`
	SettleSeconds     int    `json:"settle_seconds,omitempty"`
}

type siteSetup struct {
	input *bufio.Reader
	fd    int
	err   error
}

func createSiteConfig(input *bufio.Reader, path string, options executionOptions, replace bool) error {
	if !replace {
		if _, err := os.Lstat(path); err == nil {
			return consoleError("설정 파일이 이미 있습니다. --configure --config 옵션으로 새 파일을 지정하세요", "The configuration file already exists. Use --configure --config to choose a new file.")
		} else if !os.IsNotExist(err) {
			return err
		}
	}
	fd := int(os.Stdin.Fd())
	if !term.IsTerminal(fd) {
		return consoleError("터미널에서 설정을 실행하세요", "Run the setup in a terminal.")
	}
	fmt.Println(consoleText("ABLESTACK 현장 설정", "ABLESTACK site setup"))
	fmt.Println(consoleText("입력한 계정 정보는 설정 JSON에 평문으로 저장됩니다.", "Credentials are stored as plain text in the configuration JSON."))
	wizard := siteSetup{input: input, fd: fd}
	config := wizard.collect(options)
	if wizard.err != nil {
		return wizard.err
	}
	data, err := json.MarshalIndent(config, "", "  ")
	if err != nil {
		return err
	}
	data = append(data, '\n')
	if replace {
		backup, err := replaceSiteConfig(path, data)
		if err != nil {
			return err
		}
		fmt.Printf(consoleText("기존 설정을 백업했습니다. %s\n", "Previous configuration backed up to %s\n"), backup)
	} else if err := writeNewFile(path, data); err != nil {
		return err
	}
	fmt.Printf(consoleText("설정을 저장했습니다. %s\n", "Configuration saved to %s\n"), path)
	return nil
}

func replaceSiteConfig(path string, data []byte) (string, error) {
	lock := path + ".lock"
	if err := writeNewFile(lock, nil); err != nil {
		return "", fmt.Errorf(consoleText("설정 파일 변경을 시작하지 못했습니다: %w", "Could not lock the configuration for changes: %w"), err)
	}
	defer os.Remove(lock)

	directory := filepath.Dir(path)
	staged, err := writeTempConfig(directory, ".site-new-*.json", data)
	if err != nil {
		return "", err
	}
	defer os.Remove(staged)

	previous, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	backup, err := writeTempConfig(directory, "site.backup-*.json", previous)
	if err != nil {
		return "", err
	}
	if err := os.Rename(staged, path); err != nil {
		return "", fmt.Errorf(consoleText("새 설정을 저장하지 못했습니다. 기존 설정 백업 %s: %w", "Could not save the new configuration. Previous configuration backup at %s: %w"), backup, err)
	}
	return backup, nil
}

func writeTempConfig(directory, pattern string, data []byte) (string, error) {
	file, err := os.CreateTemp(directory, pattern)
	if err != nil {
		return "", err
	}
	_, writeErr := file.Write(data)
	if err := errors.Join(writeErr, file.Close()); err != nil {
		os.Remove(file.Name())
		return "", err
	}
	return file.Name(), nil
}

func (w *siteSetup) collect(options executionOptions) siteConfig {
	modes := map[string]string{"1": "hci", "2": "vm", "3": "standalone"}
	mode := modes[w.ask(consoleText("구성 유형 (1 HCI / 2 VM / 3 Standalone)", "Deployment type (1 HCI / 2 VM / 3 Standalone)"), "", consoleText("1, 2, 3 중 하나를 입력하세요.", "Enter 1, 2, or 3."), func(value string) bool {
		return modes[value] != ""
	})]
	if runtime.GOOS != "linux" {
		if options.NetworkMode == "" {
			options.NetworkMode = w.networkMode(defaultNetworkMode())
		}
		if options.WindowsVersion == "" {
			options.WindowsVersion = w.windowsVersion("auto")
		}
		if options.Browser == "" {
			choices := map[string]string{"1": "chrome", "2": "edge", "3": "auto"}
			options.Browser = choices[w.ask(consoleText("캡처 브라우저 (1 Chrome / 2 Edge / 3 자동)", "Capture browser (1 Chrome / 2 Edge / 3 Auto)"), "3", consoleText("1, 2, 3 중 하나를 입력하세요.", "Enter 1, 2, or 3."), func(value string) bool {
				return choices[value] != ""
			})]
		}
	}
	minHosts := 1
	if mode == "hci" {
		minHosts = 0
	}
	config := siteConfig{
		executionOptions: options,
		Project:          w.ask(consoleText("작업명", "Project name"), "ABLESTACK", consoleText("작업명을 50자 이하로 입력하세요.", "Enter a project name of up to 50 characters."), textWithin(50)),
		Operator:         w.ask(consoleText("작업자", "Operator"), "", consoleText("작업자를 50자 이하로 입력하세요.", "Enter an operator name of up to 50 characters."), textWithin(50)),
		DeploymentType:   mode,
		CaptureDetails:   true,
		Accounts:         make(map[string]siteAccount),
		Hosts:            make([]siteTarget, 0),
		Services:         make(map[string]siteTarget),
	}
	hostCount := w.number(consoleText("호스트 수", "Number of hosts"), "", minHosts, 0)
	allowUntrusted := w.yes(consoleText("현장 장비의 신뢰되지 않는 HTTPS 인증서도 허용할까요?", "Allow untrusted HTTPS certificates from site equipment?"), true)
	shared := hostCount > 1 && w.yes(consoleText("Cube 호스트에 같은 계정을 사용할까요?", "Use the same account for all Cube hosts?"), true)
	if shared {
		config.Accounts["cockpit"] = w.account(consoleText("Cube 공통", "Shared Cube account"))
	}
	names := make(map[string]bool)
	for index := 1; index <= hostCount && w.err == nil; index++ {
		name := w.ask(fmt.Sprintf(consoleText("Cube %d 이름", "Cube %d name"), index), fmt.Sprintf("ablecube%d", index),
			consoleText("이름은 42자 이하로 입력하고 다른 Cube 이름과 겹치지 않게 하세요.", "Enter a unique Cube name of up to 42 characters."), func(value string) bool {
				return textWithin(42)(value) && !names[value]
			})
		names[name] = true
		host := w.target(name, 19090, allowUntrusted)
		host.Account = "cockpit"
		if !shared {
			if hostCount > 1 {
				host.Account = fmt.Sprintf("cockpit_%d", index)
			}
			config.Accounts[host.Account] = w.account(name)
		}
		config.Hosts = append(config.Hosts, host)
	}
	if len(config.Hosts) > 0 && w.err == nil {
		index := 1
		if len(config.Hosts) > 1 {
			fmt.Println(consoleText("CCVM에 접속할 마스터 호스트를 선택하세요.", "Choose the master host for the CCVM connection."))
			for i, host := range config.Hosts {
				fmt.Printf("  %d  %s\n", i+1, host.Name)
			}
			index = w.number(consoleText("마스터 호스트 번호", "Master host number"), "1", 1, len(config.Hosts))
		}
		if index > 0 {
			config.MasterHost = config.Hosts[index-1].Name
		}
	}

	if mode == "hci" {
		config.Services["glue"], config.Accounts["glue"] = w.service("glue", "Glue", 18443, allowUntrusted)
	}
	config.Services["mold"], config.Accounts["mold"] = w.mold(allowUntrusted)
	config.Services["wall"] = siteTarget{
		Name: "Wall", Port: w.port("Wall", 18081), Account: "wall",
		AllowUntrustedTLS: allowUntrusted, SettleSeconds: 4,
	}
	config.Accounts["wall"] = w.account("Wall")
	return config
}

func (w *siteSetup) networkMode(current string) string {
	if w.yes(consoleText("폐쇄망에서 실행할까요?", "Run in offline mode?"), current == "offline") {
		return "offline"
	}
	return "online"
}

func (w *siteSetup) windowsVersion(current string) string {
	return w.ask(consoleText("Windows 버전 (auto 자동 감지 / 10 / 11)", "Windows version (auto detect / 10 / 11)"), current, consoleText("auto, 10, 11 중 하나를 입력하세요.", "Enter auto, 10, or 11."), validWindowsVersion)
}

func (w *siteSetup) ask(prompt, defaultValue, invalid string, valid func(string) bool) string {
	if defaultValue != "" {
		prompt += " [" + defaultValue + "]"
	}
	for w.err == nil {
		fmt.Print(prompt + " > ")
		line, err := w.input.ReadString('\n')
		if err != nil {
			w.err = fmt.Errorf(consoleText("설정 입력이 중단되었습니다: %w", "Setup input was interrupted: %w"), err)
			break
		}
		value := strings.TrimSpace(line)
		if value == "" {
			value = defaultValue
		}
		if valid(value) {
			return value
		}
		fmt.Println(invalid)
	}
	return ""
}

func (w *siteSetup) number(prompt, fallback string, minimum, maximum int) int {
	message := fmt.Sprintf(consoleText("%d 이상의 숫자를 입력하세요.", "Enter a number of at least %d."), minimum)
	if maximum > 0 {
		message = fmt.Sprintf(consoleText("%d부터 %d 사이의 숫자를 입력하세요.", "Enter a number between %d and %d."), minimum, maximum)
	}
	value := w.ask(prompt, fallback, message, func(value string) bool {
		count, err := strconv.Atoi(value)
		return err == nil && count >= minimum && (maximum == 0 || count <= maximum)
	})
	number, _ := strconv.Atoi(value)
	return number
}

func (w *siteSetup) yes(prompt string, defaultYes bool) bool {
	fallback := "n"
	if defaultYes {
		fallback = "y"
	}
	answer := w.ask(prompt+" (y/n)", fallback, consoleText("y 또는 n을 입력하세요.", "Enter y or n."), func(value string) bool {
		return strings.EqualFold(value, "y") || strings.EqualFold(value, "n")
	})
	return strings.EqualFold(answer, "y")
}

func (w *siteSetup) account(label string) siteAccount {
	username := w.ask(label+consoleText(" 아이디", " username"), "", consoleText("아이디를 입력하세요.", "Enter a username."), textWithin(0))
	for w.err == nil {
		fmt.Print(label + consoleText(" 비밀번호 (화면에 표시되지 않음) > ", " password (hidden) > "))
		password, err := term.ReadPassword(w.fd)
		fmt.Println()
		if err != nil {
			w.err = fmt.Errorf(consoleText("비밀번호 입력이 중단되었습니다: %w", "Password entry was interrupted: %w"), err)
			break
		}
		if len(password) > 0 && string(password) != "CHANGE_ME" && utf8.Valid(password) {
			return siteAccount{Username: username, Password: string(password)}
		}
		fmt.Println(consoleText("실제 비밀번호를 입력하세요.", "Enter the actual password."))
	}
	return siteAccount{Username: username}
}

func (w *siteSetup) port(name string, defaultPort int) int {
	return w.number(name+consoleText(" 포트", " port"), strconv.Itoa(defaultPort), 1, 65535)
}

func (w *siteSetup) address(name string) string {
	address := w.ask(name+" IP", "", consoleText("IPv4 또는 IPv6 주소를 입력하세요.", "Enter an IPv4 or IPv6 address."), func(value string) bool {
		ip, err := netip.ParseAddr(value)
		return err == nil && ip.Zone() == ""
	})
	if w.err != nil {
		return ""
	}
	ip, _ := netip.ParseAddr(address)
	return ip.String()
}

func (w *siteSetup) target(name string, defaultPort int, allowUntrusted bool) siteTarget {
	target := siteTarget{Name: name, AllowUntrustedTLS: allowUntrusted}
	target.IP = w.address(name)
	if w.err == nil {
		target.Port = w.port(name, defaultPort)
	}
	return target
}

// Mold serves HTTP by default, but some sites switch it to HTTPS on a site-specific port.
func (w *siteSetup) mold(allowUntrusted bool) (siteTarget, siteAccount) {
	target := siteTarget{Name: "Mold", Account: "mold", AllowUntrustedTLS: allowUntrusted}
	target.IP = w.address("Mold")
	if w.err == nil {
		if w.yes(consoleText("Mold에 HTTPS로 접속할까요?", "Does Mold use HTTPS?"), false) {
			target.Scheme = "https"
		}
		target.Port = w.port("Mold", 18080)
	}
	return target, w.account("Mold")
}

func (w *siteSetup) service(key, name string, defaultPort int, allowUntrusted bool) (siteTarget, siteAccount) {
	target := w.target(name, defaultPort, allowUntrusted)
	target.Account = key
	return target, w.account(name)
}

func textWithin(limit int) func(string) bool {
	return func(value string) bool {
		return value != "" && utf8.ValidString(value) && strings.IndexFunc(value, unicode.IsControl) < 0 &&
			(limit == 0 || utf8.RuneCountInString(value) <= limit)
	}
}
