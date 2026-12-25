local view = require("rexpad_view")
local pixels = require("pixels")

local rgb_background = "#204060"
local bright = "#ffcc33"
local background = rex.tui.style {bg = rgb_background}
local inverse = rex.tui.style {reverse = true}
local pulse = {rex.tui.style {fg = bright}, rex.tui.style {fg = "#808080"}}

local style_options = {
    {},
    {fg = 1},
    {bg = 4},
    {fg = bright},
    {bg = rgb_background},
    {bold = true},
    {dim = true},
    {italic = true},
    {underline = true},
    {strikethrough = true},
    {reverse = true},
    {bold = true, underline = true},
    {fg = bright, bg = rgb_background, bold = true},
    {font_size = 18},
    {font_family = "mono"},
    {line_height = 2},
    {opacity = 0.5, bg = rgb_background},
}

local symbol_samples = {
    {"tick", "✓", "[x]"},
    {"circles", "○●◔◑◕", "oO123"},
    {"box", "┌─┐", "+-+"},
    {"dots", "⠿", ":"},
    {"bars", "▏▌█", ".+#"},
    {"emoji", "🚀", "^"},
    {"wide", "東京", "JP"},
    {"accent", "e" .. string.char(0xcc, 0x81), "e"},
    {"rtl", "שלום", "RTL"},
}

local function print_at(frame, x, y, value, style)
    if x > frame.width or y > frame.height then
        return
    end
    local text = rex.text.truncate(value, frame.width - x + 1)
    frame:print(x, y, style and style(text) or text)
end

local function draw_styles(frame)
    local styles = {}
    for index, options in ipairs(style_options) do
        local id = string.format("S%02d", index)
        local row = index + 1
        print_at(frame, 1, row, id)
        local ok = pcall(function()
            print_at(frame, 6, row, "Aa09", rex.tui.style(options))
        end)
        if not ok then
            print_at(frame, 6, row, "Aa09")
        end
        styles[index] = {id = id, status = ok and "accepted" or "rejected"}
    end
    return styles
end

local pending = "Compare the narrow display with the full width checklist"
local geometry_sizes = {{20, 24}, {32, 24}, {48, 24}, {80, 24}, {120, 24}, {1, 1}, {20, 1}}

local function draw_geometry(frame, fill)
    local width = frame.width
    if frame.height == 1 then
        view.draw(frame, {}, "unavailable")
        return
    end
    print_at(frame, 3, 2, "Inset")
    print_at(frame, 1, 4, string.rep("-", width))
    print_at(frame, 1, 5, string.rep(" ", width), fill)
    print_at(frame, 1, 6, "L")
    print_at(frame, math.floor((width + 1) / 2), 6, "C")
    print_at(frame, width, 6, "R")
    print_at(frame, 1, 7, "outer [inner]")
    print_at(frame, 1, 8, "X")
    print_at(frame, 1, 8, "Z")
    print_at(frame, 1, 9, pending)
    if width > 4 then
        for index, part in ipairs(rex.text.wrap(pending, width - 4)) do
            if index + 9 > frame.height then
                break
            end
            print_at(frame, 1, index + 9, "    " .. part)
        end
    end
end

local function measure_geometry()
    local geometry = {}
    for index, size in ipairs(geometry_sizes) do
        local width, height = size[1], size[2]
        local lines = {}
        for row = 1, height do
            lines[row] = string.rep(" ", width)
        end
        local frame = {width = width, height = height}
        function frame:print(x, y, text)
            local span = rex.text.width(text)
            assert(x >= 1 and y >= 1 and y <= height and x + span - 1 <= width)
            lines[y] = lines[y]:sub(1, x - 1) .. text .. lines[y]:sub(x + span)
        end
        draw_geometry(frame)
        for row = 1, height do
            lines[row] = lines[row]:gsub(" +$", "")
        end
        geometry[index] = {width = width, height = height, lines = lines}
    end
    return geometry
end

local function draw_symbols(frame)
    for index, sample in ipairs(symbol_samples) do
        print_at(frame, 1, index + 1, table.concat(sample, " "))
    end
    print_at(frame, 1, 11, "[x] [~] [ ]")
end

local function measure_symbols()
    local symbols = {}
    for index, sample in ipairs(symbol_samples) do
        symbols[index] = {label = sample[1], text = sample[2], width = rex.text.width(sample[2])}
    end
    return symbols
end

local function request(self)
    self.cache.requests = self.cache.requests + 1
    self:redraw()
end

local function pointer(state, ev)
    if ev.kind == "click" and ev.y == 4 then
        state.selected = not state.selected
        return true
    end
    if ev.kind == "wheel" and ev.dy and ev.dy ~= 0 then
        local row = math.max(4, math.min(5, state.row + ev.dy))
        if row ~= state.row then
            state.row = row
            return true
        end
    end
    return false
end

local function motion_step(self, token)
    rex.after(0.2, function()
        local cache = self.cache
        if cache.motion_token ~= token then
            return
        end
        cache.steps = cache.steps + 1
        request(self)
        if cache.steps < 4 then
            motion_step(self, token)
        end
    end)
end

local function draw_motion(frame, cache)
    print_at(frame, 1, 2, "[~] Static")
    local input = cache.input
    print_at(frame, 1, input.row, "Select", input.selected and inverse)
    local steps = cache.steps
    local style = steps > 0 and pulse[(steps - 1) % 2 + 1]
    print_at(frame, 1, 6, "[~] " .. (steps * 25) .. "%", style)
end

-- Tile indices are row-major over a 2 by 4 rectangle.
local halves = {{1, 2, 3, 4}, {5, 6, 7, 8}}
local quadrant_regions = {{1, 3}, {2, 4}, {5, 7}, {6, 8}}
local dot_regions = {{1}, {3}, {5}, {2}, {4}, {6}, {7}, {8}}
local quadrant_glyphs = {
    " ", "▘", "▝", "▀", "▖", "▌", "▞", "▛",
    "▗", "▚", "▐", "▜", "▄", "▙", "▟", "█",
}
local black, white = {0, 0, 0}, {255, 255, 255}
local palette = {black, white, {255, 0, 0}, {0, 0, 255}}

local function decode(pixel)
    return {
        tonumber(pixel:sub(2, 3), 16),
        tonumber(pixel:sub(4, 5), 16),
        tonumber(pixel:sub(6, 7), 16),
    }
end

local function encode(color)
    return string.format("#%02x%02x%02x", color[1], color[2], color[3])
end

local sources = {}
for index, image in ipairs(pixels) do
    local source = {}
    for offset, pixel in ipairs(image) do
        source[offset] = decode(pixel)
    end
    sources[index] = source
end

local function mean(tile, region)
    local total = {0, 0, 0}
    for _, index in ipairs(region) do
        local color = tile[index]
        for channel = 1, 3 do
            total[channel] = total[channel] + color[channel]
        end
    end
    for channel = 1, 3 do
        total[channel] = math.floor(total[channel] / #region)
    end
    return total
end

local function nearest(color)
    local best, best_distance = nil, math.huge
    for _, candidate in ipairs(palette) do
        local distance = 0
        for channel = 1, 3 do
            distance = distance + (color[channel] - candidate[channel]) ^ 2
        end
        if distance < best_distance then
            best, best_distance = candidate, distance
        end
    end
    return best
end

local function binary(color)
    return math.max(color[1], color[2], color[3]) >= 128 and white or black
end

local function tile_colors(tile, regions, quantize)
    local colors = {}
    local error_sum = 0
    for index, region in ipairs(regions) do
        local color = mean(tile, region)
        if quantize then
            color = quantize(color)
        end
        for _, pixel in ipairs(region) do
            for channel = 1, 3 do
                error_sum = error_sum + math.abs(tile[pixel][channel] - color[channel])
            end
        end
        colors[index] = color
    end
    return colors, error_sum
end

local monochrome = rex.tui.style {fg = "#ffffff", bg = "#000000"}

local function raster_cell(tile, page)
    if page == 5 or page == 8 then
        local colors, error_sum = tile_colors(tile, halves, page == 8 and nearest)
        local style = rex.tui.style {fg = encode(colors[1]), bg = encode(colors[2])}
        return "▀", style, error_sum
    end

    local regions = page == 6 and quadrant_regions or dot_regions
    local colors, error_sum = tile_colors(tile, regions, binary)
    local mask = 0
    for index, color in ipairs(colors) do
        if color == white then
            mask = mask + 2 ^ (index - 1)
        end
    end
    local glyph = page == 6 and quadrant_glyphs[mask + 1] or utf8.char(0x2800 + mask)
    return glyph, monochrome, error_sum
end

local function draw_raster(frame, source, top, page)
    local total_error = 0
    for row = 0, 5 do
        for col = 0, 15 do
            local tile = {}
            for dy = 0, 3 do
                local offset = (row * 4 + dy) * 32 + col * 2
                tile[#tile + 1] = source[offset + 1]
                tile[#tile + 1] = source[offset + 2]
            end
            local glyph, style, error_sum = raster_cell(tile, page)
            print_at(frame, col + 1, top + row, glyph, style)
            total_error = total_error + error_sum
        end
    end
    return total_error / (32 * 24 * 3)
end

rex.block_type {
    name = "local.rexpad.tasks",
    title = "Cell sampler",
    options = {list = "string", state_home = "string", anchor = "string?"},
    create = function(self)
        local cache = self.cache
        cache.page, cache.seq, cache.requests, cache.steps = 1, 0, 0, 0
        cache.input = {selected = false, row = 4}
        cache.geometry = measure_geometry()
        cache.symbols = measure_symbols()
        cache.loss = {}
    end,
    close = function(self)
        self.cache.motion_token = nil
    end,
    draw = function(self, frame)
        local cache = self.cache
        local page = cache.page
        if page == 2 and frame.height == 1 then
            draw_geometry(frame, background)
            return
        end
        print_at(frame, 1, 1, "P" .. page .. " #" .. cache.seq)
        if page == 1 then
            cache.styles = draw_styles(frame)
        elseif page == 2 then
            draw_geometry(frame, background)
        elseif page == 3 then
            draw_symbols(frame)
        elseif page == 4 then
            draw_motion(frame, cache)
        else
            cache.loss[tostring(page)] = {
                draw_raster(frame, sources[1], 3, page),
                draw_raster(frame, sources[2], 11, page),
            }
            print_at(frame, 1, 19, "50%")
        end
    end,
    key = function(self, ev)
        local cache = self.cache
        local key = ev.key
        if key and key:match("^[1-8]$") then
            cache.page = tonumber(key)
            cache.seq = cache.seq + 1
            request(self)
        elseif cache.page == 4 and key == "j" then
            cache.input.selected = not cache.input.selected
            request(self)
        elseif cache.page == 4 and key == "m" then
            cache.steps = 0
            cache.motion_token = {}
            request(self)
            motion_step(self, cache.motion_token)
        end
    end,
    on = {
        mouse = function(self, ev)
            if self.cache.page == 4 and pointer(self.cache.input, ev) then
                request(self)
            end
        end,
    },
    methods = {
        report = function(self)
            local cache = self.cache
            return {
                page = cache.page, seq = cache.seq, requests = cache.requests, steps = cache.steps,
                styles = cache.styles, geometry = cache.geometry, symbols = cache.symbols,
                loss = cache.loss,
            }
        end,
        exercise = function()
            local state = {selected = false, row = 4}
            pointer(state, {kind = "click", y = 4})
            pointer(state, {kind = "wheel", dy = 1})
            return {selected = state.selected, moved = state.row == 5}
        end,
    },
}
