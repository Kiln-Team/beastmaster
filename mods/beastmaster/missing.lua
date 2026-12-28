-- What is not installed: Beastmaster works alone, but some of its settings need a content pack. One
-- message, WAIT_S after the host's character is loaded (on a dedicated server: the first player's there), names what is
-- missing and what it would give. Once in a world for each M.VERSION of the message (kept with the world: "mp <version>"),
-- with the setting tips.
-- The pack is known by its items: a harness, and the Stable, which an old one lacks (the beasts pack had it before 2.0.0).
-- M.new(env) where env has: setting(key), tell(world, player, text), save(), present() (account -> player entity),
-- ready(world, player) (their character is loaded), stable() (the game has the wilds pack's Stable).
local species = require("species")
local words = require("words")

local M = {}
local P = {}
P.__index = P

M.VERSION = 1
M.WAIT_S = 20

function M.new(env)
	return setmetatable({ env = env, told = 0 }, P)
end

function P:load(text)
	self.told, self.since, self.done = 0, nil, nil
	for v in ("\n" .. (text or "")):gmatch("\nmp (%d+)") do self.told = tonumber(v) end
end

function P:serialize()
	return self.told > 0 and "mp " .. self.told or ""
end

-- Whether the game has one of the wilds pack's harnesses.
function M.wilds_pack()
	for _, sp in ipairs(species.list) do
		if sp.harness then
			local ok, id = pcall(emf.item, sp.harness)
			if ok and id then return true end
		end
	end
	return false
end

-- Whether something is missing that the settings ask for: the pack, or what an old one of it does not have.
local function missing(self)
	local on = self.env.setting
	return emf.item and ((on("home_beasts") or on("breeding") or on("wild_bears")) and not self.env.stable()
		or on("wild_replace_pct") > 0 and not M.wilds_pack())
end

local function to_whom(self, world)
	local host = emf.local_player()
	if host and host ~= 0 then return self.env.ready(world, host) and host or nil end
	for _, player in pairs(self.env.present() or {}) do
		if self.env.ready(world, player) then return player end
	end
end

function P:step(world, now)
	if self.done or self.told >= M.VERSION or not self.env.setting("tips") then return end
	local player = to_whom(self, world)
	if not player then
		self.since = nil
		return
	end
	self.since = self.since or now
	if now - self.since < M.WAIT_S then return end
	self.done = true
	local say = words.of(player, world:account(player))
	if not missing(self) then return end
	self.env.tell(world, player, say("Not installed or switched off: {parts}. It is in Beastmaster's download; the rest works without it.",
		{ parts = say("the wilds pack (the wild animals and pack beasts, and a Stable, Training Grounds and Breeding Den to build)") }))
	self.told = M.VERSION
	self.env.save()
end

return M
