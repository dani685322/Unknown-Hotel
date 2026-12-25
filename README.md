# Unknown Hotel

**One night, one hundred doors, and you are not the only guest.**

Unknown Hotel is a horror game you play in the browser, alone or with up to three friends. You come in out of the rain at six in the evening and sign the guest book. If you are still there at six in the morning, you may leave.

This is an original game. Its residents, rooms, rules, story, models, sounds and music are its own and were made for it.

It is built with Three.js, keeps parties and accounts on its own Node.js server or, without one, on Firebase, and comes with **Unknown Halls**, a launcher with a Creator Studio for safe scenes of your own.

## Features

- Three floors with their own rooms, sounds and residents:
  - **The Hotel**: Doors 001 to 100, the clock turns an hour every eight or nine doors, from six in the evening to six in the morning.
  - **The Cellars**: Doors C01 to C100, 100 doors under the hotel, from the laundry chute to the coal cage.
  - **The Back Stairs**: Doors S01 to S36, a race with ten coats behind you.
- The whole floor is laid out from a seed and built at the start of a run, so no door has anything to load.
- Hallways in many shapes, and between them big rooms: a ballroom, a swimming bath, a little theatre, a winter garden, a kitchen, an underground lake and more. Every one is modelled in Blender.
- Twenty-four residents. Each follows its trade, and each has its own way to get past it (see **Who lives here**).
- Things to do: serve dinner, put overdue books back, bolt doors behind you, and at the last door flick the four levers of the fuse box.
- Wardrobes to climb into (somebody rents them), drawers to search, and hands that reach for what you use.
- Public and private parties of up to four, with codes, guest accounts, a chat that pops up with tabs and whispers, gestures, and helping up whoever has fallen.
- Five difficulties, Easy to Hell, and nine house rules that make a run harder or kinder, for more or less gold.
- Hats and coats for your guest, seen by your friends.
- A guest register with a painted portrait of everybody you have met, and twenty-one badges.
- **APEX**, a chat of our own beside the game, with spaces, channels and direct messages.
- A front desk, `launcher.html`: a start page with the lobby, how to play and what is new.
- Admin terminal and chat commands for Owners; the main owner can make other players Owners.
- All sounds and music are made while you play; there is not one sound file.
- Autosave for solo runs in the Hotel and the Cellars, with Resume on the title screen. Runs from older versions go on.

## Play right away

### In the browser, with GitHub Codespaces

1. Click the green **Code** button on the repository page, open the **Codespaces** tab and choose **Create codespace on main**.
2. When the editor has loaded, open the terminal and run:

   ```bash
   npm install
   npm run dev
   ```

3. Open the link that pops up, or port `5173` in the **Ports** tab.

### On your own computer, from a ZIP

1. Click the green **Code** button and choose **Download ZIP**, then unpack it.
2. Install [Node.js](https://nodejs.org/) 22 or newer.
3. Open a terminal in the unpacked folder and run:

   ```bash
   npm install
   npm run dev
   ```

4. Open `http://localhost:5173`.

### As one file, without a server

[`chromebook/Unknown-Halls.html`](chromebook/Unknown-Halls.html) is the whole game in a single page. Download it with the **Download raw file** button and open it, on a Chromebook from the Files app; it opens in Chrome.

- Playing alone needs no internet. Parties and accounts are online, through Firebase (a Google service), so they need it; APEX needs the project's own server.
- Settings and saved runs stay in the browser of that device.
- Or download the whole project as a ZIP, unpack it, and open `index.html`: it leads to the packed game by itself. Unpack the ZIP first; do not open the page inside it.

Make it again after every change of the game with `npm run build:chromebook`.

### Always the newest version: the loader

[`chromebook/Open-Unknown-Halls.html`](chromebook/Open-Unknown-Halls.html) is a small page that fetches the newest `Unknown-Halls.html` from this project on GitHub each time you open it, so there is nothing to download again after an update.

1. Open the file on GitHub and press **Download raw file**, or copy its text into the Text app and save it as `Open-Unknown-Halls.html`.
2. Open it from the Files app. It counts the MB as they arrive, then the hotel opens.

- It needs internet. Without it, it says so and offers **Try again**; the downloaded one-file copy still works offline.
- It only ever fetches our own game file.
- At school, use it only in the times your school allows.

## Controls

| Key | Action |
| --- | ------ |
| `W` `A` `S` `D` | Move. Unlocked doors open when you walk into them |
| Mouse | Look |
| `Shift` | Run |
| `C` | Crouch (press again to stand) |
| `E` | Use: doors, drawers, wardrobes, mirrors, chairs, bolts, things to carry, and helping a fallen teammate |
| `Q` | Use the item in your hand. In a wardrobe: pay the rent. With the Night Auditor: pay your bill |
| `F` | Light on or off |
| `1` to `6` | Choose an item |
| `G` | Gestures, then a number. In the chat: `/e dance` |
| `T` | Chat. `Tab` changes the tab: everything, your party, or a whisper to one teammate |
| `V` | Mute or unmute your microphone in a voice call |
| `1` to `4` | At the fuse box of the last door: flick the levers |
| `A` `D` | Rock your way out when the Runner has rolled you up |
| `O` | Options (pauses a solo run) |
| `/` | Admin terminal (with a role that has commands) |
| `X` | Give up while you lie on the floor |

Any key skips the arrival. Playing needs a keyboard; touch gestures can still turn the camera.

## Who lives here

### In the Hotel

Doors in the Hotel bring nobody. The Rosace, the Girandole, the Gazelier, the Latchling, Gloam, the Porter, Linen, the Sitter, the Drizzle, the Night Auditor and the Wake-Up Call each have a clock of their own: about every five minutes there is a 50% chance that each comes (more on harder difficulties), as soon as the room suits it. Several can be about at once, but only one that rushes, and never Gloam together with Linen. The others belong to their rooms.

| Name | From door | How to get past |
| --- | --- | --- |
| The Rosace | 004 | Plaster falls: stand in a door frame, under an arch or in a wardrobe |
| The Miscount | 004 | On a false door the number and the handle are the wrong way round |
| The Gazelier | 005 | Walk with the dark between its beams. When it hisses, it turns the other way |
| Gloam | 008 | Keep your light burning, or hide |
| The Girandole | 012 | Turn both mirrors to the wall, but not while the glass burns |
| The Porter | 014 | Keep walking while his wheels squeak. Do not hide |
| Linen | 022 | Put your light out until she has crawled past |
| The Sitter | 030 | Keep your eyes on her and walk backwards |
| The Butler | 037 and 100 | Whoever sits is a guest: take a chair when he comes. At 100 he cannot see: crouch |
| The Hush | 050 | It cannot see. Crouch, keep a bookcase between you, or hide in a wardrobe |
| The Concierge | 085 | When he calls a number, stand at that door before he rings again |
| The Turnkey | 045 | In the Run Chase hold Shift, open every door and do not stop |
| The Latchkey | 071 | Shut the doors behind you, or keep running while it lies against a wall |
| The Latchling | dark rooms | Your keys jingle by themselves: stand still for a moment |
| The Lodger | wardrobes | When he knocks, pay the rent with `Q` or climb out |
| Thimble | drawers | He borrows five gold. Catch him, and he gives back ten |
| The Drizzle | 010 to 049 | When it rains, stand right under them, by a door or in a wardrobe |
| The Runner | from 010 | Walk beside the carpet. Rolled up: rock out with `A` and `D` |
| The Night Auditor | 051 to 091 | Pay with `Q`, show a receipt, or dodge its count and pull its crank |
| The Wake-Up Call | from 059 | Press the stop on its head before it rings |

### In the Cellars and on the Back Stairs

| Name | From door | How to get past |
| --- | --- | --- |
| Clatter | C04 | It cannot leave the rails. When they hum, stand against the wall |
| The Drip | C04 | Walk round where water falls, and stop when it twitches |
| The Stoker | C77 and C100 | He cannot bear an open furnace. Open one, and be somewhere else. At C100, crouch |
| The Livery | S01 | You cannot hide. Keep walking, and wind every clock you see |

The Drizzle (C10 to C49), the Night Auditor (from C30) and the Wake-Up Call (from C59) come down to the Cellars too, as do Gloam and the Porter. Below, visitors still come with the doors.

Choose the floor on the title screen under **House rules**, or at the party desk.

## Playing with friends

1. Press **Party** on the title screen and log in, sign up, or choose **Play as guest**: a name is enough.
2. Open a party: give it a name, choose a difficulty, and decide whether it appears in the list.
3. Tell your friends the code on the brass plate, or let them pick the party from the list.
4. The leader chooses the floor, the difficulty and the house rules. With two guests or more (a hotel buddy counts) the leader starts the night.

Everyone walks through the same hotel, and what you carry, serve, bolt or answer counts for the whole party. What lies in the drawers is there for each of you. Whoever loses all health lies on the floor for up to 28 seconds, less each time: stand beside them, press `E` and keep still to help them up.

Everybody needs the same version of the game. After an update, reload the page before you join.

**Voice calls** (private parties only): press **Join voice** in your party; a notice comes first. Voice goes straight between your computers. People in your call can find out your internet address (roughly your town and internet provider) and your computer's address on your home or school network, and a free Google server (`stun.l.google.com`) also sees your internet address to help you connect. Anyone with your party code can join and hear you, so only call people you know. `V` mutes your microphone, and **People** on the call badge has a **Silence** button for each player. The game records nothing, but it cannot stop someone else from recording. Headphones stop echoes.

The easiest way to play with a friend anywhere is the [single file](#as-one-file-without-a-server) or the web copy: parties go through Firebase, so nobody has to run anything. The two ways below are for a game served by your own PC, which keeps its parties and accounts on its own server.

### With a friend somewhere else

The game stays on your PC, and VS Code gives it an address on the internet for as long as you play:

1. Keep `npm run dev` running. In a second terminal, run `npm run friends`. It serves only the finished game, none of your files.
2. In VS Code open the **Ports** tab, choose **Forward a Port**, type `4173`, and sign in with GitHub.
3. Right-click the row, **Port Visibility**, **Public**. Copy the **Forwarded Address**, add `?play=1`, and send it to your friend.
4. When you have finished playing, right-click the row and choose **Stop Forwarding Port**. While it is on, everybody who has the link can open the game.

### Over your home network

Other devices on the same Wi-Fi can open the game that runs on your PC:

1. On the PC, run `npm run dev` and keep it open. It prints a **Network** address.
2. Let the game through the Windows firewall once. In PowerShell opened **as administrator**:

   ```powershell
   New-NetFirewallRule -DisplayName "Unknown Halls game" -Direction Inbound -Protocol TCP -LocalPort 5173 -Action Allow -Profile Private -RemoteAddress LocalSubnet
   ```

3. On the other device, open that address with `/?play=1` at the end, and sign in with an account of its own.

This is plain `http`. Some managed devices only open `https` pages; use the single file there.

The first time, the game picks lighter graphics on Chromebooks and other modest machines; the lightest preset is **Lowest**. If it still runs slowly it turns them down by itself. **Options** has a switch for that, and choosing a preset yourself keeps your choice.

## For developers

### Requirements

- [Node.js](https://nodejs.org/) 22 or newer, with npm.
- A modern desktop browser such as Chrome, Edge or Firefox.

### Start

```bash
git clone https://github.com/dani685322/Unknown-Hotel.git
cd Unknown-Hotel
npm install
npm run dev
```

`npm run dev` starts the game in Vite on `http://localhost:5173`, the only port the browser needs, and the API and WebSocket server on port `8080`. Vite passes `/api` and `/ws` on to it. In Codespaces or another forwarded environment, open the forwarded address of port `5173`. Stop both with `Ctrl+C`.

Separately: `npm run dev:frontend` starts only the page (playing alone works without the server), `npm run server` only the server.

### Build and tests

```bash
npm run build
npm run build:chromebook
node --test
node --check server/index.js
```

### Models

Everything you see is modelled and animated in Blender by the scripts in `blender/`. `hotel_kit.py` and `trade_kit.py` hold the shared tools, and every creature and room has a script of its own. To rebuild one after changing it:

```powershell
blender --background --factory-startup --python blender/figure.py
```

This writes the `.glb` for the game, a scene to open in Blender, and preview pictures. Some files still carry the short working names from the first months:

| In the game | Script and model |
| --- | --- |
| The Rosace, the Girandole, the Latchling | `rosace`, `girandole`, `latchling` |
| The Gazelier, the Butler, the Latchkey | `eyes`, `figure`, `latchkey` |
| Thimble, the Miscount, the Lodger | `thimble` (timothy), `miscount` (dupe), `lodger` (hide) |
| Gloam | `small_ones` |
| The Porter, Linen, the Sitter, the Concierge | `porter`, `linen`, `sitter`, `concierge` |
| Clatter, the Drip, the Stoker, the Livery | `clatter`, `drip`, `stoker`, `livery` |
| Mister Lost, small frights, hats | `keeper`, `frights`, `hats` |
| The Drizzle, the Runner, the Night Auditor, the Wake-Up Call | `drizzle`, `runner`, `auditor`, `wakeup` |
| Players and their gestures | `explorer`, `explorer_gestures` |
| Building kits | `hall_kit`, `hall_parts`, `service_kit`, `backstairs_kit`, `vault_kit`, `works_kit`, `luggage_kit` |
| Things to hold and to carry | `items`, `errands` |
| Rooms | every script that ends in `_room`, and `library`, `courtyard`, `seek_hall`, `arrival` |

A big room is one `.glb` with its pieces and one `-layout.json` that says where they stand, what you bump into, and where wardrobes, dressers and lamps are. `src/world/setRooms.js` puts it together, and the tests check that every one can be crossed. What a floor consists of stands in one table, `src/world/floors.js`.

## Admin

Admin commands need a signed-in account that is listed in `Secret Folder/UsernameAdmin.js` or has been given a role. The names in that file can only sign up after the main owner has typed `/invite <name>`, so nobody can take one of them first. A display name never grants access, and the server checks the account again before a command reaches another player. Open the terminal with `/`, a backtick, or `Ctrl+Shift+A`, or press `T` and type a command such as `/heal all` in chat.

Online accounts (the single file and the web copy) are different: no server checks who takes a name, so a username gives nothing. They have Owner commands only when the Firebase database marks them under `owners/<account id>`. The main owner's mark is the word `main`, typed in the Firebase console, and only that account can use `/role` (which writes `true` for the others). Whoever signs up with a name first keeps it, so sign up the Owner names before sharing the game.

Most commands can be aimed at a player: add a name, `@name` or `all`. Without one they affect only you.

```text
/help [command]
/rooms [all|dark|locked|...]
/tp <room> [player|all]   48, +5, -3, next, prev, back, lobby, library, shop, dinner, concierge, chase, courtyard, finale,
                          dark, locked, kitchen, glasshouse, laundry, bedrooms, bath, ballroom, theatre,
                          narrow, arches, screens, columns, salon, service, alcove, gallery.
                          In the Cellars also: winehall, cistern, icehouse, cavern, workshop, railway, lake,
                          boilerhouse, winder
/tp <player>          go to a player
/tp all               bring everyone to you
/bring <player|all>
/open                 unlock and open the way to the next room
/seed [number]        show the run seed, or restart on a chosen one
/floor [1|2|3]        1 the Hotel, 2 the Cellars, 3 the Back Stairs: starts a new run there
/restart
/spawn <rosace|girandole|latchling|gazelier|gloam|porter|linen|sitter|concierge|butler|latchkey|clatter|stoker|drizzle|runner|auditor|wakeup> [room]
/kill <name|id|all>   for the whole party
/guests               who is about
/coats <0 to 5>       how many pairs of coats follow you on the Back Stairs
/god [on|off] [player|all]
/noclip [on|off] [player|all]
/heal [player|all] [amount]
/damage <amount> [player|all]
/revive [player|all]
/give <lighter|torch|coffee|hairpin|sign|key|receipt> [how many] [player|all]
/fuel [player|all]
/gold [amount] [player|all]
/speed <0 to 4>       for the whole party
/role <player> [Owner|Player]  the main owner only, for example: /role Claude Owner
/demote <player>      make an Owner an ordinary player again
/invite <name>        the main owner only: lets a friend from the Owner list sign up within the next hour
/roles                what an Owner can do
/stats
/close
```

Suggestions appear while typing; `Tab` completes and the arrow keys recall earlier commands. The `/` before a command is optional. `Escape`, `/close` or `/terminal` dismiss the terminal.

There is one role: **Owner**, with every command. Everybody else is an ordinary player without commands. The role is saved on the account, and only the main owner can give it or take it away.

## Updating the Changelog

Every update to Unknown Hotel must include a README changelog entry. Add the newest entry to the top of **Updates** with the date and the affected systems.

Use this format:

```markdown
### YYYY-MM-DD - Short update title

- Added or changed behavior.
- Fixed bug or clarified a limitation.
- Validation performed, when useful.
- For update format, include the version number like this for example: `### 1.0.1.9 goes to 1.0.2.0 and that will be named the app Version 2 of the (title) ###`
```

Do not remove old entries. Keep entries concise and describe what the player can now do or what changed behaviorally.

## Updates

### 2026-12-24: 1.3.0.0, a smaller and faster game

- **A smaller file.** The one-file game for Chromebooks is 19.5 MB now, down from 46.7 MB. The models are packed to take less room, and they look the same. RModel is smaller too.
- **Faster graphics on weak computers.** A lamp that lights nothing at a point is skipped there. That cut the graphics work per frame by up to 45 percent on Low in our tests, and the picture stays the same.
- **The night waits when the mouse lets go.** In a solo night, letting go of the mouse (Escape, or another window) pauses it behind **Click to go back in**: click, and you carry on where you stopped. In a party the night goes on, and a plate says **You are not steering** until you click again.
- **The shaders warm up one at a time** while the title shows, so the warm-up is done sooner. The title can stutter a little while it runs.
- Saves from 1.2.5.0 still load.

### 2026-12-24: the home page on the web link

- The web link opens the home page now, with **Play Unknown Halls** and the front desk. What needs the game's own server (sign in, friends, creating games) is left out there; to play together, press **Party** in the game.
- The door plaque on that page is no longer cut off on middle-sized screens.

### 2026-12-23: 1.2.5.0, the Run Chase and the library at Door 050

- **The Run Chase, Doors 040 to 048.** Brass room keys are stuck to the wallpaper and swing round to point the way. At Door 045 they tear out of the walls and build **the Turnkey** behind you, a towering jailer with a padlock for a chest, who runs at nine tenths of your sprint. Hold Shift: you never run out of breath, and luggage is piled across the halls. Door 049 bursts as you run into it. In the new Key Office your Do Not Disturb sign rises into your hand, leaps onto his keyhole and stops him, and every key flies home to its hook.
- **The library is at Door 050** now, with an entrance of its own: the lamps sink, the desk bell rings, and there stands the Hush, listening. The Concierge's corridor moved to Door 085.
- **RModel**, a viewer of our own for every model, animation, sound, prop and picture of the game: open `chromebook/RModel.html`, or the RModel card on the launcher.
- **Voice calls** in private parties, so there is commentary: see [Playing with friends](#playing-with-friends). `V` mutes your microphone.
- **The books glow.** Each overdue book shines where it lies, with a small spark you can see through the bookcases, and while you carry one an arrow hangs over the gap where it belongs.
- **The Hush** is new: tall and gaunt, a brass ear trumpet where its head should be, a coat of torn pages and pen-nib fingers. It hunts the library by ear in the Butler's place.
- Doors 040 to 049 are the same in every run. The hotel was rebuilt, so a saved run goes on at the same door with its room fresh, and everybody in a party needs this version.
- **Easier on the eyes:** a lighter or torch that is running low now sags slowly instead of flickering fast.
- **Fairer:** the Porter leaves alone whoever shelters from the Rosace or Gloam (in a wardrobe, a doorway or under an arch); a saved run keeps the lost things you found; in a party the hunter of the library and of the last rooms is steered by the leader's game, so everybody sees it in the same place, and it does not hear somebody during their entrance; somebody who joins late keeps a creature's warning; and at Door 071 only those it is after hear it crash.

### 2026-12-23: 1.2.4.0, every creature on its own clock, the library's Butler, and a kinder chase

- **Every creature is back in the Hotel.** Gloam, the Porter, Linen, the Sitter, the Drizzle, the Night Auditor and the Wake-Up Call come by clocks of their own, like the Rosace, the Girandole, the Gazelier and the Latchling: about every five minutes, a 50% chance each. The Concierge's round and the Runner's carpets are back. Doors still bring nobody.
- So that every warning is heard, arrivals are a few seconds apart and nothing talks over the Rosace. Gloam and Linen never come together. A lone player who has stopped moving is left alone until they are back.
- **The library's Butler is back**: he walks between the shelves and hunts by ear. He cannot see: crouch, and he only finds you by walking into you.
- **Door 071:** the Latchkey runs into the wall at every bend and lies there for 3 seconds, and you never run out of breath in that hall.
- **The Pass key is now a Hairpin**, and drawn as one: only real keys look like keys.
- A wrong password now also says to choose **Sign up** if there is no online account yet. `/spawn concierge` reaches the whole party.
- New tests for the clocks, the walls and the library.

### 2026-12-23: 1.2.3.0, the Hotel's creatures come by the clock

- **Doors in the Hotel no longer bring creatures.** The Rosace, the Girandole, the Gazelier and the Latchling each have a clock of their own: about every five minutes there is a 50% chance that it comes, as soon as the room suits it. Several can be about at once, but only one that rushes. Harder difficulties and every Night Lamp raise the chance, and the servants' bells bring them sooner.
- **Out of the Hotel:** Gloam, the Porter, Linen, the Sitter, the Concierge, the Drizzle, the Runner, the Night Auditor and the Wake-Up Call. Door 043 in the Long Corridor is open. Owners can still call any of them. The Cellars and the Back Stairs are as they were.
- The guest register and the Sociable badge ask only for those who still come to the Hotel. After You can no longer be earned; whoever has it keeps it.
- Fixed: a connection that dropped while a party was being set up could leave the game waiting for good.
- Everybody in a party needs this version.
- 12 new tests.

### 2026-12-23: 1.2.2.0, online parties and accounts

- **Play together from the single file.** Parties now work with nobody running a server: `Unknown-Halls.html` (and the Chromebook loader that opens it) and the web copy play together through Firebase. A game started with `npm run dev` still uses its own server.
- **Accounts**: sign up or log in on the Party screen with a username and a password, or play as a guest with a name. No e-mail is asked, so a forgotten password cannot be brought back. Gold, badges, hats and saved runs stay on each device.
- Online accounts get Owner commands only from a mark in the database, never from their name. The main owner gives and takes the role with `/role`.
- With no server to check, every player's game checks what it receives from the others, and the database rules (`firebase/database.rules.json`) decide who may write where. `scripts/firebase/check-rules.mjs` and `check-party.mjs` try them against the live database with throwaway guests.
- 18 new tests in `tests/online-party.test.js`. Not yet tried on a real Chromebook or by two people at two computers.

### 2026-12-23: 1.2.1.1, small fixes

- Starting a **New run** from the title screen now banks the saved run's gold, as Abandon run does, instead of throwing it away.
- A whisper you are still typing is no longer sent to the whole party if that teammate leaves first.
- The guest register can be scrolled on low screens, such as a phone held sideways.
- The party badge says 1 Player.

### 2026-12-23: 1.2.1.0, four new residents, new furniture and moves, better graphics and sounds

**Four new residents**, each with a page and a portrait in the guest register
- **The Drizzle** (evening halls, from Door 010): seven wet umbrellas. When they open it rains in the hall. Stand right under them, by a door or in a wardrobe, or hold a light on them to send them away.
- **The Runner** (a few halls of the Hotel): a red and gold carpet down the middle. Walk beside it. If it rolls you up, rock out with `A` and `D` (on a touch screen, tap left and right), or a friend unrolls you with `E`.
- **The Night Auditor** (from Door 051, and C30): an adding machine that bills whoever carries the most gold and keeps the next door shut. Pay with `Q`, show a Paid receipt, or step out of its way while it counts and pull its crank with `E`.
- **The Wake-Up Call** (from 1 am): an alarm clock looking for a guest. Press the stop on its head with `E` before it rings, or the Rosace comes (Clatter in the Cellars).
- New: the **Paid receipt** (found in drawers now and then) and the **Snooze** badge. The Sociable badge now needs the four newcomers too. The Rosace comes less often, because the newcomers take some of its turns.

**Around the hotel**
- Eight new pieces of furniture: a roll-top desk, a hat stand, a gramophone, a glass cabinet, a card table with chairs, a high chair, a folding mirror and a tea trolley. They are solid.
- Friends are seen climbing into wardrobes and shivering there, searching drawers and picking things up.

**Looks**
- Lamps in the big rooms are softer and warmer, wet rooms have floor shadows, corners are softly shaded on Medium and High, and floors catch a little more lamp light.
- The bathhouse and glasshouse no longer freeze the game when first seen, and looking back through a door draws much less.

**Sounds, made by code**
- Doors, drawers, wardrobes, footsteps on every floor, coins, switches, fuses, gates, clocks, thunder and rain are remade to sound like a real old house. New: tile and gravel steps, rain and wind at the windows, a locked door's rattle, chairs, a friend's wardrobe, and more.

**Fixed:** the title screen no longer cuts the last letter off UNKNOWN, and the guest register counts badges right.

Saved runs carry on. Everybody in a party has to reload the page once.

### 2026-12-23: 1.2.0.0, one night in our own hotel

Every resident, room, thing and rule is now our own. Entries below this one use the working names of earlier versions.

**The night**
- The Hotel has 100 doors now: twelve hours, from six in the evening to six in the morning, shared out over the doors, so the clock turns an hour every eight or nine doors. The hour stands under the door number, and the clock strikes on the first door of each hour.
- You come in through the revolving door and sign the guest book. At Door 100, six in the morning, five fuses, the fuse box and its four levers bring the lift, as before, and the morning waits upstairs.
- The Cellars have 100 doors under the hotel, C01 to C100, with a new stretch: the Luggage Tunnels. At C100 the same fuse box and levers in the Winding House call up the cage.
- The hunters (the Butler above, the Stoker below) move at three quarters of their old speed everywhere, and close by every heavy step shakes your view.
- **A third floor: the Back Stairs**, 36 doors, S01 to S36. Ten empty coats march behind you. Wind the clocks on the walls to send them away.

**The residents** have new looks, new voices and new rules
- The Rosace tears along the ceiling, Clatter runs on rails, the Girandole crosses from mirror to mirror, and the Gazelier turns four beams of gaslight over the carpet.
- The Butler serves dinner at Door 037. Bring three dishes to the right tables, and sit down when he comes.
- The Latchkey, a rolling ring of forty keys, chases you at Door 071. Shut the doors behind you.
- The Concierge calls room numbers at midnight. The Stoker shuts his furnace doors. The Lodger wants his rent.
- The Latchling hangs on your keys, Thimble borrows your gold, and behind the Miscount's false door stand only more doors.

**Rooms and things**
- The Library: put four overdue books back. No codes and no padlock any more.
- Lost Property: Mister Lost swaps. Bring him lost things from the drawers and choose something from the counter.
- New things: night coffee, a pass key, a Do Not Disturb sign, and oil for the Night Lamp, which wakes you at the last full hour.
- Everything you hold shows its real colours in the dark.

**Good to know**
- Runs saved before this version go on: you stand at the same door of the same floor with your gold, health and things, and the room's puzzle starts fresh. A thing the hotel no longer has is paid out in gold; a room key is not kept, because the room is new. Hats, coats, badges and the guest register stay.
- Among screens and in narrow halls the Girandole's candle light now shows half a second longer, so there is always time to step off it.
- Everybody in a party has to reload the page once.

### 2026-12-22: 1.1.9.5, smoother, lighter, more lifelike

- **Movement with weight:** walking eases in and out, crouching, falling, getting up and the sprint view move with weight, and footsteps land when the view dips. You coast about 0.3 m after letting go, a door takes about a quarter of a second to swing open and knocks against its stop, drawers slide softly, and leaving a wardrobe early no longer snaps its doors. Teammates glide at an even speed, and your hand sways when you turn.
- **Less lag on High:** shadows are drawn again only when a lamp or something that casts one moves, so a frame needs far fewer draw calls (590 to about 205 at Door 005 with two rooms behind you). The rooms ahead are built a little at a time, so a new run stutters less. Low and Medium gain a little; Medium has about 1 ms of new picture work.
- **More lifelike:** wall lamps light the wallpaper around them, wood has a grain on Medium and High, carpets and wallpaper have a fine weave, the library has a real patterned carpet, furniture and creatures have soft shadows on the floor, corners are a little darker, and the colour is a little less orange.
- Tested in a hidden browser on this PC; not yet on a Chromebook. If Medium feels slower there, pick Low.

### 2026-12-22: 1.1.9.4, APEX, a chat of our own beside the game

- **APEX** opens from the launcher (`launcher.html`, the APEX button) or at `apex.html`. It is its own page, not part of the game screen, and it uses the game's accounts. Guests cannot use it.
- **Spaces and channels.** Everybody is in **Unknown Halls**. You can make up to 5 spaces of your own and let friends in with their invite code (30 spaces at most). The maker adds and removes channels; in Unknown Halls the Owner does.
- **Talking:** messages of up to 500 letters and 20 lines, direct messages between two people, an "is writing" line, unread marks, who is here, editing and deleting your own. The maker of a space and the site's Owner can delete any message in it.
- **Report and block** use the same report book and block list as the game's chat. Blocking also stops old direct messages from being rewritten. A report of a direct message tells the Owner who and why, never the words.
- **Settings:** display colour and compact view, kept in your browser. It works on a phone too, where the menu button counts what is unread.
- It works while the host's game server is running; the copy on GitHub Pages only says so. Restart the server after updating: it makes its new tables (`apex_...`) by itself. 11 new tests in `tests/apex.test.js`.
- 1.1.9.4 also holds the lever board, our own chase theme, the new heartbeat and the Chromebook loader below.

### 2026-12-22: the lever board at the last door, and a hunter that remembers

- With all five fuses, opening the box at Door 100 (and 200) plays out: the heavy door swings open, the fuses click into their clips one after another, a brass shutter rolls up and you are brought up close to four knife switches.
- Flick them one at a time: `1` to `4`, or look at one and press `E`, or click or tap it. `E` or `Escape` steps back. When all four lamps are lit, the catch drops off the main lever. Pulling it gives the lift its power and calls the hunter to the box.
- The Figure and the Stoker go to the last place they heard somebody walking (teammates too), listen there for 3 seconds and go back to their round. They move at three quarters of their old speed, in the library as well.
- Their footfalls are heavy: within about 12 metres every step shakes your view and thuds through the floor, harder the closer they are.
- In a party every lever counts for everybody, and somebody who arrives late finds them as they are.

### 2026-12-22: a loader for the Chromebook

- `chromebook/Open-Unknown-Halls.html` opens the newest version of the game from GitHub each time, so a Chromebook needs no new download after an update. It fetches only our own game file, and says so plainly when there is no internet.

### 2026-12-22: our own chase theme

- When Seek chases you through the hall, the music is our own chase theme: drums, a ticking clock, a harpsichord tune and strings. It is made by code in small steps while the title screen is up. Until it is ready, the old beat plays.

### 2026-12-22: a new heartbeat

- When somebody hunts you, your heart now goes **lub-dub**, like a real one, made by code (`src/audio/heartbeat.js`). It beats faster the closer he is.

### 2026-12-22: the front desk, a start page

- `public/launcher.html` is a start page of our own: the lobby, how to play and what is new, with holiday lights in December. The web link opens it first; `?play=1` still goes straight into the hotel.
- While the game runs on the host computer it is at `/launcher.html`.

### 2026-12-22: 1.1.9.3, a chat that pops up

- **The chat is a window at the top left**, under your health. It pops up by itself when somebody writes and goes away again after a few seconds. `T` opens it with the keyboard in it, `Enter` sends, `Esc` closes.
- **The chat button** beside your gold keeps the window open while you play, and shows how many messages you have not read.
- **Tabs**: everything, your party, and one for every teammate. What you type in the tab of a teammate is a whisper that only they can read. The `Tab` key changes tabs while you type.
- What a teammate says also hangs over their head for a moment, on a slip of note paper.
- `/` opens the chat for everybody who has no admin terminal. You can also write while you lie on the floor and wait for help.
- **You can carry 50 of the same thing** in one slot: lockpicks, vitamins and crucifixes, whether you find them, buy them or get them from Mister Lost. The shop packs up to 50 of each for a run. Owners can type `/give lockpick 50`.
- Fixed: a second message sent right after the first one got lost.
- 281 tests.

### 2026-12-22: 1.1.9.2, guest accounts

- **Play as guest**: join or open a party with just a name, without an account or password. It lasts as long as the browser tab, and nothing about a guest is stored.
- The party desk says **Party member** now, and in small letters under every name whether somebody signed in with an account or with a guest account.
- The title menu has new names: **Party**, **Difficulty**, **Shop**, **Account** and **Game Options**. **New run** stands under the big button when there is a saved run, and the guest register lies in **Account**.
- **Abandon run** in the options of a running game: two clicks take you back to the title screen. Your gold goes to the bank, and in a party the others play on.
- Guests have no commands and chat only in their party. Friends, the shop and the Creator Studio still need an account. Nobody can come in as a guest under the name of an account or of an Owner.
- 277 tests.

### 2026-12-22: 1.1.9.1, picking things up

- Fixed: `E` closed an open drawer instead of taking what lies in it. It takes the thing you look at now, and closes the drawer only when you look at its front.
- Fixed: books could be taken through a bookcase from behind.
- New: `npm run friends` serves the finished game for a friend somewhere else. The guide is above.
- 273 tests.

### 2026-12-22: 1.1.9.0, wishes from playing together

- **A heartbeat instead of the monster noise** in the library, the boiler house and the power houses. It starts when he comes near, and beats faster and louder the closer he is.
- **The books in the library stand on the bookshelves**, between the other books, no longer on ledges and tables.
- **The padlock answers.** When all five wheels are set and it stays shut, it says why: the note with the order is missing, books are missing, or a digit is wrong. `Enter` tries the lock.
- **One role is left: Owner.** All other roles are gone. Only the main owner can make somebody an Owner.
- The FPS strip sits in the top right corner of the screen.
- Fixed: when a teammate went back to an earlier door, your screen showed them in the wrong place, or not at all although they stood beside you.
- 271 tests.

### 2026-12-22: 1.1.8.0 as one file, for Chromebooks

- **The whole game in one HTML file**: `chromebook/Unknown-Halls.html`. It needs no server and no internet; both floors, saved runs and all options work in it. It is a copy for playing alone.
- Opening `index.html` from an unpacked project ZIP now starts that file. Before, the page stayed without its game, because a browser does not let a page opened from a file load its other files.
- New: `npm run build:chromebook` makes that file from the current game. The game itself has not changed.
- Checked in Chrome on Windows with the internet switched off. Not yet tried on a real Chromebook.

### 2026-12-22: 1.1.8.0, three more big rooms

- **The Swimming Bath**, twice in a run: a dark pool under a glass roof, and something very large has fallen through it.
- **The Ballroom**, once in the first half: evening clothes that go on dancing without their people. Look into the mirrors.
- **The Little Theatre**, once in the second half: you come in on the stage, and the house is full.
- A run in the hotel meets about 14 big rooms now instead of 11. In the admin terminal: `tp bath`, `tp ballroom`, `tp theatre`.
- Because of the new rooms, a hotel run that was saved before this update goes on in a building whose rooms are arranged differently. The Cellars have not changed.
### 2026-12-22: 1.1.7.0, the grand lobby

- Door 0 is a real hotel lobby now, modelled in Blender: a marble floor with the keyhole emblem, a curved front desk with its key rack, two staircases up to galleries, a glass dome, a fire with armchairs and a revolving door that is chained shut and turns by itself. Look up.
- The Cellars begin in a Lower Reception of their own (Door 100): the same lobby, rebuilt under the ground by somebody who only remembered it.
- Runs that were saved behind Door 0 go on as before; the rooms after it have not changed.
### 2026-12-22: 1.1.6.0, a third bug hunt

**Playing together**
- The leader waits until their own building is loaded before the party starts, so nobody runs ahead of the leader. The desk shows "The lift is going down…" meanwhile, and a second press cannot start another run.
- Whoever joins a party that has just escaped waits for the next run and keeps what they packed in the Cloakroom.
- God mode, noclip and speed that an admin gave to others end when that admin leaves. Newcomers get the speed of the party.
- Walking into a room where the leader already stands brings its monster along, for example the chase behind Door 35 or 135.
- Blocked players are not heard in the chat during a run. Linen crawls on the same side for everybody.

**On your own**
- "Revive here" in the library, the boiler house and the power houses brings the Figure or the Stoker back.
- Door 100 and Door 200 are saved, so a run can be resumed there.
- You get your breath back in a wardrobe and at the padlock.
- The first click on an item takes it into your hand, the next one uses it.
- Gold found after a visit to Mister Lost is paid in full, also after a reload. A run with a revive counts as one run in the guest register.

**Picture and loading**
- Two lamps of the same strength no longer flicker against each other.
- Browsers that stop at 30 frames a second keep their graphics. The picture stays sharp when the window moves to another screen.
- Models that do not arrive are asked for again. The game also starts when the browser forbids storage.
- Small pictures on the padlock and the price tags are released after a run.
### 2026-12-22: 1.1.5.0, logbooks for the Stoker

- The Boiler House behind Door 150 has glowing logbooks of its own instead of the library's books, and the Ice House is in its final version.
### 2026-12-22: 1.1.4.0, last touches on the Cellars

- Deep water is clearer: in the Cistern you can see what stands below the surface.
- Final versions of the Cavern, the Cistern and the Boiler House, and freshly painted portraits of Clatter and the Drip.
- The title page speaks of two hundred doors.
### 2026-12-22: 1.1.3.0, the second floor: the Cellars, Doors 101 to 200

- **A second floor.** The lift has another button, and it goes down. Under the hotel lie **the Cellars**: one hundred more doors, from 101 to 200, through six depths that look and sound different: **the Vaults** of old brick, **the Waterworks** full of pipes, **the Diggings** of a mine the hotel was built over, **the Drowned Cellars**, **the Deep** and **the Engine Floor**. Choose the floor under **House rules** on the title screen or at the party desk, or press "Down to the Cellars" after you have escaped from the hotel.
- **Big rooms** down there: the Great Cellar, the Cistern, the Ice House, the Cavern and the Workshop, each up to twice in a run.
- **Landmarks:** Seek hunts you along the Old Railway behind Door 135. Behind Door 150 lies the Boiler House with five logbooks and a padlock. Behind Door 190 an underground lake in which an older hotel has sunk. Behind Door 200 the Winding House, whose cage goes up to daylight. Mister Lost has opened a branch behind Door 152.
- **Three new residents**, each with a page in the guest register:
  - **Clatter**, a runaway ore cart with a throat full of room keys. Hide in a wardrobe when iron rattles far away.
  - **The Stoker**, blind like the butler upstairs, with a furnace in his chest. Crouch.
  - **The Drip** hangs under the ceiling and looks like stone. Water falls from it: walk round it. When it twitches, stop: it falls where you were going. If it gets you, press E again and again.
- **Leaking steam pipes** in the Waterworks and on the Engine Floor: wait until the steam stops, or crouch and go under it. The Drowned Cellars stand ankle-deep in black water.
- Badges **Below Stairs**, **Night Shift** and **Daylight**.
- Admin terminal: `floor 2` starts a run in the Cellars, `floor 1` one in the hotel. `tp 150`, `tp boilerhouse`, `tp cistern` and so on work down there.
- The Cellars are only loaded when somebody goes there, so the hotel starts as fast as before.
- Eyes no longer hurt you through the walls of arches and screens, the Porter walks round columns, and Linen keeps out of the low service corridors.
- A run that was saved before a rebuild of the hotel no longer wakes up inside a piece of furniture.
- Everything down there is modelled in Blender: three building kits with 84 pieces, nine big rooms and three monsters. The scripts are in the folder `blender`.
- 247 tests. The computer player went from Door 101 to 200 with every monster on, and two players built exactly the same Cellars.
### 2026-12-21: 1.1.2.0, hallways with character

- **Nine shapes of hallways** instead of nearly always the same straight one, and never the same twice in a row: long and narrow corridors, halls divided by **arches**, halls with carved **screens** to look round, **colonnades** with marble columns, **sitting rooms** with an open fire, a billiard table, a piano, club chairs or a stuffed bear in a porter's cap, and **service corridors** behind the scenes with tiled walls, pipes, staff doors, servants' bells, a dumbwaiter, a laundry chute and bare bulbs. The alcoves and galleries are still there.
- Parquet floors with long rugs in the colours of the wing, Persian rugs in the colonnades and galleries, cement tiles in the service corridors.
- Wardrobes and dressers stand in different places from room to room. One is never more than 12 metres away.
- Fewer rooms with fake doors: about 8 in a run instead of 14.
- The service corridors and sitting rooms have sounds of their own: steam, pipes, a servants' bell that rings by itself, a crackling fire.
- The monsters know the new halls: the Porter walks round the furniture and leaves through the real door, Linen avoids the arches, and the Sitter never comes where no portrait can hang.
- **New graphics setting "Lowest"** for weak Chromebooks: twice as fast as Low, and it only loses the shine on floors and brass. The game chooses it by itself on a computer that needs it. "Simple surfaces" in the options does the same for any other setting.
- `rooms salon`, `tp service`, `tp arches` and so on find the new halls in the admin terminal.
- New Blender files: `hall_parts.py` and `service_kit.py`, 38 pieces.
- 204 tests, among them every hallway of 100 hotels: every exit, wardrobe, dresser and lever can be reached, and the way from door to door is free for whoever has to run.
### 2026-12-21: 1.1.1.0, the Long Corridor, house rules, hats and the morning after

- **The Long Corridor**, once in every run between Door 20 and Door 98, and in it **the Concierge**: a tailcoat with a brass reception bell for a head and a blue lantern. Walk away from his light. When the bell rings twice he is on your other side: turn round. After a few turns he bows and lets you pass. He has a page in the guest register, and there is a badge for getting past him untouched.
- **The morning after:** the last lift no longer ends in white. You step out of the front door into the sunrise, walk down the drive, may turn round and look at the whole hotel, and leave through the gate. Whoever got out with you is waiting there. Enter or Escape skips it.
- **House rules** on the title screen: choose Easy to Hell for runs on your own as well (until now they were always Normal), and hang up rules that make a run harder or kinder: Lights Out, Full House, Thin Skin, Short Notice, Single Occupancy, Empty Drawers, Feather Bed, Running Shoes, Night Light. Harder means more gold to take home. In a party the leader chooses, and the server checks it.
- **Hats and coats** in the Cloakroom, with a mirror in which your guest turns round. Twelve hats, from a fez to Timothy himself, and seven coats. Your friends see what you wear.
- **Small frights:** pale rings of leaves in the winter garden close round your ankles (press E to tear loose), about one wardrobe in fifteen is occupied, and when lightning strikes somebody may be standing at the window.
- Badge **By the Book** for leaving with three of the harder rules.
- **Third bug hunt**, each finding checked twice. Fixed, among others:
  - The gold of a run is in the bank the moment the lift leaves, also when the leader starts again early or the tab is closed. It is paid once, in however many tabs an old run is resumed.
  - Rejoining the party no longer fills the drawers and niches you have emptied. The key to a locked door can always be found again.
  - Clicking "Play Again" twice started two runs and threw away what everybody had packed in the Cloakroom.
  - The leader can choose difficulty and house rules for the next run between two runs, but nobody can change a run that is going on.
  - Whoever joined while the leader stood on the end page got a hotel without monsters.
  - The walking grids of the monsters are worked out many times faster.
- 198 tests, among them 1,800 walks past the Concierge at every speed of reaction.
### 2026-12-21: 1.1.0.0, the lift, the Lost Property office and the guest register

- **A run begins in the lift:** a cabin with red cushions rides down, the bell rings, the doors slide open, and you step into the lobby. Any key skips it.
- **Lost Property, always behind Door 52:** a warm shop with a stove, a wall full of lost things, and **Mister Lost**, who wears all the hats nobody came back for. Six things are for sale for the gold you found, the stove heals you slowly, and nothing hunts you there. In a party everybody buys for themselves. Admins: `/tp shop`.
- **Guest register** on the title screen: a book with a painted portrait of all thirteen residents and how to survive them. A page stays empty until you have met whoever lives there. The picture of whoever caught you hangs on the end screen.
- **Fourteen badges**, from reaching Door 10 to leaving on Hell. A run with helping admin commands earns none.
- **Rush can be seen coming** from the far end of the halls: a burning face that grows until it fills the door.
- Every room has small sounds of its own: dripping taps, a creaking swing door, wind in the winter garden, and so on.
- Timothy leaps at your face again instead of beside it.
- The guide in this README is up to date: controls, multiplayer, who lives here, models and commands.
- **Second bug hunt** through everything new, each finding checked twice. Fixed, among others:
  - Thunder was never heard at all; now every flash has its clap.
  - When a teammate opened Door 035, whoever stood beside the door landed behind the walls of Seek's hall and was stuck.
  - Joining a party while the models were still loading threw you back to Reception, alone.
  - The find behind a picture came back every time a run was resumed: endless gold and crucifixes.
  - The chase music went on after Seek had gone, monsters went on roaring when the tab was hidden, and the heartbeat piled up into a rumble.
  - Rain, hum and footsteps belong to the room you stand in, not to the door that was opened last.
  - Eyes no longer hurt through the walls of the connecting rooms, and the Porter no longer comes through the wall beside a door.
  - After the leader left, the next door brought a monster nine times out of ten.
  - A lever that a teammate has pulled no longer asks to be pulled again.
- **Server:** a door number sent as text could lock a whole party in; such messages are thrown away now. Puzzles can only be solved in the room the party is in.
- 167 tests, among them the thunder at four picture rates, the shop, the party puzzles and the doors that slam shut.
### 2026-12-21: 1.0.9.0, the laundry, the connecting rooms, the small horrors and a bug hunt

- **Two more big rooms:** the laundry with its rows of hanging sheets, and the connecting rooms, three bedrooms that are the same room three times, almost.
- **Timothy** jumps out of his drawer at your face, **Dupe** is a mouth of splintered doors behind the wrong door, **Hide** creeps up on you in the wardrobe, and **Gloam** has a body. All of them are models from Blender with their own movements.
- **Balance:** Rush comes about 9 times in a run instead of 5, Screech less often, everybody else once or twice at every difficulty, and it is never quiet for more than about 11 doors. Crucifixes are rare now.
- Hide waits while Rush, Ambush or Gloam is about. Before, Ambush took longer than Hide's patience, so hiding properly could still cost 35 health.
- Pictures of the items in the bag and in the Cloakroom are rendered from their models.
- You breathe harder when you are hurt or out of breath, and crouching lands softly.
- **Bug hunt** through all the code with a second check of every finding. Fixed, among others:
  - Resuming a saved run could empty the drawer with the key of a locked room.
  - After escaping, "Play Again" started a run without health bar, bag and messages.
  - A teammate who fell one room back could not be seen or helped up.
  - Lying on the floor while the others left by the lift ended in "You died".
  - Clicking "Enter the hotel" before all models had arrived left the whole hotel bare. It waits now.
  - Whoever rejoined the party at Door 100 lost all fuses.
  - Getting up beside the Figure or Seek meant falling again at once. They step back now.
  - Rush came through the door that had slammed shut, and Screech could bite inside a wardrobe.
  - Monster voices went on roaring on the end screen.
  - Two lamps in a hall could strobe where their light was equally strong.
- **Server:** no message or request of a single player can stop it any more. The names with Owner powers in `UsernameAdmin.js` can only sign up when HuNao has typed `invite <name>` in the terminal, and look-alike letters are refused. Doors cannot be opened faster than anyone could walk.
- 148 tests, among them attacks on the server, lamps in long walks, and the monsters of 120 simulated runs at every difficulty.
### 2026-12-21: 1.0.8.0, three new guests, puzzles, big rooms and a title screen

- **Three new monsters**, each breaking a habit the others teach:
  - **The Porter** (from Door 14) squeaks through the hall with his luggage cage and takes whoever stands still or hides. Keep walking.
  - **Linen** (from Door 22) crawls along the ceiling toward any light in a hand. Put yours out with F until she has passed.
  - **The Sitter** (from Door 30) has stepped out of her portrait and only moves while nobody looks at her. Walk backwards to the door.
- **The library has a real padlock.** Every book shows a sign and a digit, a note on a table shows the order of the signs, and you turn five brass wheels on the door.
- **The power house behind Door 100** needs five fuses for the box beside the lift. Throw the switch, keep away from the Figure until the lift has come, and ride up out of the hotel.
- **Iron gates with a lever** and **niches behind pictures** in some halls.
- **Big rooms** between the hallways, twice each in a run: the dining hall, the kitchen and the winter garden. `rooms kitchen` and `tp kitchen` find them.
- **Playing together:** whoever falls in a party lies there for a while and can be helped up with E. Press G for gestures, or type `/e dance`.
- **New title screen** with a picture of the hotel rendered in Blender, and Options, Cloakroom, sign-in and party screens in the same style.
- **Hands and held things** are modelled in Blender: lighter with a lid, torch, key with the door's number on its tag, lockpicks, vitamins, crucifix.
- Unlocked doors open when you walk into them. The camera moves with more weight, and hands follow a turn a little late.
- Rain runs down the hallway windows, and lightning lights every pane.
- Every monster has a voice of its own that swells as it comes closer, and its own scare. A limiter keeps many sounds at once from crackling.
- New tests: names and imports in every file, puzzles, big rooms, teamwork, camera, monster rules and voices.
### 2026-12-21 - 1.0.7.0: Five wings, real hallways and lamps that shatter

- Ordinary hallways are built from a Blender kit: carved panels, pilasters, cornices, beams and coffered ceilings instead of flat painted walls. Along the walls stand guest-room doors with numbers, windows with moonlight, radiators, benches, trolleys, luggage, busts, mirrors, pictures and more, planned differently for every room.
- The hotel has five wings: crimson, emerald, midnight, violet and amber, each with its own wallpaper, carpet and lamp light. Their order changes with every run.
- The lobby has the lift you came in, a grand stair behind a chained gate, and the reception desk against the wall.
- Lamps burst one after another when Rush or Ambush charges past, and stay dark.
- Monsters get light before lamps do, so Rush can be seen coming on weaker machines too. Rooms behind your back are not drawn.
- Hints appear on a slip of paper at the side instead of a blue box in the middle.
- Validation: `node --test` (94 passing; the hallway planner is checked on more than a thousand rooms: every exit, wardrobe and dresser can be reached), production build, Door 0 to 100 opened with every key found.
### 2026-12-21 - 1.0.6.0: Closets you climb into, drawers you search, and Seek's new hall

- Hiding happens before your eyes: the doors swing open, you climb in between the old coats, turn round, and the doors close to a gap you peek through. Climbing out is the same backwards. Teammates see the doors move.
- Every dresser has four drawers that open by themselves. You see what lies in them, your hand reaches in, and coins fly to the counter. Everyone in a party finds the same things, each for themselves.
- Keys lie in a drawer now instead of floating on top. The drawer with the key does not close properly.
- E uses what you look at, so things close together can be told apart.
- Door 035 is a new winding hall of 92 metres, modelled in Blender: bends, toppled furniture to dodge, black ooze full of eyes, arms that grab from the walls and chandeliers that Seek tears down. Seek follows the hall instead of walking through walls. Sprinting costs less stamina during the chase. A steady runner gets away; whoever walks is caught.
- New sounds for footsteps on carpet, wood, stone and metal, doors, drawers, closets, coins and thunder. Quiet music for each kind of room and chase music for Seek, with its own slider in Options.
- Validation: `node --test` (87 passing, including a simulated chase), production build, Door 0 to 100 opened with every key found in a drawer, and a two-player test of closets, drawers and the chase.
### 2026-12-21 - 1.0.5.0: The courtyard, the way out and new screens

- Door 090 is a real courtyard, 30 by 38 metres, modelled in Blender: the hotel on all four sides, a fountain with a statue, hedges, lamps, a pavilion and porches with wardrobes. It rains, with sound, and lightning lights the sky softly now and then.
- Door 100 is an old power house with turning flywheels, glowing coils and sparking lamps. You escape in a brass cage lift, whose gate slides open before the last screen.
- New screens: a brass door plate, a wax-red health bar, drawn item icons, fuel meters on the lighter and flashlight, the door number on each key, and warnings that look like warnings. A run ends with a page of the guest register and a stamp.
- The rooms before the library, the courtyard and the exit are never Dupe rooms, because their side doors led into a wall there.
- Lightning and sparking lamps stay under three flashes a second.
- Validation: `node --test` (77 passing), production build, both rooms seen and used in the running game, the screens checked at desktop, Chromebook and phone sizes.
### 2026-12-21 - 1.0.4.0: The whole hotel, open doors, a massive library and Blender furniture

- The whole hotel is laid out when a run starts, and all 101 rooms are built in the background during the first seconds. After that no door has anything left to load.
- Doors stay open behind you, so you can walk back. Rooms keep what you did to them. Only rooms in sight are drawn. The doors to Seek and the library still slam shut.
- Rush and Ambush start at the far end of the rooms open behind you, so you see them come down the hall. The lamps there go out ahead of them.
- Door 050 is a new library, 34 by 46 metres and two storeys high: a maze of bookcases, galleries, reading tables and a globe, modelled in Blender. The five code books hide in different places each run.
- The Figure walks round furniture instead of through it, and cannot grab you through a shelf.
- New Blender furniture everywhere: wardrobes, dressers, doors and casings, the reception desk with its key rack, chandeliers, wall lamps, armchairs, tables, clocks, plants, vases and lamps.
- New animations: monsters react to the crucifix, Screech flees when stared down, Eyes come down from the ceiling, Seek reaches for you when close. Teammates cower, reach, wave and fall.
- A key only opens its own door, and leaves the bag once that door is open.
- In a party, a teammate opening a door no longer pulls you along or out of a wardrobe, except into Seek and the library.
- Fixed: books counted wrongly when two players took one at once, solo saves overwritten by a shared run, end screens with no way on, warnings hidden by other messages, party difficulty doing nothing, hidden lobby messages, game keys working behind menus, and more.
- Validation: `node --test` (68 passing), production build, Door 0 to 100 opened in one run, and a two-player test of doors, hiding, books and a fallen teammate. Not tested on a real Chromebook.
### 2026-12-21 - 1.0.3.0: Chromebooks and other modest machines

- The game chooses a graphics preset to suit the machine on its first run, and turns graphics down by itself when it stays under 30 frames a second. New switch in Options.
- The Low and Medium presets use fewer lights at once, the biggest cost on a weak graphics chip.
- Accounts, passwords and server code can no longer be downloaded through the game's address by other devices on the network.
- README: how to play on a Chromebook over Wi-Fi.
- Validation: `node --test` (40 passing), production build, menu and game screens at Chromebook sizes, and automatic step-down tested with a simulated slow machine. Not tested on a real Chromebook.
### 2026-12-21 - 1.0.2.9: 3D monsters, animations and jumpscares

- Rush, Ambush, Screech, Eyes, the Figure and Seek are now original 3D models made in Blender, replacing flat pictures and simple shapes.
- Every creature is animated. Seek claws itself up out of the floor before the chase. The Figure lopes on its long arms, charges at noise and sometimes stops dead to listen. The Eyes turn to follow you.
- Jumpscares are 3D: the creature lunges at the camera. The death screen waits a moment so it can be seen. The Figure and Seek now have one too.
- Other players are a 3D explorer with a lantern and a coat in their own colour, who walks, runs and sneaks.
- Seek starts inside the room instead of behind the wall. It gives you the time it takes to rise, then runs faster than before.
- Validation: `node --test` (38 passing, with new checks of every model file), production build, and each creature, animation and jumpscare viewed in the running game.
### 2026-12-21 - 1.0.2.8: No more freezes, walls between rooms, roles and party commands

- Fixed the freeze at every new door. Rooms used to change the number of lights, which made the graphics card rebuild every surface. The hotel now always uses the same few lights and prepares its shaders on the title screen.
- Every room is closed off behind you by a wall and a shut door, so the previous room can no longer be seen.
- Commands can be aimed at players: `heal all`, `tp 48` (just you), `tp 48 all` (everyone), `tp Claude`, `tp all` (bring everyone). `kill`, `speed` and every `spawn` now happen in the whole party's game. `timescale` is now called `speed`.
- Players in a shared run can be in different rooms. The party list shows which door each one is at.
- New roles with their own commands: `role <player> <role>`, `demote` and `roles`. The server checks every role and command.
- Press `T` and type `/tp 10` to run a command from chat. Roles show next to names in chat.
- Reloading the page keeps you signed in, and signing in on the launcher carries over to the hotel. Options has an **Account** button during solo runs.
- The terminal no longer loses the keyboard when clicked, closes after a teleport or spawn, and explains why when it will not open. Seek waits a moment after a teleport.
- Fixed encounters stopping after teleporting backwards, a dead teammate still looking alive, god mode replaying the jumpscare sound, `revive` after escaping, and `restart` from the title screen.
- Validation: `node --test` (30 passing), production build, every command run with two signed-in browser players, and no shader built in 20 rooms of every type or by any monster after the title screen.
### 2026-12-21 - Shared runs and account menu

- **Start Hotel** now starts a shared run for the whole party. The game's own server passes the messages, so no outside matchmaking service is needed. The leader's game decides rooms and monsters; other members cannot spawn, teleport or pretend to be someone else.
- Late joiners arrive in the room the party has reached. After a death, **Rejoin your party** brings a player back to the others. If the leader leaves, another member takes over. Options has a **Leave party** button.
- The account button opens a menu with **Change account** and **Sign out**. Signing out ends that login on the server and switches off owner powers.
- Fixed doors, side tables and clock pendulums lying on their side, and armchairs and plants rendering far too pale.
- `npm run dev` now says so when the game is already running instead of failing with port errors.
- Validation: `node --test` (26 passing, including a leader, a member and a late joiner on a real server) and two browser players sharing a run.
### 2026-12-21 - 1.0.2.7: Admin terminal upgrade, working threats and a full playthrough

- Admin terminal: live status strip, suggestions while typing, Tab completion for arguments, grouped `help`, and new commands (`open`, `seed`, `entities`, `fuel`, `where`, more `spawn` types). `tp` accepts names, relative moves and `back`. `/` now works on keyboard layouts where it is not on the US key. `revive` works after the run's own revive is used and clears the death screen.
- Fixed Seek never catching anyone, and Seek following the player through every room after Door 35.
- Fixed Rush and Ambush missing anyone standing near a wall; only a wardrobe is safe now. Their faces also point the way they charge.
- Fixed the Figure snapping back to its route the moment the player went quiet; it walks back.
- Fixed held keys repeating: holding `E` on a fake door no longer kills from full health, and wardrobes no longer flicker open and shut.
- Crouch is now `C` only. `Ctrl` + `W` closes the browser tab and a page cannot prevent it.
- The in-run Options button, fullscreen button and library code display are visible again. `O` opens Options and pauses a solo run; `Escape` always closes it.
- Alcoves are open niches with a bench instead of solid blocks. Wardrobe panels are no longer orange.
- Graphics: HiDPI screens no longer render far more pixels than chosen; changing one option keeps the preset's resolution cap; the shadow, dust and glow toggles do what they say; chandelier shadow maps are freed.
- Cloakroom: purchases are capped at what one run can use and arrive in full. It opens from the end-of-run screen, and the title screen offers a new run when an autosave exists.
- Validation: `node --test` (24 passing, with new tests for Seek, Rush, the Figure, room targets, shop and settings), production build, every admin command run as the owner, and an automated playthrough from Reception to the Door 100 ending using only player keys with god mode off.

### 2026-12-18 - Fix nothing loading and silent title buttons

- Fixed `npm run dev` on Windows: the old script (`node server/index.js & vite ...`) ran through `cmd.exe`, where `&` waits for the first command to finish. A working backend never finishes, so Vite never started and nothing loaded. `npm run dev` now runs `scripts/dev.mjs`, which starts the backend and Vite as separate processes on every platform. If the backend cannot start (for example without `OWNER_USERNAME` / `OWNER_PASSWORD`) it prints a hint and Vite keeps running so solo play still works.
- The title screen now shows "Loading the 3D engine…" and a readable error if the game module fails to load or the engine cannot start; Options, Cloakroom, Multiplayer and Login show that error instead of silently doing nothing.
- Engine startup retries simpler WebGL contexts and explains when WebGL is unavailable (some embedded previews do not support it). The settings panel and Cloakroom can no longer take the whole game down if they fail to initialise.
- Admin: `exec()` now requires an owner account itself, not only the keyboard shortcut, so commands cannot be run by calling it from the browser console.
- Validation: `npm run dev` started Vite with the backend unable to start; all five title buttons, Options, Cloakroom, Multiplayer and a real click on Enter were exercised on that server, at desktop and phone sizes.

### 2026-12-18 - Original prop library and hotel decor

- New `src/props/Props.js` replaces the plain box props with detailed, original Victorian-hotel pieces: panelled wardrobes with gilt trim, chests of drawers with brass pulls and lamps, vases or mirrors on top, crystal chandeliers, glass-shaded wall sconces, gilded picture frames with title plates, doors in moulded casings with hinges and kick plates, and a brass key pickup that spins and glows.
- New decor placed in free wall slots (seeded separately so room layouts are unchanged): potted plants, armchair and side-table sets, floor lamps, grandfather clocks with a swinging pendulum, console tables with a mirror, and a rug in the Reception Lobby. Decor has collisions and avoids pillars, wardrobes, dressers, alcoves and wall paintings.
- Prop geometry and materials are cached and shared; room disposal skips shared pieces and frees each door's number texture.
- Playtest: confirmed hiding in a wardrobe with E lets Rush pass without damage and that E exits the wardrobe.
- Validation: `vite build`, `node --test`, browser views of the Reception Lobby and a dark hallway.

### 2026-12-18 - Full settings, Cloakroom shop, Gloam, Seek hazards and Guiding Light hints

- Settings: the Options screen now has Low/Medium/High graphics presets plus toggles for bloom, film grain and colour grade, dust, light shafts and halos, and shadows; sliders for render scale, brightness, field of view, mouse sensitivity and master volume; head bob and FPS counter toggles; fullscreen; and reset to defaults. Everything is saved in `unknown-hotel.settings` (`src/data/settings.js`) and the HUD button now opens Options. Mouse sensitivity, FOV and volume finally take effect in the live game.
- Cloakroom shop (`src/data/shop.js`): gold from each run is banked when the run ends (+100 for escaping). Spend it on the title screen on a Flashlight, Lockpicks, Vitamins, a Crucifix or a spare revive; purchases are packed into your next new run and never applied when resuming an autosave.
- New entity Gloam: in lit rooms from Door 8 a bank of creeping darkness sweeps from the exit back toward the entrance, killing the lamps ahead of it. Keep a lit lighter/flashlight (it burns fuel faster nearby) or hide in a wardrobe; unprotected players are smothered. Available as `/spawn gloam`, synced in multiplayer.
- Seek corridor hazards: grasping shadow arms reach from the walls (stay in the middle of the hall) and chandeliers can tear loose above the path.
- Rush now dims the room lights as a warning before it charges.
- Guiding Light hints: a one-time piece of advice the first time each room type, danger, low health, low fuel or exhaustion appears; seen hints are remembered.
- HUD layout: the event banner, hint and interact prompt no longer stack on top of each other or on the crosshair.
- Validation: `vite build`, `node --test` (14 passing), and browser checks of the options screen, presets, shop purchases, Gloam damage and light dimming, Seek arms, and the library, courtyard and finale rooms.

### 2026-12-18 - HD graphics overhaul, stamina and a real startup fix

- Fixed a startup crash: `Enter the hotel` failed with `this.clearAllEntities is not a function` because the extracted entity methods were only installed on `DOMContentLoaded`, which has already fired when `legacyGame.js` is imported. They are now installed right after the class is defined.
- Fixed HD mode rendering far darker than Fast mode: the post-processing pipeline skipped the sRGB output conversion. The new `src/graphics/PostFX.js` renders into an MSAA target, adds bloom, then a final pass with sRGB encoding, colour grade, vignette, animated film grain and fear/damage chromatic aberration. The old CSS dot-grid grain overlay is removed.
- Replaced square dust points with soft, depth-faded motes (`src/graphics/DustField.js`); added halos and soft light shafts for chandeliers and sconces (`src/graphics/Glow.js`); warmer fog and brighter lamps so rooms are readable.
- New first-person lighter model with a hinged lid, teardrop flame and halo, plus a hand and sleeve for every held item.
- Gameplay: sprinting now costs stamina (new HUD bar, exhausted jog when empty); smooth crouch, sprint FOV kick and strafe lean; the player can no longer walk through desks, wardrobes, dressers, benches, alcoves or library shelves.
- Gameplay: lighter and flashlight drain more slowly, warn and flicker when low, and an empty lighter is kept on autosave resume so batteries can refill it; Seek now accelerates during the chase; the Guiding Light revive is limited to one per run; the end-of-run panel shows best door, deaths and escapes (stored locally).
- Validation: `vite build`, `node --test` (14 passing), and browser playthrough of the lobby, Door 001/002, the Seek corridor, collisions, stamina, and the death/revive flow.

### 2026-11-25 - Restore hotel start-screen controls

- Initialize the dynamically loaded hotel runtime whether the page is still loading or its load event has already fired, so the Enter Hotel, Options, and Multiplayer controls remain interactive in the play tab.
- Validation: production build, JavaScript syntax checks, existing tests, and DOM-ready timing regression tests.

### 1.0.2.3 - Unknown Halls platform MVP

- Add an original game-discovery launcher and same-tab game route while loading Three.js only for `?play=1` sessions.
- Add SQLite-backed published games, owner approval, verified daily visits, friends, earned-coin cosmetics, inventory, and moderated game chat APIs.
- Add Creator Studio safe scene JSON validation and an owner approval queue; executable scripts and uploaded web games remain blocked.
- Validation: production build, source syntax checks, API smoke tests, and launcher/play-view browser checks.

### 1.0.2.4 - Autosave and halls polish

- Autosave active hotel runs every few seconds, at door transitions, and before the page closes; the title screen can resume the saved door and loadout.
- Autosave Creator Studio drafts on the current device and patch an existing draft on the server when available.
- Add more deliberate alcove and gallery hall variants, a less synthetic discovery visual system, and visible autosave feedback.
- Add the safe 3D scene editor/runtime, recovered projects, friend activity, discovery sorting, and owner chat moderation.
- Keep `HuNao` as the configured owner identity and repair its database role at server startup without storing a password in source.
- Validation: production build, JavaScript syntax checks, API integration tests, owner-role and autosave checks, and port 5173 HTTP/API checks.

### 1.0.2.2 - Restore trusted launcher and fix development startup

- Keep `index.html` on the saved update 1.0.2.1 game instead of the remote iframe launcher.
- Use the Three.js 0.128-compatible BufferGeometryUtils import so Vite can optimize dependencies.
- Make `npm run dev` start both Vite on port 5173 and the authentication backend; the signed-in owner username `HuNao` is already listed in `UsernameAdmin.js`.
- Validation: production build, source syntax checks, module transform on port 5173, and working directory comparison to the saved update.

### 1.0.2.1 - Fix Door 050 freeze and gate Admin by account

- Remove a stale touch-control reference that crashed the Figure update loop in the Library at Door 050.
- Reduce Library book draw calls with instanced meshes and dispose old room resources as the run advances.
- Connect the sign-in screen to the active game and grant Admin only to a signed-in username listed in `UsernameAdmin.js`.
- Validation: production build, JavaScript syntax checks, Door 050 browser regression, Admin allow/deny checks, and port 5173 HTTP check.

### 1.0.2.0 - Remove touchscreen HUD controls

- Remove the virtual joystick, crouch, item, and interact buttons and their listeners.
- Keep touch camera-look gestures and clarify that keyboard input is required for movement and actions.
- Harden lobby rendering against injected player and party names; limit and heartbeat-check WebSocket traffic.
- Keep saved preferences and run data optional when browser storage is blocked or full.
- Validation: production build, syntax checks, browser control/terminal checks, and port 5173 HTTP checks.

### 1.0.1.9 - Correct movement and terminal Admin

- Fix camera-relative `W/A/S/D` direction in the main game and use explicit forward/strafe axes in the modular player controls.
- Make `Q` use the selected item and `F` toggle the equipped light, matching the controls table.
- Replace clickable Admin power buttons with the owner-gated command terminal and wire up the README shortcuts and commands in the active game.
- Validation: production build, syntax checks, and browser checks for all movement directions, terminal commands, Room 100 teleport, and clean console output.

### 1.0.1.8 - Entity and room generation modules

- Extract entity behavior and procedural entity textures into `src/entities` modules.
- Extract seeded room plans and encounter selection into `src/world/legacyRoomGeneration.js` and load them from the main `index.html` game.
- Fix obsolete download and copy button handlers that prevented the game engine from starting.
- Remove the extracted standalone HTML after integrating its entity and room-generation systems.
- Validation: production build and syntax checks; browser checks for start, Rush mesh, Rooms 099–100, victory, and both graphics modes; port 5173 HTTP checks.

### 1.0.1.7 - High-quality bloom lighting

- Add a subtle Unreal bloom pass that brings out practical lamps, entity glows, and guiding lights.
- Keep post-processing in HD mode and fall back to direct rendering if the GPU or browser cannot run the effect.
- Raise the Vite chunk warning budget to 1 MiB for the Three.js post-processing build.
- Validation: production build, JavaScript syntax checks, room-generation smoke check, and port 5173 HTTP checks.

### 1.0.1.6 - Renderer startup, final room, and control room

- Bundle Three.js and PeerJS through Vite so the production page receives the same dependencies as development.
- Keep the title screen visible and show the startup error if WebGL or room creation fails.
- Generate Room 100 before declaring the run complete, and space entity encounters using seeded room rolls.
- Synchronize Screech and Seek triggers in peer sessions and reject invalid remote avatar coordinates.
- Add room-specific ambient tones and a modeled Rush/Ambush face, and dispose encounter meshes when they leave play.
- Refresh the admin panel with live run diagnostics and recovery controls; update the setup guide to use port 5173.
- Guard the standalone room generator when callers request fewer than 50 rooms.
- Validation: production build and inline-script syntax check.

### 2026-11-19 - Rush and Ambush encounter logic

- Added red Rush and green Ambush entity skins.
- Changed both entities to spawn at a distance and run toward the player instead of teleporting.
- Added hidden and crouched-player pursuit prevention.
- Added three light flickers and a five-second hide warning.
- Added safe hiding: Rush or Ambush leaves after the player hides.
- Added spectator mode after a missed hide, including camera following another party member.

### 2026-11-19 - Locker and Admin controls

- Added `E` to enter and `E` again to leave lockers.
- Fixed locker exit position and movement-state cleanup.
- Fixed Admin console typing by preventing the global key trap from blocking normal input.
- Added `/close`, `/terminal`, and `Escape` to dismiss Admin.
- Preserved `/` as the Admin open shortcut.

### 2026-11-19 - Multiplayer start synchronization

- Added shared party run seeds so the hotel layout is consistent for every member.
- Added shared leader room progression and player-state synchronization.
- Added explicit `party_started` acknowledgements and visible lobby status feedback.
- Added runtime start error handling.

### 2026-11-19 - Party, chat, difficulty, and joining improvements

- Added public party discovery with Join buttons.
- Added private party joining by code.
- Added automatic lobby WebSocket connection after authentication.
- Added upper-case party code normalization and explicit join success feedback.
- Added Easy, Normal, Hard, Extreme, and Hell difficulties.
- Added party bots, leadership transfer, kick, ban, and live party chat with `T` or `Enter`.

### 2026-11-19 - Initial multiplayer foundation

- Added account login and registration.
- Added WebSocket lobby, party creation, party members, and party leave actions.
- Added Three.js multiplayer remote player meshes.
- Added same-origin API and WebSocket proxy support on port `5173`.
- Added the Node.js multiplayer backend on port `8080`.
