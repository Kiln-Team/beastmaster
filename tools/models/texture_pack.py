"""Make an EML content mod that only puts other pictures into the materials of packs made by make_mod.py.

  python tools/models/texture_pack.py pack.json

pack.json (relative paths are relative to it):
  {
    "id": "my_beasts_hd", "title": "My beasts: HD textures", "version": "1.0.0", "out": "content/my_beasts_hd",
    "description": "...",
    "after": ["my_beasts"],                  # the ids of the packs with the materials (also ids they had or will have:
                                             #   one that is not installed is passed over)
    "textures": [
      {
        "name": "wolf",                      # names its files
        "materials": ["<material GUID>"],    # material_guid of the packs' textures; all of them get these pictures
        "albedo_dir": "tex/wolf",            # the folders with albedo_mipNN.png, normal_mipNN.png, material_mipNN.png
        "normal_dir": "maps/wolf", "material_dir": "maps/wolf",   # each optional: that image stays the pack's
        "albedo_size": 2048, "normal_size": 1024, "material_size": 512,   # optional: the first level taken
        "made_for": {"albedo_dir": "tex1024/wolf", "size": 1024}  # optional: the pack's own colours these are for
      }
    ]
  }
The mod adds no resource: no model, template, material or GUID of its own. EML runs mods in no fixed order and refuses a
second resource with a GUID that is there already, so the mod first requires "mods.<id>" of each pack in "after" (EML runs
a mod once, whoever asks first) and then writes size, levels and contents of the images in the packs' own materials.
Everything that wears such a material (a young one, another pack's texture_of) wears the new picture. A material that is
not there (another version, a pack that is not installed, a dedicated server without render data) is passed over.
"made_for": the pictures belong to a model's texture places. The small levels of the pack's colour picture are compared
with the ones named here; a pack with another picture there (a model made anew) keeps its own and the log says so.
mod.json says "side": "client", "clients": "none": each player's own choice, no server asks for it.
The pictures are blocks (texture_blocks.py, needs NumPy and Pillow) in files under bin/, one for each different picture.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_mod  # noqa: E402

KINDS = ("albedo", "normal", "material")
TAIL = 4096  # levels under this many bytes are a texture's mip tail

MOD_LUA = r'''-- %(title)s: an EML data patch made by EMF's tools/models/texture_pack.py.
-- It adds nothing: it puts other pictures into materials that other packs add. Without it they look as they are.
if not loader.features.patch then
	return
end

local function log(...) print("%(id)s:", ...) end
local pack = require("textures")

-- the packs first (EML runs mods in no fixed order, and each once)
for _, id in ipairs(pack.after) do
	if loader.has_mod(id) then require("mods." .. id) end
end

local function read(file, size)
	local s = io.read_to_string("bin/" .. file)
	assert(#s == size, "a damaged file, unpack the mod again: bin/" .. file)
	return s
end

local made = {}  -- a file's contents: several materials may wear one picture
local function contents(p)
	if not made[p.file] then
		local s = read(p.file, p.size)
		made[p.file] = { chain = game.assets.create_content(buffer.wrap(s)),
			tail = game.assets.create_content(buffer.wrap(s:sub(p.tail + 1))) }
	end
	return made[p.file]
end

local function put(tex, p)
	assert(tostring(tex.format) == p.format, "the picture is " .. p.format .. ", the texture " .. tostring(tex.format))
	local c = contents(p)
	tex.width, tex.height, tex.levelCount = p.width, p.width, p.levels
	tex.content.hash = c.chain
	tex.mipTailContent.hash = c.tail
	tex.mipTailContent.sortKey = c.tail.hash2
	while #tex.mipChainContentRanges > 0 do table.remove(tex.mipChainContentRanges) end
	for _, start in ipairs(p.starts) do
		table.insert(tex.mipChainContentRanges, { start = start, count = p.size - start })
	end
end

local function kind_of(im)
	local name = tostring(im.texture.debugName)
	return name:find("albedo") and "albedo" or name:match("_([a-z]+)_map")
end

-- are the pack's colours the ones these pictures were made for? (the bytes of its small levels)
local function is_for(images, t)
	if not t.made_for then return true end
	for _, im in ipairs(images) do
		if kind_of(im) == "albedo" then
			local c = game.assets.get_content(game.guid.from_content_hash(im.texture.mipTailContent.hash))
			return c ~= nil and c:read_data():to_string() == read(t.made_for.file, t.made_for.size)
		end
	end
	return false
end

local changed, absent = 0, 0
for _, t in ipairs(pack.textures) do
	for _, guid in ipairs(t.materials) do
		local mat = game.assets.get_resource(guid, "keen::RenderMaterialResource")
		if not mat then
			absent = absent + 1
		else
			local ok, err = pcall(function()
				local images = mat.data.images
				if not is_for(images, t) then
					log(t.name .. ": " .. guid .. " has other colours than these were made for: it keeps its own")
					return
				end
				for _, im in ipairs(images) do
					local p = t[kind_of(im)]
					if p then
						local fine, why = pcall(put, im.texture, p)
						if not fine then log(t.name .. ": " .. guid .. ": an image keeps the pack's picture: " .. tostring(why)) end
					end
				end
				changed = changed + 1
			end)
			if not ok then log(t.name .. ": " .. guid .. " keeps the pack's pictures: " .. tostring(err)) end
		end
	end
	collectgarbage()
end
log(string.format("%%d materials have the HD pictures, %%d are not installed", changed, absent))
'''


def level_files(who, folder, kind, size):
    pngs = sorted(f for f in os.listdir(folder) if re.match(r"^%s_mip\d+\.png$" % kind, f)) if os.path.isdir(folder) else []
    if not pngs:
        raise SystemExit("%s: no %s_mipNN.png in %s" % (who, kind, folder))
    return [os.path.join(folder, f) for f in make_mod.levels_from(pngs, folder, size, who)]


def blocks(who, folder, kind, size):
    """(the levels' blocks, largest first; the first level's width) of a folder's pictures"""
    import texture_blocks
    levels, (w, h) = texture_blocks.encode_pngs(level_files(who, folder, kind, size), texture_blocks.FORMATS[kind])
    if w != h or w & (w - 1) or len(levels) != w.bit_length():
        raise SystemExit("%s: %s: a square power of two with every level down to 1x1 is needed" % (who, kind))
    return levels, w


def keep(out, name, data, used):
    """`data` as a file of `out`/bin named by its content (a second one with the same content uses the first's)"""
    digest = hashlib.sha256(data).hexdigest()[:16]
    file = used.setdefault(digest, "%s-%s.bin" % (name, digest))
    os.makedirs(os.path.join(out, "bin"), exist_ok=True)
    with open(os.path.join(out, "bin", file), "wb") as f:
        f.write(data)
    return file


def picture(out, name, kind, levels, width, used):
    import texture_blocks
    starts, at = [], 0
    for b in levels:
        if len(b) >= TAIL:
            starts.append(at)
        at += len(b)
    tail = sum(len(b) for b in levels if len(b) >= TAIL)
    return {"file": keep(out, "%s_%s" % (name, kind), b"".join(levels), used), "size": at, "tail": tail, "width": width,
            "levels": len(levels), "format": texture_blocks.FORMATS[kind], "starts": starts}


def build(pack, base):
    """Writes the mod of `pack` (relative paths: to `base`); returns its folder."""
    def path(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    out, used, entries, seen = path(pack["out"]), {}, [], {}
    os.makedirs(os.path.join(out, "src"), exist_ok=True)
    for t in pack["textures"]:
        name = t["name"]
        if not make_mod.NAME.match(name):
            raise SystemExit("texture name '%s': use lowercase letters, digits and _" % name)
        entry = {"name": name, "materials": [g.lower() for g in t["materials"]]}
        for g in entry["materials"]:
            if not make_mod.new_creature.GUID.match(g):
                raise SystemExit("%s: a material is named by its GUID, not %r" % (name, g))
            if seen.setdefault(g, name) != name:
                raise SystemExit("%s: the material %s has the pictures of %s already" % (name, g, seen[g]))
        for kind in KINDS:
            if t.get(kind + "_dir"):
                entry[kind] = picture(out, name, kind, *blocks(name, path(t[kind + "_dir"]), kind, t.get(kind + "_size")), used)
        if not any(k in entry for k in KINDS):
            raise SystemExit("%s: no pictures (albedo_dir, normal_dir, material_dir)" % name)
        if t.get("made_for"):
            levels, _ = blocks(name, path(t["made_for"]["albedo_dir"]), "albedo", t["made_for"].get("size"))
            data = b"".join(b for b in levels if len(b) < TAIL)
            entry["made_for"] = {"file": keep(out, name + "_made_for", data, used), "size": len(data)}
        entries.append(entry)
    make_mod.remove_binary(out, set(used.values()))
    with open(os.path.join(out, "src", "textures.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write("-- generated by tools/models/texture_pack.py\nreturn %s\n"
                % make_mod.lua_value({"after": pack["after"], "textures": entries}))
    with open(os.path.join(out, "src", "mod.lua"), "w", encoding="utf-8", newline="\n") as f:
        f.write(MOD_LUA % {"id": pack["id"], "title": pack.get("title", pack["id"])})
    with open(os.path.join(out, "mod.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"id": pack["id"], "name": pack.get("title", pack["id"]), "version": pack.get("version", "0.1.0"),
                   "capabilities": ["patch"], "side": "client", "clients": "none", "description": pack["description"],
                   "authors": pack.get("authors", ["EMF contributors"])}, f, indent=2)
        f.write("\n")
    return out


def main(argv):
    if len(argv) != 1 or argv[0].startswith("-"):
        raise SystemExit("usage: texture_pack.py <pack.json>")
    pack_path = os.path.abspath(argv[0])
    with open(pack_path, encoding="utf-8") as f:
        pack = json.load(f)
    out = build(pack, os.path.dirname(pack_path))
    folder = os.path.join(out, "bin")
    print("%d textures, %.1f MB in %s" % (len(pack["textures"]), sum(os.path.getsize(os.path.join(folder, f))
                                                                    for f in os.listdir(folder)) / 1e6, out))


if __name__ == "__main__":
    main(sys.argv[1:])
