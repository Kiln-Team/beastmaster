-- Saved teams (1.41): MAX per player, each some beasts that were active together, to make active again in one go at a stable.
-- A beast's `teams` is the set of the teams it is in ({[1] = true}), so a new name changes nothing. A beast that was given
-- away or let go leaves its name with the team (roster.lua's `strays`), told once when that team is used next. Both are
-- kept with the world (roster.lua).
-- Using a team works out who is active afterwards first and changes everything at once. It calls nobody: a call keeps its
-- mana and its wait. A beast of the team that is in the stable stays there while it rests, trains or is paired, or when no
-- slot is left. One that is active already stays so whatever it does. The other active beasts go to the stable; what it
-- has no place for stays active.
-- M.new(env) where env has: beasts() (the roster), open(world, player) (the active slots), places(account) (the stable's),
-- paired(beast), state(beast, account, say) ("rests 1:20"), change(world, account, on, off) (makes some active, stores the
-- others, saves), save().
local species = require("species")

local M = {}
M.MAX = 3
local T = {}
T.__index = T

function M.new(env) return setmetatable({ env = env }, T) end

-- The number in `text`, or nil when it is no team's.
function M.number(text)
	local n = math.tointeger(tonumber(text))
	return n and n >= 1 and n <= M.MAX and n or nil
end

local function names(list)
	local out = {}
	for i, b in ipairs(list) do out[i] = b.name end
	return out
end

-- The beasts of `account` in team `n`, in list order.
function T:members(account, n)
	local out = {}
	for _, b in ipairs(self.env.beasts():list(account)) do
		if b.teams and b.teams[n] then out[#out + 1] = b end
	end
	return out
end

function T:active(account)
	local out = {}
	for _, b in ipairs(self.env.beasts():list(account)) do
		if b.active then out[#out + 1] = b end
	end
	return out
end

-- Whether saving the active beasts as team `n` would lose another team.
function T:other(account, n)
	local is, now = self:members(account, n), self:active(account)
	if #is == 0 then return false end
	if #is ~= #now then return true end
	for i, b in ipairs(is) do
		if now[i] ~= b then return true end
	end
	return false
end

-- The active beasts are team `n` from now on.
function T:save(account, n, say)
	local now = self:active(account)
	if #now == 0 then return say("No beast of yours is active: make the ones for the team active first.") end
	local roster = self.env.beasts()
	for _, b in ipairs(roster:list(account)) do roster.in_team(b, n, b.active) end
	roster:strays_of(account, n)
	self.env.save()
	return say("Team {n} is saved: {names}.", { n = n, names = say.list(names(now)) })
end

-- Team `n` becomes active.
function T:use(world, account, player, n, say)
	local env, roster = self.env, self.env.beasts()
	local open, places = env.open(world, player), env.places(account)
	local final, on, left = {}, {}, {}
	local chosen = {}
	for _, b in ipairs(self:members(account, n)) do
		if not b.active and (b.rest > 0 or b.training or b.young or env.paired(b)) then
			left[#left + 1] = b.name .. " (" .. env.state(b, account, say) .. ")"
		elseif #final >= open then
			left[#left + 1] = b.name .. " (" .. say("no free slot") .. ")"
		else
			final[#final + 1], chosen[b] = b, true
			if not b.active then on[#on + 1] = b end
		end
	end
	local strays = roster:strays_of(account, n)
	for _, name in ipairs(strays) do left[#left + 1] = name .. " (" .. say("not yours any more") .. ")" end
	if #strays > 0 then env.save() end
	local missing = #left > 0 and " " .. say("Left out: {names}.", { names = table.concat(left, ", ") }) or ""
	if #final == 0 then
		return say("Nobody of team {n} can be active now: nothing changed.", { n = n }) .. missing
	end
	local all, others = 0, {}
	for _, b in ipairs(roster:list(account)) do
		if not species.is_carrier(b.species) then all = all + 1 end
		if b.active and not chosen[b] then others[#others + 1] = b end
	end
	-- the stable holds `places`, or what it holds now when that is more (the setting was lowered)
	local room = math.max(places, all - #self:active(account))
	local stay, off = {}, {}
	for _, b in ipairs(others) do
		local list = #stay < all - #final - room and stay or off
		list[#list + 1] = b
	end
	if #on > 0 or #off > 0 then env.change(world, account, on, off) end
	local said = say.n(#final, "Team {t}: {names} is active.", "Team {t}: {names} are active.", { t = n, names = say.list(names(final)) }) .. missing
	if #stay > 0 then
		said = said .. " " .. say.n(#stay, "{names} stays active: your stable is full.", "{names} stay active: your stable is full.",
			{ names = say.list(names(stay)) })
	end
	if #off > 0 then
		said = said .. " " .. say.n(#off, "{names} goes to the stable.", "{names} go to the stable.", { names = say.list(names(off)) })
	end
	return said
end

-- The teams for the window: {name, who, none (nobody in it, and nobody who left it)}.
function T:view(say, account)
	local out = {}
	for n = 1, M.MAX do
		local is = names(self:members(account, n))
		out[n] = { name = say("Team {n}", { n = n }), who = #is > 0 and table.concat(is, ", ") or say("nobody yet"),
			none = #is == 0 and not self.env.beasts():has_strays(account, n) }
	end
	return out
end

-- The answer to /beastmaster team.
function T:text(say, account)
	local lines = {}
	for n = 1, M.MAX do
		local is = {}
		for i, b in ipairs(self:members(account, n)) do is[i] = b.name .. " (" .. self.env.state(b, account, say) .. ")" end
		lines[n] = say("Team {n}", { n = n }) .. ": " .. (#is > 0 and table.concat(is, ", ") or say("nobody yet"))
	end
	lines[#lines + 1] = say("At a stable: /beastmaster team save 1 saves your active beasts as team 1, /beastmaster team 1 makes them active again.")
	return table.concat(lines, "\n")
end

return M
