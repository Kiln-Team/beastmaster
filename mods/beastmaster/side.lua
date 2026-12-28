-- The side (Faction) of a creature that is in the world already.
-- A creature's attack is a body of its own (an entity with ImpactHierarchy) with a Faction of its own, taken over from
-- the creature when both appear. Turned alone, the creature is struck by its own bites: its attack is still on the
-- other side. Whoever sets the side in the step of the spawn needs none of this: the attack takes it over.
local M = {}

local function turn_attacks(world, id, faction)
	for _, e in ipairs(world:entities()) do
		local h = e ~= id and world:get("ImpactHierarchy", e)
		local f = h and (h.parentImpactId == id or h.rootImpactId == id) and world:get("Faction", e)
		if f then f.faction = faction end
	end
end

-- Puts creature `id` and its attacks on side `faction`; returns the side it was on, or nil: it has none.
function M.turn(world, id, faction)
	local f = world:get("Faction", id)
	if not f then return nil end
	local was = f.faction
	f.faction = faction
	local ok, err = pcall(turn_attacks, world, id, faction)
	if not ok then emf.log("the attacks of creature " .. id .. " keep their side: " .. tostring(err)) end
	return was
end

return M
