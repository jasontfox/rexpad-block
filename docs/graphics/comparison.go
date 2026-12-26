// Rebuild the comparison sheet from the repository root with Go and the two
// module versions below already present in the Go module cache.
//
//	repo=$PWD
//	work=$(mktemp -d)
//	(
//	  cd "$work"
//	  go mod init rexpad-comparison
//	  go mod edit -require=golang.org/x/image@v0.47.0 -require=golang.org/x/text@v0.43.0
//	  GOPROXY=off GOSUMDB=off go run -mod=mod "$repo/docs/graphics/comparison.go" \
//	    "$repo/docs/graphics/treatments.json" "$repo/docs/graphics/comparison.png"
//	)
//
// The temporary module is outside the repository.
// To render the Rich title comparison, use rich-titles.png as the output
// and pass rich-titles.json as the final argument.
// To render the title progress preview, pass --title-fill before the input,
// use rich-titles.json as the input, and use title-fill.png as the output.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"image"
	"image/color"
	"image/draw"
	"image/png"
	"log"
	"math"
	"os"
	"strconv"
	"strings"
	"unicode"

	xdraw "golang.org/x/image/draw"
	"golang.org/x/image/font"
	"golang.org/x/image/font/gofont/gobold"
	"golang.org/x/image/font/gofont/gomono"
	"golang.org/x/image/font/gofont/gomonobold"
	"golang.org/x/image/font/gofont/goregular"
	"golang.org/x/image/font/opentype"
	"golang.org/x/image/math/fixed"
	"golang.org/x/image/vector"
	"golang.org/x/text/width"
)

const (
	canvasWidth  = 1320
	canvasHeight = 496
	scale        = 2
	panelWidth   = 398
	panelTop     = 190
	panelHeight  = 250
	rowHeight    = 27
	cellWidth    = 10
)

var (
	paper      = rgb(0xf3f0ea)
	ink        = rgb(0x212b36)
	subtle     = rgb(0x515965)
	edge       = rgb(0x303942)
	panel      = rgb(0x181e26)
	text       = rgb(0xd5dce3)
	strong     = rgb(0xf1f4f7)
	dim        = rgb(0x8893a0)
	activeFG   = rgb(0xffcc33)
	activeBG   = rgb(0x204060)
	titleTrack = rgb(0x26353d)
	titleFill  = rgb(0x29665f)
)

var circleFractions = map[rune]float64{'○': 0, '◔': 0.25, '◑': 0.5, '◕': 0.75, '●': 1}

type report struct {
	Modes map[string]struct {
		Short struct {
			Widths map[string]struct {
				Lines []string
			}
		}
	}
}

type sheet struct {
	canvas                *image.RGBA
	title, caption, label font.Face
	mono, monoBold        font.Face
}

func rgb(hex uint32) color.RGBA {
	return color.RGBA{uint8(hex >> 16), uint8(hex >> 8), uint8(hex), 255}
}

func face(data []byte, size float64) font.Face {
	parsed, err := opentype.Parse(data)
	if err != nil {
		log.Fatal(err)
	}
	result, err := opentype.NewFace(parsed, &opentype.FaceOptions{
		Size: size * scale, DPI: 72, Hinting: font.HintingNone,
	})
	if err != nil {
		log.Fatal(err)
	}
	return result
}

func (s sheet) rectangle(x, y, w, h int, fill color.RGBA) {
	box := image.Rect(x*scale, y*scale, (x+w)*scale, (y+h)*scale)
	draw.Draw(s.canvas, box, image.NewUniform(fill), image.Point{}, draw.Src)
}

func (s sheet) print(x, y int, label string, f font.Face, fill color.RGBA) {
	d := font.Drawer{Dst: s.canvas, Src: image.NewUniform(fill), Face: f, Dot: fixed.P(x*scale, y*scale)}
	d.DrawString(label)
}

func (s sheet) polygon(x, y int, coords [][2]float64, fill color.RGBA) {
	const size = 14 * scale
	raster := vector.NewRasterizer(size, size)
	raster.MoveTo(float32(coords[0][0]*scale), float32(coords[0][1]*scale))
	for _, pair := range coords[1:] {
		raster.LineTo(float32(pair[0]*scale), float32(pair[1]*scale))
	}
	raster.ClosePath()
	raster.Draw(s.canvas, image.Rect(x*scale, y*scale, x*scale+size, y*scale+size),
		image.NewUniform(fill), image.Point{})
}

func (s sheet) circle(x, y int, radius, fraction float64, fill color.RGBA) {
	const steps = 32
	points := make([][2]float64, 0, steps+2)
	if fraction < 1 {
		points = append(points, [2]float64{5, 6})
	}
	for i := 0; i <= steps; i++ {
		theta := 2 * math.Pi * fraction * float64(i) / steps
		points = append(points, [2]float64{5 + radius*math.Sin(theta), 6 - radius*math.Cos(theta)})
	}
	s.polygon(x, y, points, fill)
}

func (s sheet) glyph(x, y int, r rune, fg, bg color.RGBA) bool {
	switch r {
	case '✓':
		s.polygon(x, y-11, [][2]float64{{0.5, 6}, {2, 4.8}, {4, 7}, {8.5, 2}, {10, 3.2}, {4, 10}}, fg)
	case '▶':
		s.polygon(x, y-11, [][2]float64{{2, 1}, {9.5, 6}, {2, 11}}, fg)
	default:
		fraction, ok := circleFractions[r]
		if !ok {
			return false
		}
		s.circle(x, y-11, 4.3, 1, fg)
		s.circle(x, y-11, 3.2, 1, bg)
		if fraction != 0 {
			s.circle(x, y-11, 4.1, fraction, fg)
		}
	}
	return true
}

func runeCells(r rune) int {
	if unicode.Is(unicode.Mn, r) || unicode.Is(unicode.Me, r) {
		return 0
	}
	switch width.LookupRune(r).Kind() {
	case width.EastAsianFullwidth, width.EastAsianWide:
		return 2
	}
	return 1
}

func cells(line string) int {
	count := 0
	for _, r := range line {
		count += runeCells(r)
	}
	return count
}

func (s sheet) renderTitleTrack(x, y, percent int) {
	const trackCells = 12
	s.rectangle(x, y-17, trackCells*cellWidth, rowHeight, titleTrack)
	s.rectangle(x, y-17, trackCells*percent/100*cellWidth, rowHeight, titleFill)
}

func (s sheet) renderTitleExamples(left, y, width int) {
	s.print(left, y-16, "Fill at each completion level", s.label, ink)
	s.rectangle(left, y, width, 66, edge)
	s.rectangle(left+1, y+1, width-2, 64, panel)
	const exampleSpacing = 158
	for i, percent := range []int{0, 25, 50, 75, 100} {
		x, baseline := left+25+i*exampleSpacing, y+28
		s.renderTitleTrack(x, baseline, percent)
		s.print(x, baseline, "Planning", s.monoBold, strong)
		s.print(x, baseline+26, fmt.Sprintf("%d%%", percent), s.mono, text)
	}
}

func (s sheet) renderPanel(left int, mode, label string, lines []string, withTitleFill bool) {
	s.print(left, panelTop-16, label, s.label, ink)
	s.rectangle(left, panelTop, panelWidth, panelHeight, edge)
	s.rectangle(left+1, panelTop+1, panelWidth-2, panelHeight-2, panel)
	x := left + (panelWidth-32*cellWidth)/2
	for i, line := range lines {
		y := panelTop + 36 + i*rowHeight
		f, fg, bg := s.mono, text, panel
		switch {
		case strings.HasSuffix(line, "%") || (mode == "baseline" && strings.Contains(line, "% [")):
			f, fg = s.monoBold, strong
			if withTitleFill {
				value := strings.TrimSuffix(line, "%")
				percent, err := strconv.Atoi(value[strings.LastIndexByte(value, ' ')+1:])
				if err == nil && percent >= 0 && percent <= 100 {
					s.renderTitleTrack(x, y, percent)
				}
			}
		case strings.HasPrefix(line, "▶ "):
			f, fg, bg = s.monoBold, activeFG, activeBG
			s.rectangle(x, y-17, cellWidth*cells(line), 24, bg)
		case strings.HasPrefix(line, "> ") || strings.HasPrefix(line, "[~] "):
			f, fg = s.monoBold, strong
		case strings.HasPrefix(line, "x ") || strings.HasPrefix(line, "✓ "):
			fg = dim
		}

		col := x
		for _, r := range line {
			if !s.glyph(col, y, r, fg, bg) {
				s.print(col, y, string(r), f, fg)
			}
			col += cellWidth * runeCells(r)
		}
	}
}

func readReport(input string) (report, error) {
	var source report
	data, err := os.ReadFile(input)
	if err != nil {
		return source, err
	}
	err = json.Unmarshal(data, &source)
	return source, err
}

func run(input, output, revisedInput string, withTitleFill bool) error {
	source, err := readReport(input)
	if err != nil {
		return err
	}
	type panelEntry struct {
		mode, label string
		lines       []string
		titleFill   bool
	}
	entry := func(source report, mode, label string) panelEntry {
		return panelEntry{mode: mode, label: label, lines: source.Modes[mode].Short.Widths["32"].Lines}
	}
	title := "Checklist treatments"
	width, height := canvasWidth, canvasHeight
	panels := []panelEntry{
		entry(source, "baseline", "Current"),
		entry(source, "restrained", "Restrained"),
		entry(source, "rich", "Rich"),
	}
	if withTitleFill {
		title = "Progress behind the title"
		width -= panelWidth + 21
		height = 610
		panels = []panelEntry{
			entry(source, "rich_titles", "Percentage only"),
			entry(source, "rich_titles", "Title progress"),
		}
		panels[1].titleFill = true
	} else if revisedInput != "" {
		revised, err := readReport(revisedInput)
		if err != nil {
			return err
		}
		title = "Rich checklist"
		width -= panelWidth + 21
		panels = []panelEntry{
			entry(source, "rich", "Original Rich"),
			entry(revised, "rich_titles", "Percentage only"),
		}
	}

	s := sheet{
		canvas: image.NewRGBA(image.Rect(0, 0, width*scale, height*scale)),
		title:  face(gobold.TTF, 45), caption: face(goregular.TTF, 18), label: face(gobold.TTF, 20),
		mono: face(gomono.TTF, 16), monoBold: face(gomonobold.TTF, 16),
	}
	defer s.title.Close()
	defer s.caption.Close()
	defer s.label.Close()
	defer s.mono.Close()
	defer s.monoBold.Close()
	s.rectangle(0, 0, width, height, paper)
	s.print(42, 89, title, s.title, ink)
	s.print(44, 122, "32 columns · simulated layout", s.caption, subtle)

	for i, entry := range panels {
		lines := entry.lines
		if len(lines) == 0 || len(lines) > 8 {
			return fmt.Errorf("%s requires one to eight layout rows", entry.mode)
		}
		for _, line := range lines {
			if cells(line) > 32 {
				return fmt.Errorf("%s line exceeds 32 columns: %q", entry.mode, line)
			}
		}
		s.renderPanel(42+i*(panelWidth+21), entry.mode, entry.label, lines, entry.titleFill)
	}
	if withTitleFill {
		s.renderTitleExamples(42, 498, 2*panelWidth+21)
	}

	final := image.NewRGBA(image.Rect(0, 0, width, height))
	xdraw.CatmullRom.Scale(final, final.Bounds(), s.canvas, s.canvas.Bounds(), draw.Src, nil)
	file, err := os.Create(output)
	if err != nil {
		return err
	}
	if err := png.Encode(file, final); err != nil {
		file.Close()
		return err
	}
	return file.Close()
}

func main() {
	withTitleFill := flag.Bool("title-fill", false, "render the title progress preview")
	flag.Parse()
	if flag.NArg() != 2 && (flag.NArg() != 3 || *withTitleFill) {
		log.Fatal("usage: comparison treatments.json output.png [rich-titles.json] or comparison --title-fill rich-titles.json output.png")
	}
	var revisedInput string
	if flag.NArg() == 3 {
		revisedInput = flag.Arg(2)
	}
	if err := run(flag.Arg(0), flag.Arg(1), revisedInput, *withTitleFill); err != nil {
		log.Fatal(err)
	}
}
