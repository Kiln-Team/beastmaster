-- Another kind of pack beast (the Beasts window's "Change to" buttons): the harness or saddle of the new kind is taken from the
-- player's bag, and their pack beast is of that kind from then on. The old harness does not come back. It stays the same
-- beast: its loyalty, who may order it, a name its owner gave it, and its bag, which is kept for the player (bag.lua).
-- Only while it is at home, one change at a time for each player. Everything is looked at again when the item was taken (the
-- answer comes some steps later): when it cannot change any more, the item goes back.
-- M.new(env) where env has: now(world), beasts() (the roster), bag (bag.lua's), tell(world, player, text), save().
local species = require("species")
local words = require("words")

local M = {}
local K = {}
K.__index = K

M.KEY = "pack.to."       -- a button's key: this and the kind's id
local ANSWER_S = 30      -- a take without an answer for this long does not hold up the next one

function M.new(env)
	return setmetatable({ env = env, under_way = {} }, K)  -- under_way: account -> {at, id}
end

-- A world was loaded: an answer from before gives its item back.
function K:reset() self.under_way = {} end

-- Why `beast` cannot change now, whatever is in the bag, or nil.
local function not_now(say, beast)
	if beast.out then return say("Send {name} home first.", { name = beast.name }) end
	if beast.rest > 0 then return say("{name} rests: wait until it can come again.", { name = beast.name }) end
end

-- What `sp`'s harness or saddle is called in the game (a kind of another mod may not say it: its word then).
function M.item(say, sp) return sp.harness_name or say.known(sp.harness_word) end

local function no_item(say, sp) return say("You need this in your bag: {item}.", { item = M.item(say, sp) }) end

-- The buttons for pack beast `beast`: {key, text, off, tip}, one for each other kind whose harness the game knows.
function K:buttons(world, player, beast, say)
	local out, carried = {}, nil
	for _, sp in ipairs(self.env.bag:kinds(world)) do
		if sp.id ~= beast.species then
			carried = carried or self.env.bag:carried(world, player)
			local why = not_now(say, beast) or not carried[sp.id] and no_item(say, sp) or nil
			out[#out + 1] = { key = M.KEY .. sp.id, text = say("Change to: {kind}", { kind = species.name(sp, say) }), off = why and true or nil,
				tip = why or say("It takes this from your bag: {item}. The old one does not come back. Name, loyalty and bag stay.",
					{ item = M.item(say, sp) }) }
		end
	end
	return out
end

-- The kind `id` that `beast` of `account` can become now; or nil and why (no why: there is no such button).
function K:check(world, player, account, beast, id, say)
	local to
	for _, sp in ipairs(self.env.bag:kinds(world)) do
		if sp.id == id and id ~= beast.species then to = sp end
	end
	if not to then return nil end
	local busy = self.under_way[account]
	if busy and self.env.now(world) - busy.at < ANSWER_S then return nil, say("Your pack beast is being changed already.") end
	local why = not_now(say, beast) or not self.env.bag:carried(world, player)[id] and no_item(say, to)
	if why then return nil, why end
	return to
end

local function still_theirs(self, account, beast, from)
	for _, b in ipairs(self.env.beasts():list(account)) do
		if b == beast then return b.species == from and not b.out and b.rest <= 0 end
	end
	return false
end

-- Takes the item and changes `beast`. What to say now, or nil: the answer comes later, as a message.
function K:change(world, player, account, beast, id, say)
	local to, why = self:check(world, player, account, beast, id, say)
	if not to then return why end
	local from, mine = beast.species, { at = self.env.now(world) }
	self.under_way[account] = mine
	local called, queued = pcall(emf.take, world, player, to.harness, 1, function(w, taken)
		local current = self.under_way[account] == mine
		if current then self.under_way[account] = nil end
		local say = words.of(player, account)  -- as they are now
		if (taken or 0) < 1 then
			if current then self.env.tell(w, player, no_item(say, to)) end
			return
		end
		if not (current and still_theirs(self, account, beast, from)) then
			pcall(emf.give, w, player, to.harness, 1)
			self.env.tell(w, player, say("{name} did not change. You get this back: {item}.", { name = beast.name, item = M.item(say, to) }))
			return
		end
		self.env.beasts():change_kind(account, beast, to.id, species.by_id(from).name, to.name)
		self.env.save()
		self.env.tell(w, player, beast.name == to.name and say("{kind} is your pack beast now. Its loyalty and its bag are as they were.",
			{ kind = species.name(to, say) }) or say("{name} changed to: {kind}. Its loyalty and its bag are as they were.",
			{ name = beast.name, kind = species.name(to, say) }))
	end)
	if not (called and queued) then
		self.under_way[account] = nil
		return say("Your bag could not be checked just now; try again.")
	end
end

return M
