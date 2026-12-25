// Inspect the installed Rex executable on a disposable copy.
package main

import (
	"bufio"
	"crypto/sha256"
	"debug/elf"
	"debug/gosym"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

var interfaceNames = regexp.MustCompile(`(?i)lua|tui|image|kitty|frame|viewer|compos`)
var transportNames = regexp.MustCompile(`/(blockplugin\.\(\*terminalStream\)\.pumpOutput|mux\.\(\*Terminal\)\.(writeOutputLocked|holdLocked|finishHoldLocked)|screen\.\(\*Core\)\.Format\.func1)$`)
var directCall = regexp.MustCompile(`^\s*([[:xdigit:]]+):\s+callq?\s+(?:0x)?([[:xdigit:]]+)(?:\s|$)`)

func copyRex(path, copyPath string) ([]byte, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	if err := os.WriteFile(copyPath, data, 0600); err != nil {
		return nil, err
	}
	return data, nil
}

// The ELF .text section can start with C or linker code before runtime.text.
func goTextStart(binary *elf.File, text *elf.Section, table *gosym.Table) (uint64, error) {
	symbols, err := binary.DynamicSymbols()
	if err != nil {
		return 0, err
	}
	entries := make(map[string]uint64, len(table.Funcs))
	for _, fn := range table.Funcs {
		entries[fn.Name] = fn.Entry
	}
	base := text.Addr
	matches := 0
	for _, symbol := range symbols {
		entry, ok := entries[symbol.Name]
		if !ok || elf.ST_TYPE(symbol.Info) != elf.STT_FUNC ||
			symbol.Value < text.Addr || symbol.Value >= text.Addr+text.Size {
			continue
		}
		candidate := text.Addr + (symbol.Value - entry)
		if matches > 0 && candidate != base {
			return 0, fmt.Errorf("ELF symbols disagree on runtime.text")
		}
		base = candidate
		matches++
	}
	if matches < 2 || base < text.Addr || base >= text.Addr+text.Size {
		return 0, fmt.Errorf("cannot validate runtime.text against ELF symbols")
	}
	return base, nil
}

func inspect(path string) error {
	binary, err := elf.Open(path)
	if err != nil {
		return err
	}
	defer binary.Close()
	if binary.Machine != elf.EM_X86_64 || binary.Class != elf.ELFCLASS64 {
		return fmt.Errorf("expected x86-64 ELF, got %s %s", binary.Machine, binary.Class)
	}
	text := binary.Section(".text")
	pcLine := binary.Section(".gopclntab")
	if text == nil || pcLine == nil {
		return fmt.Errorf("missing .text or .gopclntab")
	}
	tableData, err := pcLine.Data()
	if err != nil {
		return err
	}
	table, err := gosym.NewTable(nil, gosym.NewLineTable(tableData, text.Addr))
	if err != nil {
		return err
	}
	if len(table.Funcs) == 0 {
		return fmt.Errorf("Go PC-line table contains no functions")
	}
	base, err := goTextStart(binary, text, table)
	if err != nil {
		return err
	}
	if base != text.Addr {
		table, err = gosym.NewTable(nil, gosym.NewLineTable(tableData, base))
		if err != nil {
			return err
		}
	}
	fmt.Printf("text\t%#x\truntime.text\t%#x\n", text.Addr, base)
	sort.Slice(table.Funcs, func(i, j int) bool {
		return table.Funcs[i].Entry < table.Funcs[j].Entry
	})
	entries := make(map[uint64]string, len(table.Funcs))
	var selected []gosym.Func
	for _, fn := range table.Funcs {
		entries[fn.Entry] = fn.Name
		if strings.HasPrefix(fn.Name, "go.superlogical.com/rex/") &&
			(interfaceNames.MatchString(fn.Name) || transportNames.MatchString(fn.Name)) {
			selected = append(selected, fn)
			fmt.Printf("name\t%#x\t%#x\t%s\n", fn.Entry, fn.End, fn.Name)
		}
	}
	if len(selected) == 0 {
		return fmt.Errorf("no matching Rex functions")
	}
	return inspectCalls(path, selected, entries, os.Stdout)
}

func inspectCalls(path string, functions []gosym.Func, entries map[uint64]string, out io.Writer) error {
	cmd := exec.Command("objdump", "-d", "--no-show-raw-insn", "-j", ".text", path)
	cmd.Stderr = os.Stderr
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	if err := cmd.Start(); err != nil {
		return err
	}
	scanner := bufio.NewScanner(pipe)
	next := 0
	for scanner.Scan() {
		match := directCall.FindStringSubmatch(scanner.Text())
		if match == nil {
			continue
		}
		site, _ := strconv.ParseUint(match[1], 16, 64)
		for next < len(functions) && functions[next].End <= site {
			next++
		}
		if next == len(functions) || site < functions[next].Entry {
			continue
		}
		target, _ := strconv.ParseUint(match[2], 16, 64)
		callee, ok := entries[target]
		if !ok {
			continue
		}
		caller := functions[next]
		fmt.Fprintf(out, "edge\t%s\t%#x\t%#x\t%s\t%#x\n", caller.Name, caller.Entry, site, callee, target)
	}
	if err := scanner.Err(); err != nil {
		pipe.Close()
		cmd.Wait()
		return err
	}
	return cmd.Wait()
}

func run() error {
	path, err := exec.LookPath("rex")
	if err != nil {
		return err
	}
	dir, err := os.MkdirTemp("", "rex-interfaces-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)
	copyPath := filepath.Join(dir, "rex")
	data, err := copyRex(path, copyPath)
	if err != nil {
		return err
	}
	fmt.Printf("sha256\t%x\n", sha256.Sum256(data))
	if err := inspect(copyPath); err != nil {
		return fmt.Errorf("static trace unavailable: %w", err)
	}
	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
