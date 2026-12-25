local view = {}

local markers = { pending = "[ ] ", active = "[~] ", done = "[x] " }
local messages = {
    invalid = "Invalid binding",
    waiting = "Waiting for list",
    empty = "Empty list",
    unavailable = "Unavailable",
}
local bold = rex.tui.style { bold = true }
local highlight = {
    rex.tui.style { underline = true },
    rex.tui.style { underline = true, bold = true },
    rex.tui.style { underline = true, reverse = true },
    rex.tui.style { underline = true, reverse = true, bold = true },
}
local selected = {
    rex.tui.style { reverse = true },
    rex.tui.style { reverse = true, bold = true },
}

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

    local task_width = math.max(1, width - 4)
    for index, group in ipairs(groups) do
        local progress = view.fraction(group)
        local heading = rounded(progress, 100) .. "%"
        if width >= 20 then
            local filled = rounded(progress, 5)
            heading = heading .. " [" .. string.rep("#", filled)
                .. string.rep("-", 5 - filled) .. "]"
        end
        local heading_prefix = heading .. " "
        local heading_text = rex.text.truncate(heading_prefix .. group.title, width)
        lines[#lines + 1] = {
            text = heading_text,
            kind = "heading",
            bold = true,
            group = group.source_index or index,
            prefix_bytes = #heading_prefix,
            first_byte = 1,
            last_byte = #heading_text - #heading_prefix,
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
                    group = group.source_index or index,
                    prefix_bytes = #prefix,
                    first_byte = first_byte,
                    last_byte = first_byte and first_byte + #text - #prefix - 1,
                    match = item.match,
                }
                offset = last_byte and last_byte + 1 or offset
                prefix = "    "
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
    local weight = line.bold and 2 or 1
    local active = line.match and line.match == current
    local style = active and selected[weight] or (line.bold and bold)
    frame:print(1, row, style and style(text) or text)
    if not line.match or not line.first_byte then
        return
    end
    local hits = line.match.hits
    local offset = line.prefix_bytes - line.first_byte + 1
    local last = #text - offset
    local underline = highlight[weight + (active and 2 or 0)]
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
