-- Loyalty: how long a beast has fought beside its owner, 1 to 10. Points come from the kills it takes part in; from
-- loyalty L to L + 1 takes 10 x L points (fewer with a faster pace: the loyalty_pace setting). At loyalty L a beast has
-- (L - 1) / 9 x 20 % more health and damage and is (L - 1) / 9 x 25 % bigger (x1.2 and x1.25 at loyalty 10).
local species = require("species")

local M = {}
M.MAX = 10

local function pace_of(pace)
	return (type(pace) == "number" and pace > 0) and pace or 1
end

-- The points each level needs in all, for the pace asked last (one world has one: the setting).
local needs, needs_pace = nil, nil
local function needs_for(pace)
	local p = pace_of(pace)
	if p ~= needs_pace then
		needs, needs_pace = { [1] = 0 }, p
		for l = 1, M.MAX - 1 do needs[l + 1] = needs[l] + math.ceil(10 * l / p) end
	end
	return needs
end

-- The points a beast needs in all to reach `level`.
function M.points_for(level, pace)
	return needs_for(pace)[math.max(1, math.min(level, M.MAX))]
end

-- The loyalty of a beast with `points`.
function M.level(points, pace)
	local l, need, have = 1, needs_for(pace), points or 0
	while l < M.MAX and have >= need[l + 1] do l = l + 1 end
	return l
end

-- Health and damage at `level`, against loyalty 1.
function M.factor(level)
	return 1 + (level - 1) / 9 * 0.2
end

-- Size at `level`, against loyalty 1.
function M.size(level)
	return 1 + (level - 1) / 9 * 0.25
end

-- The components a beast of kind `sp` with `points` is spawned with (emf.spawn's): its size from loyalty on top of its
-- kind's (the game draws a creature at the size it is made with); nil at loyalty 1. `grown` (optional): a young one's part of its
-- grown size (breeding.lua). `alpha`: it was an alpha in the wild.
function M.spawn_size(sp, points, pace, grown, alpha)
	local lvl = M.level(points, pace)
	grown = (grown or 1) * (alpha and species.ALPHA or 1)
	if lvl <= 1 and grown == 1 then return nil end
	return { ScaleComponent = { uniformScale = (sp.scale or 1) * M.size(lvl) * grown } }
end

return M
