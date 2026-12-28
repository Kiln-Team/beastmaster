-- Petting: the game's "E Pet" prompt on a beast and what a pet does, for the beasts at home (home.lua) and for those out
-- with their owner (M.new).
--   The owner's pet earns the beast a loyalty point once a game day, wherever it is petted (beast.petted, the day of
-- home.lua's count); another player's only pleases it.
--   A beast out has the prompt only while a player within NEAR_M looks towards it (their camera; one beast a player, the
-- one nearest to where they look), nothing at that player goes first (env.first) and it is calm (env.calm, pack.lua's). It
-- is taken back at the next look (every LOOK_S) that finds otherwise. It is of low priority for the game: a chest, a door
-- or a workbench wins. A pack beast has none: its bag has the E there.
-- M.new(env) where env has: now(world), setting(key), ids() (the beasts out: entity id -> {account, beast}), present()
-- (account -> player entity), calm(world, id, e, now), first(world, player), settle(world, id, e, player) (it turns to
-- them), at_home(id) (another part has its prompt on that entity now), day(), tell(world, player, text), gain(world,
-- account, beast), show(world, what, id).
local aim = require("aim")
local words = require("words")

local M = {}
local P = {}
P.__index = P

M.NEAR_M = 3.5
M.KEEP_M = 1         -- one that has the prompt keeps it this much farther
M.LOOK_S = 0.4
local OFF_LOOK_M = 2.5       -- m from the middle of the view
local BEHIND_M = 0.5         -- one farther behind them than this has none (the camera sees over their shoulder)
local OFFER_EVERY_S = 10     -- s between two looks at a prompt (offered again when EMF no longer holds it)
local AT_HOME = { verb = "Pet" }
local OUT = { verb = "Pet", range = 5, low_priority = true }

-- Keeps the prompt on the beast of `e` ({id, offer_at, offered}); fn(world, player, entity) when somebody presses E.
function M.prompt(world, e, now, fn, opts)
	if not emf.offer or now < (e.offer_at or 0) then return end
	e.offer_at = now + OFFER_EVERY_S
	local held = e.offered and (not emf.offered or emf.offered(world, e.id))
	if not held then e.offered = emf.offer(world, e.id, opts or AT_HOME, fn) == true end
end

-- `player` petted beast `b` of `account` (entity `id`) on game day `day`: the point, and what they are told.
function M.enjoy(env, world, player, id, account, b, day)
	local who = world:account(player)
	local tell, say = env.tell or function() end, words.of(player, who)
	if who ~= account then
		tell(world, player, say("{name} enjoys it.", { name = b.name }))
	elseif b.petted ~= day and env.gain then
		b.petted = day
		if env.show then env.show(world, "joy", id) end
		env.gain(world, account, b)
		tell(world, player, say("{name} enjoys it: a loyalty point.", { name = b.name }))
	else
		tell(world, player, say("{name} enjoys it (a pet earns a loyalty point once a game day: again tomorrow).", { name = b.name }))
	end
end

function M.new(env)
	local p = setmetatable({ env = env }, P)
	p:reset()
	return p
end

-- A new world (or a reload): entity ids from before mean nothing now.
function P:reset()
	self.on = {}  -- entity id -> {id, beast, offer_at, offered}: the beasts out with the prompt
	self.next_look = 0
end

function P:take_back(world, id)
	self.on[id] = nil
	if emf.offer_remove and world:position(id) and not self.env.at_home(id) then emf.offer_remove(world, id) end
end

-- The beast out that `player` can pet now, or nil. `at`: where the beasts are.
function P:choice(world, player, ids, at, now)
	local px, py, pz = world:position(player)
	if not px then return nil end
	local near = {}
	for id, p in pairs(at) do
		local range = M.NEAR_M + (self.on[id] and M.KEEP_M or 0)
		if (p[1] - px) ^ 2 + (p[2] - py) ^ 2 + (p[3] - pz) ^ 2 <= range * range then near[#near + 1] = id end
	end
	local ray = #near > 0 and aim.ray(world, player)
	if not ray then return nil end
	table.sort(near)
	local id = aim.pick(world, player, M.NEAR_M + M.KEEP_M + 1, function(id)
		local p = at[id]
		return (p[1] - px) * ray.dx + (p[3] - pz) * ray.dz >= -BEHIND_M and self.env.calm(world, id, ids[id], now)
	end, OFF_LOOK_M, near)
	return id and not self.env.first(world, player) and id or nil
end

-- E at the prompt of a beast out.
function P:petted(world, player, id, beast)
	local e, now = self.env.ids()[id], self.env.now(world)
	if not (e and e.beast == beast and self.env.setting("pet_out") and self.env.calm(world, id, e, now)) then return end
	self.env.settle(world, id, e, player)
	M.enjoy(self.env, world, player, id, e.account, beast, self.env.day())
end

-- Every server step (it looks every LOOK_S).
function P:step(world)
	local now = self.env.now(world)
	if now < self.next_look and self.next_look - now <= M.LOOK_S then return end
	self.next_look = now + M.LOOK_S
	local ids, want = self.env.ids(), {}
	if emf.offer and self.env.setting("pet_out") and next(ids) then
		local at = {}
		for id in pairs(ids) do
			local x, y, z = world:position(id)
			if x then at[id] = { x, y, z } end
		end
		for _, player in pairs(self.env.present() or {}) do
			local id = self:choice(world, player, ids, at, now)
			if id then want[id] = true end
		end
	end
	for id, o in pairs(self.on) do
		if not want[id] or ids[id].beast ~= o.beast then self:take_back(world, id) end
	end
	for id in pairs(want) do
		local beast = ids[id].beast
		self.on[id] = self.on[id] or { id = id, beast = beast }
		M.prompt(world, self.on[id], now, function(w, player, entity) self:petted(w, player, entity, beast) end, OUT)
	end
end

return M
