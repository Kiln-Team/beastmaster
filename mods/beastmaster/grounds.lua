-- The Training Grounds as a place home.lua shows beasts at (home_mod.new(env, grounds.place(...))): the beasts in
-- training (training.lua) show up on the platform of their own Training Grounds while their owner is within 50 m of
-- it, on spots round the dummy (SPOTS, the platform's frame: x across, z forward, turned with the prop), and pass the
-- time there in scenes, one after another. They take turns: at most one of a Training Grounds is up (e.up: it attacks,
-- sniffs about, or has just come), the others are held on their spots, since two big ones at once meet at the dummy and
-- push each other round it. When the one that is up is done it goes to its spot, and the one that waited longest is up
-- next, NEXT_S later. One alone just goes on. The scenes:
--   attack: the beast goes for the dummy and swings at it: an enemy order (allies) on an invisible target at the dummy
--     (the game's Base_Door_Collision, DoNotSave, no health: nothing breaks), renewed every ORDER_EVERY_S, for ATTACK_S;
--     the beast's swings come at its kind's own pace (a wolf about every 2.8 s, seen in game). Its fight state is left
--     alone meanwhile (home.lua's calm skips a beast with an order). The first time a beast is up it attacks.
--   rest: on its spot (put back there when it is farther than AT_SPOT_M from it) it turns to face the dummy and is held
--     in the game's Sleep state (lies down, or stands) for REST_S.
--   sniff: the game's own roaming near the grounds for SNIFF_S.
--   things: by the nearest of the things on the platform (THINGS: the hay, the bowl, the rope, the bones) when it is
--     within NEAR_THING_M: put beside it (a step, the game's teleport with a ground search) facing it, and held for
--     THINGS_S; farther from every one, or with another beast within CLEAR_M of that place, a rest instead.
--   One the game's AI wakes from a rest is held on its spot again CALM_S later.
--   After an attack comes no attack; at night (18 to 6 by the game's clock) only rests and things.
-- The invisible target of a Training Grounds is spawned at its first attack and taken away when none of its beasts is
-- shown there any more (only where it was spawned: the game gives ids out again); a world load forgets it (it is not
-- saved).
local training_mod = require("training")
local home_mod = require("home")
local idle_mod = require("idle")

local M = {}

M.TARGET = "217bfc46-d4c4-4732-b097-0e8564cb57bc"  -- Base_Door_Collision: what Night Raids' raiders swing at in a wall
local TOP = 0.32               -- m: the platform's planks above its place
local SPOTS = { { x = 0.95, z = 0.95 }, { x = -0.95, z = -0.95 }, { x = -0.95, z = 0.95 }, { x = 0.95, z = -0.95 } }
local FLOOR_R = 2.25           -- m: the platform's planks inside its rim
local THINGS = {               -- frame metres: where each thing lies, and the spot beside it a beast lies at
	{ name = "hay", x = 1.67, z = 0.51 },
	{ name = "bowl", x = -1.84, z = 0.0 },
	{ name = "rope", x = 0.15, z = -1.81 },
	{ name = "bones", x = -0.2, z = 1.83 },
}
local BESIDE_M = 0.65          -- a beast lies this much nearer the middle than the thing
local NEAR_THING_M = 3         -- a beast this near a thing may go and lie by it
local ATTACK_S = { 8, 15 }
local REST_S = { 10, 25 }
local SNIFF_S = { 10, 20 }
local THINGS_S = { 15, 30 }
local NEXT_S = { 2, 5 }        -- s between the end of one's turn and the next one's
local AT_SPOT_M = 0.6
local CLEAR_M = 1.6
local CALM_S = 5               -- s: one put to sleep in the middle of a charge goes on with it in its sleep
local ORDER_S, ORDER_EVERY_S = 4, 3  -- the order lasts ORDER_S and is renewed every ORDER_EVERY_S
local WEIGHTS = { attack = 45, rest = 20, sniff = 20, things = 15 }
local NIGHT_FROM, DAWN = 18, 6

local function yaw_to(x, z, tx, tz)
	return math.deg(math.atan(tx - x, tz - z))
end

local function night(world)
	local h = emf.time_of_day and emf.time_of_day(world)
	return h ~= nil and (h >= NIGHT_FROM or h < DAWN)
end

-- `up`: it may be up now (attack, sniff); `turn`: it is its turn, with others waiting.
local function pick(after_attack, up, turn)
	local w = {}
	for k, v in pairs(WEIGHTS) do
		local moves = k == "attack" or k == "sniff"
		if not (k == "attack" and after_attack) and (up or not moves) and (moves or not turn) then w[k] = v end
	end
	local total = 0
	for _, v in pairs(w) do total = total + v end
	local r = math.random() * total
	for _, k in ipairs({ "attack", "rest", "sniff", "things" }) do
		if w[k] then
			r = r - w[k]
			if r <= 0 then return k end
		end
	end
	return "rest"
end

-- The invisible target at Training Grounds `h` (spawned when needed), or nil when the game refused it.
local function target(home, world, h)
	local st = home.place_state
	st.targets = st.targets or {}
	local key = home.p.key(h)
	local t = st.targets[key]
	if t then
		local x, y, z = world:position(t.id)
		if x and math.abs(x - t.x) < 0.5 and math.abs(y - t.y) < 0.5 and math.abs(z - t.z) < 0.5 then return t.id end
		st.targets[key] = nil
	end
	if st.refused then return nil end
	local x, y, z = home_mod.at(h, 0, 0, TOP)
	local id = emf.spawn(world, M.TARGET, x, y, z)
	if not id or id == 0 then
		st.refused = true
		home.env.log("training: the game refused the dummy's invisible target: beasts in training do not attack it")
		return nil
	end
	st.targets[key] = { id = id, x = x, y = y, z = z }
	if home.env.kept then home.env.kept() end
	return id
end

local function end_order(e)
	if e.ordered and emf.enemy_order_cancel then emf.enemy_order_cancel(e.ordered) end
	e.ordered = nil
end

-- The other beasts shown at entry `e`'s Training Grounds.
local function others(home, e)
	local out = {}
	for _, o in pairs(home.at) do
		if o ~= e and o.key == e.key then out[#out + 1] = o end
	end
	return out
end

-- Entry `e` is up no longer: the one that waited longest is up next.
local function done(home, e, now)
	if not e.up then return end
	e.up, e.up_at = nil, now
	local next_one
	for _, o in ipairs(others(home, e)) do
		if o.up then return end
		local a, b = o.up_at or -1, next_one and (next_one.up_at or -1)
		if not b or a < b or a == b and o.spot < next_one.spot then next_one = o end
	end
	if next_one then
		next_one.turn = true
		next_one.until_s = math.min(next_one.until_s, now + home_mod.between(NEXT_S))
	end
end

-- Entry `e`'s beast is held on its spot, facing the dummy: true when it is.
local function rest(home, world, e, h, now, x, z)
	local sx, sy, sz = home:spot(h, e)
	local cx, _, cz = home_mod.at(h, 0, 0)
	home:wake(world, e)
	if (sx - x) ^ 2 + (sz - z) ^ 2 > AT_SPOT_M * AT_SPOT_M then
		home:turn(world, e, yaw_to(sx, sz, cx, cz), sx, sy, sz)
	else
		home:turn(world, e, yaw_to(x, z, cx, cz))
	end
	if not home:hold(world, e, now) then return false end
	e.scene, e.until_s = "rest", now + home_mod.between(REST_S)
	done(home, e, now)
	return true
end

-- Whether another beast of the place is within CLEAR_M of (x, z).
local function taken(home, world, e, x, z)
	for _, o in ipairs(others(home, e)) do
		local ox, _, oz = world:position(o.id)
		if ox and (ox - x) ^ 2 + (oz - z) ^ 2 < CLEAR_M * CLEAR_M then return true end
	end
	return false
end

local function start(home, world, e, h, now, x, z, scene)
	if scene == "attack" then
		local t = target(home, world, h)
		local id = t and emf.enemy_order and emf.enemy_order(world, e.id, t, { seconds = ORDER_S, allies = true })
		if id then
			home:wake(world, e)
			e.ordered, e.order_at = id, now + ORDER_EVERY_S
			e.scene, e.until_s, e.up = "attack", now + home_mod.between(ATTACK_S), true
			return
		end
		scene = "sniff"
	end
	if scene == "things" then
		local best, best_d
		for _, th in ipairs(THINGS) do
			local tx, _, tz = home_mod.at(h, th.x, th.z)
			local d = math.sqrt((tx - x) ^ 2 + (tz - z) ^ 2)
			if d <= NEAR_THING_M and (not best_d or d < best_d) then best, best_d = th, d end
		end
		if best then
			local r = math.sqrt(best.x ^ 2 + best.z ^ 2)
			local k = (r - BESIDE_M) / r
			local sx, sy, sz = home_mod.at(h, best.x * k, best.z * k, TOP + 0.2)
			local tx, _, tz = home_mod.at(h, best.x, best.z)
			if not taken(home, world, e, sx, sz) then
				home:wake(world, e)
				home:turn(world, e, yaw_to(sx, sz, tx, tz), sx, sy, sz)
				if home:hold(world, e, now) then
					e.scene, e.thing, e.until_s = "things", best.name, now + home_mod.between(THINGS_S)
					done(home, e, now)
					return
				end
			end
		end
		scene = "rest"
	end
	if scene == "rest" and rest(home, world, e, h, now, x, z) then return end
	e.scene, e.until_s, e.up = "sniff", now + home_mod.between(SNIFF_S), true
	home:rise(world, e, now, h, function(w, at) home:guard_place(w, e, at) end)
end

-- place.scene: the beast's scenes at its Training Grounds (every second, from home.lua's upkeep).
local function scene(home, world, e, h, now, x, z)
	local mates = others(home, e)
	local free = true
	for _, o in ipairs(mates) do free = free and not o.up and (e.turn or not o.turn) end
	if e.ordered then
		if now >= e.until_s then
			end_order(e)
			home:guard_place(world, e, h)  -- the order took its guard of the grounds
			start(home, world, e, h, now, x, z, pick(true, #mates == 0 and not night(world)))
		elseif now >= e.order_at then
			local t = target(home, world, h)
			local id = t and emf.enemy_order(world, e.id, t, { seconds = ORDER_S, allies = true })
			if id then
				e.ordered, e.order_at = id, now + ORDER_EVERY_S
			else
				end_order(e)
				home:guard_place(world, e, h)
				start(home, world, e, h, now, x, z, "sniff")
			end
		end
		return
	end
	if e.sc.held then
		if e.up then done(home, e, now) end  -- petted while it was up
		local ai = world:get("DynamicEnemy01BehaviorState", e.id)
		if ai and ai.state ~= idle_mod.SLEEP then  -- the game's AI woke it
			home:wake(world, e)
			home:guard_place(world, e, h)
			e.again_at = now + CALM_S
		end
	elseif not e.up then
		if free and not e.again_at then
			e.up = true  -- it has just come, and nobody is up
		elseif now >= (e.again_at or 0) then
			e.again_at = nil
			if rest(home, world, e, h, now, x, z) then return end
			e.again_at = now + CALM_S  -- the game's time is not known yet, or the state cannot hold it
		end
	end
	if now < e.until_s then return end
	if e.up and #mates > 0 and e.scene == "sniff" and rest(home, world, e, h, now, x, z) then return end
	local up = not night(world) and (e.up or free)
	local turn = e.turn
	e.turn, e.again_at = nil, nil
	if up and not e.started then
		e.started = true
		start(home, world, e, h, now, x, z, "attack")
	else
		start(home, world, e, h, now, x, z, pick(e.scene == "attack", up, turn))
	end
end

-- place.after_check: the invisible target of a Training Grounds none of whose beasts is shown goes.
local function after_check(home, world)
	local st = home.place_state
	if not st.targets then return end
	local shown = {}
	for _, e in pairs(home.at) do shown[e.key] = true end
	for key, t in pairs(st.targets) do
		if not shown[key] then
			local x, y, z = world:position(t.id)
			if x and math.abs(x - t.x) < 0.5 and math.abs(y - t.y) < 0.5 and math.abs(z - t.z) < 0.5 then
				emf.destroy(world, t.id)
			end
			st.targets[key] = nil
		end
	end
end

local WORDS = { attack = "attacking the dummy", rest = "resting", sniff = "sniffing about", stroll = "sniffing about" }

-- The place for home_mod.new: `grounds()` the Training Grounds found now (stable.lua S:grounds()), `room()` the beasts
-- each holds (training.lua T:room()), `key(h)` a Training Grounds' key (training.lua T:key_of: the known one's).
function M.place(grounds, room, key)
	return {
		name = "Training Grounds",
		log = "training",
		room = function() return room() end,
		phase = 0.8,
		spots = SPOTS,
		floor = function(lx, lz) return lx * lx + lz * lz <= FLOOR_R * FLOOR_R end,
		spawn_y = TOP + 0.2,
		roam_m = 4,
		places = function() return grounds() end,
		on = function() return true end,
		belongs = function(b) return b.training ~= nil and not b.out end,
		fits = function(b, key) return b.training == key end,
		key = key or training_mod.key,
		scene = scene,
		after_check = after_check,
		yaw = function(h, e)
			local sx, _, sz = home_mod.at(h, SPOTS[e.spot].x, SPOTS[e.spot].z)
			local cx, _, cz = home_mod.at(h, 0, 0)
			return yaw_to(sx, sz, cx, cz)
		end,
		words = function(e)
			if e.scene == "things" then return "lying by the " .. (e.thing or "things") end
			return WORDS[e.scene] or e.scene
		end,
	}
end

return M
