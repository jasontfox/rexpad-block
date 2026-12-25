local feed = require("rexpad_feed")
local view = require("rexpad_view")

local function poll(self, token)
    local cache = self.cache
    if cache.token ~= token then
        return
    end

    cache.polls = cache.polls + 1
    local changed, status, groups = feed.refresh(cache.reader)
    if self.cache.token ~= token then
        return
    end

    if changed then
        cache.status = status
        cache.groups = groups
        cache.width = nil
        cache.lines = nil
        cache.changes = cache.changes + 1
        self:redraw()
    end

    if status ~= "invalid" and self.cache.token == token then
        rex.after(0.5, function()
            poll(self, token)
        end)
    end
end

rex.block_type {
    name = "local.rexpad.tasks",
    title = "Rexpad",
    options = { list = "string", state_home = "string" },
    create = function(self)
        local cache = self.cache
        cache.token = {}
        cache.reader = feed.bind(self.options)
        cache.status = nil
        cache.groups = {}
        cache.width = nil
        cache.lines = nil
        cache.polls = 0
        cache.changes = 0
        poll(self, cache.token)
    end,
    close = function(self)
        self.cache.token = nil
    end,
    draw = function(self, frame)
        if frame.width <= 0 or frame.height <= 0 then
            return
        end

        local cache = self.cache
        if cache.width ~= frame.width then
            cache.lines = view.layout(cache.groups, frame.width)
            cache.width = frame.width
        end
        view.draw(frame, cache.lines, cache.status)
    end,
    keys = {
        r = function(self)
            self:redraw()
        end,
    },
    methods = {
        info = function(self)
            local cache = self.cache
            return {
                list = self.options.list,
                state_home = self.options.state_home,
                status = cache.status,
                polls = cache.polls,
                changes = cache.changes,
            }
        end,
    },
}
