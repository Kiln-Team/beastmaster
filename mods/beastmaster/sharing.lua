-- A beast its owner shares (beast.shared, off at the start; kept with the world: roster.lua's sh lines): any other
-- player in the world may tell it to Stay or to Follow. It stays its owner's: it is called, sent home, sent to fight and
-- looked after by them alone, its kills are theirs, and a pack beast's bag opens for them only (bag.lua).
--   Stay, from a friend, is a post with `lent`, the friend's account: it comes back to its owner once that friend is
--   farther than post_far_m from the spot, or left the world (pack.lua). Follow, from a friend, sends it back at once.
-- M.new(env) where env has: ids() (entity id -> {account, beast}, the beasts out: pack.lua), pack() (its posts and
-- orders), creatures(world, x, z, range) (census.lua's), save().
local aim = require("aim")
local lower = require("text").lower
local words = require("words")

local M = {}
local S = {}
S.__index = S

M.ORDER_M = 8       -- m: a friend's order reaches this far
M.NAME_M = 40       -- m: a shared beast named by a friend is looked for this near

function M.new(env)
	return setmetatable({ env = env }, S)
end

function M.button(say, b)
	return { key = "share", line = 10, text = b.shared and say("Shared: yes") or say("Shared: no"),
		tip = say("Shared: other players may tell it to Stay or Follow. It stays yours") }
end

local function apart(world, a, b)
	local x, y, z = world:position(a)
	local u, v, w = world:position(b)
	return x and u and math.sqrt((x - u) ^ 2 + (y - v) ^ 2 + (z - w) ^ 2) or math.huge
end

local function lent_to(e, account) return e ~= nil and e.beast.shared and account ~= nil and e.account ~= account end

-- The owner shares `b`, or not any more (`on` false): it comes back to its owner from where a friend left it.
function S:set(world, account, b, on)
	b.shared = on or nil
	self.env.save()
	local pack = self.env.pack()
	local owner = pack:owner(world, account)
	local say = words.of(owner, account)
	if on then
		return say("{name} is shared: other players may tell it to Stay or Follow.", { name = b.name })
	end
	if pack:lent(b) and owner then pack:follow(world, owner, b) end
	return say("{name} is yours alone again.", { name = b.name })
end

-- The entries {account, beast} of the beasts shared with `player` within `range` m of them, the nearest first.
function S:near(world, player, account, range)
	local out = {}
	for id, e in pairs(self.env.ids()) do
		if lent_to(e, account) then
			local d = apart(world, player, id)
			if d <= range then out[#out + 1] = { d = d, id = id, e = e } end
		end
	end
	table.sort(out, function(a, b) return a.d < b.d or a.d == b.d and a.id < b.id end)
	for i, o in ipairs(out) do out[i] = o.e end
	return out
end

-- The one under their crosshair within ORDER_M, the one named `name` within NAME_M; or nil.
function S:aimed(world, player, account)
	local ids = self.env.ids()
	local x, _, z = world:position(player)
	if not x then return nil end
	local id = aim.pick(world, player, M.ORDER_M, function(e) return lent_to(ids[e], account) end, nil,
		self.env.creatures(world, x, z, M.ORDER_M))
	return id and ids[id] or nil
end
function S:named(world, player, account, name)
	for _, e in ipairs(self:near(world, player, account, M.NAME_M)) do
		if lower(e.beast.name) == lower(name) then return e end
	end
end

-- A friend's "stay" or "follow" for entry `e`. What it did.
function S:order(world, account, e, word)
	local pack, b = self.env.pack(), e.beast
	local owner = pack:owner(world, e.account)
	local say, t = words.of(pack:owner(world, account), account), { name = b.name }
	if not owner then return say("{name}'s owner is not here.", t) end
	if word == "follow" then
		return pack:follow(world, owner, b) and say("{name} goes back to its owner.", t) or say("{name} follows its owner already.", t)
	end
	local ok, why = pack:post(world, e.account, b, "stay", nil, account)
	if not ok then return say("That did not work: {why}.", { why = tostring(why) }) end
	return say("{name} stays here. Follow sends it back to its owner.", t)
end

return M
