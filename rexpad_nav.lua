local view = require("rexpad_view")
local nav = {}

local character = "[%z\1-\127\194-\244][\128-\191]*"
local movement = { j = 1, down = 1, k = -1, up = -1 }
local paging = { space = 1, [" "] = 1, pagedown = 1, b = -1, pageup = -1 }

local function terms(query)
    local result = {}
    for term in query:gmatch("%S+") do
        local lower = term:lower()
        local sensitive = term ~= lower
        local needle = {}
        for char in term:gmatch(character) do
            needle[#needle + 1] = sensitive and char or char:lower()
        end
        result[#result + 1] = { needle = needle, sensitive = sensitive }
    end
    return result
end

local function match(text, needles)
    local chars, folded, offsets = {}, {}, { 1 }
    for char in text:gmatch(character) do
        local i = #chars + 1
        chars[i], folded[i] = char, char:lower()
        offsets[i + 1] = offsets[i] + #char
    end
    local hits = {}
    for _, term in ipairs(needles) do
        local haystack = term.sensitive and chars or folded
        local i = 1
        for _, wanted in ipairs(term.needle) do
            while haystack[i] and haystack[i] ~= wanted do
                i = i + 1
            end
            if not haystack[i] then
                return
            end
            for byte = offsets[i], offsets[i + 1] - 1 do
                hits[byte] = true
            end
            i = i + 1
        end
    end
    return hits
end

local function filter(groups, needles)
    local filtered, results, occurrences = {}, {}, {}
    local function source(text, key, group, id)
        local hits = match(text, needles)
        if hits then
            local result = { key = key, group = group, id = id, hits = hits }
            results[#results + 1] = result
            return result
        end
    end
    for index, group in ipairs(groups) do
        local occurrence = (occurrences[group.title] or 0) + 1
        occurrences[group.title] = occurrence
        local heading = source(group.title, "heading:" .. occurrence .. ":" .. group.title, index)
        local items = {}
        for _, item in ipairs(group.items) do
            local found = source(item.text, "task:" .. item.id, index, item.id)
            if found then
                items[#items + 1] = {
                    text = item.text, id = item.id, status = item.status, match = found,
                }
            end
        end
        if heading or #items > 0 then
            filtered[#filtered + 1] = {
                title = group.title, progress = view.fraction(group), source_index = index,
                items = items, match = heading,
            }
        end
    end
    return filtered, results
end

local function clamp(first, lines, capacity)
    return math.max(1, math.min(first, #lines - math.max(1, capacity) + 1))
end

local function reveal(state, line)
    if line then
        local visible = view.visible(state.lines, state.first, state.capacity)
        if line < state.first or line >= state.first + visible then
            state.first = clamp(line, state.lines, state.capacity)
        end
    end
end

local function sync(self, frame)
    local cache = self.cache
    local state = cache.nav
    if not state then
        state = { first = 1, follow = true, width = 80, height = 24 }
        cache.nav = state
    end
    if frame and (state.width ~= frame.width or state.height ~= frame.height) then
        state.width, state.height = frame.width, frame.height
        state.reveal = true
    end

    local groups = cache.groups
    if state.groups ~= groups or state.full_width ~= state.width then
        local active
        for _, group in ipairs(groups) do
            for _, item in ipairs(group.items) do
                if item.status == "active" then
                    active = item.id
                    break
                end
            end
            if active then
                break
            end
        end
        if active ~= state.active then
            state.follow = true
            state.active = active
        end
        state.groups, state.full_width = groups, state.width
        state.full = view.layout(groups, state.width)
        state.active_line = nil
        if active then
            for i, line in ipairs(state.full) do
                if line.id == active then
                    state.active_line = i
                    break
                end
            end
        end
    end

    state.capacity = view.capacity(state.height, cache.status, state.query ~= nil)
    if state.query ~= nil then
        local search = state.search
        if not search or search.groups ~= groups or search.width ~= state.width
            or search.query ~= state.query then
            local current = search and search.query == state.query and search.results[state.index]
            local needles = terms(state.query)
            local lines, results = state.full, {}
            if #needles > 0 then
                local filtered
                filtered, results = filter(groups, needles)
                lines = view.layout(filtered, state.width)
                for i, line in ipairs(lines) do
                    if line.match and not line.match.line then
                        line.match.line = i
                    end
                end
            end
            state.index = math.max(1, math.min(state.index, #results))
            if current then
                for i, result in ipairs(results) do
                    if result.key == current.key then
                        state.index = i
                        break
                    end
                end
            end
            state.search = {
                groups = groups, width = state.width, query = state.query,
                lines = lines, results = results, blank = #needles == 0,
            }
            state.reveal = true
        end
        state.lines = state.search.lines
    else
        state.lines = state.full
    end
    state.first = clamp(state.first, state.lines, state.capacity)
    if not state.query and state.follow then
        reveal(state, state.active_line)
    end
    if state.query and state.reveal then
        local current = state.search.results[state.index]
        reveal(state, current and current.line)
        state.reveal = false
    end
    return state
end

function nav.draw(self, frame)
    if frame.width <= 0 or frame.height <= 0 then
        return
    end
    local state = sync(self, frame)

    local footer, current
    if state.query ~= nil then
        local search = state.search
        current = search.results[state.index]
        if search.blank then
            footer = "0/0"
        elseif current then
            footer = state.index .. "/" .. #search.results
        else
            footer = "No matches"
        end
        if state.limit then
            footer = "Limit " .. footer
        end
        if state.query ~= "" then
            footer = footer .. " " .. state.query
        end
    end
    view.draw(frame, state.lines, self.cache.status, state.first, footer, current)
end

local function exit_search(self, state, escape)
    local current = state.search.results[state.index]
    state.first = state.before_search
    state.query, state.search, state.editing, state.limit, state.replace = nil, nil, nil, nil, nil
    if escape or current then
        state.follow = false
    end
    sync(self)
    if current then
        for i, line in ipairs(state.lines) do
            if line.group == current.group and line.id == current.id then
                reveal(state, i)
                break
            end
        end
    end
end

local function cycle(state, delta)
    local count = #state.search.results
    if count > 0 then
        state.index = (state.index + delta - 1) % count + 1
        reveal(state, state.search.results[state.index].line)
    end
end

local function edit(state, query)
    if #query > 256 or #terms(query) > 16 then
        state.limit = true
        return
    end
    if query ~= state.query then
        state.index = 1
    end
    state.query, state.replace, state.limit = query, false, false
end

local function insert(state, text)
    if text and text ~= "" then
        local prior = state.replace and "" or state.query
        edit(state, prior .. text)
    end
end

local function paste(text)
    return (text:gsub("\r\n", " "):gsub("[\r\n\t]", " ")
        :gsub("[%z\1-\31\127]", ""):gsub("\194[\128-\159]", ""))
end

local function scroll(state, first)
    state.first = clamp(first, state.lines, state.capacity)
    state.follow = false
end

function nav.input(self, kind, ev)
    local state = sync(self)
    local key = ev.key
    if kind == "mouse" and ev.kind == "wheel" and ev.dy and ev.dy ~= 0 then
        scroll(state, state.first + ev.dy)
    elseif kind == "paste" and state.editing then
        insert(state, paste(ev.text or ""))
    elseif kind ~= "key" then
        return
    elseif state.editing then
        if ev.text and paste(ev.text) == ev.text and ev.text ~= "" then
            insert(state, ev.text)
        elseif key == "backspace" then
            edit(state, state.replace and "" or (state.query:gsub(character .. "$", "")))
        elseif key == "ctrl+u" then
            edit(state, "")
        elseif key == "ctrl+n" or key == "down" then
            cycle(state, 1)
        elseif key == "ctrl+p" or key == "up" then
            cycle(state, -1)
        elseif key == "esc" then
            exit_search(self, state, true)
        elseif key == "enter" then
            if state.search.blank then
                exit_search(self, state)
            else
                state.editing, state.replace = false, false
            end
        else
            return
        end
    elseif key == "/" or key == "ctrl+f" then
        if state.query == nil then
            state.before_search, state.query, state.index = state.first, "", 1
        else
            state.replace = true
        end
        state.editing = true
    elseif key == "esc" and state.query then
        exit_search(self, state, true)
    elseif (key == "n" or key == "N") and state.query then
        cycle(state, key == "n" and 1 or -1)
    elseif movement[key] then
        scroll(state, state.first + movement[key])
    elseif paging[key] then
        local count = view.visible(state.lines, state.first, state.capacity)
        scroll(state, state.first + paging[key] * math.max(1, count))
    elseif key == "g" or key == "home" then
        scroll(state, 1)
    elseif key == "G" or key == "end" then
        scroll(state, #state.lines)
    elseif key == "f" then
        state.follow = true
    elseif key == "q" then
        self:close()
        return
    elseif key ~= "r" then
        return
    end
    self:redraw()
end

return nav
