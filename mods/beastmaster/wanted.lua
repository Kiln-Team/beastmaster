-- Wanted: one kind of beast a player looks for (/beastmaster want fox, or the button on the kind's page of the Journal).
-- When a wild one is within NEAR_M of them they are told, once per animal, and nobody else is; of several that come near
-- at the same time the nearest is named. The mark ends when they tame one of the kind.
-- Kept with the world: "wk <account> <kind>".
-- M.new(env) where env has: now(world), present() (account -> player entity), creatures(world, x, z, range) (ids),
-- species_of(world, id) (a wild animal's species, or nil), tells(id, player) (the player has yet to hear of this alpha or
-- legend another way: main.lua adds W:also there), never(say, sp) (why a wild one never comes, or nil: where.lua),
-- hint(say, sp) (how it is met and its bait), bait(say, sp) (its bait's name, or nil), tell(world, player, text), save().
local species = require("species")
local words = require("words")
local track = require("track")
local capital = require("text").capital

local M = {}
local W = {}
W.__index = W

M.NEAR_M = 60
M.STEP_S = 3

function M.new(env)
	local w = setmetatable({ env = env }, W)
	w:load("")
	return w
end

function W:load(text)
	self.kinds = {}  -- account -> species id
	self.told = {}   -- account -> {animal's id -> its SpawnTime, 0 when it has none}
	self.next_t = 0
	for account, id in ("\n" .. (text or "")):gmatch("\nwk (0x%x+) ([%w_-]+)") do self.kinds[account] = id end
end

function W:serialize()
	local lines = {}
	for account, id in pairs(self.kinds) do lines[#lines + 1] = "wk " .. account .. " " .. id end
	table.sort(lines)
	return table.concat(lines, "\n")
end

-- The species `account` looks for, or nil.
function W:kind(account)
	local id = self.kinds[account]
	return id and species.by_id(id) or nil
end

function W:clear(account)
	self.kinds[account], self.told[account] = nil, nil
	self.env.save()
end

-- Marks `sp` as wanted, or takes its mark off when it is wanted already. Returns what to tell the player.
function W:toggle(say, account, sp)
	local kind = species.name(sp, say)
	if self.kinds[account] == sp.id then
		self:clear(account)
		return say("{kind}: no longer wanted.", { kind = kind })
	end
	local why = self.env.never(say, sp)
	if why then return say("{kind} can't be marked as wanted: {why}.", { kind = kind, why = why }) end
	self.kinds[account], self.told[account] = sp.id, nil
	self.env.save()
	return say("{kind} is wanted now: you are told when a wild one is within {n} m.", { kind = kind, n = M.NEAR_M })
end

-- What /beastmaster want says without a kind.
function W:text(say, account)
	local sp = self:kind(account)
	if not sp then return say("No kind is marked as wanted. /beastmaster want <kind> marks one: you are told when a wild one is near.") end
	return say("Wanted: {kind}.", { kind = species.name(sp, say) }) .. " " .. capital(self.env.hint(say, sp))
end

-- `sp` was tamed by `account`: its mark ends. Returns a sentence for them, or nil.
function W:tamed(say, account, sp)
	if self.kinds[account] ~= sp.id then return nil end
	self:clear(account)
	return say("It is no longer marked as wanted.")
end

local function stamp(world, id)
	local s = world:get("SpawnTime", id)
	return s and s.spawnTime or 0
end

local function note(self, world, account, id)
	local told = self.told[account] or {}
	self.told[account] = told
	told[id] = stamp(world, id)
end

-- The alpha or legend `id` of species `sp` is told to `account` in another message: what to add to it, or nil.
function W:also(say, world, account, id, sp)
	if self.kinds[account] ~= sp.id then return nil end
	note(self, world, account, id)
	return say("You marked this kind as wanted.")
end

local function is(self, world, id, sp)
	local s = self.env.species_of(world, id)
	return s and s.id == sp.id
end

local function look(self, world, account, player, sp)
	local px, _, pz = world:position(player)
	if not px then return end
	local told = self.told[account]
	for id, at in pairs(told or {}) do
		if not world:position(id) or stamp(world, id) ~= at then told[id] = nil end  -- gone; the game gives ids out again
	end
	local near
	for _, id in ipairs(self.env.creatures(world, px, pz, M.NEAR_M)) do
		local x, _, z = world:position(id)
		local d = x and math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
		if d and d <= M.NEAR_M and not (told and told[id]) and is(self, world, id, sp) and not self.env.tells(id, player) then
			note(self, world, account, id)
			told = self.told[account]
			if not near or d < near.d then near = { d = d, x = x, z = z } end
		end
	end
	if not near then return end
	local say = words.of(player, account)
	local bait = self.env.bait(say, sp)
	self.env.tell(world, player, say("Wanted: {kind}, {n} m to the {way}.", { kind = species.name(sp, say),
		n = math.floor(near.d + 0.5), way = say.known(track.way(px, pz, near.x, near.z)) }) ..
		(bait and " " .. say("Bait: {item}.", { item = bait }) or ""))
end

function W:step(world)
	if not next(self.kinds) then return end
	local now = self.env.now(world)
	if now < self.next_t and self.next_t - now <= M.STEP_S then return end
	self.next_t = now + M.STEP_S
	for account, player in pairs(self.env.present() or {}) do
		local sp = self:kind(account)
		if sp then look(self, world, account, player, sp) end
	end
end

return M
