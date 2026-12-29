"""Make an EML content mod that adds new RenderModels and creature templates that use them.

  python tools/models/make_mod.py pack.json [--leave-out <creature name>]... [--empty-packs <folder>]

--leave-out builds the pack without that creature (one whose licence is not settled), its files removed from the out
folder; the mod's description is the pack's and each kept creature's own "description" (its sentence and credit).
--empty-packs builds nothing: it writes the empty packs that go with this one into <folder> (see "packs").

pack.json ("binary": true beside "id": texture levels and render data go into files under bin/ that EML reads with
io.read_to_string, about a third of the size of Lua text):
  {
    "id": "my_beasts", "title": "My beasts", "out": "content/my_beasts",
    "creatures": [
      {
        "name": "beast_wolf",                         # debugName of the new model; also the Lua module names
        "description": "And a wolf.",                 # optional: added to the mod's description while it is in it
        "glb": "beast.glb",                           # a skinned glb (bones named jNNN...; its corners share their
                                                      #   normals over texture seams: shared_normals.py), or
        "game_dump": "<survey>/dump/pet_dog_01",      # a dumped game model (<stem>.json + .render.bin): round trip
        "hierarchy": "<survey>/hierarchies/<guid>.json",   # the skeleton the glb is skinned to (needed with glb)
        "closed": 1.0,                                # optional: refuse a skin with a hole of more cm2 (holes.py)
        "source_model_guid": "...",                   # the game model whose materials and other fields are kept
        "source_model_json": "<survey>/dump/pet_dog_01.json",  # a dumped record with the same material list
        "source_template": "Animal_Wildlife_Dog_04_black_AG2",  # behaviour, stats, animations
        "template_name": "Beast_Wolf",
        "model_guid": "...", "template_guid": "...",  # FIXED forever once shared (saves refer to them)
        "faction": "PlayerAlly",                      # optional: another Faction
        "texture": {"albedo_dir": "tex/wolf", "slot": 0, "flat_size": 128},  # optional: our albedo (albedo_mipNN.png)
        "texture_of": "wolf",                         # or: wears the texture of that earlier creature of the pack
                                                      #   and, where the folder has them, normal_mipNN.png,
                                                      #   material_mipNN.png (blender/material_maps.py) and
                                                      #   emissive_mipNN.png; more keys: "A texture's emissive map"
        "more_textures": [{"albedo_dir": "tex/armour", "slot": 1}],  # optional: ours for more material slots, each
                                                      #   with the keys of "texture"; or {"slot": 1, "texture_of":
                                                      #   "wolf"}: what that earlier creature wears in that slot;
                                                      #   more keys: "New colours on another texture's maps"
        "template_add": [{"type": "ScaleComponent", "value": {"uniformScale": 1.4}}],  # optional: whole components
        "template_set": {"DamageMod": {"dataStorage[2]": {"mul": 1.5}}},  # optional: fields (a value or {"mul": n})
        "template_drop_sub_entities": ["<template guid>"],  # optional: sub-entities of the source template (a
                                                      #   weapon in the hand) the creature does not get
        "attacks": {                                  # optional: its own copy of the source template's arsenal
          "arsenal_guid": "...",                      #   FIXED forever
          "sequences": {"<attack sequence guid>": {   #   attacks that play a copy of their sequence, every event
            "guid": "...",                            #   moved by [old s, new s] anchors from [0, 0] (after the last:
            "times": [[0, 0], [0.53, 0.94], [2.4, 3.03]]}}  # by its shift): hits that land when our swings do
        },
        "clip_speeds": {                              # optional: a walk and run at a pace of its own: a small
          "graph": "<guid>", "graph_guid": "...",     #   creature on a bigger one's skeleton. The game's animation
          "speeds": {"<clip guid>": 1.5}              #   graph and its copy's GUID (FIXED forever), in which these
        },                                            #   clips play that much faster; several may share one
        "own_proportions": {                          # optional: a skeleton of its own (own_creature.py), with
          "sidecar": "panther_own.json",              #   blender/fit_to_game_skeleton.py --own-proportions's sidecar
          "skeleton_guid": "...",                     #   the skeleton copy's GUID (FIXED forever)
          "reference_clip": "<clips>/sabretooth_<guid>.json",  # a game clip whose first frame stands (the idle),
                                                      #   or "rest" (a creature made in the game's rest pose)
          "clips": "<clips>/sabretooth_*.json",       #   every game clip the graph plays (EML dumps <owner>_<guid>.json)
          "graph": "<guid>", "graph_guid": "...",     #   the game's animation graph and its copy's GUID
          "paws": true,                               #   optional: front paws that roll (paw_motion.py; checked by
                                                      #   paw_check.py), with "sidecar": "game" for no other change
          "lids": {                                   #   optional: eyes that shut in the sleep (lid_motion.py): the
            "joints": {"30": {"move": [0, 0, 0.01]}}, #   way ("move", metres) and turn ("turn", degrees, "about" a
            "clips": {"<clip guid>": [[1.8, 0], [2.3, 1]]}}  # place) of still lid joints, and how far they are shut
        },                                            #   at which second of which clip; with "sidecar": "game" only
                                                      #   these clips are copied, the others stay the game's;
                                                      #   also "speeds" (as in clip_speeds) and "stand_clip" (see there);
                                                      #   {"of": "<earlier creature>", "graph_guid", "speeds"}: that
                                                      #   one's skeleton and clips, stored once (colour versions)
        "new_skeleton": {                             # optional, instead: the glb's own skeleton and animations
          "scale": 0.5,                               #   (new_creature.py; "glb" then needs no jNNN bone names)
          "skeleton_guid": "...",                     #   FIXED forever; the clips' GUIDs follow from it
          "graph": "<guid>", "graph_guid": "...",     #   the game's animation graph and its copy's GUID
          "clips": {"walk": {"animation": "Walk", "loop": true}},   # our clips: the glb's animations
          "roles": {"<game clip guid>": "walk"},      #   our clip wherever the graph plays that game clip
          "default_role": "walk",                     #   our clip for every other game clip of the graph
          "slots": {"Head": "Head", "Pelvis": "Hips"},#   the graph's slots: our joints (others: the root)
          "model_glb": "wolf_palette.glb",            #   optional: the model from a retextured copy (new_creature.py)
          "widen": 1.2,                               #   optional: the model this much wider across the body
          "sleep_in_idle": true                       #   optional: the graph copy gets up with the clip that ends
                                                      #   the sleep (WAKE_LUA); a graph with the wolf's sleep states
        }
      }
    ],
    "props": [                                        # optional: still models with no template of their own
      {
        "name": "beastmaster_stable",                 # debugName of the model; also the Lua module names
        "glb": "stable.glb",                          # a glb without a skeleton (gltf_in.load_static_groups)
        "source_model_guid": "...", "source_model_json": "<dump>.json",  # a game model whose record and materials
        "model_guid": "...",                          # FIXED forever once shared   are kept
        "width": 4.0, "yaw": 0, "material": 2,        # fitted to this width (metres), turned, every mesh in one slot
        "texture": {"albedo_dir": "tex/stable", "slot": 2},  # optional, as a creature's, or instead:
        "materials": {"0": "<game material GUID>"}    # each slot wears a game material (blender/game_materials.py);
                                                      #   "name:<debugName>" finds it by name; a creature may name
                                                      #   one too, for a slot its texture does not replace
      }
    ],
    "icons": {"falchion": "icons/falchion"},          # optional: item pictures (albedo_mipNN.png, 256 down to 1) as
                                                      # icon_<name>.lua for a content script's set_icon
    "content_scripts": ["beastmaster_stable.lua"]     # optional: Lua files run after the creatures with EMF's helper
  }
Relative paths are relative to pack.json. Missing GUIDs are generated and written back into pack.json.

New colours on another texture's maps (a creature's "texture" or one of its "more_textures": worn armour, say):
  "maps_of": "wolf"                      the maps besides the albedo (normal, material, flat ones) are those of the
                                         texture this earlier creature of the pack has of its own in the same slot;
                                         albedo_dir has albedo_mipNN.png only. Our material is a copy of that one's:
                                         the maps are neither written nor stored a second time.
  "size": 512                            any texture: the width of the first level taken from the folder (default:
                                         its largest). An albedo may be smaller than the maps it goes with.

Packs that became one ("packs": ["bear.json"] beside "id"): pack files beside this one whose creatures, props, icons and
content scripts are built into it, each kept in its own file with its old "id". Their GUIDs stay, so nothing changes for
a save. A download with the joined pack needs an empty pack for each old id (--empty-packs; "empty_version" in the old
file, above every version that was full), or a player who updates keeps the full old one beside it: nothing removes a pack
that a newer download lacks. Where that happens all the same, the joined pack leaves out what the old one adds and says
so. A script that both files list ("content_scripts") runs once and has to look for itself.

A texture's emissive map (what glows; a creature's or a prop's "texture"):
  emissive_mipNN.png in albedo_dir       8-bit levels like the other maps: at most 1.0 in linear light (EML reads the
                                         8 bits as sRGB), a faint glow
  "emissive_float": "glow_linear.npy"    instead: a linear float picture, values above 1.0 kept (a peak of 3 to 4
                                         glows by day). A NumPy file of shape (side, side, 3), rows from the bottom
                                         (as Blender keeps pixels), the side a power of two. make_mod.py box filters
                                         it and writes every level as BC6H unsigned float blocks (emissive_bc6h.py,
                                         needs NumPy); the mod puts them into the texture as they are.
  "blocks": true                         the albedo, normal and material levels are encoded at build time
                                         (texture_blocks.py, needs NumPy and Pillow) and go into the texture as they
                                         are: the mods are applied faster. Without it EML encodes the PNG levels.
  "emissive_size": 1024                  with emissive_float: the first level's side (default: the file's)
  "emissive_donor": "<material GUID>"    a game material whose images include an emissive map, or "name:<debugName>".
                                         Our material is a copy of the source model's material in the slot; where that
                                         one has no emissive image (the game's bows, staffs and wands), it is a copy of
                                         the donor instead (seen in game on skinned and chain meshes with the material
                                         of wpn_dagger_t7_common_01). A source material that has one is used as it is.
An emissive map on a material without an emissive image and no donor is not written: the mod warns when it is
applied ("has no emissive image") and the model keeps the source material. The game's emissive images are
BC6H_ufloat_block; float levels for an image of another format are refused the same way.
A content script (lowercase letters, digits and _) is copied into the mod as content_<name>.lua with
content/lib/emf_content.lua (docs/modding/content.md in EMF) next to it; one that fails when the mod is applied is logged and
the creatures stay.
Component names without "::" are keen::ecs:: ones. template_set field paths are names and 0-based [n] indices
(dataStorage[2] is the third value). template_add replaces a component the template has already. A creature with
own_proportions needs "hierarchy" (the game skeleton's dump); its clips and graph copy are made at build time from the
dumps, and a clip or graph a game update removed is skipped (logged) when the mod is applied. A creature with
new_skeleton gets a whole skeleton (made from the source model's skeleton record, every array replaced), its clips and
a graph copy whose every clip reference is ours; a graph with IK chains or foot IK is refused (they name the game
skeleton's joints).
"""
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import uuid
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import encode  # noqa: E402
import gltf_in  # noqa: E402
import holes  # noqa: E402
import new_creature  # noqa: E402
import own_creature  # noqa: E402
import paw_check  # noqa: E402
import rendermodel as rm  # noqa: E402
import shared_normals  # noqa: E402

NAME = re.compile(r"^[a-z][a-z0-9_]{0,47}$")


def lua_value(v, indent=""):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v) if v == v else "0.0"
    if isinstance(v, str):
        return '"%s"' % v.replace("\\", "\\\\").replace('"', '\\"')
    if isinstance(v, (list, tuple)):
        if not v:
            return "{}"
        if all(not isinstance(x, (dict, list, tuple)) for x in v):
            return "{" + ", ".join(lua_value(x) for x in v) + "}"
        inner = indent + "  "
        return "{\n" + ",\n".join(inner + lua_value(x, inner) for x in v) + "\n" + indent + "}"
    if isinstance(v, dict):
        return "{" + ", ".join("%s = %s" % (k if LUA_NAME.match(k) else "[%s]" % lua_value(k), lua_value(x, indent))
                               for k, x in v.items()) + "}"
    raise TypeError(type(v))


LUA_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def lua_bytes(data):
    """Bytes as a Lua string literal: printable ASCII as is, everything else as a 3-digit decimal escape."""
    out = []
    for c in data:
        if 32 <= c < 127 and c not in (34, 92):
            out.append(chr(c))
        else:
            out.append("\\%03d" % c)
    return '"' + "".join(out) + '"'


MOD_LUA = r'''-- %(title)s: an EML data patch made by EMF's tools/models/make_mod.py.
-- It adds new render models and creature templates that use them. Spawn one with EMF: spawn <template guid>
-- (the GUIDs are in creatures.lua). The GUIDs are fixed: keep them when you change a model, or saves and other
-- mods lose track of it.
if not loader.features.patch then
	return
end

local function log(...) print("%(id)s:", ...) end
-- a part that could not be added: EML's warn, so the build's reply lists it and EMF tells the player
local function problem(...) (warn or print)("%(id)s:", ...) end

local function fill(list, items)
	while #list > 0 do table.remove(list) end
	for _, item in ipairs(items) do table.insert(list, item) end
end

-- a resource of ours: a copy of `source` that write(data) changes, then read back from its own bytes. EML holds a Lua
-- reference for every struct a script puts in a list, and all packs together have a million of them; a record that was
-- read holds none. Lua does not collect the lists by itself in time, and each pass frees one level of them (record,
-- list, struct, its array).
local function make_record(kind, source, guid, write)
	local resource = game.assets.create_resource(source, kind, guid, 0)
	write(resource.data)
	local buf = buffer.create()
	buf:write_resource(kind, resource.data)
	resource.data = buf:read_resource(kind)
	for _ = 1, 4 do collectgarbage() end
end

-- a generated module whose data is copied: let Lua free it (EML's Lua has no global package table: then it stays)
local function unload(name)
	if package and package.loaded then package.loaded[name] = nil end
end

-- textures: a level's bytes in a block format; levels under 4 KB go into the mip tail (as in the game's own files)
local function block_bytes(format)
	if format:find("BC1") or format:find("BC4") then return 8 end
	return 16
end

-- block encoders work on 4x4 blocks: a level under 4x4 (2x2, 1x1) is encoded as a 4x4 image that repeats its pixels,
-- which gives the one block the game stores for such a level
local function at_least_4x4(img)
	if img.width >= 4 and img.height >= 4 then return img end
	local big = image.create(4, 4)
	for y = 0, 3 do
		for x = 0, 3 do
			local r, g, b, a = img:get_pixel(x %% img.width, y %% img.height)
			big:set_pixel(x, y, r, g, b, a)
		end
	end
	return big
end

local function write_texture(tex, levels)
	local format = tostring(tex.format)
	local chain, tail = buffer.create(), buffer.create()
	local starts, sizes, total = {}, {}, 0
	for i, img in ipairs(levels) do
		local enc = image.encode_texture(at_least_4x4(img), tex.format):to_string()
		starts[i], sizes[i] = total, #enc
		total = total + #enc
		chain:write_string(enc)
		if #enc < 4096 then tail:write_string(enc) end
	end
	local ranges = {}
	for i = 1, #levels do
		if sizes[i] >= 4096 then table.insert(ranges, { start = starts[i], count = total - starts[i] }) end
	end
	tex.width = levels[1].width
	tex.height = levels[1].height
	tex.levelCount = #levels
	tex.content.hash = game.assets.create_content(chain)
	local t = game.assets.create_content(tail)
	tex.mipTailContent.hash = t
	tex.mipTailContent.sortKey = t.hash2
	fill(tex.mipChainContentRanges, ranges)
	return format
end

-- the average colour of a game texture: its 1x1 level, the last block of its mip tail
local function average_color(tex)
	local data = game.assets.get_content(game.guid.from_content_hash(tex.mipTailContent.hash)):read_data():to_string()
	local block = data:sub(-block_bytes(tostring(tex.format)))
	local img = image.decode_texture(buffer.wrap(block), tex.format, 4, 4, 0)  -- one block decodes as 4x4
	return img:get_pixel(0, 0)
end

local function flat_levels(size, r, g, b, a)
	local levels, w = {}, size
	while true do
		local img = image.create(w, w)
		for y = 0, w - 1 do
			for x = 0, w - 1 do img:set_pixel(x, y, r, g, b, a) end
		end
		table.insert(levels, img)
		if w == 1 then break end
		w = w // 2
	end
	return levels
end

-- a game material by its debugName (a material's GUID is not in model_survey's dump; its name is). A name that
-- two materials share names neither: asking for it is an error that says so.
local materials_by_name
local function material_named(name)
	if not materials_by_name then
		materials_by_name = {}
		for _, r in ipairs(game.assets.get_resources_by_type("keen::RenderMaterialResource")) do
			local n = tostring(r.data.debugName)
			materials_by_name[n] = materials_by_name[n] == nil and tostring(r.guid) or false
		end
	end
	assert(materials_by_name[name] ~= false,
		"two game materials are named " .. tostring(name) .. ": name the one meant by its GUID")
	return materials_by_name[name]
end

-- a copy of the model's material in one slot: our albedo and the maps named in texture.maps (PNG levels), the other
-- maps flat at the source's average
local function make_material(c, m)
	local slot = m.materials[c.texture.slot + 1]
	local srcmat = game.assets.get_resource(tostring(slot.material), "keen::RenderMaterialResource")
	assert(srcmat, "the source material was not found")
	local mat = game.assets.create_resource(srcmat.data, "keen::RenderMaterialResource", c.texture.material_guid, 0).data
	local ours = { albedo = true }
	for _, kind in ipairs(c.texture.maps or {}) do ours[kind] = true end
	local done = {}
	for _, im in ipairs(mat.images) do
		local name = tostring(im.texture.debugName)
		local kind = name:find("albedo") and "albedo" or name:match("_([a-z]+)_map")
		if kind and ours[kind] then
			local levels = {}
			for _, png in ipairs(require(c.name .. "_" .. kind)) do
				table.insert(levels, image.decode(buffer.wrap(png), "png"))
			end
			done[#done + 1] = kind .. " " .. write_texture(im.texture, levels)
		else
			local r, g, b, a = average_color(im.texture)
			done[#done + 1] = string.format("flat %%s(%%d,%%d,%%d) %%s", kind or "?", r, g, b,
				write_texture(im.texture, flat_levels(c.texture.flat_size, r, g, b, a)))
		end
	end
	slot.material = c.texture.material_guid
	return table.concat(done, "; ")
end

local templates = {}
for _, t in ipairs(game.assets.get_resources_by_type("keen::ecs::TemplateResource")) do
	templates[t.data.name] = t
end
local registry = game.assets.get_resources_by_type("keen::GuidRegistryResource")[1]
local registered = {}
if registry then
	for _, g in ipairs(registry.data.guids) do registered[tostring(g)] = true end
end

-- a dedicated server's data has no render data (no keen::RenderModel at all, no materials): there a creature gets
-- everything but its model and material (its template still names the model, as the game's own templates do there)
local render_data
local function has_render_data()
	if render_data == nil then render_data = #game.assets.get_resources_by_type("keen::RenderModel") > 0 end
	return render_data
end

-- a model (a creature's or a prop's): a copy of the source model's record, then our geometry and our material; nil on a
-- dedicated server (no render data). Returns the model record and our record fields.
local function make_model(c)
	local data, m
	local src = game.assets.get_resource(c.source_model_guid, "keen::RenderModel")
	if not src then
		assert(not has_render_data(), c.name .. ": the source model was not found (the game changed?)")
		log(c.name .. ": no render data here (a dedicated server): the model and its material are left out")
	else
		-- c.geometry: this creature is another texture on an earlier creature's fitted model, whose files it uses
		local shape = c.geometry or c.name
		data = require(shape .. "_data")
		m = game.assets.create_resource(src.data, "keen::RenderModel", c.model_guid, 0).data
		m.debugName = c.geometry and c.name or data.debugName
		m.boundingBox = data.boundingBox
		m.boundingSphere = data.boundingSphere
		m.positionScale = data.positionScale
		m.positionOffset = data.positionOffset
		if data.wholeModelRadius > m.wholeModelRadius then m.wholeModelRadius = data.wholeModelRadius end
		fill(m.meshlets, {})
		fill(m.meshes, data.meshes)
		fill(m.lods, data.lods)
		fill(m.skinningMap, data.skinningMap)
		fill(m.blendShapes, {})
		m.blendShapeMask = 0
		-- the source's cloth simulation (the mage's robe, the knight's cape) runs over the source's own vertices: never on
		-- our geometry (seen in game: the lich and the bone golem glitched as they walked)
		if m.cloth ~= nil then
			local ok, err = pcall(function() m.cloth = nil end)
			if not ok then log(c.name .. ": the source's cloth could not be removed: " .. tostring(err)) end
		end
		m.jointCount = data.jointCount
		m.indexData = data.indexData
		m.meshletData = data.meshletData
		m.vertexData = data.vertexData
		m.skinningData = data.skinningData
		m.blendShapeData = data.blendShapeData
		m.renderData.hash = game.assets.create_content(buffer.wrap(require(shape .. "_blob")))
		-- a prop on the game's own materials: each slot names one (the game's art stays the game's)
		for _, s in ipairs(c.materials or {}) do
			local guid = s.material or material_named(s.material_name)
			assert(guid, "no game material named " .. tostring(s.material_name))
			m.materials[s.slot + 1].material = guid
			log(string.format("%%s: slot %%d wears the game material %%s", c.name, s.slot, tostring(guid)))
		end
		-- the texture of an earlier creature of the pack (a young one wears its grown one's coat)
		if c.wears then
			if game.assets.get_resource(c.wears.material_guid, "keen::RenderMaterialResource") then
				m.materials[c.wears.slot + 1].material = c.wears.material_guid
			else
				log(c.name .. ": the texture it shares was not made: it keeps the source material")
			end
		end
		if c.texture then
			local ok, result = pcall(make_material, c, m)
			log(c.name .. (ok and (": material " .. c.texture.material_guid .. ": " .. result)
				or (": texture failed, keeping the source material: " .. tostring(result))))
		end
	end
	return m, data
end

for _, c in ipairs(require("creatures")) do
	-- one creature that cannot be added (a game update) does not stop the others
	local ok, err = pcall(function()

	-- 1) the model
	local m, data = make_model(c)

	-- 1b) a skeleton of its own (new_skeleton): the whole skeleton, its own clips, and a copy of a game creature's
	-- animation graph whose every clip reference plays ours (a game clip carries the game skeleton's hash)
	if c.skeleton and c.skeleton.new then
		local GRAPH = "keen::anim_graph::runtime_graph::AnimationGraphResource2_0"
		local HIER = "keen::ModelHierarchyResource"
		local CLIP = "keen::JointAnimation"
		local NONE = "00000000-0000-0000-0000-000000000000"
		-- the graph first: without it nothing of this creature is changed (the creature is not added)
		local src_g = game.assets.get_resource(c.animation.graph, GRAPH)
		assert(src_g, "the game graph " .. c.animation.graph .. " was not found (the game changed?)")
		local gd = src_g.data
		assert(#gd.ikChains == 0 and gd.bipedFeetIkNodeId.value == 0 and gd.genericFeetIkNodeId.value == 0
			and tostring(gd.feetIKSettingsReference) == NONE,
			"the game graph " .. c.animation.graph .. " uses IK on its own skeleton's joints: it cannot play on ours")
		for _, node in ipairs(gd.nodeDefinitions) do
			if tostring(node.type):find("LayerBlend", 1, true) then
				assert(tostring(node.value.blendOptions.boneMask) == NONE, "the game graph " .. c.animation.graph ..
					" has a bone mask (it names its own skeleton's joints): it cannot play on ours")
			end
		end
		local sk = require(c.name .. "_skeleton")
		-- a game skeleton record holds ours, every array replaced: the source model's (without render data, the game
		-- graph's)
		local shape_h = tostring(m and m.hierarchy or gd.hierarchy)
		local src_h = game.assets.get_resource(shape_h, HIER)
		assert(src_h, c.name .. ": the game skeleton " .. shape_h .. " was not found")
		make_record(HIER, src_h.data, sk.guid, function(h)
			h.hierarchyId = sk.guid
			fill(h.jointNames, sk.jointNames)
			fill(h.jointParentIndices, sk.jointParentIndices)
			fill(h.unbendableJoints, {})
			fill(h.skinToJointMatrices, sk.skinToJointMatrices)
			fill(h.defaultPoseJoints, sk.defaultPoseJoints)
			local units = {}
			for i = 1, #sk.pose, 16 do units[#units + 1] = { data = { sk.pose:byte(i, i + 15) } } end
			fill(h.defaultPose.data, units)
			h.defaultPose.alignedJointCount = sk.alignedJointCount
			h.jointCount = sk.jointCount
		end)
		if m then
			m.hierarchy = sk.guid
			m.hierarchyJointCount = sk.jointCount
			-- per-joint data the source model keeps for its own skeleton (skinned bounds, colliders): not for ours
			for _, part in ipairs({ { m.skinnedTree, { "jointMatrix", "jointParent", "jointSpringData", "leafJoints",
				"inverseTransformTree" } }, { m.collider, { "spheres", "capsules", "instances" } }, { m.sdf, { "parts" } } }) do
				local obj = part[1]
				if obj ~= nil then
					for _, f in ipairs(part[2]) do
						if obj[f] ~= nil and #obj[f] > 0 then
							log(string.format("%%s: the source model's %%s (%%d) name its skeleton's joints: removed", c.name,
								f, #obj[f]))
							fill(obj[f], {})
						end
					end
				end
			end
		end
		-- our clips, each in a copy of a game clip's record with every field replaced
		local shape
		for old in pairs(c.animation.roles) do shape = shape or game.assets.get_resource(old, CLIP) end
		assert(shape, c.name .. ": none of the game clips the pack names was found (the game changed?)")
		local seconds, made = {}, 0
		for _, cl in ipairs(require(c.name .. "_clips")) do
			make_record(CLIP, shape.data, cl.guid, function(anim)
				anim.hierarchyHash, anim.jointCount = cl.hierarchyHash, cl.jointCount
				anim.positionFactor, anim.positionTangent, anim.scaleFactor = cl.positionFactor, cl.positionTangent,
					cl.scaleFactor
				anim.fps, anim.frameCount, anim.flags = cl.fps, cl.frameCount, cl.flags
				fill(anim.headers, cl.headers)
				local bytes = {}
				for i = 1, #cl.bytes, 16 do bytes[#bytes + 1] = { data = { cl.bytes:byte(i, i + 15) } } end
				fill(anim.data, bytes)
			end)
			seconds[cl.guid] = cl.frameCount / cl.fps
			made = made + 1
		end
		unload(c.name .. "_clips")
		-- the graph copy: every clip reference plays our clip for its role, with our clip's length; the slots point
		-- at our joints. rootMotionAnimation and the animation hashes stay the game's (how far a clip moves the
		-- creature; the hashes key the game clip's events)
		local g = game.assets.create_resource(gd, GRAPH, c.animation.graph_guid, 0).data
		g.hierarchy = sk.guid
		-- a node whose clips are offsets (animationContentAdditive) adds them to the pose: it plays an offset of ours
		-- (a whole pose there would double every joint's scale)
		local ours, offset_swaps, defaulted, seen = 0, 0, {}, {}
		local function swap(obj, field, length, offsets)
			local old = tostring(obj[field])
			if old == "nil" or old == NONE then return end
			local new = c.animation.roles[old]
			if not new then
				new = c.animation.default
				if not seen[old] then
					seen[old] = true
					defaulted[#defaulted + 1] = old
				end
			end
			if offsets and not c.animation.offsets[new] then
				new = c.animation.zero
				offset_swaps = offset_swaps + 1
			end
			obj[field] = new
			ours = ours + 1
			if length then obj[length] = seconds[new] end
		end
		for _, node in ipairs(g.nodeDefinitions) do
			local t = tostring(node.type)
			if t:find("SampleAnimationClip", 1, true) or t:find("BlendSpace", 1, true) then
				local offsets = node.value.animationContentAdditive == true
				swap(node.value, "additiveReferenceAnimation", nil, offsets)
				swap(node.value, "additiveReferenceAnimationGenderAlternative", nil, offsets)
				if t:find("SampleAnimationClip", 1, true) then
					swap(node.value, "animation", "animationDuration", offsets)
					swap(node.value, "animationGenderAlternative", nil, offsets)
				else
					for _, it in ipairs(node.value.items) do
						swap(it, "animation", "animationDuration", offsets)
						swap(it, "animationGenderAlternative", nil, offsets)
					end
				end
			end
		end
		for i, j in ipairs(sk.slots) do g.slotBoneIndexMapping[i] = j end
		unload(c.name .. "_skeleton")
		log(string.format("%%s: new skeleton %%s (%%d joints), %%d clips, graph %%s: %%d clip references ours, %%d by default (%%s), %%d in offset nodes: the zero offset",
			c.name, sk.guid, sk.jointCount, made, c.animation.graph_guid, ours, #defaulted, table.concat(defaulted, " "),
			offset_swaps))
	elseif c.skeleton then
		-- 1c) own_proportions: a copy of the game skeleton fitted to the creature, the game creature's clips
		-- retargeted to it, and a copy of its animation graph that plays them
		-- the graph first: without it nothing of this creature is changed (the creature is not added)
		local GRAPH = "keen::anim_graph::runtime_graph::AnimationGraphResource2_0"
		local src_g = game.assets.get_resource(c.animation.graph, GRAPH)
		assert(src_g, "the game graph " .. c.animation.graph .. " was not found (the game changed?)")
		local sk = require(c.name .. "_skeleton")
		local src_h = game.assets.get_resource(sk.source, "keen::ModelHierarchyResource")
		assert(src_h, c.name .. ": the game skeleton " .. sk.source .. " was not found (the game changed?)")
		local n = #sk.joints
		make_record("keen::ModelHierarchyResource", src_h.data, sk.guid, function(h)
			h.hierarchyId = sk.guid
			assert(h.jointCount == n, c.name .. ": the game skeleton has " .. tostring(h.jointCount) .. " joints, ours " .. n)
			-- the default pose vectors: rotations, then positions, then scales, each padded to a multiple of 4 joints
			local a = h.defaultPose.alignedJointCount
			for i, j in ipairs(sk.joints) do
				local d = h.defaultPoseJoints[i]
				d.orientation.x, d.orientation.y, d.orientation.z, d.orientation.w = j.q[1], j.q[2], j.q[3], j.q[4]
				d.position.x, d.position.y, d.position.z = j.t[1], j.t[2], j.t[3]
				h.defaultPose.data[i] = { data = j.qb }
				h.defaultPose.data[a + i] = { data = j.tb }
				local b = h.skinToJointMatrices[i]
				for _, col in ipairs({ "x", "y", "z" }) do
					for _, k in ipairs({ "x", "y", "z" }) do b.rot[col][k] = j.ibm.rot[col][k] end
				end
				b.pos.x, b.pos.y, b.pos.z = j.ibm.pos.x, j.ibm.pos.y, j.ibm.pos.z
			end
		end)
		if m then m.hierarchy = sk.guid end
		local map, made = {}, 0
		for _, cl in ipairs(require(c.name .. "_clips")) do
			local src_c = game.assets.get_resource(cl.source, "keen::JointAnimation")
			if not src_c then  -- a game update removed it: the graph copy keeps the game's (same skeleton hash)
				log(string.format("%%s: the game clip %%s is gone: it stays the game's", c.name, cl.source))
			else
				make_record("keen::JointAnimation", src_c.data, cl.guid, function(anim)
					anim.positionFactor, anim.positionTangent, anim.scaleFactor = cl.positionFactor, cl.positionTangent,
						cl.scaleFactor
					anim.fps, anim.frameCount, anim.flags = cl.fps, cl.frameCount, cl.flags
					fill(anim.headers, cl.headers)
					local units = {}
					for i = 1, #cl.bytes, 16 do units[#units + 1] = { data = { cl.bytes:byte(i, i + 15) } } end
					fill(anim.data, units)
				end)
				map[cl.source] = cl.guid
				made = made + 1
			end
		end
		unload(c.name .. "_clips")
		local g = game.assets.create_resource(src_g.data, GRAPH, c.animation.graph_guid, 0).data
		g.hierarchy = sk.guid
		local ours, left = 0, 0
		local function swap(obj, field)
			local old = tostring(obj[field])
			if map[old] then
				obj[field] = map[old]
				ours = ours + 1
			elseif old ~= "nil" and old ~= "00000000-0000-0000-0000-000000000000" then
				left = left + 1
			end
		end
		for _, node in ipairs(g.nodeDefinitions) do
			local t = tostring(node.type)
			-- rootMotionAnimation is left alone: it names a keen::RootMotionAnimation (how far a clip moves the
			-- creature), a resource of its own that shares the clip's GUID
			if t:find("SampleAnimationClip", 1, true) then
				for _, f in ipairs({ "animation", "animationGenderAlternative", "additiveReferenceAnimation",
					"additiveReferenceAnimationGenderAlternative" }) do swap(node.value, f) end
			elseif t:find("BlendSpace", 1, true) then
				swap(node.value, "additiveReferenceAnimation")
				swap(node.value, "additiveReferenceAnimationGenderAlternative")
				for _, it in ipairs(node.value.items) do
					swap(it, "animation")
					swap(it, "animationGenderAlternative")
				end
			end
		end
		log(string.format("%%s: skeleton %%s (%%d joints), %%d clips, graph %%s: %%d clip references ours, %%d left as the game's",
			c.name, sk.guid, n, made, c.animation.graph_guid, ours, left))
	end

	-- 2) the creature: a copy of the source template, pointing at the new model
	local source = templates[c.source_template]
	assert(source, c.name .. ": the source template " .. c.source_template .. " was not found (the game changed?)")
	local tpl = game.assets.create_resource(source.data, "keen::ecs::TemplateResource", c.template_guid, 0).data
	tpl.name = c.template_name
	local set = false
	for _, comp in ipairs(tpl.components) do
		if comp.type == "keen::ecs::ModelResource" then
			comp.value.model = c.model_guid
			set = true
		end
	end
	assert(set, c.name .. ": the source template has no ModelResource")
	if c.animation then
		local found = false
		for _, comp in ipairs(tpl.components) do
			if comp.type == "keen::ecs::AnimationGraphResourceComponent2" then
				if tostring(comp.value.animationGraph) ~= c.animation.graph then
					log(string.format("%%s: the source template's graph is %%s, not %%s: it plays the copy anyway", c.name,
						tostring(comp.value.animationGraph), c.animation.graph))
				end
				comp.value.animationGraph = c.animation.graph_guid
				found = true
			end
		end
		assert(found, c.name .. ": the source template has no AnimationGraphResourceComponent2")
	end
	if c.faction then
		for _, comp in ipairs(tpl.components) do
			if comp.type == "keen::ecs::Faction" then comp.value.faction = c.faction end
		end
	end

	-- 3) extra components (a whole component; one the template has already is replaced), then field edits
	for _, add in ipairs(c.template_add or {}) do
		local replaced = false
		for i, comp in ipairs(tpl.components) do
			if comp.type == add.type then
				tpl.components[i] = add
				replaced = true
			end
		end
		if not replaced then table.insert(tpl.components, add) end
	end
	for _, ref in ipairs(c.template_drop_sub_entities or {}) do
		local dropped = false
		for _, comp in ipairs(tpl.components) do
			if comp.type == "keen::ecs::SubEntities" then
				local kept = {}
				for _, sub in ipairs(comp.value.subEntities) do
					if tostring(sub.templateRef):lower() == ref then dropped = true else kept[#kept + 1] = sub end
				end
				if dropped then comp.value.subEntities = kept end
			end
		end
		if not dropped then
			log(c.name .. ": the template has no sub-entity " .. ref .. " (the game changed?): none left out")
		end
	end
	for _, e in ipairs(c.template_set or {}) do
		local done = false
		for _, comp in ipairs(tpl.components) do
			if comp.type == e.component then
				local obj = comp.value
				for i = 1, #e.path - 1 do obj = obj[e.path[i]] end
				local key = e.path[#e.path]
				if e.mul then obj[key] = obj[key] * e.mul else obj[key] = e.value end
				done = true
			end
		end
		if not done then log(c.name .. ": the template has no " .. e.component .. " (the game changed?): not set") end
	end

	-- 3b) attacks: a copy of the template's arsenal (the game's own creatures keep theirs) whose attacks play copies
	-- of their sequences with every event moved by the anchors, so the hits land when this creature's swings do
	if c.attacks then
		local ref
		for _, comp in ipairs(tpl.components) do
			if comp.type == "keen::ecs::EnemyArsenalReference" then ref = comp.value end
		end
		assert(ref, c.name .. ": the source template has no EnemyArsenalReference (no attacks to retime)")
		local areg = game.assets.get_resources_by_type("keen::enemy::EnemyArsenalRegistryResource")[1]
		assert(areg, c.name .. ": the game has no enemy arsenal registry (the game changed?)")
		local from = tostring(ref.arsenal)
		local src
		for _, a in ipairs(areg.data.arsenals) do
			if tostring(a.guid) == from then src = a end
		end
		assert(src, c.name .. ": the arsenal " .. from .. " is not in the registry (the game changed?)")
		local seqs = {}
		for old in pairs(c.attacks.sequences) do
			seqs[old] = game.assets.get_resource(old, "keen::actor::ActorSequenceResource")
			assert(seqs[old], c.name .. ": the sequence " .. old .. " was not found (the game changed?)")
		end
		table.insert(areg.data.arsenals, src)
		local copy = areg.data.arsenals[#areg.data.arsenals]
		copy.guid = c.attacks.arsenal_guid
		assert(tostring(src.guid) == from, c.name .. ": copying the arsenal changed the game's own")
		local retimed = 0
		for _, atk in ipairs(copy.attacks) do
			local s = c.attacks.sequences[tostring(atk.description.actionSequence)]
			if s then
				atk.description.actionSequence = s.guid
				retimed = retimed + 1
			end
		end
		local function moved(times, t)
			local last = times[#times]
			if t >= last[1] then return t + (last[2] - last[1]) end
			for i = 1, #times - 1 do
				local a, b = times[i], times[i + 1]
				if t < b[1] then
					return math.floor(a[2] + ((t - a[1]) * (b[2] - a[2]) + (b[1] - a[1]) // 2) // (b[1] - a[1]))
				end
			end
		end
		local function field(v, k)  -- an event without the field (a proxy may raise instead of giving nil)
			local ok, x = pcall(function() return v[k] end)
			if ok then return x end
		end
		for old, s in pairs(c.attacks.sequences) do
			local d = game.assets.create_resource(seqs[old].data, "keen::actor::ActorSequenceResource", s.guid, 0).data
			d.resourceId = s.guid
			for _, sub in ipairs(d.subSequences) do
				sub.length.value = moved(s.times, sub.length.value)
				for _, ev in ipairs(sub.events) do
					local tm, dur = field(ev.value, "time"), field(ev.value, "duration")
					if tm then
						local t = tm.value
						local nt = moved(s.times, t)
						if dur then dur.value = moved(s.times, t + dur.value) - nt end
						tm.value = nt
					end
				end
			end
		end
		-- the game plays only the sequences its actor sequence collection lists: list each copy where its source is
		local coll = game.assets.get_resources_by_type("keen::ActorSequenceCollectionResource")[1]
		local listed = 0
		if coll then
			local has = {}
			for _, g in ipairs(coll.data.sequences) do has[tostring(g)] = true end
			for old, s in pairs(c.attacks.sequences) do
				if has[old] then
					table.insert(coll.data.sequences, s.guid)
					listed = listed + 1
				end
			end
		end
		log(string.format("%%s: %%d sequence copies listed in the game's sequence collection", c.name, listed))
		ref.arsenal = c.attacks.arsenal_guid
		log(string.format("%%s: arsenal %%s (a copy of %%s): %%d of %%d attacks retimed", c.name,
			c.attacks.arsenal_guid, from, retimed, #copy.attacks))
	end

	-- 4) the GUID registry: if the game lists the source template there, list ours too
	if registry and registered[tostring(source.guid)] then
		table.insert(registry.data.guids, c.template_guid)
	end
	if m then
		log(string.format("added %%s: model %%s (%%d meshes), template %%s %%s", c.name, c.model_guid, #data.meshes,
			c.template_name, c.template_guid))
	else
		log(string.format("added %%s: no model here (no render data), template %%s %%s", c.name, c.template_name,
			c.template_guid))
	end
	end)
	if not ok then problem(c.name .. ": not added: " .. tostring(err)) end
end
'''


SEGMENT = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)((?:\[\d+\])*)$")


def component_type(name):
    """"DamageMod" -> "keen::ecs::DamageMod"; a full type name stays as it is."""
    return name if "::" in name else "keen::ecs::" + name


def field_path(text):
    """"dataStorage[2]" -> ["dataStorage", 3]: dotted field names, 0-based [n] indices (as the game's docs write
    them) turned into Lua's 1-based ones."""
    path = []
    for part in text.split("."):
        m = SEGMENT.match(part)
        if not m:
            raise SystemExit("template_set field '%s': use names and [n] indices, like dataStorage[2] or a.b" % text)
        path.append(m.group(1))
        path.extend(int(i) + 1 for i in re.findall(r"\[(\d+)\]", m.group(2)))
    return path


def finish_groups(c, groups):
    """The light runs on over a body's texture seams (shared_normals.py); a game model is rebuilt as it is. Returns
    the number of corners that got another normal."""
    return 0 if c.get("game_dump") else shared_normals.share(groups)


def shared_geometry(creatures):
    """{name: earlier creature's name} for the creatures that are the very same fitted model as an earlier one (the
    same glb on the same skeleton and source model, as a colour version is): their model data is written once."""
    first, shared = {}, {}
    for c in creatures:
        own = c.get("own_proportions") or {}
        if c.get("game_dump") or c.get("new_skeleton") or not c.get("glb") or own and not (own.get("of") or any(
                (d.get("own_proportions") or {}).get("of") == c["name"] for d in creatures)):
            continue
        key = tuple(os.path.normpath(c[k]) if c.get(k) else None
                    for k in ("glb", "hierarchy", "source_model_json")) + (own.get("of") or (c["name"] if own else None),)
        if key in first:
            shared[c["name"]] = first[key]
        else:
            first[key] = c["name"]
    return shared


GUID_TEXT = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")


def listing_entry(c):
    """What the generated mod.lua needs to know about one creature (creatures.lua)."""
    entry = {k: c[k] for k in ("name", "model_guid", "template_guid", "source_model_guid",
                               "source_template", "template_name")}
    if c.get("faction"):
        entry["faction"] = c["faction"]  # e.g. "PlayerAlly": the creature never attacks players
    if c.get("materials"):  # slots that wear another game material (a fur atlas for blender/fur_cards.py)
        entry["materials"] = material_slots(c["name"], c["materials"])
        if c.get("texture") and int(c["texture"].get("slot", 1)) in [s["slot"] for s in entry["materials"]]:
            raise SystemExit("%s: slot %d has a game material and our texture: one of them" %
                             (c["name"], int(c["texture"].get("slot", 1))))
    if c.get("template_add"):
        entry["template_add"] = [{"type": component_type(a["type"]), "value": a["value"]} for a in c["template_add"]]
    if c.get("template_set"):
        entry["template_set"] = [set_entry(component_type(comp), field_path(f), v)
                                 for comp, fields in c["template_set"].items() for f, v in fields.items()]
    if "template_drop_sub_entities" in c:
        refs = c["template_drop_sub_entities"]
        if not (isinstance(refs, list) and refs and all(isinstance(r, str) and GUID_TEXT.match(r) for r in refs)):
            raise SystemExit("%s: template_drop_sub_entities is a list of template GUIDs" % c["name"])
        entry["template_drop_sub_entities"] = [r.lower() for r in refs]
    if c.get("attacks") is not None:
        entry["attacks"] = attacks_entry(c["name"], c["attacks"])
    if c.get("clip_speeds"):
        entry["animation"] = speeds_entry(c)
    if c.get("own_proportions"):
        op = c["own_proportions"]
        if op.get("of") and not op.get("skeleton_guid"):
            raise SystemExit("%s: own_proportions: \"of\" names no earlier creature with own_proportions of its own"
                             % c["name"])
        missing = [k for k in OWN_KEYS if not op.get(k)]
        if missing:
            raise SystemExit("%s: own_proportions needs %s" % (c["name"], ", ".join(missing)))
        if not c.get("hierarchy"):
            raise SystemExit("%s: own_proportions needs \"hierarchy\" (the game skeleton's dump)" % c["name"])
        entry["skeleton"] = {"guid": op["skeleton_guid"]}
        entry["animation"] = {"graph": op["graph"], "graph_guid": op["graph_guid"]}
        if op.get("of"):
            entry["skeleton"]["of"] = op["of"]
        if op.get("speeds"):
            entry["animation"]["own_speeds"] = checked_speeds(c["name"], op["speeds"])
    if c.get("new_skeleton"):
        if c.get("own_proportions"):
            raise SystemExit("%s: own_proportions or new_skeleton, not both" % c["name"])
        cfg = c["new_skeleton"]
        new_creature.check(cfg, c["name"])
        roles, default = new_creature.roles(cfg)
        entry["skeleton"] = {"guid": cfg["skeleton_guid"], "new": True}
        entry["animation"] = {"graph": cfg["graph"], "graph_guid": cfg["graph_guid"], "roles": roles,
                              "default": default, "zero": new_creature.clip_guid(cfg["skeleton_guid"], new_creature.ZERO),
                              "offsets": new_creature.offsets(cfg)}
        if cfg.get("sleep_in_idle"):
            entry["animation"]["sleep_in_idle"] = True
    return entry


def speeds_entry(c):
    """A creature's "clip_speeds" for the mod, checked: the game graph, its copy's GUID and {clip GUID: speed}."""
    cfg = c["clip_speeds"]
    if c.get("own_proportions") or c.get("new_skeleton"):
        raise SystemExit("%s: clip_speeds is for a creature on a game skeleton, not with own_proportions or new_skeleton"
                         % c["name"])
    for k in ("graph", "graph_guid"):
        if not GUID_TEXT.match(str(cfg.get(k))):
            raise SystemExit("%s: clip_speeds needs \"%s\" (a GUID)" % (c["name"], k))
    graph, copy = cfg["graph"].lower(), cfg["graph_guid"].lower()
    if graph == copy:
        raise SystemExit("%s: clip_speeds: the graph's copy needs a GUID of its own" % c["name"])
    if not cfg.get("speeds"):
        raise SystemExit("%s: clip_speeds needs \"speeds\" ({clip GUID: how many times as fast})" % c["name"])
    return {"graph": graph, "graph_guid": copy, "speeds": checked_speeds(c["name"], cfg["speeds"])}


def checked_speeds(name, speeds):
    """{clip GUID in lower case: speed}, checked."""
    for clip, v in speeds.items():
        if not GUID_TEXT.match(clip):
            raise SystemExit("%s: clip_speeds: %r is not a clip GUID" % (name, clip))
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.25 <= v <= 4:
            raise SystemExit("%s: clip_speeds: the speed of %s is a number from 0.25 to 4, not %r" % (name, clip, v))
    return {k.lower(): v for k, v in speeds.items()}


def with_shared_skeletons(creatures):
    """The pack's creatures with every own_proportions that says "of" filled in from the earlier creature it names
    (its skeleton, clips and graph); the creature keeps its own graph_guid and speeds."""
    out, made = [], {}
    for c in creatures:
        op = c.get("own_proportions")
        if op and op.get("of") in made:
            base = made[op["of"]]
            c = dict(c, own_proportions=dict({k: v for k, v in base.items() if k != "speeds"}, **op))
        elif op and not op.get("of"):
            made[c["name"]] = op
        out.append(c)
    return out


OWN_KEYS = ("sidecar", "skeleton_guid", "reference_clip", "clips", "graph", "graph_guid")


def worn_texture(c, creatures):
    """{"slot", "material_guid"} of the texture creature `c` shares ("texture_of": the name of an earlier creature with a
    texture of its own)."""
    if c.get("texture"):
        raise SystemExit("%s: texture or texture_of, not both" % c["name"])
    for other in creatures:
        if other is c:
            break
        if other["name"] == c["texture_of"] and other.get("texture"):
            t = other["texture"]
            return {"slot": int(t.get("slot", 1)), "material_guid": t["material_guid"]}
    raise SystemExit("%s: texture_of names no earlier creature with a texture: %s" % (c["name"], c["texture_of"]))


def attacks_entry(name, a):
    """A creature's "attacks" for the mod: the arsenal copy's GUID, and per source sequence (GUID, lower case) its
    copy's GUID and the time anchors in nanoseconds (the game's unit), checked: from [0, 0], both columns forward."""
    if not a.get("arsenal_guid"):
        raise SystemExit("%s: attacks needs \"arsenal_guid\" (the arsenal copy's GUID, fixed forever)" % name)
    if not a.get("sequences"):
        raise SystemExit("%s: attacks needs \"sequences\" ({source sequence GUID: {guid, times}})" % name)
    out = {}
    for old, s in a["sequences"].items():
        key = old.lower()
        if not new_creature.GUID.match(key):
            raise SystemExit("%s: attacks: %r is not a sequence GUID" % (name, old))
        if not s.get("guid"):
            raise SystemExit("%s: attacks: the copy of %s needs a \"guid\" (fixed forever)" % (name, key))
        times = [[int(round(float(o) * 1e9)), int(round(float(n) * 1e9))] for o, n in s.get("times", [])]
        if len(times) < 2 or times[0] != [0, 0]:
            raise SystemExit("%s: attacks: the times of %s start at [0, 0] and have two anchors or more" % (name, key))
        if any(o1 <= o0 or n1 <= n0 for (o0, n0), (o1, n1) in zip(times, times[1:])):
            raise SystemExit("%s: attacks: the times of %s go forward in both columns" % (name, key))
        out[key] = {"guid": s["guid"], "times": times}
    return {"arsenal_guid": a["arsenal_guid"], "sequences": out}


def check_texture_slot(name, slot, groups):
    """SystemExit when the texture replaces a material slot none of the model's meshes draw with: the model would
    wear the source model's own texture of its slot through our UVs (game_material_N names a mesh's slot)."""
    drawn = sorted({g["material"] for g in groups})
    if slot not in drawn:
        raise SystemExit("%s: the texture is for slot %d, but the model draws only with slot %s (name its materials "
                         "game_material_%d or set the texture's slot)" % (name, slot, ", ".join(map(str, drawn)), slot))


def write_own(src, name, built):
    """<name>_skeleton.lua and <name>_clips.lua from own_creature.build: the skeleton copy's rest pose and inverse
    binds, and the retargeted clips."""
    joints = []
    for (q, t, _), ibm in zip(built["skeleton"]["rest"], built["skeleton"]["skinToJointMatrices"]):
        joints.append({"q": list(q), "t": list(t), "qb": list(struct.pack("<4f", *q)),
                       "tb": list(struct.pack("<4f", t[0], t[1], t[2], 0.0)), "ibm": ibm})
    with open(os.path.join(src, name + "_skeleton.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write("-- generated by tools/models/make_mod.py: the skeleton of %s (a copy of %s fitted to it)\nreturn %s\n"
                % (name, built["skeleton"]["source"], lua_value({"source": built["skeleton"]["source"],
                                                                 "guid": built["skeleton"]["guid"], "joints": joints})))
    parts = []
    for cl in built["clips"]:
        k = cl["clip"]
        raw = bytes(x for u in k["data"] for x in u["data"])
        head = {"source": cl["source"], "guid": cl["guid"], "positionFactor": k["positionFactor"],
                "positionTangent": k["positionTangent"], "scaleFactor": k["scaleFactor"], "fps": k["fps"],
                "frameCount": k["frameCount"], "flags": k["flags"], "headers": k["headers"]}
        parts.append(lua_value(head)[:-1] + ", bytes = " + lua_bytes(raw) + "}")
    with open(os.path.join(src, name + "_clips.lua"), "w", encoding="ascii", newline="\n") as f:
        f.write("-- generated by tools/models/make_mod.py: the clips of %s, retargeted from the game creature's\n"
                "return {\n%s\n}\n" % (name, ",\n".join(parts)))


def signed64(v):
    """A u64 as Lua holds it (a signed 64-bit integer; EML shows u64 fields that way)."""
    v &= 0xFFFFFFFFFFFFFFFF
    return v - (1 << 64) if v >= 1 << 63 else v


def write_new(src, name, built):
    """<name>_skeleton.lua and <name>_clips.lua from new_creature.build: the whole skeleton (names, parents, inverse
    binds, rest pose, the graph's slot map) and the clips."""
    h = built["hierarchy"]
    pose = bytes(x for u in h["defaultPose"]["data"] for x in u["data"])
    skel = {"guid": h["hierarchyId"], "new": True, "jointCount": h["jointCount"],
            "alignedJointCount": h["defaultPose"]["alignedJointCount"], "jointNames": h["jointNames"],
            "jointParentIndices": h["jointParentIndices"], "skinToJointMatrices": h["skinToJointMatrices"],
            "defaultPoseJoints": h["defaultPoseJoints"], "slots": built["slots"],
            "names": built["sk"]["names"]}
    with open(os.path.join(src, name + "_skeleton.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write("-- generated by tools/models/make_mod.py: the skeleton of %s (its own)\nreturn %s, pose = %s}\n"
                % (name, lua_value(skel)[:-1], lua_bytes(pose)))
    parts = []
    for cl in built["clips"] + [built["zero"]]:
        k = cl["clip"]
        raw = bytes(x for u in k["data"] for x in u["data"])
        head = {"name": cl["name"], "guid": cl["guid"], "hierarchyHash": signed64(k["hierarchyHash"]),
                "jointCount": k["jointCount"], "positionFactor": k["positionFactor"],
                "positionTangent": k["positionTangent"], "scaleFactor": k["scaleFactor"], "fps": k["fps"],
                "frameCount": k["frameCount"], "flags": k["flags"], "headers": k["headers"]}
        parts.append(lua_value(head)[:-1] + ", bytes = " + lua_bytes(raw) + "}")
    with open(os.path.join(src, name + "_clips.lua"), "w", encoding="ascii", newline="\n") as f:
        f.write("-- generated by tools/models/make_mod.py: the clips of %s, made from its own animations\n"
                "return {\n%s\n}\n" % (name, ",\n".join(parts)))


def set_entry(component, path, v):
    """One template_set edit: a value, or {"mul": n} to multiply the template's own value (it follows the game when
    the game changes the source creature)."""
    if isinstance(v, dict):
        if set(v) != {"mul"} or isinstance(v["mul"], bool) or not isinstance(v["mul"], (int, float)):
            raise SystemExit("template_set %s: use a value or {\"mul\": number}, not %r" % (".".join(map(str, path)), v))
        return {"component": component, "path": path, "mul": v["mul"]}
    if not isinstance(v, (int, float, str, bool)):
        raise SystemExit("template_set %s: use a value or {\"mul\": number}, not %r" % (".".join(map(str, path)), v))
    return {"component": component, "path": path, "value": v}


CONTENT_LUA = r'''
-- the pack's content scripts (make_mod's "content_scripts"), after the creatures: one that fails is logged, and the
-- creatures and the other scripts stay
for _, name in ipairs(%(modules)s) do
	local ok, err = pcall(require, name)
	if not ok then problem(name .. ": not added: " .. tostring(err)) end
end
'''


PROPS_LUA = r'''
-- the pack's props (make_mod's "props"): a model of its own each, no template (a content script's object uses it)
for _, p in ipairs(require("props")) do
	local ok, err = pcall(function()
		local m, data = make_model(p)
		if m then log(string.format("added prop %s: model %s (%d meshes)", p.name, p.model_guid, #data.meshes)) end
	end)
	if not ok then problem(p.name .. ": not added: " .. tostring(err)) end
end
'''

PROP_KEYS = ("name", "glb", "source_model_guid", "source_model_json", "model_guid")


def prop_entry(p):
    """What the generated mod.lua needs to know about one prop (props.lua); refuses an entry without its keys."""
    for k in PROP_KEYS:
        if not p.get(k):
            raise SystemExit("prop %s: \"%s\" is missing" % (p.get("name", "?"), k))
    if not NAME.match(p["name"]):
        raise SystemExit("prop name '%s': use lowercase letters, digits and _" % p["name"])
    entry = {"name": p["name"], "source_model_guid": p["source_model_guid"], "model_guid": p["model_guid"]}
    if p.get("materials"):
        if p.get("texture"):
            raise SystemExit("prop %s: \"materials\" (the game's own) or \"texture\" (ours), not both" % p["name"])
        entry["materials"] = material_slots("prop " + p["name"], p["materials"])
    return entry


def material_slots(who, materials):
    """{"<slot>": "<game material GUID>" or "name:<its debugName>"} as the list the generated mod.lua reads."""
    slots = []
    for k, value in materials.items():
        if not str(k).isdigit():
            raise SystemExit("%s: material slots are numbers, not '%s'" % (who, k))
        if str(value).startswith("name:"):
            slots.append({"slot": int(k), "material_name": str(value)[5:]})
        else:
            slots.append({"slot": int(k), "material": value})
    return sorted(slots, key=lambda s: s["slot"])


# What a pack with an emissive map adds to mod.lua: (the text of MOD_LUA it is put in place of, the text). A pack
# without one gets MOD_LUA as it is, so its mod.lua does not change with these.
EMISSIVE_LUA = (
    # float levels: a module that is { raw = true, format, width, height, levels } goes into the texture unencoded
    ('''			local levels = {}
			for _, png in ipairs(require(c.name .. "_" .. kind)) do
				table.insert(levels, image.decode(buffer.wrap(png), "png"))
			end
			done[#done + 1] = kind .. " " .. write_texture(im.texture, levels)
''', '''			local source = require(c.name .. "_" .. kind)
			if source.raw then  -- float levels: blocks encoded by make_mod.py (values above 1.0)
				done[#done + 1] = kind .. " " .. write_raw_texture(im.texture, source) .. " (" .. #source.levels .. " raw levels)"
			else
				local levels = {}
				for _, png in ipairs(source) do
					table.insert(levels, image.decode(buffer.wrap(png), "png"))
				end
				done[#done + 1] = kind .. " " .. write_texture(im.texture, levels)
			end
'''),
    ('''-- the average colour of a game texture''', '''-- float levels: a texture from blocks that are already in its format (write_texture without the encoding)
local function write_raw_texture(tex, source)
	local format = tostring(tex.format)
	assert(format == source.format, "the raw levels are " .. source.format .. ", the texture is " .. format)
	local chain, tail = buffer.create(), buffer.create()
	local starts, sizes, total = {}, {}, 0
	local w, h = source.width, source.height
	for i, enc in ipairs(source.levels) do
		assert(#enc == math.max(w // 4, 1) * math.max(h // 4, 1) * block_bytes(format), "raw level " .. i .. " has the wrong size")
		starts[i], sizes[i] = total, #enc
		total = total + #enc
		chain:write_string(enc)
		if #enc < 4096 then tail:write_string(enc) end
		w, h = math.max(w // 2, 1), math.max(h // 2, 1)
	end
	local ranges = {}
	for i = 1, #source.levels do
		if sizes[i] >= 4096 then table.insert(ranges, { start = starts[i], count = total - starts[i] }) end
	end
	tex.width = source.width
	tex.height = source.height
	tex.levelCount = #source.levels
	tex.content.hash = game.assets.create_content(chain)
	local t = game.assets.create_content(tail)
	tex.mipTailContent.hash = t
	tex.mipTailContent.sortKey = t.hash2
	fill(tex.mipChainContentRanges, ranges)
	return format
end

-- the average colour of a game texture'''),
    # the donor: our material is a copy of a material that has an emissive image
    ('''-- a copy of the model's material in one slot:''', '''-- an emissive map of ours needs a material with an emissive image to copy. A source material without one (the
-- game's bow, staff and wand, the chain dagger) is exchanged for the texture's emissive_donor, a game material that
-- has one (seen in game on skinned and chain meshes: the material of wpn_dagger_t7_common_01, effect "Pbr" as theirs)
local function has_emissive(mat)
	for _, im in ipairs(mat.images) do
		local name = tostring(im.texture.debugName)
		if not name:find("albedo") and name:match("_([a-z]+)_map") == "emissive" then return true end
	end
	return false
end
local function emissive_source(c, srcmat)
	local wanted = false
	for _, kind in ipairs(c.texture.maps or {}) do wanted = wanted or kind == "emissive" end
	if not wanted or has_emissive(srcmat.data) then return srcmat end
	local function refuse(why)  -- a warning (the build's reply lists it), then the texture is left out
		problem(c.name .. ": " .. why)
		error(why, 0)
	end
	local who = tostring(srcmat.data.debugName)
	local named = c.texture.emissive_donor_name
	if not c.texture.emissive_donor and not named then
		refuse("the source material " .. who .. " has no emissive image: give the texture an \\"emissive_donor\\" (a game material that has one)")
	end
	local guid = c.texture.emissive_donor or material_named(named)
	if not guid then refuse("the emissive donor: no game material is named " .. tostring(named)) end
	local donor = game.assets.get_resource(guid, "keen::RenderMaterialResource")
	if not donor then refuse("the emissive donor material " .. guid .. " was not found (the game changed?)") end
	if not has_emissive(donor.data) then
		refuse("the emissive donor material " .. tostring(donor.data.debugName) .. " (" .. guid .. ") has no emissive image either")
	end
	log(c.name .. ": material copied from the emissive donor " .. tostring(donor.data.debugName) .. " (" .. guid .. ") in place of " .. who)
	return donor
end

-- a copy of the model's material in one slot:'''),
    ('''	assert(srcmat, "the source material was not found")
''', '''	assert(srcmat, "the source material was not found")
	srcmat = emissive_source(c, srcmat)
'''),
)


# the parts of it that write raw levels: all that a pack with "blocks" and no emissive map needs
RAW_LUA = EMISSIVE_LUA[:2]


# What a pack with "more_textures" adds: each more slot's material, made as the first one is.
MORE_LUA = (
    ("""				or (": texture failed, keeping the source material: " .. tostring(result))))
		end
""", """				or (": texture failed, keeping the source material: " .. tostring(result))))
		end
		for _, t in ipairs(c.more_textures or {}) do
			if t.wears then
				local there = game.assets.get_resource(t.wears.material_guid, "keen::RenderMaterialResource")
				if there then m.materials[t.wears.slot + 1].material = t.wears.material_guid end
				log(string.format(there and "%s: slot %d wears %s" or "%s: slot %d keeps the source material: %s was not made",
					c.name, t.wears.slot, t.wears.material_guid))
			else
				local ok, result = pcall(make_material, t, m)
				log(c.name .. (ok and (": material " .. t.texture.material_guid .. ": " .. result)
					or (": texture failed, keeping the source material: " .. tostring(result))))
			end
		end
"""),
)


# What a pack with a "maps_of" adds: that material is a copy of the earlier creature's, only its albedo is new.
SHARED_LUA = (
    ("""	local srcmat = game.assets.get_resource(tostring(slot.material), "keen::RenderMaterialResource")
""", """	local srcmat = game.assets.get_resource(c.texture.maps_of or tostring(slot.material), "keen::RenderMaterialResource")
"""),
    ("""	local done = {}
	for _, im in ipairs(mat.images) do
""", """	local done, kept = {}, {}
	for _, im in ipairs(mat.images) do
"""),
    ("""		else
			local r, g, b, a = average_color(im.texture)
""", """		elseif c.texture.maps_of then
			kept[#kept + 1] = kind or "?"
		else
			local r, g, b, a = average_color(im.texture)
"""),
    ("""	slot.material = c.texture.material_guid
	return""", """	slot.material = c.texture.material_guid
	if kept[1] then done[#done + 1] = table.concat(kept, ", ") .. " of " .. c.texture.maps_of end
	return"""),
)


# What a pack with "clip_speeds" adds: the creature's own copy of its animation graph, its clips at another pace.
SPEEDS_LUA = (
    ("""for _, c in ipairs(require("creatures")) do
""", """local PACED = {}  -- the graph copies made
for _, c in ipairs(require("creatures")) do
"""),
    ("""	-- 2) the creature: a copy of the source template, pointing at the new model
""", """	-- 1d) clip_speeds: a copy of the game creature's animation graph in which some clips play faster or slower
	-- (once for all that share it: colour versions)
	if c.animation and c.animation.speeds and not PACED[c.animation.graph_guid] then
		local GRAPH = "keen::anim_graph::runtime_graph::AnimationGraphResource2_0"
		local src_g = game.assets.get_resource(c.animation.graph, GRAPH)
		assert(src_g, "the game graph " .. c.animation.graph .. " was not found (the game changed?)")
		local seen, paces = {}, {}
		for i, node in ipairs(src_g.data.nodeDefinitions) do
			local t, v = tostring(node.type), node.value
			local clips = {}
			if t:find("SampleAnimationClip", 1, true) then
				clips[1] = tostring(v.animation)
			elseif t:find("BlendSpace", 1, true) then
				for _, it in ipairs(v.items) do clips[#clips + 1] = tostring(it.animation) end
			end
			for _, clip in ipairs(clips) do
				if c.animation.speeds[clip] then
					assert(not v.speedController.useInputId, "an input of the game's sets the speed of clip " .. clip)
					seen[clip], paces[i] = true, c.animation.speeds[clip]
				end
			end
		end
		for clip in pairs(c.animation.speeds) do
			assert(seen[clip], "the game graph " .. c.animation.graph .. " plays no clip " .. clip .. " (the game changed?)")
		end
		local g = game.assets.create_resource(src_g.data, GRAPH, c.animation.graph_guid, 0).data
		for i, pace in pairs(paces) do g.nodeDefinitions[i].value.speedController.rawValueController.speedMultiplier = pace end
		PACED[c.animation.graph_guid] = true
		log(c.name .. ": graph " .. c.animation.graph_guid .. ", clips at a pace of their own")
	end

	-- 2) the creature: a copy of the source template, pointing at the new model
"""),
)


# What a pack needs in which several creatures share a skeleton of one's own proportions ("of"), or play its clips at a
# pace of their own ("speeds"): skeleton, clips and graph copies are made once.
OWN_LUA = (
    ("""for _, c in ipairs(require("creatures")) do
	-- one creature""", """local OWN, OWN_GRAPHS = {}, {}  -- the skeletons made (and what each game clip became), the graph copies made
for _, c in ipairs(require("creatures")) do
	-- one creature"""),
    ("""		local sk = require(c.name .. "_skeleton")
		local src_h = game.assets.get_resource(sk.source,""", """		-- clips at a pace of their own: which nodes play them (nothing is made before this is known)
		local paces, seen = {}, {}
		for i, node in ipairs(c.animation.own_speeds and src_g.data.nodeDefinitions or {}) do
			local t, v, played = tostring(node.type), node.value, {}
			if t:find("SampleAnimationClip", 1, true) then
				played[1] = tostring(v.animation)
			elseif t:find("BlendSpace", 1, true) then
				for _, it in ipairs(v.items) do played[#played + 1] = tostring(it.animation) end
			end
			for _, clip in ipairs(played) do
				local pace = c.animation.own_speeds[clip]
				if pace then
					assert(not v.speedController.useInputId, "an input of the game's sets the speed of clip " .. clip)
					seen[clip], paces[i] = true, pace
				end
			end
		end
		for clip in pairs(c.animation.own_speeds or {}) do
			assert(seen[clip], "the game graph " .. c.animation.graph .. " plays no clip " .. clip .. " (the game changed?)")
		end
		local owner = c.skeleton.of or c.name
		local sk = require(owner .. "_skeleton")
		local src_h = game.assets.get_resource(sk.source,"""),
    ("""		local n = #sk.joints
		make_record(""", """		local n = #sk.joints
		if not OWN[sk.guid] then make_record("""),
    ("""				b.pos.x, b.pos.y, b.pos.z = j.ibm.pos.x, j.ibm.pos.y, j.ibm.pos.z
			end
		end)
		if m then m.hierarchy = sk.guid end
		local map, made = {}, 0
		for _, cl in ipairs(require(c.name .. "_clips")) do
""", """				b.pos.x, b.pos.y, b.pos.z = j.ibm.pos.x, j.ibm.pos.y, j.ibm.pos.z
			end
		end) end
		if m then m.hierarchy = sk.guid end
		local map, made = OWN[sk.guid] or {}, 0
		for _, cl in ipairs(OWN[sk.guid] and {} or require(owner .. "_clips")) do
"""),
    ("""		unload(c.name .. "_clips")
		local g = game.assets.create_resource(src_g.data, GRAPH, c.animation.graph_guid, 0).data
		g.hierarchy = sk.guid
		local ours, left = 0, 0
""", """		unload(owner .. "_clips")
		OWN[sk.guid] = map
		if not OWN_GRAPHS[c.animation.graph_guid] then
		OWN_GRAPHS[c.animation.graph_guid] = true
		local g = game.assets.create_resource(src_g.data, GRAPH, c.animation.graph_guid, 0).data
		g.hierarchy = sk.guid
		for i, pace in pairs(paces) do g.nodeDefinitions[i].value.speedController.rawValueController.speedMultiplier = pace end
		local ours, left = 0, 0
"""),
    ("""			c.name, sk.guid, n, made, c.animation.graph_guid, ours, left))
""", """			c.name, sk.guid, n, made, c.animation.graph_guid, ours, left))
		end
"""),
)


def with_emissive(lua):
    """mod.lua's text with the parts a pack with an emissive map needs (EMISSIVE_LUA)."""
    return with_parts(lua, EMISSIVE_LUA)


def with_parts(lua, parts):
    """mod.lua's text with each (old, new) of `parts` put in place."""
    for old, new in parts:
        if lua.count(old) != 1:
            raise SystemExit("make_mod.py: MOD_LUA no longer has the text an emissive part goes in place of: %r"
                             % old.splitlines()[0])
        lua = lua.replace(old, new)
    return lua


# new_skeleton's "sleep_in_idle". In the wolf's graph the state Sleep_Loop holds a machine of its own: Start (lies down),
# Sleep, End (gets up). End is never seen: as soon as the AI asks for Idle, the machine around it leaves Sleep_Loop for
# Idle, 0.4 s from the sleeping pose to the standing one. Here Idle moves into that inner machine and both of the AI's
# words lead to the state around it: the outer machine stays where it is and the inner one goes Sleep, End, Idle. The
# game's bully does the same with its falls (three words lead to one state, the machine in it tells them apart).
# Everything else (a hit, a bite, a step, a run) still leaves at once from any of them, in its own time, and Idle is
# reached from them in its own time as before.
# A graph the script cannot write would stop every pack: it is written and read back once here, and when anything is not
# as wanted the copy is as it was before.
WAKE_LUA = [('''		local g = game.assets.create_resource(gd, GRAPH, c.animation.graph_guid, 0).data
''',
             '''		local graph_copy = game.assets.create_resource(gd, GRAPH, c.animation.graph_guid, 0)
		local g = graph_copy.data
'''),
            ('''		for i, j in ipairs(sk.slots) do g.slotBoneIndexMapping[i] = j end
''', '''		for i, j in ipairs(sk.slots) do g.slotBoneIndexMapping[i] = j end
		if c.animation.sleep_in_idle then
			local function kind(node, name) return tostring(node.type):find(name .. "NodeDefinition", 1, true) ~= nil end
			local function look(graph)
				local by, machines, at = {}, {}, {}
				for i, node in ipairs(graph.nodeDefinitions) do
					by[node.value.id.value], at[node.value.id.value] = node, i
					if kind(node, "StateMachine") then machines[#machines + 1] = node end
				end
				return by, machines, at
			end
			local function state(by, machine, name)
				for _, id in ipairs(machine.value.states) do
					local s = by[id.value]
					if s and tostring(s.value.debugName) == name then return s end
				end
			end
			-- "Idle", "Sleep" ...: what a machine's ways are, by the names of their states
			local function ways(by, machine)
				local out = {}
				for _, id in ipairs(machine.value.transitions) do
					local w = by[id.value]
					local a, b = by[w.value.fromState.value], by[w.value.toState.value]
					out[tostring(a.value.debugName) .. ">" .. tostring(b.value.debugName)] = w
				end
				return out
			end
			local before = buffer.create()
			local kept = pcall(function() before:write_resource(GRAPH, g) end)
			local ok, err = pcall(function()
				if not kept then error("the graph cannot be written to try it") end
				local by, machines, at = look(g)
				local outer, inner, around, idle
				for _, m in ipairs(machines) do
					local loop = state(by, m, "Sleep_Loop")
					if loop then outer, around, idle = m, loop, state(by, m, "Idle") end
				end
				if not (outer and idle) then error("no state machine has Idle and Sleep_Loop") end
				for _, m in ipairs(machines) do
					if m.value.parentStateMachineStateId.value == around.value.id.value then inner = m end
				end
				if not inner then error("Sleep_Loop has no state machine in it") end
				local start, sleep, stop = state(by, inner, "Start"), state(by, inner, "Sleep"), state(by, inner, "End")
				local has = ways(by, inner)
				local auto, up = has["Start>Sleep"], has["Sleep>End"]
				if not (start and sleep and stop and auto and up and auto.value.autoTransition) then
					error("the machine in Sleep_Loop has other states than Start, Sleep and End")
				end
				local awake = by[up.value.conditionNode.value]  -- not asked to sleep
				if not kind(awake, "BoolNegate") then error("Sleep ends on something else now") end
				local ids = { idle = idle.value.id.value, inner = inner.value.id.value, around = around.value.id.value,
					start = start.value.id.value, stop = stop.value.id.value }
				local list, place, was = g.nodeDefinitions, at[ids.inner], #g.nodeDefinitions
				if at[ids.idle] >= place or at[awake.value.id.value] >= place then
					error("the graph's nodes are in another order now")
				end
				-- Idle's place: the machine in Sleep_Loop
				idle.value.parentStateMachineId = { value = ids.inner }
				table.insert(inner.value.states, 1, { value = ids.idle })
				inner.value.entryState = { value = ids.idle }
				for i, id in ipairs(outer.value.states) do
					if id.value == ids.idle then outer.value.states[i] = { value = ids.around } end
				end
				outer.value.entryState = { value = ids.around }
				for i = 1, outer.value.numGlobalTransitions do
					local to = outer.value.globalTransitions[i]
					if to.toState.value == ids.idle then to.toState = { value = ids.around } end
				end
				around.value.restartOnRetrigger = false
				-- the ways that are missing, in front of the machine as the others are: to sleep; up again before it slept;
				-- and to Idle when the clip that gets up is over
				local asleep, not_asleep = awake.value.input.value, awake.value.id.value
				for n, w in ipairs({ { ids.idle, ids.start, 0.4, asleep, false }, { ids.start, ids.idle, 0.4, not_asleep, false },
						{ ids.stop, ids.idle, 0.2, 0, true } }) do
					local id = 3000000000 + n
					if by[id] then error("a node has the number " .. id) end
					table.insert(list, place, { type = auto.type, value = { id = { value = id }, type = auto.value.type,
						fromState = { value = w[1] }, toState = { value = w[2] }, duration = w[3], priority = auto.value.priority,
						conditionNode = { value = w[4] }, rootMotionMode = auto.value.rootMotionMode, eventMode = auto.value.eventMode,
						autoTransition = w[5], blendCurve = auto.value.blendCurve, blendProfile = auto.value.blendProfile } })
					table.insert(inner.value.transitions, { value = id })
				end
				-- as the game will read it
				local buf = buffer.create()
				buf:write_resource(GRAPH, g)
				local back = buf:read_resource(GRAPH)
				local b2, _, at2 = look(back)
				local out2, in2 = b2[outer.value.id.value], b2[ids.inner]
				local got = ways(b2, in2)
				for _, name in ipairs({ "Idle>Start", "Start>Sleep", "Start>Idle", "Sleep>End", "End>Idle" }) do
					if not got[name] then error(name .. " is not in the graph once written") end
					if at2[got[name].value.id.value] >= at2[ids.inner] then error(name .. " is behind its machine") end
				end
				if #back.nodeDefinitions ~= was + 3 or in2.value.entryState.value ~= ids.idle
					or out2.value.entryState.value ~= ids.around or state(b2, out2, "Idle") then
					error("the graph is another one once written")
				end
				log(c.name .. ": gets up with the clip that ends its sleep")
			end)
			if not ok then
				problem(c.name .. ": wakes as the game's graph does: " .. tostring(err))
				if kept then graph_copy.data = before:read_resource(GRAPH) end
			end
			collectgarbage()
		end
''')]


# goes in place of the first line of a loop over what the pack adds; %(old)s: [{id, names}] (joined's "old_packs")
OLD_LUA = r'''-- Packs that are part of this one now. The download has an empty one in the place of each. A player's full one from an
-- older download adds its things itself, whichever pack comes first: ours are left out (the game data takes a GUID
-- once, but a crafting recipe twice), and the player is told.
local left_out = {}
for _, old in ipairs(%(old)s) do
	local ok, theirs = true, {}
	if loader.has_mod(old.id) then ok, theirs = pcall(require, "mods." .. old.id .. ".creatures") end
	if ok and #theirs > 0 then
		problem("the pack " .. old.id .. " is from an older download and part of this one now: remove it")
		for _, name in ipairs(old.names) do left_out[name] = true end
	end
end
local function ours(list)
	local out = {}
	for _, it in ipairs(list) do
		if not left_out[type(it) == "table" and it.name or it] then out[#out + 1] = it end
	end
	return out
end

'''


def with_old_packs(lua, old, modules):
    """mod.lua's text, whole, which leaves out what a player's old pack in `old` adds itself."""
    first = 'for _, c in ipairs(require("creatures")) do\n'
    parts = [(first, OLD_LUA % {"old": lua_value(old)} + first.replace('require("creatures")', 'ours(require("creatures"))'))]
    if 'ipairs(require("props"))' in lua:
        parts.append(('ipairs(require("props"))', 'ipairs(ours(require("props")))'))
    if modules:
        listed = "ipairs(%s)" % lua_value(list(modules))
        parts.append((listed, "ipairs(ours(%s))" % listed[len("ipairs("):-1]))
    return with_parts(lua, parts)


def write_scripts(src, pack, listing, content_modules=(), props=()):
    """creatures.lua (and props.lua) and mod.lua into the mod's src folder; mod.lua makes the props' models after the
    creatures, then runs `content_modules` (copy_content's names)."""
    with open(os.path.join(src, "creatures.lua"), "w", encoding="utf-8") as f:
        f.write("-- generated by tools/models/make_mod.py: the creatures this mod adds\nreturn " + lua_value(listing) + "\n")
    props_file = os.path.join(src, "props.lua")
    if props:
        with open(props_file, "w", encoding="utf-8") as f:
            f.write("-- generated by tools/models/make_mod.py: the props' models this mod adds\nreturn "
                    + lua_value(list(props)) + "\n")
    elif os.path.exists(props_file):
        os.remove(props_file)
    lua = MOD_LUA % {"title": pack.get("title", pack["id"]), "id": pack["id"]}
    made = list(listing) + list(props) + [t for e in listing for t in e.get("more_textures", ())]
    packed = [e.get("texture") or {} for k in ("creatures", "props") for e in pack.get(k) or ()]
    packed += [t for c in pack.get("creatures") or () for t in c.get("more_textures") or ()]
    if any("emissive" in e.get("texture", {}).get("maps", ()) for e in made):
        lua = with_emissive(lua)
    elif any(t.get("blocks") for t in packed):
        lua = with_parts(lua, RAW_LUA)
    if any(e.get("more_textures") for e in listing):
        lua = with_parts(lua, MORE_LUA)
    if any(e.get("texture", {}).get("maps_of") for e in made):
        lua = with_parts(lua, SHARED_LUA)
    if any("sleep_in_idle" in e.get("animation", {}) for e in listing):
        lua = with_parts(lua, WAKE_LUA)
    paced = {}
    for e in listing:
        a = e.get("animation", {})
        if "speeds" in a and paced.setdefault(a["graph_guid"], a) != a:
            raise SystemExit("%s: clip_speeds: another creature has the graph copy %s with other clips or speeds"
                             % (e["name"], a["graph_guid"]))
    graphs = {}
    for e in listing:
        if (e.get("skeleton") or {}).get("new") or not e.get("skeleton"):
            continue
        a = e["animation"]
        if a["graph_guid"] in paced or graphs.setdefault(a["graph_guid"], (e["skeleton"]["guid"], a)) != (e["skeleton"]["guid"], a):
            raise SystemExit("%s: own_proportions: another creature has the graph copy %s with another skeleton or speeds"
                             % (e["name"], a["graph_guid"]))
    if any("of" in e.get("skeleton", {}) or "own_speeds" in e.get("animation", {}) for e in listing):
        lua = with_parts(lua, OWN_LUA)
    if paced:
        lua = with_parts(lua, SPEEDS_LUA)
    if props:
        lua += PROPS_LUA
    if content_modules:
        lua += CONTENT_LUA % {"modules": lua_value(list(content_modules))}
    if pack.get("old_packs"):
        lua = with_old_packs(lua, pack["old_packs"], content_modules)
    with open(os.path.join(src, "mod.lua"), "w", encoding="utf-8") as f:
        f.write(lua)


CONTENT_LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "content", "lib", "emf_content.lua")
SCRIPT_NAME = re.compile(r"^[a-z0-9_]+\.lua$")


def copy_content(src, scripts, base):
    """The pack's "content_scripts" (Lua files that use EMF's content helper, paths relative to the pack's folder
    `base`) into the mod's src folder as content_<name>.lua, with content/lib/emf_content.lua next to them; the
    content_*.lua of scripts the pack no longer lists go, and the helper too when none is left. Returns the module
    names in the pack's order."""
    names = []
    for s in scripts:
        if not SCRIPT_NAME.match(os.path.basename(s)):
            raise SystemExit("content script '%s': name it with lowercase letters, digits and _, ending in .lua" % s)
        p = s if os.path.isabs(s) else os.path.join(base, s)
        if not os.path.isfile(p):
            raise SystemExit("content script '%s' not found (paths are relative to the pack)" % s)
        names.append(("content_" + os.path.basename(s)[:-4], p))
    keep = {n + ".lua" for n, _ in names}
    for f in os.listdir(src):
        if (f.startswith("content_") and f.endswith(".lua") and f not in keep) or (f == "emf_content.lua" and not names):
            os.remove(os.path.join(src, f))
    for n, p in names:
        shutil.copyfile(p, os.path.join(src, n + ".lua"))
    if names:
        shutil.copyfile(CONTENT_LIB, os.path.join(src, "emf_content.lua"))
    return [n for n, _ in names]


GENERATED = ("_data.lua", "_blob.lua", "_albedo.lua", "_normal.lua", "_material.lua", "_emissive.lua", "_skeleton.lua",
             "_clips.lua")


OWN_GENERATED = ("_skeleton.lua", "_clips.lua")


def module_names(pack):
    """The names a pack's generated files start with: its creatures, their more textures' and its props."""
    return ({c["name"] for c in pack["creatures"]} | {p.get("name") for p in pack.get("props", [])}
            | {slot_name(c, t) for c in pack["creatures"] for t in c.get("more_textures", [])
               if not t.get("texture_of")})


def slot_name(c, t):
    """The name of the files of `c`'s texture `t` out of its "more_textures"."""
    if t.get("slot") is None:
        raise SystemExit("%s: each of more_textures needs its \"slot\"" % c["name"])
    return "%s_slot%d" % (c["name"], int(t["slot"]))


def remove_stale(src, names, own=None):
    """Removes the generated files of creatures not in `names` from the mod's src folder (a creature taken out of the
    pack would otherwise ship its model unused), and the skeleton and clip files of creatures not in `own` (those
    without own_proportions now; None: every creature keeps them)."""
    for f in os.listdir(src):
        for suffix in GENERATED:
            if not f.endswith(suffix):
                continue
            name = f[: -len(suffix)]
            if name not in names or (own is not None and suffix in OWN_GENERATED and name not in own):
                os.remove(os.path.join(src, f))


OPTIONAL_MAPS = ("normal", "material", "emissive")


def cached_file(target, encoder, parts, make):
    """Writes the text `make()` gives into `target`. With EMF_TEXTURE_CACHE (a folder) set it is kept there and taken from
    there the next time; the key is the encoder's own source and `parts` (strings and bytes: all that `make` reads)."""
    cache, kept = os.environ.get("EMF_TEXTURE_CACHE"), None
    if cache:
        key = hashlib.sha256()
        with open(encoder.__file__, "rb") as f:
            parts = [f.read()] + list(parts)
        for p in parts:
            p = p if isinstance(p, bytes) else str(p).encode("utf-8")
            key.update(b"%d:" % len(p) + p)
        kept = os.path.join(cache, key.hexdigest() + ".z")
        try:
            with open(kept, "rb") as f:
                data = zlib.decompress(f.read())
            os.utime(kept)
        except (OSError, zlib.error):
            data = None
    if not cache or data is None:
        data = make().encode("ascii")
        if kept:
            os.makedirs(cache, exist_ok=True)
            with open("%s.%d" % (kept, os.getpid()), "wb") as f:
                f.write(zlib.compress(data, 1))
            os.replace(f.name, kept)
    with open(target, "wb") as f:
        f.write(data)


def file_bytes(name):
    with open(name, "rb") as f:
        return f.read()


def write_float_emissive(target, name, source, size):
    """<name>_emissive.lua from a linear float picture (the texture's "emissive_float"): BC6H unsigned float levels
    as they go into the texture, from `size` (None: the picture's own side) down to 1x1."""
    try:
        import emissive_bc6h
    except ImportError as e:
        raise SystemExit("%s: \"emissive_float\" needs NumPy (%s)" % (name, e))
    if not os.path.isfile(source):
        raise SystemExit("%s: emissive_float '%s' not found (paths are relative to the pack)" % (name, source))

    def make():
        levels, side = emissive_bc6h.encode_levels(emissive_bc6h.load_linear(source), size)
        return emissive_bc6h.lua_module(name, levels, side, lua_bytes)
    cached_file(target, emissive_bc6h, ["emissive", name, size, file_bytes(source)], make)


def write_blocks(target, name, kind, pngs):
    """<name>_<kind>.lua from PNG levels, encoded here as blocks of the kind's format."""
    try:
        import texture_blocks
    except ImportError as e:
        raise SystemExit("%s: \"blocks\" needs NumPy and Pillow (%s)" % (name, e))

    def make():
        levels, size = texture_blocks.encode_pngs(pngs, texture_blocks.FORMATS[kind])
        return texture_blocks.lua_module(name, kind, levels, size, lua_bytes)
    cached_file(target, texture_blocks, [kind, name] + [file_bytes(f) for f in pngs], make)


def levels_from(pngs, folder, size, name):
    """The levels of `pngs` (largest first) from the one `size` pixels wide on (None: all)."""
    if size is None:
        return pngs
    for i, f in enumerate(pngs):
        with open(os.path.join(folder, f), "rb") as fh:
            if int.from_bytes(fh.read(20)[16:], "big") == size:
                return pngs[i:]
    raise SystemExit("%s: \"size\" %r: no level of that width in %s" % (name, size, folder))


def write_maps(src, name, folder, emissive_float=None, emissive_size=None, blocks=False, size=None):
    """<name>_albedo.lua from the albedo_mipNN.png levels in `folder` (largest first), and <name>_normal.lua,
    <name>_material.lua and <name>_emissive.lua from normal_mipNN.png, material_mipNN.png and emissive_mipNN.png
    where the folder has them (a map it does not have loses its file). With `emissive_float` (a linear float
    picture's path) the emissive map is made from that file instead, as float levels, whatever the folder has.
    With `blocks` the albedo, normal and material levels are written encoded (write_blocks). `size`: the width of the
    largest level taken (None: the largest there is).
    Returns the optional maps written."""
    written = []
    for kind in ("albedo",) + OPTIONAL_MAPS:
        pngs = sorted(f for f in os.listdir(folder) if re.match(r"^%s_mip\d+\.png$" % kind, f))
        target = os.path.join(src, "%s_%s.lua" % (name, kind))
        if kind == "emissive" and emissive_float:
            write_float_emissive(target, name, emissive_float, emissive_size)
            written.append(kind)
            continue
        if not pngs:
            if kind == "albedo":
                raise SystemExit("%s: no albedo_mipNN.png in %s" % (name, folder))
            if os.path.exists(target):
                os.remove(target)
            continue
        pngs = levels_from(pngs, folder, size, name)
        if blocks and kind != "emissive":
            write_blocks(target, name, kind, [os.path.join(folder, f) for f in pngs])
            if kind != "albedo":
                written.append(kind)
            continue
        parts = []
        for f in pngs:
            with open(os.path.join(folder, f), "rb") as fh:
                parts.append(lua_bytes(fh.read()))
        with open(target, "w", encoding="ascii", newline="\n") as f:
            f.write("-- generated by tools/models/make_mod.py: %s of %s, %d PNG levels (largest first)\n"
                    "return {\n%s\n}\n" % (kind, name, len(parts), ",\n".join(parts)))
        if kind != "albedo":
            written.append(kind)
    return written


def shared_maps(c, t, folder, creatures):
    """The GUID of the material whose maps (all but the albedo) `c`'s texture `t` shares ("maps_of": an earlier creature
    with a texture of its own in the same slot)."""
    others = re.compile(r"^(%s)_mip\d+\.png$" % "|".join(OPTIONAL_MAPS))
    if t.get("emissive_float") or any(others.match(f) for f in os.listdir(folder)):
        raise SystemExit("%s: \"maps_of\" goes with an albedo only, not with other maps of its own" % c["name"])
    theirs = own_texture(c, t, "maps_of", creatures)
    if theirs.get("maps_of"):
        raise SystemExit("%s: maps_of: the texture of %s has shared maps itself: name the creature they come from"
                         % (c["name"], t["maps_of"]))
    return theirs["material_guid"]


def texture_entry(c, src, path, groups, creatures=(), owner=None):
    """A creature's or a prop's "texture" for the mod: its map files written into `src`, and (what the generated
    mod.lua needs to know about it, whether a GUID was added to the pack's entry). `creatures`: the pack's, for a
    "maps_of" (`owner`: the one of them whose texture it is, when `c` is not)."""
    t, name = c["texture"], c["name"]
    check_texture_slot(name, int(t.get("slot", 1)), groups)
    if t.get("emissive_size") is not None and not t.get("emissive_float"):
        raise SystemExit("%s: \"emissive_size\" goes with \"emissive_float\" (PNG levels have their own sizes)" % name)
    donor = t.get("emissive_donor")
    if donor is not None and not (isinstance(donor, str) and (new_creature.GUID.match(donor.lower())
                                                               or len(donor) > len("name:") and donor.startswith("name:"))):
        raise SystemExit("%s: \"emissive_donor\" is a game material's GUID or \"name:<its debugName>\", not %r"
                         % (name, donor))
    changed = False
    if not t.get("material_guid"):
        t["material_guid"] = str(uuid.uuid4())
        changed = True
    shared = shared_maps(owner or c, t, path(t["albedo_dir"]), creatures) if t.get("maps_of") else None
    maps = write_maps(src, name, path(t["albedo_dir"]), size=t.get("size"),
                      emissive_float=path(t["emissive_float"]) if t.get("emissive_float") else None,
                      emissive_size=t.get("emissive_size"), blocks=bool(t.get("blocks")))
    entry = {"slot": int(t.get("slot", 1)), "material_guid": t["material_guid"]}
    if shared:
        return dict(entry, maps_of=shared), changed
    entry["flat_size"] = int(t.get("flat_size", 128))
    if maps:
        entry["maps"] = maps
    if donor is not None:
        if "emissive" not in maps:
            raise SystemExit("%s: \"emissive_donor\" without an emissive map (emissive_mipNN.png in %s, or "
                             "\"emissive_float\")" % (name, t["albedo_dir"]))
        if donor.startswith("name:"):
            entry["emissive_donor_name"] = donor[len("name:"):]
        else:
            entry["emissive_donor"] = donor.lower()
    return entry, changed


def worn_slot(c, t, creatures):
    """{"slot", "material_guid"} of `t` out of `c`'s more_textures with a "texture_of": the texture of its own that this
    earlier creature has in the same slot."""
    if t.get("albedo_dir"):
        raise SystemExit("%s: slot %s: albedo_dir or texture_of, not both" % (c["name"], t.get("slot")))
    return {"slot": int(t["slot"]), "material_guid": own_texture(c, t, "texture_of", creatures)["material_guid"]}


def own_texture(c, t, key, creatures):
    """The texture of its own that the earlier creature named by `t`[`key`] has in the slot of `c`'s texture `t`."""
    slot = int(t.get("slot", 1))
    for other in creatures:
        if other is c:
            break
        if other["name"] == t[key]:
            for o in [other.get("texture")] + other.get("more_textures", []):
                if o and int(o.get("slot", 1)) == slot and o.get("material_guid"):
                    return o
    raise SystemExit("%s: %s names no earlier creature with a texture of its own in slot %d: %s"
                     % (c["name"], key, slot, t[key]))


def more_textures(c, src, path, groups, creatures=()):
    """A creature's "more_textures" for the mod (texture_entry for each, or what it wears of an earlier one of
    `creatures`), and whether a GUID was added."""
    taken = {s["slot"] for s in material_slots(c["name"], c["materials"])} if c.get("materials") else set()
    if c.get("texture"):
        taken.add(int(c["texture"].get("slot", 1)))
    entries, changed = [], False
    for t in c["more_textures"]:
        name, slot = slot_name(c, t), int(t["slot"])
        if slot in taken:
            raise SystemExit("%s: slot %d has a material or a texture already" % (c["name"], slot))
        taken.add(slot)
        if t.get("texture_of"):
            check_texture_slot(c["name"], slot, groups)
            entries.append({"wears": worn_slot(c, t, creatures)})
            continue
        entry, added = texture_entry({"name": name, "texture": t}, src, path, groups, creatures, c)
        entries.append({"name": name, "texture": entry})
        changed = changed or added
    return entries, changed


BINARY_FILE = re.compile(r"^(icon_.+|.+(_blob|_albedo|_normal|_material|_emissive))\.lua$")
BINARY_NAME = re.compile(r"^.+-[0-9a-f]{16}\.bin$")
LUA_STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
LONG_STRING = 256  # shorter ones stay in the Lua file


def write_binary(out):
    """Moves the long strings (lua_bytes) of the generated textures, render data and icons in `out`/src into
    `out`/bin/<module>-<hash>.bin, which the module reads with EML's io.read_to_string (paths are relative to the mod's
    folder). The hash is the content's: a changed picture is a changed Lua file too. The clips stay text (their Lua
    references are counted there). bin files of ours that no module reads any more go."""
    src, folder, used = os.path.join(out, "src"), os.path.join(out, "bin"), set()
    for f in sorted(os.listdir(src)):
        if not BINARY_FILE.match(f):
            continue
        with open(os.path.join(src, f), encoding="ascii", newline="") as fh:
            text = fh.read()
        head, _, body = text.partition("\n")
        if not head.startswith("-- generated by tools/models/make_mod.py"):
            continue
        read = re.match(r'local s = io\.read_to_string\("bin/([^"]+)"\)', body)
        if read:  # made by an earlier build and not written again
            used.add(read.group(1))
            continue
        parts, at = [], [0]

        def move(m):
            data = re.sub(rb"\\(\d{3})", lambda d: bytes([int(d.group(1))]), m.group(0)[1:-1].encode("ascii"))
            if len(data) < LONG_STRING:
                return m.group(0)
            parts.append(data)
            at[0] += len(data)
            return "s:sub(%d, %d)" % (at[0] - len(data) + 1, at[0])
        body = LUA_STRING.sub(move, body)
        if not parts:
            continue
        data = b"".join(parts)
        name = "%s-%s.bin" % (f[:-len(".lua")], hashlib.sha256(data).hexdigest()[:16])
        used.add(name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "wb") as fh:
            fh.write(data)
        with open(os.path.join(src, f), "w", encoding="ascii", newline="\n") as fh:
            fh.write('%s\nlocal s = io.read_to_string("bin/%s")\nassert(#s == %d, "a damaged file, unpack the mod again: bin/%s")\n%s'
                     % (head, name, len(data), name, body))
    remove_binary(out, used)


def remove_binary(out, keep=()):
    """Removes write_binary's files from `out`/bin but those in `keep`, and the folder when it is empty."""
    folder = os.path.join(out, "bin")
    if not os.path.isdir(folder):
        return
    for f in os.listdir(folder):
        if BINARY_NAME.match(f) and f not in keep:
            os.remove(os.path.join(folder, f))
    if not os.listdir(folder):
        os.rmdir(folder)


def write_icons(src, icons, path):
    """The pack's "icons" ({name: folder}): icon_<name>.lua for each, a list of the folder's albedo_mipNN.png files'
    bytes, largest first, which a content script hands to emf_content's set_icon(item guid, require("icon_<name>")).
    Removes the icon modules of an earlier build that the pack no longer names."""
    for f in os.listdir(src):
        m = re.match(r"^icon_(.+)\.lua$", f)
        if m and m.group(1) not in icons:
            os.remove(os.path.join(src, f))
    for name, folder in icons.items():
        if not NAME.match(name):
            raise SystemExit("icon name '%s': use lowercase letters, digits and _" % name)
        folder = path(folder)
        pngs = sorted((f for f in os.listdir(folder) if re.match(r"^albedo_mip\d+\.png$", f)),
                      key=lambda f: int(re.search(r"\d+", f).group()))
        if not pngs:
            raise SystemExit("icon %s: no albedo_mipNN.png in %s" % (name, folder))
        parts = []
        for f in pngs:
            with open(os.path.join(folder, f), "rb") as fh:
                parts.append(lua_bytes(fh.read()))
        with open(os.path.join(src, "icon_%s.lua" % name), "w", encoding="ascii", newline="\n") as f:
            f.write("-- generated by tools/models/make_mod.py: the item picture %s, %d PNG levels (largest first)\n"
                    "return {\n%s\n}\n" % (name, len(parts), ",\n".join(parts)))


def remove_maps(src, name):
    """Removes the texture files of an earlier build of ours."""
    for kind in ("albedo",) + OPTIONAL_MAPS:
        target = os.path.join(src, "%s_%s.lua" % (name, kind))
        if os.path.exists(target):
            os.remove(target)


def build_prop(p, src, path):
    """A prop's model files (<name>_data.lua, _blob.lua, _albedo.lua) from its still glb, fitted by load_static_groups
    ("width" metres, "yaw" degrees, all its meshes in material slot "material"); returns (props.lua entry, whether a
    GUID was added to `p`)."""
    entry = prop_entry(p)
    source = rm.load_record(path(p["source_model_json"]))
    groups, report = gltf_in.load_static_groups(path(p["glb"]), width=p.get("width"), yaw=float(p.get("yaw", 0)),
                                                material=p.get("material"), material_count=len(source["materials"]))
    groups = encode.split_groups(groups)  # a dense prop (the second Stable's thatch) is more than one mesh
    blob, fields = encode.build(groups)
    ctr = fields["boundingSphere"]["center"]
    radius = max(((q[0] - ctr["x"]) ** 2 + (q[1] - ctr["y"]) ** 2 + (q[2] - ctr["z"]) ** 2) ** 0.5
                 for g in groups for q in g["pos"])
    data = dict(fields, debugName=p["name"], wholeModelRadius=radius)
    with open(os.path.join(src, p["name"] + "_data.lua"), "w", encoding="utf-8") as f:
        f.write("-- generated by tools/models/make_mod.py: record fields of the prop %s\nreturn %s\n"
                % (p["name"], lua_value(data)))
    with open(os.path.join(src, p["name"] + "_blob.lua"), "w", encoding="ascii", newline="\n") as f:
        f.write("-- generated by tools/models/make_mod.py: render data of the prop %s (vertices, indices), %d bytes\n"
                "return %s\n" % (p["name"], len(blob), lua_bytes(blob)))
    changed = False
    if p.get("texture"):
        entry["texture"], changed = texture_entry(p, src, path, groups)
    else:
        remove_maps(src, p["name"])
    print("%s: prop, %d meshes, %d bytes, %.2f x %.2f x %.2f m, model %s" % (
        p["name"], len(fields["meshes"]), len(blob), report["size"][0], report["size"][1], report["size"][2],
        p["model_guid"]))
    return entry, changed


USAGE = "usage: make_mod.py <pack.json> [--leave-out <creature name>]... [--empty-packs <folder>]"


def parse_args(argv):
    """(the pack's path, the creature names to leave out, the folder for empty old packs or None) from make_mod's
    command line."""
    if not argv or argv[0].startswith("--"):
        raise SystemExit(USAGE)
    leave, empty, rest = [], None, argv[1:]
    while rest:
        if rest[0] not in ("--leave-out", "--empty-packs") or len(rest) < 2:
            raise SystemExit(USAGE)
        if rest[0] == "--empty-packs":
            empty = rest[1]
        else:
            leave.append(rest[1])
        rest = rest[2:]
    return argv[0], leave, empty


JOINED = ("creatures", "props", "content_scripts", "icons")


def joined(pack, load):
    """The pack with what the pack files of its "packs" add (load(name) -> the file's dict; their "id" was a pack of its
    own once), theirs first: a new top-level dict over the same creature objects, with "old_packs", what mod.lua needs
    to know about them."""
    if not pack.get("packs"):
        return pack
    whole = dict(pack, creatures=[], props=[], content_scripts=[], icons={}, old_packs=[])
    for part in [load(name) for name in pack["packs"]] + [pack]:
        if part.get("packs") and part is not pack:
            raise SystemExit("%s: a pack in \"packs\" cannot have \"packs\" itself" % part["id"])
        for k in ("creatures", "props"):
            whole[k] += part.get(k, [])
        whole["content_scripts"] += [s for s in part.get("content_scripts", []) if s not in whole["content_scripts"]]
        whole["icons"].update(part.get("icons", {}))
        if part is not pack:
            shared = pack.get("content_scripts", [])  # those look for themselves whether another pack was first
            whole["old_packs"].append({"id": part["id"], "names": [e["name"] for k in ("creatures", "props") for e in part.get(k, [])]
                                       + ["content_" + os.path.basename(s)[:-4] for s in part.get("content_scripts", [])
                                          if s not in shared]})
    for key in ("name", "template_name", "template_guid", "model_guid"):
        seen = [e[key] for k in ("creatures", "props") for e in whole[k] if e.get(key)]
        if len(seen) != len(set(seen)):
            raise SystemExit("%s: %s twice: %s" % (pack["id"], key, sorted({v for v in seen if seen.count(v) > 1})))
    return whole


def write_empty_packs(pack, load, folder):
    """A pack that adds nothing for each of the pack's "packs", under its old id and its "empty_version", into
    folder/<id>: in a download it takes the place of the full one an older download brought (Kiln's launcher and a copy
    by hand replace a pack by its id, and remove none)."""
    for name in pack.get("packs", []):
        old = load(name)
        out = os.path.join(folder, old["id"])
        os.makedirs(os.path.join(out, "src"), exist_ok=True)
        what = "Empty: what this pack had is in the pack %s now. This one only takes the place of the old one." % pack["title"]
        with open(os.path.join(out, "src", "creatures.lua"), "w", encoding="utf-8") as f:
            f.write("-- generated by tools/models/make_mod.py: no creatures (mod.lua of %s looks)\nreturn {}\n" % pack["id"])
        with open(os.path.join(out, "src", "mod.lua"), "w", encoding="utf-8") as f:
            f.write("-- %s\n" % what)
        with open(os.path.join(out, "mod.json"), "w", encoding="utf-8") as f:
            json.dump({"id": old["id"], "name": old.get("title", old["id"]), "version": old["empty_version"],
                       "capabilities": ["patch"], "description": what,
                       "authors": old.get("authors", ["EMF contributors"])}, f, indent=2)
            f.write("\n")
        print("empty pack written to", out)


def leave_out(pack, names):
    """The pack without the creatures named (a build without a creature whose licence is not settled): a new top-level
    dict over the same creature objects, whose description is the pack's and each kept creature's own "description"
    (a creature's sentence and credit)."""
    have = [c["name"] for c in pack["creatures"]]
    unknown = [n for n in names if n not in have]
    if unknown:
        raise SystemExit("--leave-out %s: the pack has no such creature (it has %s)" % (", ".join(unknown),
                                                                                       ", ".join(have)))
    kept = [c for c in pack["creatures"] if c["name"] not in names]
    parts = [pack.get("description", "New creatures made with EMF tools/models.")]
    parts += [c["description"] for c in kept if c.get("description")]
    return dict(pack, creatures=kept, description=" ".join(parts))


def main():
    pack_arg, leave, empty = parse_args(sys.argv[1:])
    pack_path = os.path.abspath(pack_arg)
    base = os.path.dirname(pack_path)
    files = {}  # pack file -> what it holds; new GUIDs are written back into the one they belong to

    def load(name):
        p = os.path.join(base, name)
        if os.path.dirname(os.path.abspath(p)) != base:
            raise SystemExit("\"packs\": %s is not beside the pack (its paths are relative to its own folder)" % name)
        if p not in files:
            with open(p, encoding="utf-8") as f:
                files[p] = json.load(f)
        return files[p]

    full = load(os.path.basename(pack_path))
    if empty:
        write_empty_packs(full, load, empty)
        return
    pack = leave_out(joined(full, load), leave)
    if leave:
        print("left out:", ", ".join(leave))

    def path(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    out = path(pack["out"])
    os.makedirs(os.path.join(out, "src"), exist_ok=True)
    remove_stale(os.path.join(out, "src"),
                 module_names(pack),
                 own={c["name"] for c in pack["creatures"]
                      if c.get("own_proportions") and not c["own_proportions"].get("of") or c.get("new_skeleton")})
    write_icons(os.path.join(out, "src"), pack.get("icons", {}), path)
    content_modules = copy_content(os.path.join(out, "src"), pack.get("content_scripts", []), base)
    changed = False
    listing = []
    same_model = shared_geometry(pack["creatures"])
    models = {}  # name -> (groups, blob, record fields) of the models built
    rolling = {}  # name -> (own skeleton and clips, game skeleton) of the creatures with "paws"
    filled = {c["name"]: c for c in with_shared_skeletons(pack["creatures"])}
    for c in pack["creatures"]:
        if not NAME.match(c["name"]):
            raise SystemExit("creature name '%s': use lowercase letters, digits and _" % c["name"])
        for key in ("model_guid", "template_guid"):
            if not c.get(key):
                c[key] = str(uuid.uuid4())
                changed = True
        source = rm.load_record(path(c["source_model_json"]))
        built_new = None
        if c.get("new_skeleton"):
            for key in ("skeleton_guid", "graph_guid"):
                if not c["new_skeleton"].get(key):
                    c["new_skeleton"][key] = str(uuid.uuid4())
                    changed = True
        if c.get("game_dump"):
            model = rm.load_record(path(c["game_dump"]) + ".json")
            with open(path(c["game_dump"]) + ".render.bin", "rb") as f:
                groups = encode.groups_from_model(model, f.read())
            palette = model["skinningMap"]
        elif c.get("new_skeleton"):
            built_new = new_creature.build(c["new_skeleton"], path(c["glb"]), c["name"])
            model_glb = c["new_skeleton"].get("model_glb")
            widen_by = float(c["new_skeleton"].get("widen", 1.0))
            groups, report = new_creature.model_groups(path(c["glb"]), built_new,
                                                       material_count=len(source["materials"]),
                                                       model_glb=path(model_glb) if model_glb else None,
                                                       widen_by=widen_by)
            print("%s: model on the new skeleton, rest difference %.2g, %.2f times as wide"
                  % (c["name"], report["max_rest_difference"], widen_by))
            palette = None
        elif c["name"] not in same_model:
            groups, _ = gltf_in.load_groups(path(c["glb"]), rm.load_record(path(c["hierarchy"])),
                                            material_count=len(source["materials"]))
            palette = None
        if c["name"] in same_model:  # the same fitted model as an earlier creature: built once
            groups, blob, fields = models[same_model[c["name"]]]
        else:
            finish_groups(c, groups)
            blob, fields = encode.build(groups, palette=palette)
            models[c["name"]] = (groups, blob, fields)
        if c.get("closed") is not None:
            holes.check(c["name"], groups, float(c["closed"]))
        ctr = fields["boundingSphere"]["center"]
        radius = max(((p[0] - ctr["x"]) ** 2 + (p[1] - ctr["y"]) ** 2 + (p[2] - ctr["z"]) ** 2) ** 0.5
                     for g in groups for p in g["pos"])
        data = dict(fields, debugName=c["name"], wholeModelRadius=radius)
        if c["name"] in same_model:  # the earlier creature's files hold this model
            for suffix in ("_data.lua", "_blob.lua"):
                stale = os.path.join(out, "src", c["name"] + suffix)
                if os.path.exists(stale):
                    os.remove(stale)
        else:
            with open(os.path.join(out, "src", c["name"] + "_data.lua"), "w", encoding="utf-8") as f:
                f.write("-- generated by tools/models/make_mod.py: record fields of the model %s\nreturn %s\n"
                        % (c["name"], lua_value(data)))
            with open(os.path.join(out, "src", c["name"] + "_blob.lua"), "w", encoding="ascii", newline="\n") as f:
                f.write("-- generated by tools/models/make_mod.py: render data of %s (vertices, skin, indices), "
                        "%d bytes\nreturn %s\n" % (c["name"], len(blob), lua_bytes(blob)))
        entry = listing_entry(dict(c, own_proportions=filled[c["name"]]["own_proportions"]) if c.get("own_proportions") else c)
        if c["name"] in same_model:
            entry["geometry"] = same_model[c["name"]]
        if c.get("own_proportions") and not c["own_proportions"].get("of"):
            op = dict(c["own_proportions"])
            for k in ("sidecar", "reference_clip", "clips", "stand_clip"):
                if op.get(k) and (k, op[k]) not in (("reference_clip", "rest"), ("sidecar", "game")):
                    op[k] = path(op[k])
            built = own_creature.build(op, rm.load_record(path(c["hierarchy"])))
            write_own(os.path.join(out, "src"), c["name"], built)
            print("%s: own skeleton %s, %d clips retargeted" % (c["name"], op["skeleton_guid"], len(built["clips"])))
            rolling[c["name"]] = (built, rm.load_record(path(c["hierarchy"]))) if op.get("paws") else None
        if c.get("own_proportions"):
            roll = rolling.get(c["own_proportions"].get("of") or c["name"])
            if roll and c["name"] not in same_model:
                paw_check.check(c["name"], groups, *roll)
        if built_new:
            write_new(os.path.join(out, "src"), c["name"], built_new)
            print("%s: new skeleton %s (%d joints), %d clips" % (c["name"], c["new_skeleton"]["skeleton_guid"],
                                                                built_new["hierarchy"]["jointCount"],
                                                                len(built_new["clips"])))
        if c.get("texture"):
            entry["texture"], added = texture_entry(c, os.path.join(out, "src"), path, groups, pack["creatures"])
            changed = changed or added
        else:
            remove_maps(os.path.join(out, "src"), c["name"])
            if c.get("texture_of"):
                entry["wears"] = worn_texture(c, pack["creatures"])
                check_texture_slot(c["name"], entry["wears"]["slot"], groups)
        if c.get("more_textures"):
            if entry.get("wears") and entry["wears"]["slot"] in [int(t.get("slot", -1)) for t in c["more_textures"]]:
                raise SystemExit("%s: slot %d has a texture_of already" % (c["name"], entry["wears"]["slot"]))
            entry["more_textures"], added = more_textures(c, os.path.join(out, "src"), path, groups,
                                                         pack["creatures"])
            changed = changed or added
        listing.append(entry)
        print("%s: %d meshes, %d bytes, template %s %s" % (c["name"], len(fields["meshes"]), len(blob),
                                                            c["template_name"], c["template_guid"]))
    props = []
    for p in pack.get("props", []):
        if not p.get("model_guid"):
            p["model_guid"] = str(uuid.uuid4())
            changed = True
        entry, added = build_prop(p, os.path.join(out, "src"), path)
        changed = changed or added
        props.append(entry)
    write_scripts(os.path.join(out, "src"), pack, listing, content_modules, props)
    if pack.get("binary"):
        write_binary(out)
    else:
        remove_binary(out)
    with open(os.path.join(out, "mod.json"), "w", encoding="utf-8") as f:
        json.dump({"id": pack["id"], "name": pack.get("title", pack["id"]), "version": pack.get("version", "0.1.0"),
                   "capabilities": ["patch"],
                   "description": pack["description"],
                   "authors": pack.get("authors", ["EMF contributors"])}, f, indent=2)
        f.write("\n")
    if changed:
        for p, held in files.items():
            with open(p, "w", encoding="utf-8") as f:
                json.dump(held, f, indent=2)
                f.write("\n")
        print("new GUIDs were written into", ", ".join(files), "- keep them")
    print("mod written to", out)


if __name__ == "__main__":
    main()
