-- The boar, the Shroud Boar and the wolf bite foes on two legs too: a content script of the wilds pack (make_mod.py
-- "content_scripts"). The aurochs is made from the boar and has the boar's attacks.
--
-- The game drops an attack whose target is higher or lower than the attack's maxVerticalRange. Both bites of a boar have
-- 0.5 m; a Scavenger is aimed at by its pelvis, 0.5 to 1.1 m over a boar's feet (measured in the game), a Vukah too (0.76 m as
-- it stands), so a boar beside one picks a bite and drops it, again and again. An animal or a skeleton is aimed at by its
-- feet. A wolf's bites have 1.0 m: on a slope, or with the foe a step higher, it is the same. Foxes, hyenas, jackals and
-- snakes have the wolf's attacks.
--
-- Each bite stays as it is for a player as the target, and only for that; a copy with a limit of REACH_M is for every other
-- target. So a wild boar is to a player what it was. The game's own arsenals tell the two apart with the same constraint
-- (the Shroud Boar's cloud). Attacks are the server's: a joined player's game needs nothing.
--
-- The copies' GUIDs below are FIXED FOREVER.
if not loader.features.patch then return end

local REACH_M = 2.4
local PLAYER = "keen::enemy01::IsPlayerTargetConstrain"

local BITES = {  -- arsenal -> its bites: the game's attack -> our copy
	["3455f88c-a026-41f3-823e-c63c7a7112a4"] = { name = "wolf", bites = {
		["1768f0a1-e567-4e0e-9e33-39fd7ec68972"] = "29e7531b-00ba-4775-9e19-a60df72d7ca8",
		["30feadfa-7153-4db2-a996-aee4a766a236"] = "1a7db237-d6ac-4f93-a83b-e84a4e4862f1" } },
	["4446add4-219f-4cee-8ba4-9ea2e9a3db49"] = { name = "boar", bites = {
		["f92a77db-b8ee-459a-88aa-ba4fd5a98c83"] = "0fb09c9e-d79c-418d-96ff-7968621b3e52",
		["09ec3167-f34d-4352-939e-e44426a66f62"] = "c73412ac-fba6-40c4-9727-b3d951b7c0fa" } },
	["fbb47f73-efb0-4c4b-9072-b41c1d0314be"] = { name = "Shroud Boar", bites = {
		["eed7e80d-d04f-472d-a1d3-7033382192aa"] = "ce64ad9f-0c85-443c-bddb-de686fa7f950",
		["e5cab2b3-0d73-4e45-8b18-906a3f3b31a0"] = "6805edd8-e8b8-4eed-888c-1f04e957d7f7" } },
}

local function constraint(is_player) return { type = PLAYER, value = { negated = false, isPlayer = is_player } } end

-- The game's bite `source` of the list `attacks` for players only, a copy of it for everything else.
local function split(attacks, source, guid)
	table.insert(attacks, source)  -- EML inserts a copy
	local copy = attacks[#attacks]
	copy.guid = guid
	copy.description.maxVerticalRange = REACH_M
	table.insert(copy.selectionConstrain, constraint(false))
	table.insert(source.selectionConstrain, constraint(true))  -- last: until here the game's bite is as it was
end

local registry = game.assets.get_resources_by_type("keen::enemy::EnemyArsenalRegistryResource")[1]
if not registry then
	print("Beastmaster bites: the game has no arsenal registry (the game changed?): left as they are")
	return
end
for _, arsenal in ipairs(registry.data.arsenals) do
	local todo = BITES[tostring(arsenal.guid):lower()]
	if todo then
		local attacks, found, there = arsenal.attacks, {}, {}
		for i = 1, #attacks do
			local id = tostring(attacks[i].guid):lower()
			there[id] = true
			if todo.bites[id] then found[#found + 1] = { at = i, copy = todo.bites[id] } end
		end
		local done = 0
		for _, f in ipairs(found) do
			local limit = attacks[f.at].description.maxVerticalRange
			if not there[f.copy] and limit > 0 and limit < REACH_M then  -- 0: no limit
				local ok, err = pcall(split, attacks, attacks[f.at], f.copy)
				if ok then done = done + 1 else print("Beastmaster bites: " .. todo.name .. " failed: " .. tostring(err)) end
			end
		end
		print(string.format("Beastmaster bites: %s: %d bites reach %.1f m up on targets that are no players", todo.name, done, REACH_M))
	end
end
