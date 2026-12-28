-- The journal: every kind of beast a player has had once, each coat a kind of its own; pack beasts are not in it. It
-- keeps a kind when the beast is gone. Kept with the world in the roster's u lines ("u <account> <kind,...>"); a beast
-- of a save without one counts when the save is read (roster.lua).
local species = require("species")
local breeding = require("breeding")
local lower = require("text").lower

local M = {}

-- The kinds by family, in the order of species.lua's list: { {id, name, kinds = {species, ...}}, ... }, and their number.
local families, total
local function all()
	if families then return families, total end
	local by = {}
	families, total = {}, 0
	for _, sp in ipairs(species.list) do
		if not sp.carrier then
			local id = breeding.family(sp.id)
			if not by[id] then
				by[id] = { id = id, name = (species.by_id(id) or sp).name, kinds = {} }
				families[#families + 1] = by[id]
			end
			local kinds = by[id].kinds
			kinds[#kinds + 1] = sp
			total = total + 1
		end
	end
	return families, total
end

local function had_of(f, had, say)
	local names = {}
	for _, sp in ipairs(f.kinds) do
		if had[sp.id] then names[#names + 1] = species.name(sp, say) end
	end
	return names
end

local function count(had)
	local n = 0
	for _, f in ipairs((all())) do n = n + #had_of(f, had) end
	return n, total
end

M.families, M.count = all, count  -- for the milestones (milestones.lua)

-- `text`, and when `new`: " New in your journal: 7 of 50 kinds.", as a sentence of its own; the first kind also says where
-- the journal is. `say`, here and below: words.lua's, of the player who reads it.
function M.news(say, text, had, new)
	if not new then return text end
	local n, of = count(had)
	return text .. (text:find("%.$") and " " or ". ") .. (n == 1
		and say("New in your journal: {n} of {all} kinds (/beastmaster journal).", { n = n, all = of })
		or say("New in your journal: {n} of {all} kinds.", { n = n, all = of }))
end

-- The whole journal of a player who has had `had` (kind -> true); `more`: lines under its first (the chat shows ten).
function M.text(say, had, more)
	local n, of = count(had)
	local lines = { say("Your journal: {n} of {all} kinds. /beastmaster journal <kind> shows its coats.", { n = n, all = of }), more }
	local missing = {}
	for _, f in ipairs((all())) do
		local names = had_of(f, had, say)
		if #names > 0 then
			lines[#lines + 1] = string.format("%s %d/%d: %s", say.known(f.name), #names, #f.kinds, table.concat(names, ", "))
		else
			missing[#missing + 1] = say.known(f.name)
		end
	end
	if #missing > 0 then lines[#lines + 1] = say("Not yet: {kinds}", { kinds = table.concat(missing, ", ") }) end
	return table.concat(lines, "\n")
end

-- "[ ] Dark lynx: rarely in place of sabretooths. Bait: Cat Bait.": kind `k` of a family; how it is met only with `where`
-- (where.lua's text of a kind), for one not had yet. A legend says only that it is one.
local function coat(say, k, had, where)
	local kind = species.name(k, say)
	return (had[k.id] and "[x] " or "[ ] ") .. (k.bred and say("{kind} (only born at a Breeding Den)", { kind = kind })
		or k.legend and say("{kind} (legendary)", { kind = kind })
		or where and not had[k.id] and kind .. ": " .. where(k) or kind)
end

local function coats(say, f, had, where)
	local lines = {}
	for i, k in ipairs(f.kinds) do lines[i] = coat(say, k, had, where) end
	return table.concat(lines, "\n")
end

local function share(f, had) return string.format("%d/%d", #had_of(f, had), #f.kinds) end

local function head(say, f, had) return say.known(f.name) .. " " .. share(f, had) end

-- The family with `id`, or nil.
function M.family(id)
	for _, f in ipairs((all())) do
		if f.id == id then return f end
	end
	return nil
end

-- In the Beasts window the journal is a list of the families; the row "journal.<family>" opens the page of one (`open`:
-- its id), where every kind has a line of its own that says how it is met (`where`: as above), and under it, when `mark` gives
-- one, the button "want.<kind>" (`mark`(kind): its text, or nil).
M.KEY, M.WANT = "journal.", "want."

function M.rows(say, had, open, where, mark)
	local f = open and M.family(open)
	if f then
		local rows = { { button = M.KEY .. "back", text = say("Back") }, { heading = head(say, f, had) } }
		for _, k in ipairs(f.kinds) do
			rows[#rows + 1] = { text = coat(say, k, had, where) }
			local text = mark and mark(k)
			if text then rows[#rows + 1] = { button = M.WANT .. k.id, text = text } end
		end
		return rows
	end
	local n, of = count(had)
	local rows = { { heading = say("Journal: {n} of {all} kinds", { n = n, all = of }) },
		{ text = say("Choose a family to see where its kinds are met."), dim = true } }
	for _, x in ipairs((all())) do
		local names = had_of(x, had, say)
		rows[#rows + 1] = { row = M.KEY .. x.id, text = head(say, x, had) .. (#names > 0 and ": " .. table.concat(names, ", ") or ""),
			tooltip = coats(say, x, had) }
	end
	return rows
end

-- The same for the window in the game's look ({k, v, tip, head}; `key`: clicked, it sends it).
function M.lines(say, had, open, where, mark)
	local f, lines = open and M.family(open), {}
	if f then
		lines[1] = { k = say("Back"), key = M.KEY .. "back" }
		lines[2] = { k = say.known(f.name), v = share(f, had), head = true }
		for _, k in ipairs(f.kinds) do
			lines[#lines + 1] = { k = coat(say, k, had, where) }
			local text = mark and mark(k)
			if text then lines[#lines + 1] = { k = text, key = M.WANT .. k.id } end
		end
		return lines
	end
	lines[1] = { k = say("Choose a family to see where its kinds are met.") }
	for _, x in ipairs((all())) do
		lines[#lines + 1] = { k = say.known(x.name), v = share(x, had), key = M.KEY .. x.id, tip = coats(say, x, had) }
	end
	return lines
end

-- "7 of 50 kinds".
function M.short(say, had)
	local n, of = count(had)
	return say("{n} of {all} kinds", { n = n, all = of })
end

-- The kind called `word` (its name or id, any case) and its family, or nil.
function M.find(say, word)
	local w = lower(word)
	for _, f in ipairs((all())) do
		for _, sp in ipairs(f.kinds) do
			if sp.id == w or sp.name:lower() == w or lower(species.name(sp, say)) == w then return sp, f end
		end
	end
	return nil
end

-- Whether `sp` is a kind of the journal (a pack beast is not).
function M.has(sp)
	for _, f in ipairs((all())) do
		for _, k in ipairs(f.kinds) do
			if k.id == sp.id then return true end
		end
	end
	return false
end

-- The page of the family that a kind called `word` belongs to.
function M.page(say, had, word, where)
	local sp, f = M.find(say, word)
	if sp then return head(say, f, had) .. "\n" .. coats(say, f, had, where) end
	return say("No kind of beast is called {word}.", { word = word })
end

return M
