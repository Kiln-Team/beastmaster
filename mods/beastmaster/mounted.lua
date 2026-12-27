-- A player on a mount, any mod's: Kiln seats a rider on a creature by tying them to it, and the game counts them as
-- falling for the whole ride (Kiln: docs/kiln/services/ride-seats.md). So how a rider moves is read from the mount.
-- (The mod Necromancer, in EMF, has its own copy: mods/necromancer/mounted.lua.)
local M = {}

-- What ties an entity to another: a seat on the creature itself (all of Kiln's seats but those on a server slot), and a
-- seat on one of its slots.
local TIES = { "EntityAttachment", "ServerSlotAttachment" }

local function read(world, component, id)
	return world:get(component, id)
end

-- The movement state (DynamicLocomotion.state) of the creature player `p` sits on, and its entity id; nil when they sit on
-- none (tied to a thing, or to nothing). A component of another size, after a game update, is no mount and no error.
function M.state(world, p)
	for _, name in ipairs(TIES) do
		local ok, tie = pcall(read, world, name, p)
		local on = ok and tie and tie.attachedToEntityId or 0
		if on ~= 0 then
			local moves, loc = pcall(read, world, "DynamicLocomotion", on)
			if moves and loc then return loc.state, on end
		end
	end
	return nil
end

return M
