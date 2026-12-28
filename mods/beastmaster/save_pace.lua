-- How often the save file is written (1.38.1). The game stands still while the host writes it: a few milliseconds on a good
-- disk, but seconds on a slow or busy one. So each write is timed, and slow ones come less often:
-- what a player would miss (a beast tamed, a loyalty reached: `soon` false) waits at most URGENT_MAX_S after the last write,
-- what comes all the time (points from kills, a rest, a treat's time: `soon` true) at most SOON_MAX_S.
-- One quick write does not mean the disk is fast again: what is reckoned with halves with each write.
local M = {}
local S = {}
S.__index = S

M.SLOW_S, M.STALL_S = 0.1, 0.25            -- from here on a write is slow (for `soon`), and one that everybody notices
M.SOON_TIMES, M.SOON_MAX_S = 60, 120       -- the wait after a write, in its own lengths, and at most
M.URGENT_TIMES, M.URGENT_MAX_S = 10, 20
M.SAY_AGAIN_S = 600                        -- the log hears of a stall this often

-- clock() -> seconds that go on while the disk is waited for; log(text).
function M.new(clock, log)
	return setmetatable({ clock = clock, log = log, cost = 0 }, S)
end

-- Another world: its time starts anew. What the disk is like is kept.
function S:reset() self.at, self.said, self.text = nil, nil, nil end

-- Whether a write may be made at `now`.
function S:may(now, soon)
	if not self.at or now < self.at then return true end
	if self.cost < (soon and M.SLOW_S or M.STALL_S) then return true end
	local wait = soon and math.min(M.SOON_MAX_S, self.cost * M.SOON_TIMES) or math.min(M.URGENT_MAX_S, self.cost * M.URGENT_TIMES)
	return now - self.at >= wait
end

-- write(text), timed. False when it could not be written. The host leaves out a text that is on the disk already: that says nothing about the disk.
function S:write(now, text, write)
	local t0 = self.clock()
	local ok = write(text)
	if text == self.text then return true end
	local took = math.max(0, self.clock() - t0)
	self.text = ok ~= false and text or nil
	self.at, self.cost = now, math.max(took, self.cost / 2)
	if took >= M.STALL_S and (not self.said or now - self.said >= M.SAY_AGAIN_S) then
		self.said = now
		self.log(string.format("saving the beasts took %.1f s, and the game waited for it: the disk is slow or busy. "
			.. "Beastmaster saves less often for now.", took))
	end
	return ok ~= false
end

return M
