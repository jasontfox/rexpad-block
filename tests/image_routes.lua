local names = {
    "image", "image_clipped", "draw_image", "bitmap",
    "texture", "canvas", "place_image", "pixels", "kitty",
}

local function inventory(value)
    local meta = getmetatable(value)
    local index = type(meta) == "table" and rawget(meta, "__index")
    local result = {}
    for _, name in ipairs(names) do
        local direct = type(value) == "table" and rawget(value, name)
        local inherited = type(index) == "table" and rawget(index, name)
        if direct ~= nil and type(value) == "table" then
            result[name] = {access = "direct", type = type(direct)}
        elseif inherited ~= nil and type(index) == "table" then
            result[name] = {access = "visible-index", type = type(inherited)}
        else
            result[name] = {access = "unavailable", type = "nil"}
        end
    end
    return result
end

rex.block_type {
    name = "local.rexpad.tasks",
    title = "Image routes probe",
    options = {list = "string", state_home = "string", anchor = "string?"},
    create = function(self)
        self.cache.printed = false
    end,
    draw = function(self, frame)
        local tui = rawget(rex, "tui")
        self.cache.report = {rex = inventory(rex), tui = inventory(tui), frame = inventory(frame)}
        frame:print(1, 1, "BEFORE")
        if not self.cache.printed then
            self.cache.printed = true
            -- Quiet 1 × 1 RGB upload, with no placement.
            frame:print(1, 2, "\27_Ga=t,f=24,s=1,v=1,i=23,q=2;/wAA\27\\")
        end
        frame:print(1, 3, "AFTER")
        frame:print(1, 5, rex.tui.style {fg = "#ffcc33", bold = true}("50% ◐"))
        frame:print(7, 5, "Check rendering")
        frame:print(1, 6, "○     Check rendering")
        frame:print(1, 7, "50% * Check rendering")
    end,
    methods = {
        report = function(self) return self.cache.report end,
    },
}
