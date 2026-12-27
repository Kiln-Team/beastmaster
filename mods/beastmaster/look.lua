-- How a beast looks in its armour: a kind may have a body of its own for a tier of armour (`armoured` of its entry in
-- species.lua's lists: { [care.lua's tier] = template GUID }), the same creature on the same animation graph and at the
-- same size, with the armour on it, and one more with that armour worn (`worn`, the same way). A beast that wears a tier is
-- put into the world as that body, the worn one while less than M.WORN of the armour's strength is left, broken too; without
-- a worn body, as the whole one; without a body for its tier, as that of the next lower tier there is; a bare one and one of
-- a kind (or a game) without any as its plain one. The body is chosen at the spawn, so a beast whose armour changed while it
-- is in the world is spawned anew, after the fight and healed (pack.lua's P:dress, home.lua's check).
-- The setting armour_shows turns it off. A body the game does not have (its pack is not installed or an older one: it
-- refused it REFUSALS times in a row and never made one) is not asked for again until the next world load.
local care = require("care")
local pace = require("pace")

local M = {}

M.WORN = 0.5       -- under this share of its strength left an armour looks worn ...
local GAP = 0.1    -- ... and like new again only from this much above it, so that it never goes back and forth (a repair makes it whole)
local REFUSALS = 3

local absent = {}   -- template GUID -> true: the game has no such body
local made = {}     -- template GUID -> true: it has: one was spawned since the world was loaded
local refused = {}  -- template GUID -> how often in a row the game refused it
local worn = setmetatable({}, { __mode = "k" })  -- beast -> true: its armour looks worn
local told          -- the log was told that worn bodies are missing: once for all of them

-- A new world.
function M.reset()
	absent, made, refused, told = {}, {}, {}, nil
	worn = setmetatable({}, { __mode = "k" })
end

-- Whether `b`'s armour looks worn now.
local function is_worn(b)
	local left = b.plate or 0
	if left < M.WORN then
		worn[b] = true
	elseif left >= M.WORN + GAP then
		worn[b] = nil
	end
	return worn[b] == true
end

-- The body of the highest tier up to `tier` that species `sp` has and the game may have (`shabby`: worn before whole), its
-- tier and whether it is a worn one; its plain one and 0. None of `tried`, a set of templates (or nil).
local function body(sp, tier, shabby, tried)
	local function may(t) return t and not absent[t] and not (tried and tried[t]) end
	for i = tier, 1, -1 do
		local w = shabby and sp.worn and sp.worn[i]
		if may(w) then return w, i, true end
		if may(sp.armoured[i]) then return sp.armoured[i], i, false end
	end
	return sp.template, 0, false
end

-- The template beast `b` of species `sp` is spawned from now, the tier it shows (0: its plain body), whether worn.
function M.template(b, sp, setting)
	if not sp.armoured or setting("armour_shows") == false or b.young or not care.tier(b) then return sp.template, 0, false end
	return body(sp, b.armour, is_worn(b))
end

-- The game refused `sp`'s body `template` for armour `tier` (`shabby`: the worn one): a moment's refusal, or it has none.
local function no_body(template, tier, shabby, sp)
	refused[template] = (refused[template] or 0) + 1
	if made[template] or refused[template] < REFUSALS then return end
	absent[template] = true
	if shabby then
		if not told then
			emf.log(string.format("the game has no %s in worn %s armour (the armour pack is missing or older than 1.2.0): armour without a worn look keeps the one it has when whole until the next world load",
				sp.name:lower(), care.TIERS[tier].low))
		end
		told = true
		return
	end
	emf.log(string.format("the game has no %s in %s armour (the armour pack is missing or an older one): it shows a lower one or none until the next world load",
		sp.name:lower(), care.TIERS[tier].low))
end

-- Spawns `b` as it looks now, `...` as emf.spawn's after the template; as the whole one, a lower tier or plain when the
-- game does not have the body. `again`: it is in the world already, so only the look it should have is tried then. Returns the entity id
-- (nil or 0: none) and the template it was made from.
function M.spawn(world, b, sp, setting, again, ...)
	local t, tier, shabby = M.template(b, sp, setting)
	local is_shabby, not_made, tried = shabby, {}, {}
	while tier > 0 do
		local id = emf.spawn(world, t, ...)
		if id and id ~= 0 then
			made[t], refused[t] = true, nil
			for _, r in ipairs(not_made) do no_body(r[1], r[2], r[3], sp) end  -- the place is fine: it is the body
			return id, t
		end
		if again then
			no_body(t, tier, shabby, sp)
			return nil
		end
		not_made[#not_made + 1], tried[t] = { t, tier, shabby }, true
		t, tier, shabby = body(sp, tier, is_shabby, tried)
	end
	local id = emf.spawn(world, sp.template, ...)
	if id and id ~= 0 then
		for _, r in ipairs(not_made) do no_body(r[1], r[2], r[3], sp) end
	end
	return id, sp.template
end

-- After a refused change to `want` the next try waits (pace.lua's M.wait, the second one a second too). `r` is what
-- M.later gave for that beast's creature, or nil.
function M.waits(r, want, now) return r ~= nil and r.want == want and now < r.at and r.at - now <= 60 end
function M.later(r, want, now)
	local n = r and r.want == want and r.n + 1 or 1
	return { want = want, n = n, at = now + pace.wait(n - 1) }
end

return M
