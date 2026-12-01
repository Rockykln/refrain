# Interface

A tour of what Refrain puts on your screen: the tray icon and its menu,
the Status window, the overlay, the Recently played list and the desktop
notifications.

## Tray

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="screenshots/tray-menu-light.png"/>
    <img src="screenshots/tray-menu.png" alt="Tray menu" width="320"/>
  </picture>
</p>

The icon itself says what Refrain is doing, by shape and by colour, so
it still reads on a greyscale panel or with colour-blindness:

| Icon | State |
|------|-------|
| Green triangle | Playing |
| Amber bars | Paused |
| Grey wave | Nothing playing |
| Red exclamation mark | Discord needs you: no Application ID, a rejected one, not logged in, or not answering. Discord merely being closed does *not* show this. |
| Crossed-out triangle | Sharing is paused. Outranks the red mark — you switched it off yourself. |

Every menu item carries a theme-matched icon (freedesktop icon names on
Plasma / GNOME / Breeze; bundled accent SVGs for Update and Quit) —
no unicode-glyph prefixes.

| Item              | What it does                                              |
|-------------------|-----------------------------------------------------------|
| Title             | Currently playing track (click opens the Status window)   |
| Artist • Album    | Currently playing artist + album (hidden when idle)       |
| X:XX / Y:YY (–Z:ZZ) | Elapsed / track length / remaining (hidden when idle)   |
| Previous          | Skip backward on the active source                        |
| Play / Pause      | Toggle on the active source (label follows playback state)|
| Next              | Skip forward on the active source                         |
| Update available — vX.Y.Z | Only visible when a newer release exists          |
| Recently played…  | Open the history window (hidden while the history is off) |
| Settings…         | Open the settings window                                  |
| Troubleshooting ▸ | The Discord and Last.fm rows when either has something to report, then *Live log…* and *Restart Refrain* (releases the D-Bus name and Discord connection, then starts the same binary again) |
| Quit Refrain      | Stop the daemon and exit                                  |

While Refrain is doing its job, the menu says nothing about Discord or
Last.fm. A row appears under *Troubleshooting* only when there is
something to report — Discord isn't running, an Application ID is
missing or rejected, nobody is logged in, Discord isn't answering, the
Last.fm sign-in expired, or plays are waiting in the queue:

| Row | When it appears |
|-----|-----------------|
| Discord: … | *app isn't running*, *not answering*, *not set up — add your Application ID*, *not logged in — log in to show your status*, *Application ID rejected — check it* |
| Last.fm: … | *N scrobbles waiting*, *paused — sharing is off*, *not connected*, *sign-in expired — reconnect* |

The Status window always shows both in full, whatever they say.

Left-click the tray icon opens the Status window — which also holds
*Pause sharing* — **middle-click toggles play/pause**,
right-click shows this menu. (DBusMenu keeps an open
menu's text static, so the progress line is a snapshot from when you
opened it — hover the tray icon for a live-updating tooltip.)

## Status window

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="screenshots/status-light.png"/>
    <img src="screenshots/status.png" alt="Status window" width="420"/>
  </picture>
</p>

A small window that answers "is it working?": the song playing now, one
line each for Discord and Last.fm in plain words, and a button only when
there is something to do (*Set up…*, *Fix…*, *Reconnect…*). Below are
player controls, the time played so far, the songs before this one,
*Pause sharing*, *Settings…* and a link to the project on GitHub. After a
crash it also carries a banner naming the report. The list holds as many
songs as the window has room for, so making the window taller shows more
and there is never a scroll bar. It updates live; a title too long for the
window scrolls past twice, and resting the mouse on a song in the list
scrolls that one once. While the window is on screen Refrain keeps quiet
and sends no notifications.

Every link that leaves Refrain — a song on Apple Music, the GitHub page,
Last.fm — asks first and names the page it is about to open.

It opens when you start Refrain from the menu, when you click the tray
icon, and when you start Refrain again while it is already running. A
start at login (`--silent`, what autostart uses) stays in the tray and
opens it only when something needs you — Discord not set up, the
Application ID rejected, the Last.fm sign-in expired — once per problem.

## Overlay

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="screenshots/overlay-light.png"/>
    <img src="screenshots/overlay.png" alt="The overlay" width="520"/>
  </picture>
</p>

The button to the right of the player controls swaps the Status window
for a small frameless strip: the cover, the song, a seek bar with the
time played and the song's length, and the same Previous, Play/Pause and
Next. The tray menu has the same switch, under Next. The other Refrain
windows step aside while it is up; the button on its right brings the
Status window back. Drag it by its background to move it. Notifications
stay quiet while it is on screen, as they do for the Status window.

The strip has one size and cannot be resized. A song title or artist too
long for it scrolls past twice and then stands elided, and hovering it
sends it round once more.

Click anywhere on the seek bar, or drag it, to jump to that point in the
song; the song is asked once, when you let go. The grip only appears
while the pointer is on the bar. Over Bluetooth there is no way to hand
a player a position, so there the bar only shows where the song stands.

### A key of your own

Refrain claims no key combination: on Wayland those belong to the
desktop. It offers the switch on its session-bus name instead, so the
desktop can bind a key to this command:

```sh
gdbus call --session --dest io.github.Rockykln.Refrain \
  --object-path /io/github/Rockykln/Refrain \
  --method io.github.Rockykln.Refrain.ToggleOverlay
```

On Plasma: *System Settings → Keyboard → Shortcuts → Add Command*.

### Above everything, on every desktop

Whether a window may stay above others, or follow you to every virtual
desktop, is the desktop's call — a Wayland application cannot take
either for itself. On X11 the overlay stays on top by itself.

On Plasma a window rule grants both, and *Settings → Advanced →
Overlay → Set up the window rule* writes it for you: it adds one rule
to your own `kwinrulesrc`, next to any rule you already have, and asks
KWin to read the file again. The rule matches the window titled
`Refrain`, so it leaves the other Refrain windows alone.

It also asks KWin to **remember the position**. A Wayland window cannot
place itself or even read where it is, so the spot you drag the overlay
to is the compositor's to keep — with the rule in place, it comes back
there every time you call it up again. Without the rule it lands
wherever the compositor puts it. KWin keeps that spot for as long as it
runs; after a logout it starts over.

By hand it is *System Settings → Window Management → Window Rules*: add
a rule, use *Detect Window Properties*, pick the overlay, then set
*Keep above other windows* to **Apply Initially / Yes**, *Virtual
Desktops* to **Apply Initially / All Desktops** and *Position* to
**Remember** — the same three the button writes. Apply Initially rather
than Force, so you can still push the window around yourself.

Other desktops have no equivalent, so the group is not shown there.

## Recently played

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="screenshots/history-light.png"/>
    <img src="screenshots/history.png" alt="Recently played" width="520"/>
  </picture>
</p>

*Tray → Recently played…* lists the last songs Refrain saw — 30 by
default, up to 100 — with cover, length, when each started, where it
came from (which browser, which Bluetooth device) and whether it went to
Last.fm. A song shows up the moment it plays and stays once it counts
as listened: half its length or four minutes, the rule Last.fm uses, so
skipping through a playlist leaves nothing behind. Restarting Refrain
mid-song doesn't lose or duplicate it; a song heard through and played
again is listed twice, once per play.

- Click a song to open it in Apple Music — in the browser it played in,
  while that one is still open; a search when the song's page isn't
  known.
- Right-click to copy artist and title or to remove the song from the
  list; *Clear history…* empties it.
- From ten songs on there's a search over title, artist and album —
  blind to case and accents, found words marked — and with more than
  one source a filter by source. <kbd>Ctrl</kbd>+<kbd>F</kbd> jumps into
  the search, <kbd>Esc</kbd> clears it.
- Without a mouse: <kbd>Tab</kbd> walks the songs and the list scrolls to
  the one you reach, <kbd>Enter</kbd> opens it, and the menu key (or
  <kbd>Shift</kbd>+<kbd>F10</kbd>) gives the same menu as a right-click.
  The rows in the Status window answer to <kbd>Tab</kbd> and
  <kbd>Enter</kbd> as well.
- The window opens at the size you last left it.

The list stays on your machine (`history.json`, readable only by you)
and is never sent anywhere, so the privacy mode doesn't affect it.
*Settings → Recently played* turns it off — which deletes the file — or changes
how many songs it keeps.

## On Discord

What other people see is a *Listening to* activity: the song title, the
artist under it, and the album cover. Discord draws an elapsed time and
a progress bar when Refrain knows where in the song you are and the song
runs at least 30 seconds. The member list has room for one line and
would show the name of your Discord application there; Refrain puts the
song title in its place. Without a title the name stays.

- **The title, the artist line and the cover are links** to the song on
  Apple Music. Refrain uses the address it resolved from Apple's catalog,
  or the browser tab's own as a fallback; with neither, the lines simply
  carry no link.
- **A small icon sits in the corner of the cover**, so the card says
  where the music comes from. It is Refrain's own, linking to the
  project — or your Discord application's, with its name as the tooltip,
  once *Look up the application's name on Discord* is on. Without a
  cover there is nothing to sit on: whichever icon exists fills the large
  spot instead. *Settings → General* can turn the corner off.
- **The album appears as a third line** only when it says something the
  artist line doesn't already.
- **Pausing keeps the card.** The artist line reads *Paused · Artist*,
  the progress bar goes, and the timer counts how long the pause has
  lasted rather than where the song stands
  ([why](faq.md#what-does-discord-show-while-i-pause)). Taking one
  headphone out therefore no longer empties your profile for as long as
  it is out — a pause under four seconds isn't even labelled, since a
  player reports one on its way from one song to the next. The card goes
  once the player stops naming the song, or after half an hour paused.
- **A button "Listen on Apple Music"** goes out with the status when
  there is a song address. *Settings → General* can turn it off.

How all of this is laid out is Discord's business, not Refrain's — a
client that renders an activity differently renders it differently.

## Notifications

Refrain can show a desktop notification on each track change, with the
album cover, song title, artist and album — the same data that's going to
your Discord status. It is off for new installs; turn it on under
*Settings → General → Behavior*. Configs from before 0.5.3 keep the setting
they had.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="screenshots/notification-light.png"/>
    <img src="screenshots/notification.png" alt="Track-change notification" width="520"/>
  </picture>
</p>

## Without a mouse

<kbd>Tab</kbd> walks the controls of every window and <kbd>Esc</kbd> closes
any dialog.

- **Songs.** The rows in *Recently played* and in the Status window take
  focus, and <kbd>Enter</kbd> or <kbd>Space</kbd> opens the song in
  Apple Music. A track
  change rebuilds both lists and leaves you on the same song.
- **In *Recently played*** the list scrolls to the row you reach, that row
  is outlined, and the menu key (or <kbd>Shift</kbd>+<kbd>F10</kbd>) gives
  the same menu as a right-click — the only way to *Remove from history*
  without a pointer. In the Status window the row you are on is
  underlined instead; it needs no scrolling, since it only ever shows as
  many songs as fit.
- **Links.** The ones in the legal notice, in the first-run wizard, under
  *Settings → Last.fm* and in the banner that points at a crash report
  answer to <kbd>Tab</kbd> and open with <kbd>Enter</kbd>.
