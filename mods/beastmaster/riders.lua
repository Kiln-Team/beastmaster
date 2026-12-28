-- The wild animals of Riders of Embervale (kiln-warhorse), a Kiln mod with mounts: it has its own way to tame them, and it
-- drops every hit of a player's helper on them. So no beast is ever sent at one: not by Attack, nor in any mode, also after its
-- owner's own hit (pack.lua's M.protected, P:spared). A hit that strikes one all the same is not dealt in its owner's name
-- (P:credit, P:strike): that costs them its trust. Known by the animation graph their template
-- runs, as its cooked files name them (1.0.0-beta.3); its ids follow from its names. Without that mod nothing has one.
local M = {}

M.GRAPHS = {
	["e73569b4-d215-5fee-930d-5f7e34f80298"] = true,  -- horses, every colour
	["c2efc541-7dee-5edb-958b-46e66fa05fec"] = true,  -- the winged horse
	["dfcc7ec4-e83f-530e-8489-7988552d6aed"] = true,  -- foxes
	["3fcf2b07-de1c-54ea-a4e1-43f127edbbf5"] = true,  -- the leopard
	["ad2d3c65-7eaf-549e-b408-557d7214a9bb"] = true,  -- the crocodile
	["5ad59d8c-30f9-5c74-8d68-d8285d9d7eec"] = true,  -- the scorpion
	["6631bfd3-2c8a-5890-8494-9a01ed1911af"] = true,  -- the turtle
	["d7a9c734-6f5a-5123-9c5b-5b3a9d5641d7"] = true,  -- the dragons
}

return M
