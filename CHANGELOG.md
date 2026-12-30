# Changelog

What every version changed for players is on the [Nexus page](https://www.nexusmods.com/enshrouded/mods/412); what older versions
did differently is at the end of [MODDING.md](mods/beastmaster/MODDING.md#what-changed-when).

## 1.44.1

- Petting a beast while it walks over to you no longer stops the whole mod. Before, the error "a world can only be used inside the
  callback that received it" could appear, and stables, Training Grounds and Breeding Dens no longer opened until the game was
  started again.

## 1.44.0

- Beasts keep up when you run or sprint: they set off once you are 6 m away and stay about 5 m behind you. Before, they stood until
  you were 10 m away, and a wolf was 30 m behind after 10 seconds.
- Beasts leave peaceful animals alone, such as goats, deer and hares, on Defending and Aggressive too. Before, a lion went for every
  goat it saw. Attack, and Assist when you hit one yourself, still send them.
- On Defending your beasts join in when you hit the same enemy twice. Before, they stood and watched until something hit you or them.
- On Assist your beasts stay with one foe when your swing strikes several. Before, they ran from one to the next at every swing.
- On Assist they no longer run back and forth when you shoot at something far away: they wait until it is within 45 m of you.
- A beast that comes back from a chase, or was just put beside you, obeys Attack and helps you at once, not 3 seconds later.
- A beast far from you goes on to the foe near you that you sent it at, instead of dropping it on the way.
- A beast whose foe just fell goes at once for the next one that hits you.
- A beast that finds no way to a foe, such as an archer on a rock, leaves it after 3 seconds and helps where it can.
- No beast is brought back beside you while you swim or climb. It comes as soon as you stand.
- A beast on its way back to you no longer lies down 15 m away when you stand still: it comes to you first.
- Boars, Shroud Boars and aurochs bite Scavengers and other foes on two legs. Before, they stood beside them and hardly ever bit.
  Wild boars are to you what they were.
- Wolves, foxes, hyenas, jackals and snakes bite foes that stand a step higher or on a slope. Before, they could give up the bite.
- Armour steadies wolves (with the new armour pack): in hide a light hit no longer interrupts them, in bone a medium one
  doesn't either, and in metal a heavy hit staggers them only briefly. Worn armour is one step weaker.
- Fixed: with other packs of new gear or creatures beside Beastmaster the game could crash before the main menu. The game has room for
  128 shapes of texture; the animals and armour took two of the last 19, now none.
- Fixed: on a slow or busy PC the mod could stay off after the start of the game or server ("the script ran longer than 1000 ms"
  in the log). It reads its files faster now.
- Lions have a new body: a full mane of separate locks, a sterner face, muscles under the skin. All four coats.
- Lionesses have a new body: a lean, strong build, a broad face, and front paws with toes that stand flat and fold as they walk.
  All four coats.
- Panthers have a new body: smooth muscles, a sharp face and front paws with toes and claws that stand flat. All six coats, the
  tiger among them.
- Bears have a new body: long rough fur, a heavy head and front paws with strong claws. All five coats, the bear of the
  bear pack, and all three armours laid on the new body.
- Bear cubs have a body of their own: a round head, big dark eyes, short soft fur. Lion cubs have thick legs, a shorter
  muzzle and larger eyes, on the new lioness's body and in all her coats.
- Bison have a new body: deep curls on the hump, head and front legs, a sharp face and horns with pale tips. All three coats.
- Musk oxen have a new body: long curling locks, a sharp face and broad horns with dark tips. All three coats.
- Sunmane has the lion's new body, heavy ridged ram's horns and a mane that turns from ember red to gold.
- Wolves have a new body: thick fur in separate locks, a real wolf's face, and paws with toes and claws. All five coats, the young
  ones and wolves in armour. The armour plates are rounder and lie closer. Wolves no longer close their eyes when they sleep.
- Young wolves are pups: a round head, short ears and muzzle, big eyes, thick legs and soft fur, in all five coats.
- Wolves in armour: the inside of the mouth is flesh again, not dark metal, and metal plates look like iron in the shade too.
- Stormcrest has the wolf's new body, with crystals along the back.
- Aurochs: the horns grow out of the sides of the head, one on each side, and no longer curl round the ears.
- Llamas and pack llamas: the fur has depth and looks crisper.

## 1.43.0

- Bears: the fur has depth, so light falls softly on it and the hard dark patches are gone. Every coat, the young ones and bears
  in armour.
- Foxes, hyenas and jackals of every coat, grown and young, close their eyes when they sleep.
- Bison: the third horn in the middle of the forehead is gone, and the beard moves as one piece.
- Mules and pack mules: the muzzle rests on the ground when they sleep and graze instead of sinking in, the legs no longer come
  through the back, the tail is whole and the pack mule's bag has no hole.
- Antelopes: a better tail and muzzle, cloven hooves, and no legs through the back when they sleep.
- Camels: neck, hump and bags hold together when they move, and the feet have two toes.
- Pack llamas: a better tail, feet with two toes, and no legs through the back when they sleep.
- Monitor lizards: no more holes at the elbows and shoulders.
- Fixed: a beast could get a loyalty point for a creature it never fought, when an enemy had vanished without dying.

## 1.42.0

- The wheel shows the beasts you cannot call yet as one entry. Pick it to read how to make them active and where their cards and talents are.
- Feed on the wheel names the bait of the animal in front of you.
- The whistle's key is now End, because many small keyboards have no number pad. A key you already have in your settings stays.
- Training and trials say what is missing when you cannot start one.
- A beast is now "out", "ready to call" or "at home" everywhere.
- Inspecting your own beast tells you when it has talent points to spend.
- Wolves close their eyes when they sleep: every coat, the young ones, Stormcrest and wolves in armour.
- Young wolves: the belly fur no longer hangs down and swings between the legs when they run.
- Wolves, Stormcrest and wolves in armour: the tail no longer shows a hole while they sleep.

## 1.41.0

- **Shroud Boars can be tamed**, beaten down or with raw lean meat, like the boar. They are as strong as a boar, and the cloud
  of a tame one does not hurt you.
- **Teams:** save your active beasts as one of three teams at a stable and change to a team in one click, or with
  `/beastmaster team`. You call them as always.
- With every active slot taken you can swap: choose **Make active** on a beast in the stable and pick the active one that goes
  there for it. This also works with a full stable. In the chat: `/beastmaster active Rex for Fang`.
- You can pet a beast that is out with you: look at it from close by while it is calm and press E. The first pet of each game day
  gives a loyalty point, out or at home. The setting **Pet the beasts that are out with you** switches it off.
- The Journal says where to look: click a family, and each kind you have not had names the animal it comes in place of, or where it
  lives, and its bait. If it cannot come in your world, it says why.
- Mark one kind as wanted, on its Journal page or with `/beastmaster want fox`: you get a message when a wild one is within 60 m,
  with its direction and bait. Taming one ends the mark.
- Fewer hitches on slow PCs and busy servers: after one long step Beastmaster no longer does extra work in the next one. In very
  big worlds it works less.
- Foxes and hyenas, grown and young: the fur on the chest and behind the front legs lies flat when they sleep or move. Before,
  jagged edges and dark holes showed.
- Names can have 20 characters in every script, Cyrillic, Chinese, Japanese and Korean too.
- The guide's topic about beasts helping each other is now called Pack tactics, and the tip for your first beast says how to
  switch its marker on.
- Fixed: things in the pack beast's bag were lost or doubled when the game was busy, when you left at that moment, or when the pack
  beast went home before its bag was filled again. Weapons in it keep their level and rarity.
- Fixed: feeding too fast cost extra bait. What was not eaten comes back to your bag, and a beast that dies at the last bite is no
  longer tamed.
- Fixed: a new enemy could bleed or take extra damage from what your beasts did to the one that died before it.
- Fixed: an order that cannot be done no longer ends your beast's Stay or Guard.
- Fixed: a call that finds no place for the beast no longer ends its training.
- Fixed: when the last animal of a trial is beaten the trial is won, also if you fall or leave in the second after.
- Fixed: breeding treats that cannot be given back at once come later.
- Fixed: the Beasts window could let the wrong beast go when an old world had a beast named with a number.
- If the world's beasts could not be saved, it is tried again after 10 seconds.
- If a beast falls just as you leave, you are told when you come back.
- Joined players: the beast line comes back by itself when it was lost.
- Fixed: a beast you had just tamed struck itself with its own bites in a fight, until it was called again. A weak one could kill
  itself that way.
- Young wolves, hyenas and jackals: the tail bends as it should. Before, its tip folded inside out when they slept or were stunned.

## 1.40.0

- Beasts in training swing at the dummy. On Kiln they stood before it and did nothing.
- Red and shadow foxes close their eyes when they sleep.
- The jackal's hind leg no longer has a gap on the inside of the hock, asleep or on the move.
- Young foxes have a smooth, bushy tail like the grown ones. Before, it was thin, with dark spots, and kinked when they slept.

## 1.39.0

- Beasts in training take turns at the dummy: one attacks while the others wait beside it. Before, they all went for it at once
  and pushed each other around.
- Change your pack beast into another kind: craft the harness or saddle of a llama, camel or mule and choose **Change to** in the
  Beasts window while the beast is at home. Its bag, its loyalty and the name you gave it stay. The old harness does not come back.
- The end of a trial says what each of your beasts earned, or why it earned nothing: paid once today already, at loyalty 10, bit
  nothing, or fell.
- The Journal names the reward beside each milestone and says whether you have it. The message when you reach one names it too. If
  the rewards are switched off in your world, both say so.
- Snakes sleep in a coil with their head on top, at home and while you stand still, and uncoil head
  first when they wake. Before, they lay stretched out as when awake.
- Goats, rams and deer close their eyes when they sleep.
- Wolves, grown, young and in armour, have a whole elbow as they move and a smooth hind leg when they sleep. The lioness has a
  smooth throat, the lynx a short tail with a black tip, and the elk's tail stays low when it runs.
- With a controller: the extra mod Beastmaster Controller has buttons for Attack, Follow, Stay, Guard here, Go there and Inspect
  too, without opening the list. You choose them in Kiln's menu, under Keys; none is set at the start.
- Fixed: an animal of a trial that another mod had made bigger or changed counted as beaten, stayed behind, could not be killed
  and could be tamed.
- Fixed: a beast so strong that it beat every animal of a trial with one bite got no points, and the won trial
  did not count among its deeds. Now it gets both. The end of a trial is told about a second later than before.
- Your beasts always leave the wild animals of Riders of Embervale alone, and Attack at one says why. That mod protects them from
  every helper of a player, so your beasts ran at them and did nothing.

## 1.38.1

- Fixed: long pauses on a PC or server with a slow or busy disk, above all in fights and while exploring. The game waits while
  Beastmaster's save file is written. Beastmaster now times each write, and when one is slow it saves less often: what comes all
  the time, such as points from kills, at most every two minutes, a newly tamed beast or a new loyalty within 20 seconds. On a
  good disk everything is saved as quickly as before.
- When a save made the game wait for a quarter of a second or more, the log now says so.
- Several things saved by one kill are written once, not one after the other.
- Fixed: when Beastmaster's files were loaded anew while you played, a coloured animal or an alpha that had come into the world
  less than half a minute before was forgotten.

## 1.38.0

- The first version in this repository. Before, Beastmaster was a part of [EMF](https://github.com/matenm/emf-enshrouded).
