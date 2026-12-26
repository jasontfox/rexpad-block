local view = {}

local markers = { pending = "○ ", active = "▶ ", done = "✓ " }
local character = "[%z\1-\127\194-\244][\128-\191]*"
local messages = {
    invalid = "Invalid binding",
    waiting = "Waiting for list",
    empty = "Empty list",
    unavailable = "Unavailable",
}
local function style_pair(options)
    local normal = rex.tui.style(options)
    options.underline = true
    return { normal = normal, underline = rex.tui.style(options) }
end

local plain = style_pair {}
local bold = style_pair { bold = true }
local filled = style_pair { bold = true, fg = "#f1f4f7", bg = "#234341" }
local task_styles = {
    pending = plain,
    active = style_pair { bold = true, fg = "#ffcc33", bg = "#204060" },
    done = style_pair { dim = true },
}
local selected = style_pair { reverse = true }
local selected_bold = style_pair { reverse = true, bold = true }

function view.fraction(group)
    if group.progress ~= nil then
        return group.progress
    end
    if #group.items == 0 then
        return 0
    end

    local credit = 0
    for _, item in ipairs(group.items) do
        if item.status == "done" then
            credit = credit + 1
        elseif item.status == "active" then
            credit = credit + 0.5
        end
    end
    return credit / #group.items
end

local function rounded(progress, scale)
    local whole = math.floor(progress * scale)
    if progress >= (whole + 0.5) / scale then
        return whole + 1
    end
    return whole
end

function view.layout(groups, width)
    local lines = {}
    if width <= 0 then
        return lines
    end

    local indent = "  "
    local task_width = math.max(1, width - #indent)
    for index, group in ipairs(groups) do
        if index > 1 then
            lines[#lines + 1] = { text = "", kind = "gap" }
        end

        local group_index = group.source_index or index
        local progress = view.fraction(group)
        local percent = rounded(progress, 100) .. "%"
        local title = ""
        local padding = ""
        if #percent <= width then
            title = rex.text.truncate(group.title, math.max(0, width - #percent - 1))
            padding = string.rep(" ", width - #percent - rex.text.width(title))
        else
            percent = percent:sub(1, width)
        end
        lines[#lines + 1] = {
            text = title .. padding .. percent,
            kind = "heading",
            bold = true,
            group = group_index,
            fill = rounded(progress, width),
            prefix_bytes = 0,
            first_byte = 1,
            last_byte = #title,
            match = group.match,
        }

        for _, item in ipairs(group.items) do
            local prefix = markers[item.status]
            local offset = 1
            for _, part in ipairs(rex.text.wrap(item.text, task_width)) do
                local first_byte, last_byte = item.text:find(part, offset, true)
                local text = rex.text.truncate(prefix .. part, width)
                lines[#lines + 1] = {
                    text = text,
                    kind = "task",
                    id = item.id,
                    bold = item.status == "active",
                    group = group_index,
                    style = task_styles[item.status],
                    prefix_bytes = #prefix,
                    first_byte = first_byte,
                    last_byte = first_byte and first_byte + math.max(0, #text - #prefix) - 1,
                    match = item.match,
                }
                offset = last_byte and last_byte + 1 or offset
                prefix = indent
            end
        end
    end
    return lines
end

function view.capacity(height, status, footer)
    return math.max(0, height - (messages[status] and 1 or 0) - (footer and 1 or 0))
end

function view.visible(lines, first, available)
    local count = math.min(#lines - first + 1, available)
    local overflow = #lines - first + 1 > available and available >= 2
    return count - (overflow and 1 or 0), overflow
end

local function draw_line(frame, row, line, current)
    local text = rex.text.truncate(line.text, frame.width)
    if text == "" then
        return
    end

    local is_selected = line.match and line.match == current
    local base = line.style or bold
    if is_selected then
        base = line.bold and selected_bold or selected
    end
    local fill = not is_selected and line.fill or 0
    local hits = line.first_byte and line.match and line.match.hits
    local offset = hits and line.first_byte - 1 - line.prefix_bytes
    if not hits and (fill == 0 or fill >= frame.width) then
        local style = fill == 0 and base or filled
        frame:print(1, row, style.normal(text))
        return
    end

    local column, run_column, run_byte = 1, 1, 1
    local run_style
    local cluster_byte, cluster_width, cluster = 1, 0, ""

    local function finish_cluster(stop)
        local style = column <= fill and filled or base
        local underline = false
        if hits then
            local first = math.max(line.first_byte, cluster_byte + offset)
            local last = math.min(line.last_byte, stop - 1 + offset)
            for source_byte = first, last do
                if hits[source_byte] then
                    underline = true
                    break
                end
            end
        end
        local cluster_style = underline and style.underline or style.normal
        if run_style ~= cluster_style then
            if run_style then
                frame:print(run_column, row, run_style(text:sub(run_byte, cluster_byte - 1)))
            end
            run_style, run_column, run_byte = cluster_style, column, cluster_byte
        end
        column = column + cluster_width
    end

    local byte = 1
    for glyph in text:gmatch(character) do
        local glyph_width = #glyph == 1 and 1 or rex.text.width(glyph)
        if cluster == "" and glyph_width == 0 then
            -- Rex drops leading zero-width marks because they have no base.
            cluster_byte, run_byte = byte + #glyph, byte + #glyph
        else
            local candidate = cluster .. glyph
            -- Truncation uses Rex's glyph boundaries, including joined emoji and combining marks.
            local separate = cluster_width > 0 and (#cluster == 1 and #glyph == 1
                or rex.text.truncate(candidate, cluster_width) == cluster)
            if separate then
                finish_cluster(byte)
                cluster_byte, cluster, cluster_width = byte, glyph, glyph_width
            else
                cluster = candidate
                cluster_width = byte == cluster_byte and glyph_width or rex.text.width(cluster)
            end
        end
        byte = byte + #glyph
    end
    if cluster == "" then
        return
    end
    finish_cluster(byte)
    frame:print(run_column, row, run_style(text:sub(run_byte)))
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
