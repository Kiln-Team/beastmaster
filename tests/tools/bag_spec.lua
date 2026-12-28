-- Unit tests for mods/beastmaster/bag.lua (the pack beast's bag), run by test_bag.py with a Lua 5.4 interpreter:
-- lua bag_spec.lua <path of bag.lua>. Stand-ins for EMF's Lua (emf.health, emf.offer, ...) and a server world.
local path = assert(arg[1], "usage: lua bag_spec.lua <bag.lua>")
package.path = path:match("^(.*[/\\])") .. "?.lua;" .. package.path  -- what bag.lua requires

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

-- the world: one pack beast (entity 50) of account "a" beside its owner (player 1), its inventory set up
local function rig()
	local r = { health = {}, offers = {}, now = 0 }
	r.world = {
		get = function(_, comp, id)
			if comp == "InventorySetup" and id == 50 then return { isInitialized = true, linksEntities = {} } end
			if comp == "PlayerState" and id == 1 then return {} end
			return nil
		end,
		position = function(_, id) return 0, 0, (id == 1) and 0 or 3 end,
		entities = function() return { 1, 50 } end,
		account = function(_, id) return id == 1 and "a" or nil end,
	}
	emf = {
		health = function(_, id) return r.health[id] end,
		offer = function(_, id) r.offers[#r.offers + 1] = id return true end,
		offered = function() return true end,
		offer_remove = function() end,
		put = function() end,
		give = function() end,
		log = function() end,
	}
	local bag = dofile(path)
	r.bag = bag.new({
		now = function() return r.now end,
		tell = function() end,
		save = function() end,
		owns = function(id, account) return id == 50 and account == "a" end,
	})
	r.step = function(seconds)
		for _ = 1, (seconds or 1) * 4 do
			r.now = r.now + 0.25
			r.bag:step(r.world)
		end
	end
	return r
end

test("a new pack beast that reads health 0 for its first moments is kept, and its bag offered (seen live)", function()
	local r = rig()
	r.bag:spawned(r.world, "a", 50, 1)
	r.health[50] = 0  -- the game has not filled its health in yet
	r.step(1)
	eq(r.bag.live[50] ~= nil, true, "still watched")
	r.health[50] = 252
	r.step(2)
	eq(#r.offers >= 1, true, "offered")
	eq(r.offers[1], 50, "offered on the pack beast")
end)

test("health 0 after it was alive is a fall: the bag lets it go", function()
	local r = rig()
	r.bag:spawned(r.world, "a", 50, 1)
	r.health[50] = 252
	r.step(1)
	eq(r.bag.live[50] ~= nil, true, "watched while alive")
	r.health[50] = 0
	r.step(1)
	eq(r.bag.live[50], nil, "let go after the fall")
end)

test("an id that is no longer the account's pack beast is let go at once", function()
	local r = rig()
	r.bag:spawned(r.world, "b", 50, 1)  -- owns() says 50 is account a's
	r.health[50] = 252
	r.step(1)
	eq(r.bag.live[50], nil, "let go")
end)

-- As rig(), with inventories: `kept` is what the save holds for "a"; beast 50's bag is inventories 60 and 61, whose slots
-- are r.inv[60], r.inv[61]. Each put waits in r.puts until r.answer(added) answers the oldest; `r.refuse`: the core
-- takes no request; `r.no_drop`: nothing can be dropped.
local function stocked(kept)
	local r = rig()
	r.puts, r.gives, r.saves = {}, {}, 0
	r.inv = { [60] = {}, [61] = {} }
	local get = r.world.get
	r.world.get = function(w, comp, id)
		if comp == "InventorySetup" and id == 50 then return { isInitialized = true, linksEntities = { 60, 61, 0 } } end
		if comp == "Inventory" then return r.inv[id] and { slots = r.inv[id] } end
		return get(w, comp, id)
	end
	emf.put = function(_, entity, item, count, fn)
		if r.refuse then return false end
		r.puts[#r.puts + 1] = { entity = entity, item = item, count = count, fn = fn }
		return true
	end
	emf.give = function(_, _, item, count)
		if r.no_drop then return 0 end
		r.gives[item] = (r.gives[item] or 0) + count
		return 9
	end
	r.answer = function(added)
		local p = assert(table.remove(r.puts, 1), "no put waits")
		p.fn(r.world, added)
		return p
	end
	r.health[50] = 252
	r.bag:load(kept)
	return r
end
local function slot(item, count) return { id = item, data = { count = count, pide = 0 } } end

test("a pack beast let go while the game takes no requests: its things drop at its owner's feet, gear stays kept", function()
	local r = stocked("c 0xaa 7 5 0 0\nc 0xaa 8 1 12 3")
	r.refuse = true
	r.bag:release(r.world, "0xaa", 1)
	eq(r.gives[7], 5, "wood")
	eq(r.bag:serialize(), "c 0xaa 8 1 12 3", "gear")
end)

test("what can neither go into the owner's bag nor drop stays kept for the next pack beast", function()
	local r = stocked("c 0xaa 7 5 0 0")
	r.no_drop = true
	r.bag:release(r.world, "0xaa", 1)
	r.answer(2)
	eq(r.bag:serialize(), "c 0xaa 7 3 0 0", "the rest")
end)

test("an inventory of the bag that is gone while the pack beast is still there does not empty what is kept", function()
	local r = stocked("")
	r.bag:spawned(r.world, "a", 50, 1)
	r.inv[60], r.inv[61] = { slot(7, 5) }, { slot(9, 2) }
	r.step(1)
	eq(r.bag:serialize(), "c a 7 5 0 0\nc a 9 2 0 0", "kept")
	r.inv[61] = nil
	r.step(1)
	eq(r.bag:serialize(), "c a 7 5 0 0\nc a 9 2 0 0", "one is gone")
	r.inv[60] = nil
	r.bag:gone(r.world, 50)
	eq(r.bag:serialize(), "c a 7 5 0 0\nc a 9 2 0 0", "both are gone")
end)

test("what the new pack beast had no room for is given once, also when it leaves before all is answered", function()
	local r = stocked("")
	r.bag.stacks.a = { { item = 7, count = 5, level = 0, rarity = 0 }, { item = 9, count = 2, level = 0, rarity = 0 } }
	r.bag:spawned(r.world, "a", 50, 1)
	r.step(1)
	r.answer(3)
	eq(r.gives[7], 2, "given")
	r.bag:gone(r.world, 50)
	r.answer(2)
	eq(r.bag:serialize(), "c a 7 3 0 0\nc a 9 2 0 0", "kept")
end)

test("a refused request to put things back is made again, and the bag opens then", function()
	local r = stocked("")
	r.bag.stacks.a = { { item = 7, count = 5, level = 0, rarity = 0 } }
	r.refuse = true
	r.bag:spawned(r.world, "a", 50, 1)
	r.step(1)
	eq(#r.offers, 0, "not offered yet")
	r.refuse = false
	r.step(1)
	eq(#r.puts, 1, "asked again, once")
	r.inv[60] = { slot(7, 5) }
	r.answer(5)
	r.step(1)
	eq(#r.offers > 0, true, "offered")
	eq(r.bag:serialize(), "c a 7 5 0 0", "kept")
end)

if failures > 0 then
	io.stderr:write(string.format("%d of %d failed\n", failures, ran))
	os.exit(1)
end
print(string.format("%d passed", ran))
