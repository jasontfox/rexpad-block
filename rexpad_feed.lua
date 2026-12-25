local feed = {}
local max_bytes = 1048576
local statuses = {pending = true, active = true, done = true}

local function state_home()
    local root = os.getenv("XDG_STATE_HOME")
    if root and root ~= "" then
        return root
    end
    local home = rex.fs.home_dir()
    if type(home) == "string" and home ~= "" then
        return home .. "/.local/state"
    end
end

local function canonical_root(root)
    if type(root) ~= "string" or root:sub(1, 1) ~= "/" or root:sub(-1) == "/"
        or root:find("//", 1, true) or root:find("%z") then
        return false
    end
    for component in root:gmatch("[^/]+") do
        if component == "." or component == ".." then
            return false
        end
    end
    return true
end

function feed.bind(options)
    local key = options.list
    local root = options.state_home
    local reader = {groups = {}}
    if type(key) == "string" and #key <= 128 and key:match("^[A-Za-z0-9._%-]+$")
        and key ~= "." and key ~= ".." and key:sub(1, 1) ~= "-" and key:sub(-1) ~= "-"
        and canonical_root(root) and root == state_home() then
        reader.path = root .. "/rexpad/" .. key .. ".json"
    end
    return reader
end

local function read_snapshot(path, seen_good)
    local stat, err = rex.fs.stat(path)
    if not stat then
        if not seen_good and type(err) == "string" and err:match(": not found$") then
            return nil, "waiting"
        end
        return nil, "unavailable"
    end
    if stat.kind ~= "file" or type(stat.size) ~= "number" or stat.size > max_bytes
        or rex.fs.realpath(path) ~= path then
        return nil, "unavailable"
    end

    local file = io.open(path, "rb")
    if not file then
        return nil, "unavailable"
    end
    local ok, bytes = pcall(file.read, file, max_bytes + 1)
    local closed = file:close()
    if not closed or not ok or not bytes or #bytes == 0 or #bytes > max_bytes then
        return nil, "unavailable"
    end
    return bytes
end

local function positive_integer(value)
    return type(value) == "number" and value > 0 and value < math.huge
        and value == math.floor(value)
end

local function array_size(value, limit)
    if value == nil then
        return 0
    end
    if type(value) ~= "table" then
        return nil
    end

    local count, last = 0, 0
    for index in pairs(value) do
        if not positive_integer(index) or index > limit then
            return nil
        end
        count = count + 1
        last = math.max(last, index)
    end
    if last == count then
        return count
    end
end

local function clean_text(value)
    value = value:gsub("[%z\1-\31\127]", " ")
    return (value:gsub("\194[\128-\159]", " "))
end

local function decode_snapshot(bytes)
    local state = rex.json.decode(bytes)
    if type(state) ~= "table" or not positive_integer(state.next_id)
        or state.version ~= nil or state.schema_version ~= nil then
        return nil
    end
    local group_count = array_size(state.groups, 64)
    if not group_count then
        return nil
    end

    local groups, ids = {}, {}
    local remaining_items, remaining_bytes = 512, 65536
    for index = 1, group_count do
        local group = state.groups[index]
        if type(group) ~= "table" or type(group.title) ~= "string"
            or #group.title > 4096 or #group.title > remaining_bytes then
            return nil
        end
        local progress = group.progress
        if progress ~= nil and (type(progress) ~= "number" or not (progress >= 0 and progress <= 1)) then
            return nil
        end
        local item_count = array_size(group.items, remaining_items)
        if not item_count then
            return nil
        end
        remaining_items = remaining_items - item_count
        remaining_bytes = remaining_bytes - #group.title

        local items = {}
        for item_index = 1, item_count do
            local item = group.items[item_index]
            if type(item) ~= "table" or not positive_integer(item.id) or ids[item.id]
                or not statuses[item.status] or type(item.text) ~= "string"
                or #item.text > 4096 or #item.text > remaining_bytes then
                return nil
            end
            ids[item.id] = true
            remaining_bytes = remaining_bytes - #item.text
            items[item_index] = {id = item.id, text = clean_text(item.text), status = item.status}
        end
        groups[index] = {title = clean_text(group.title), progress = progress, items = items}
    end
    return groups
end

local function publish(reader, status, groups)
    local changed = reader.status ~= status or groups ~= nil
    reader.status = status
    reader.groups = groups or reader.groups
    return changed, status, reader.groups
end

function feed.refresh(reader)
    if not reader.path then
        return publish(reader, "invalid")
    end

    local ok, bytes, status = pcall(read_snapshot, reader.path, reader.seen_good)
    if not ok or not bytes then
        reader.bytes = nil
        return publish(reader, status or "unavailable")
    end
    if bytes == reader.bytes then
        return false, reader.status, reader.groups
    end

    reader.bytes = bytes
    local decoded, groups = pcall(decode_snapshot, bytes)
    if not decoded or not groups then
        return publish(reader, "unavailable")
    end

    reader.seen_good = true
    return publish(reader, #groups > 0 and "ready" or "empty", groups)
end

return feed
