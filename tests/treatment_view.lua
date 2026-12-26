local baseline_markers = { pending = "[ ] ", active = "[~] ", done = "[x] " }
local marked = { pending = "[ ] ", active = " >  ", done = "[x] " }
local compact = { pending = "- ", active = "> ", done = "x " }
local rich_markers = { pending = "○ ", active = "▶ ", done = "✓ " }
local circles = { "○", "◔", "◑", "◕", "●" }
local messages = {
    invalid = "Invalid binding",
    waiting = "Waiting for list",
    empty = "Empty list",
    unavailable = "Unavailable",
}

local function rounded(progress, scale)
    local whole = math.floor(progress * scale)
    return whole + (progress >= (whole + 0.5) / scale and 1 or 0)
end

local function heading(title, width, progress, align_right, show_circle)
    local percent = rounded(progress, 100) .. "%"
    if align_right then
        local circle = show_circle and width >= 8 and circles[rounded(progress, 4) + 1] .. " " or ""
        local budget = width - #percent - 1 - rex.text.width(circle)
        if budget < 1 then
            return rex.text.truncate(percent, width), 0, 0
        end
        local label = rex.text.truncate(title, budget)
        if label == "" then
            return percent, 0, 0
        end
        local padding = string.rep(" ", budget - rex.text.width(label) + 1)
        return circle .. label .. padding .. percent, #circle, #label
    end

    local prefix = percent
    if width >= 20 then
        if show_circle then
            prefix = prefix .. " " .. circles[rounded(progress, 4) + 1]
        else
            local filled = rounded(progress, 5)
            prefix = prefix .. " [" .. string.rep("#", filled) .. string.rep("-", 5 - filled) .. "]"
        end
    end
    prefix = prefix .. " "
    local text = rex.text.truncate(prefix .. title, width)
    return text, #prefix, math.max(0, #text - #prefix)
end

local function style_pair(options)
    local normal = rex.tui.style(options)
    options.underline = true
    return { normal = normal, underline = rex.tui.style(options) }
end

return function(base, mode)
    if mode == "baseline" then
        return base
    end

    local rich = mode == "rich" or mode == "rich_titles"
    local combined = rich or mode == "restrained"
    local quiet = combined or mode == "quiet"
    local shade = rich or mode == "shade"
    local gap = combined or mode == "gap"
    local align_right = combined or mode == "right"
    local show_circle = mode == "rich" or mode == "circle"
    local short_indent = combined or mode == "indent"
    local markers = rich and rich_markers or short_indent and compact or mode == "mark" and marked
        or baseline_markers
    local view = { fraction = base.fraction, capacity = base.capacity, visible = base.visible }

    local plain = style_pair {}
    local bold = style_pair { bold = true }
    local dim = style_pair { dim = true }
    local shaded = style_pair { bold = true, fg = "#ffcc33", bg = "#204060" }
    local selected = style_pair { reverse = true }
    local selected_bold = style_pair { reverse = true, bold = true }

    function view.layout(groups, width)
        local lines = {}
        if width <= 0 then
            return lines
        end

        local indent = short_indent and "  " or "    "
        local task_width = math.max(1, width - #indent)
        for index, group in ipairs(groups) do
            if gap and index > 1 then
                lines[#lines + 1] = { text = "", kind = "gap" }
            end
            local group_index = group.source_index or index
            local text, prefix_bytes, label_bytes = heading(
                group.title, width, view.fraction(group), align_right, show_circle)
            lines[#lines + 1] = {
                text = text,
                kind = "heading",
                bold = true,
                group = group_index,
                prefix_bytes = prefix_bytes,
                first_byte = 1,
                last_byte = label_bytes,
                match = group.match,
            }

            for _, item in ipairs(group.items) do
                local prefix = markers[item.status]
                local offset = 1
                for _, part in ipairs(rex.text.wrap(item.text, task_width)) do
                    local first_byte, last_byte = item.text:find(part, offset, true)
                    local task_text = rex.text.truncate(prefix .. part, width)
                    lines[#lines + 1] = {
                        text = task_text,
                        kind = "task",
                        id = item.id,
                        bold = item.status == "active",
                        dim = quiet and item.status == "done",
                        shade = shade and item.status == "active",
                        group = group_index,
                        prefix_bytes = #prefix,
                        first_byte = first_byte,
                        last_byte = first_byte and first_byte + math.max(0, #task_text - #prefix) - 1,
                        match = item.match,
                    }
                    offset = last_byte and last_byte + 1 or offset
                    prefix = indent
                end
            end
        end
        return lines
    end

    local function draw_line(frame, row, line, current)
        local text = rex.text.truncate(line.text, frame.width)
        local style
        if line.match and line.match == current then
            style = line.bold and selected_bold or selected
        elseif line.shade then
            style = shaded
        elseif line.dim then
            style = dim
        elseif line.bold then
            style = bold
        end
        frame:print(1, row, style and style.normal(text) or text)
        if not line.match or not line.first_byte then
            return
        end

        local hits = line.match.hits
        local offset = line.prefix_bytes - line.first_byte + 1
        local last = math.min(line.last_byte, #text - offset)
        local underline = (style or plain).underline
        local first = line.first_byte
        while first <= last do
            if hits[first] then
                local stop = first + 1
                while stop <= last and hits[stop] do
                    stop = stop + 1
                end
                local col = 1 + rex.text.width(text:sub(1, first + offset - 1))
                if col <= frame.width then
                    frame:print(col, row, underline(text:sub(first + offset, stop + offset - 1)))
                end
                first = stop
            else
                first = first + 1
            end
        end
    end

    function view.draw(frame, lines, status, first, footer, current)
        if frame.width <= 0 or frame.height <= 0 then
            return
        end

        local row = 1
        local message = messages[status]
        if message then
            frame:print(1, row, rex.text.truncate(message, frame.width))
            row = row + 1
        end

        first = first or 1
        local count, overflow = view.visible(lines, first, view.capacity(frame.height, status, footer))
        for i = first, first + count - 1 do
            draw_line(frame, row, lines[i], current)
            row = row + 1
        end
        if overflow then
            frame:print(1, row, rex.text.truncate("...", frame.width))
        end
        if footer and (not message or frame.height >= 2) then
            frame:print(1, frame.height, rex.text.truncate(footer, frame.width))
        end
    end

    return view
end
