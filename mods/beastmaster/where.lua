-- Where a kind of beast is met in the wild, for the journal: read from the kinds themselves (species.lua, and the pools
-- of species_wilds.lua turned round), from the world's settings and from what this game has.
-- M.new(env) where env has: setting(key), bait(sp) (the item it is fed, or nil), pack() (the wilds pack is there),
-- brought(sp) (the game has this pack beast that comes by itself: wild.lua), dedicated() (no one plays on this game, so
-- it cannot tell the kinds with `needs_model` apart: replace.lua).
local species = require("species")
local wilds = require("species_wilds")
local care = require("care")

local M = {}
local W = {}
W.__index = W

local SCAVENGER = 4

-- beast id -> { pool = "animals", "coats" or "legends", kinds = the game's animals it comes in place of }
local POOLS = {}
for _, k in ipairs(wilds.kinds) do
	for _, pool in ipairs({ "animals", "coats", "legends" }) do
		for _, entry in ipairs(k[pool] or {}) do
			if entry.beast then
				local p = POOLS[entry.beast] or { pool = pool, kinds = {} }
				POOLS[entry.beast] = p
				p.kinds[#p.kinds + 1] = k
			end
		end
	end
end

function M.new(env) return setmetatable({ env = env }, W) end

local function above_0(self, key) return (self.env.setting(key) or 0) > 0 end

-- Why kind `sp` never comes in the wild of this world, or nil when it can.
function W:never(say, sp)
	local env, p = self.env, POOLS[sp.id]
	if sp.bred then return say("only born at a Breeding Den") end
	if p or sp.pack then
		local other = not p and not sp.pack:find("emf_beastmaster_wilds", 1, true)  -- species_extra.lua's, with a pack of its own
		if not p and not env.brought(sp) or not other and not env.pack() then
			return other and say("never met in the wild") or say("not in the wild: the wilds pack is missing here")
		end
	end
	if p then
		local animals, coats = above_0(self, "wild_replace_pct"), above_0(self, "wild_coat_pct")
		if p.pool == "animals" and not animals or p.pool == "legends" and not (animals or coats) then
			return say("not in the wild: animals in place of the game's are set to 0 % on this world")
		end
		if p.pool == "coats" and not coats then return say("not in the wild: rare colours are set to 0 % on this world") end
		if p.pool == "legends" and not above_0(self, "wild_legend_pct") then return say("not in the wild: legends are set to 0 % on this world") end
		if #self:replaces(p) == 0 then
			return env.setting("breeding") and say("on a dedicated server only born at a Breeding Den") or say("never on a dedicated server")
		end
	elseif sp.pack and not env.setting("wild_bears") then
		return say("not in the wild: rare wild beasts are off on this world")
	elseif sp.unseen then
		return say("never met in the wild")
	end
	return nil
end

-- The game's animals that a beast of pool `p` (POOLS) comes in place of here.
function W:replaces(p)
	local out = {}
	for _, k in ipairs(p.kinds) do
		if not (k.needs_model and self.env.dedicated()) then out[#out + 1] = k end
	end
	return out
end

-- How kind `sp`, which can come, is met.
local function met(self, say, sp)
	local p = POOLS[sp.id]
	if p then
		local names, had = {}, {}
		for _, k in ipairs(self:replaces(p)) do
			local name = species.many(k, say)
			if not had[name] then names[#names + 1] = name end
			had[name] = true
		end
		local t = { kinds = say.list(names) }
		return p.pool == "animals" and say("now and then in place of {kinds}", t) or say("rarely in place of {kinds}", t)
	end
	if sp.rare_of then return say("rarely in place of {kinds}", { kinds = species.many(sp.rare_of, say) }) end
	if sp.pack then return say("now and then one comes near you out in the open") end
	if sp.in_shroud then return say("lives wild in the Shroud") end
	if sp.factions and sp.factions[SCAVENGER] and not sp.factions[6] then return say("lives with the Scavengers") end
	return say("lives wild in the world")
end

-- "now and then in place of wolves. Bait: Lean Meat.", or why it never comes.
function W:text(say, sp)
	local never = self:never(say, sp)
	if never then return never .. "." end
	local item = self.env.bait(sp)
	return met(self, say, sp) .. "." .. (item and item ~= "" and " " .. say("Bait: {item}.", { item = care.food_word(item, say) }) or "")
end

return M
