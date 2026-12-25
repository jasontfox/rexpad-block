local candidates = {
    "image", "bitmap", "texture", "canvas", "pixels", "buffer", "bytes",
    "png", "draw_image", "place_image", "kitty", "raw", "write", "blit",
    "clip", "region", "theme", "scale", "width", "height", "cell_width_px",
    "cell_height_px", "style", "field", "text_view", "tui",
}

local function raw_types(value)
    local result = {}
    if type(value) == "table" then
        for key in next, value do
            if type(key) == "string" then
                result[key] = type(rawget(value, key))
            end
        end
    end
    for _, key in ipairs(candidates) do
        result[key] = result[key] or "absent"
    end
    return result
end

local function inventory(value)
    local mt = getmetatable(value)
    local index
    if type(mt) == "table" then
        index = rawget(mt, "__index")
    end
    return {
        direct = raw_types(value),
        index = raw_types(index),
        index_type = index == nil and "hidden or missing" or type(index),
        dynamic = {},
    }
end

local function context(self)
    local result = {rex = inventory(rex), tui = inventory(rawget(rex, "tui"))}
    if self then
        result.self = inventory(self)
    end
    return result
end

-- The rex do script prepends a local config_probe flag.
if config_probe then
    return context()
end

local function dimension(frame, key)
    local ok, value = pcall(function() return frame[key] end)
    if ok and type(value) == "number" then
        return value
    end
    return "error"
end

rex.block_type {
    name = "local.rexpad.tasks",
    title = "Interface probe",
    options = {list = "string", state_home = "string", anchor = "string?"},
    create = function(self)
        self.cache.count = 0
        self.cache.create = context(self)
    end,
    draw = function(self, frame)
        local report = context(self)
        report.frame = inventory(frame)
        report.frame.dynamic.width = dimension(frame, "width")
        report.frame.dynamic.height = dimension(frame, "height")
        self.cache.draw = report

        local style = rex.tui.style {bold = true, fg = "#ffcc33"}
        frame:print(1, 1, style("PROBE-" .. self.cache.count))
    end,
    key = function(self, ev)
        local report = context(self)
        report.event = inventory(ev)
        self.cache.key = report
        if rawget(ev, "key") == "j" then
            self.cache.count = self.cache.count + 1
            self:redraw()
        end
    end,
    methods = {
        report = function(self)
            return {
                create = self.cache.create,
                draw = self.cache.draw,
                key = self.cache.key,
            }
        end,
    },
}
