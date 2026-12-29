-- Unit tests for tools/models/packs/beastmaster_bites.lua, run by test_beast_bites.py with a Lua 5.4 interpreter:
-- lua beast_bites_spec.lua <path of the script>. A stand-in for EML's game data: a value put into a list is copied.
local script = assert(arg[1], "usage: lua beast_bites_spec.lua <beastmaster_bites.lua>")

local CAT = "40a7a246-1c1c-4361-8ec6-7e87e981c562"
local BOAR, SHROUD, WOLF = "4446add4-219f-4cee-8ba4-9ea2e9a3db49", "fbb47f73-efb0-4c4b-9072-b41c1d0314be", "3455f88c-a026-41f3-823e-c63c7a7112a4"
local PLAYER = "keen::enemy01::IsPlayerTargetConstrain"
local BITE, CHARGE = "f92a77db-b8ee-459a-88aa-ba4fd5a98c83", "09ec3167-f34d-4352-939e-e44426a66f62"

local failures, ran = 0, 0
local function test(name, fn)
	ran = ran + 1
	local ok, err = pcall(fn)
	if not ok then
		failures = failures + 1
		io.stderr:write("FAIL ", name, ": ", tostring(err), "\n")
	end
end
local function eq(a, b, what)
	if a ~= b then error(string.format("%s: %s ~= %s", what, tostring(a), tostring(b)), 2) end
end

local function deepcopy(v)
	if type(v) ~= "table" then return v end
	local t = setmetatable({}, getmetatable(v))
	for k, x in next, v do rawset(t, k, deepcopy(x)) end
	return t
end
local function list(t) return setmetatable(t, { __newindex = function(s, k, v) rawset(s, k, deepcopy(v)) end }) end
local function attack(guid, limit, more)
	return { guid = guid, description = { maxRange = 2, maxVerticalRange = limit }, selectionConstrain = list{ { type = "distance", value = {} }, more } }
end

local function data()
	return {
		{ guid = WOLF, attacks = list{ attack("1768f0a1-e567-4e0e-9e33-39fd7ec68972", 1), attack("30feadfa-7153-4db2-a996-aee4a766a236", 1) } },
		{ guid = BOAR, attacks = list{ attack(BITE, 0.5), attack(CHARGE, 0.5) } },
		{ guid = SHROUD, attacks = list{ attack("9433ef87-0000-4000-8000-000000000000", 0, { type = PLAYER, value = { isPlayer = true } }),
			attack("eed7e80d-d04f-472d-a1d3-7033382192aa", 0.5), attack("e5cab2b3-0d73-4e45-8b18-906a3f3b31a0", 0.5) } },
		{ guid = CAT, attacks = list{ attack("cat-1", 1), attack("cat-2", 1) } },
	}
end

-- runs the script over `arsenals` (nil: a game without the registry); returns what it printed
local function run(arsenals, patch)
	local said = {}
	local env = setmetatable({
		loader = { features = { patch = patch ~= false } },
		print = function(s) said[#said + 1] = s end,
		game = { assets = { get_resources_by_type = function(typ)
			eq(typ, "keen::enemy::EnemyArsenalRegistryResource", "the type asked for")
			return arsenals and { { data = { arsenals = arsenals } } } or {}
		end } },
	}, { __index = _G })
	assert(loadfile(script, "t", env))()
	return table.concat(said, "\n")
end

-- what an attack says of a target: nil (no constraint), "player" or "other"
local function meant_for(a)
	local r
	for _, c in ipairs(a.selectionConstrain) do
		if c.type == PLAYER then
			eq(r, nil, "one constraint on the target")
			eq(c.value.negated or false, false, "not negated")
			r = c.value.isPlayer and "player" or "other"
		end
	end
	return r
end

test("a boar's bites are as they were for a player, a copy of each reaches 2.4 m up on others", function()
	local a = data()
	run(a)
	local bites = a[2].attacks
	eq(#bites, 4, "attacks")
	for i = 1, 2 do
		eq(meant_for(bites[i]), "player", "the game's")
		eq(bites[i].description.maxVerticalRange, 0.5, "the game's limit")
		eq(meant_for(bites[i + 2]), "other", "the copy")
		eq(bites[i + 2].description.maxVerticalRange, 2.4, "the copy's limit")
		eq(bites[i + 2].description.maxRange, 2, "the copy's range")
		eq(bites[i + 2].selectionConstrain[1].type, "distance", "the copy keeps the game's constraints")
	end
	eq(bites[1].guid, BITE, "the game's GUID")
end)

test("the Shroud Boar's two bites, not its attack without a limit", function()
	local a = data()
	run(a)
	local at = a[3].attacks
	eq(#at, 5, "attacks")
	eq(#at[1].selectionConstrain, 2, "the first is left alone")
	eq(at[1].description.maxVerticalRange, 0, "without a limit")
	eq(meant_for(at[4]) .. meant_for(at[5]), "otherother", "the copies")
end)

test("every copy has a GUID of its own, the same at every start", function()
	local a, b, seen = data(), data(), {}
	run(a) run(b)
	for i, ars in ipairs(a) do
		for k, at in ipairs(ars.attacks) do
			eq(seen[at.guid], nil, "twice")
			seen[at.guid] = true
			eq(b[i].attacks[k].guid, at.guid, "fixed")
		end
	end
end)

test("other arsenals stay", function()
	local a = data()
	run(a)
	eq(#a[4].attacks, 2, "attacks")
	eq(meant_for(a[4].attacks[1]), nil, "the sabretooth's bite")
end)

test("a wolf's bites reach 2.4 m up on others, 1.0 m on a player as before", function()
	local a = data()
	run(a)
	local bites = a[1].attacks
	eq(#bites, 4, "attacks")
	for i = 1, 2 do
		eq(meant_for(bites[i]) .. meant_for(bites[i + 2]), "playerother", "whom for")
		eq(bites[i].description.maxVerticalRange, 1, "the game's limit")
		eq(bites[i + 2].description.maxVerticalRange, 2.4, "the copy's limit")
	end
end)

test("a second run and a bite the game gave more reach change nothing", function()
	local a = data()
	a[2].attacks[2].description.maxVerticalRange = 3
	run(a) run(a)
	eq(#a[2].attacks, 3, "attacks")
	eq(meant_for(a[2].attacks[2]), nil, "the one with more reach")
	eq(meant_for(a[2].attacks[1]), "player", "the other, once")
end)

test("a game without the registry, an attack that is gone, a loader that cannot patch", function()
	run(nil)
	local a = data()
	table.remove(a[2].attacks, 1)
	run(a)
	eq(#a[2].attacks, 2, "one bite left")
	a = data()
	run(a, false)
	eq(#a[2].attacks, 2, "not patched")
end)

print(string.format("%d tests, %d failures", ran, failures))
os.exit(failures == 0 and 0 or 1)
