local view = {}

local markers = { pending = "[ ] ", active = "[~] ", done = "[x] " }
local messages = {
    invalid = "Invalid binding",
    waiting = "Waiting for list",
    empty = "Empty list",
    unavailable = "Unavailable",
}
local bold = rex.tui.style { bold = true }

local function fraction(group)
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
    for _, group in ipairs(groups) do
        local progress = fraction(group)
        local heading = rounded(progress, 100) .. "%"
        if width >= 20 then
            local filled = rounded(progress, 5)
            heading = heading .. " [" .. string.rep("#", filled)
                .. string.rep("-", 5 - filled) .. "]"
        end
        lines[#lines + 1] = {
            text = rex.text.truncate(heading .. " " .. group.title, width),
            kind = "heading",
            bold = true,
        }

        for _, item in ipairs(group.items) do
            local prefix = markers[item.status]
            for _, part in ipairs(rex.text.wrap(item.text, task_width)) do
                lines[#lines + 1] = {
                    text = rex.text.truncate(prefix .. part, width),
                    kind = "task",
                    id = item.id,
                    bold = item.status == "active",
                }
                prefix = "    "
            end
        end
    end
    return lines
end

function view.draw(frame, lines, status)
    if frame.width <= 0 or frame.height <= 0 then
        return
    end

    local row = 1
    local message = messages[status]
    if message then
        frame:print(1, row, rex.text.truncate(message, frame.width))
        row = row + 1
    end

    local available = frame.height - row + 1
    local overflow = #lines > available and available >= 2
    local count = math.min(#lines, available)
    if overflow then
        count = count - 1
    end

    for i = 1, count do
        local line = lines[i]
        local text = rex.text.truncate(line.text, frame.width)
        frame:print(1, row, line.bold and bold(text) or text)
        row = row + 1
    end
    if overflow then
        frame:print(1, row, rex.text.truncate("...", frame.width))
    end
end

return view
