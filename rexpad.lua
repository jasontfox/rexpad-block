local feed = require("rexpad_feed")
local nav = require("rexpad_nav")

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
    options = { list = "string", state_home = "string", anchor = "string?" },
    create = function(self)
        local cache = self.cache
        cache.token = {}
        cache.reader = feed.bind(self.options)
        cache.status = nil
        cache.groups = {}
        cache.nav = nil
        cache.polls = 0
        cache.changes = 0
        poll(self, cache.token)
    end,
    close = function(self)
        self.cache.token = nil
    end,
    draw = nav.draw,
    key = function(self, ev)
        nav.input(self, "key", ev)
    end,
    on = {
        paste = function(self, ev)
            nav.input(self, "paste", ev)
        end,
        mouse = function(self, ev)
            nav.input(self, "mouse", ev)
        end,
    },
    methods = {
        info = function(self)
            local cache = self.cache
            return {
                list = self.options.list,
                state_home = self.options.state_home,
                anchor = self.options.anchor,
                status = cache.status,
                polls = cache.polls,
                changes = cache.changes,
            }
        end,
    },
}
