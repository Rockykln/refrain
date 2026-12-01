# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Versions that no longer work were taken down; [docs/releases.md](docs/releases.md)
lists every version and why.

## [Unreleased]

### Added

- **An overlay window with the controls.** The button next to Previous,
  Play and Next in the Status window switches to a small frameless
  window that holds the cover, the song, a seek bar with the elapsed and
  total time, and the same controls. The Refrain windows step aside
  while it is up, and its right-hand button brings them back. Desktops
  can bind a key to it: `ToggleOverlay` on `io.github.Rockykln.Refrain`
  shows it and hides it again. Notifications stay quiet while it is on
  screen, as they already do for the Status window. Keeping it above
  other windows and on every virtual desktop is the desktop's to grant —
  on Plasma, *Settings → Advanced → Overlay* writes that window rule for
  you, and [docs/interface.md](docs/interface.md) shows the manual way.
  The same rule keeps the spot you drag it to: Wayland gives a window no
  way to place itself, so the compositor is asked to remember it. The
  panel has one size and no handles, and a song title too long for it
  scrolls past twice, the way the Status window does it.
- **The tray menu switches to the overlay too.** The entry under Next
  says where the click leads and turns into *Back to the Status window*
  while the overlay is up.
- **The seek bar seeks.** Click anywhere on it, or drag it, and the song
  jumps there once you let go. The player it came from is the only one
  asked: a position belongs to one song, unlike Play or Next, so nothing
  is handed on to whichever other player would answer. A player that
  says it cannot seek is not asked at all, a position past the end lands
  on the end, and over Bluetooth — where no player can be given a
  position — the bar only shows where the song stands.
- **A new icon.** A white monoline R on an orange squircle, with faint
  record grooves behind it. Below 64 px a second drawing takes over,
  with a heavier stroke and no grooves — at that size they only turn to
  mush. `docs/logo.py` draws both, and the raster copy with them,
  always producing the same files.

### Fixed

- **Last.fm needs Pro for song lengths now.** Since 1 December 2026
  Last.fm answers only scrobbling and signing in unless the owner of the
  API key has a Pro subscription. Scrobbling therefore carries on
  untouched, but the second source for a song's length is gone. Refrain
  recognises the refusal: it stops asking for lengths until the
  credentials change, the check at startup says what is actually the
  matter instead of reporting Last.fm as unreachable, and the Last.fm
  tab in Settings carries a line about it for as long as it lasts.
- **The record grooves stayed inside the icon.** Qt's SVG renderer
  ignores a clip path on a group, so the faint rings also showed in the
  transparent margin around the rounded square — in the window switcher,
  behind the placeholder cover and on the notification icon. The mask is
  cut to the icon's own shape now.
- **The icon in the application menu follows an update.** It was copied
  once by `--install-desktop` and never touched again, so the menu, the
  dash and the window switcher kept the drawing of that day. Refrain
  replaces the copy at start when it differs from the one it ships.
- **The Refrain icon on the Discord card is the current one again.**
  It had been pinned to the drawing from v0.2.1, whose own rounded
  corners left dark gaps inside Discord's. The card now gets a drawing
  that goes edge to edge, so Discord can round it itself.
- **Covers are sharp on a scaled screen, and stay put between two songs
  off one album.** A cover was prepared for the screen the window
  reported before the compositor had put it anywhere, which is never a
  scaled one, and in the overlay it then covered a quarter of its
  square. The cover is now read for the screen it will appear on, again
  if that screen changes, and the overlay keeps the picture it has until
  a different one is announced.
- **A new icon for your Discord application shows up at once.** Refrain
  remembers the application's name and icon for four hours, and an icon
  changed in the Developer Portal left the old picture on the card until
  that ran out. Apply in Settings now always asks Discord again.
- **Enter in Settings saves again instead of opening a web page.** In a
  dialog, Qt lets any button answer Enter, and *Open Discord Developer
  Portal* had taken that from OK — on every tab, even the ones that
  button is not on. Desktops that fill the default button with the
  accent colour, GNOME among them, also drew it as though it were
  permanently pressed. Present since 0.2.1.
- **Enter no longer reopens the Last.fm approval page** while Refrain
  waits for it, and in the live log it closes the window rather than
  copying the whole log to the clipboard.

## [0.6.0] - 2026-11-28

### Added

- **Native Apple Music clients are picked up.** Until now Refrain only
  listened to browser tabs on `music.apple.com`, so a desktop client
  went unnoticed. Slipmat, Cider and Sidra are recognised out of the
  box, and `app_hints` in `config.toml` takes any other client. There
  is no page for them in Settings; the config file explains itself
  where the setting sits, and `app_enabled = false` turns them off.
  They report the song length themselves, so a song Apple's catalogue
  doesn't know still gets a scrobble and an end time on the Discord
  card. The *Listen on Apple Music* button links to the song in Apple's
  catalogue, so it is there for a native client too — it stays off only
  for a song the catalogue does not know, and an address a client reports
  itself is used only when Apple Music is the site it points to.

### Changed

- **PySide6 6.6.2 is now the oldest version Refrain runs on, up from
  6.6.1.** Reading the desktop's dark mode from the portal asks the
  reply to unwrap a D-Bus variant, and on 6.6.1 that loses the value or
  crashes outright, so on GNOME Refrain would not have started. The fix
  landed in 6.6.2. Distributions carry far newer versions; this only
  matters if you pinned 6.6.1 by hand.
- **The cover stands on its own while nothing is playing.** In the
  Status window the Refrain mark sat faded inside a grey square; it is
  now drawn larger and in its own colours, with nothing behind it.
- **Apply is only there when there is something to apply.** It used to
  sit greyed out next to OK and Cancel; it now slides in with the first
  change and leaves again once the form matches what is saved.
- **The quiet buttons react to the mouse like the GitHub mark.** *Show
  all*, *Legal*, *Turn on Recently played*, *Skip for now* and the
  button on a service line that is switched off drew no frame under the
  pointer while the mark beside them did, which read as if they were not
  buttons at all.
- **A remaster tag is left off what you read.** "Glass Tides (2016
  Remastered)" shows as "Glass Tides" in the Status window, in the tray
  and on the Discord card: a remaster is the same
  performance at a new mix. An edit, a version, a live take and a
  "feat." credit all stay, because each names a different recording —
  "… - Remastered 2015 - Live" keeps its "- Live". The album line on the
  Discord card drops the tag as well, instead of showing it again
  underneath. Last.fm, the history and the catalogue lookup keep the
  title exactly as the player reported it.
- **The Last.fm page says less.** The note under the options repeated
  that scrobbling runs alongside Discord and pauses with Privacy; what
  is left is how to connect and where the secrets are kept.

### Security

- **Three more files are written owner-only.** The kept cover images,
  the Status window's size and the marker for crash reports already
  seen came out readable by anyone on the machine. They now go through
  the same helper as everything else, which also means the crash marker
  is written at all when the state folder is still missing.
- **Pausing sharing now also stops a song that was already on its way.**
  *Pause sharing* kept the serving thread away from Discord, but a
  payload handed over a moment earlier still opened a connection. It
  never showed anything, and nothing was shared — but reaching for
  Discord at all is what the setting forbids.
- **The secrets file is written the way every other private file is.**
  Without a keyring, the Last.fm secret and session key go to a file of
  their own. The temporary file it is written through carried a
  predictable name and was opened without `O_EXCL` and `O_NOFOLLOW`, so
  a symlink planted in its place would have sent the secret wherever it
  pointed. That write now goes through the same helper as the rest, which
  refuses to follow one.

### Fixed

- **A theme change reaches the last few colours too.** Qt writes the
  colour a stylesheet takes from the palette once and never revisits
  it, so the border of the first-run card, the hints in Settings and
  the version line kept their old colour when the desktop switched
  between light and dark. The Play and *Pause sharing* glyphs stayed
  on the old shade after a style change as well.
- **Unticking every browser no longer looks like it worked.** The empty
  list was thrown away on save, so Apply came and went as if something
  had happened and the next open showed all fifteen ticks back. The last
  tick is held down now, and the hint says what to do instead: turning
  the browser source off reads none at all. A name typed in *Other*
  frees the tick again, and emptying the group that way is refused with
  a reason rather than in silence.
- **The Sources tab says what it means.** *Detected browsers* and
  *Detected apps* detect nothing — both are fixed lists of names Refrain
  knows — and *They share the switch above* did not say that turning the
  browser source off turns the native clients off with it.
- **Text that is working is no longer greyed in.** *Visible on your
  profile*, *Scrobbling as …* and the song, album and *Recently played*
  lines came out dimmer than the text that is dimmed on purpose. A
  refresh while the window sat in the background picked up the colour
  the theme uses for an unfocused window and wrote it in to stay.
- **The playback buttons are visible outside Plasma.** Adwaita 48 and
  other current icon themes ship only the `-symbolic` spelling of a
  name, which Qt does not look for on its own, so sixteen of the names
  Refrain asks for came out empty on GNOME, Previous, Play and Next
  among them. Refrain now falls back to that spelling and paints it in
  the text colour. The icons in the tray menu, the Status window and
  *Recently played* are fetched again when the desktop switches between
  light and dark, so they stay readable either way. Themes that carry
  the plain names, Breeze among them, are untouched.
- **The window follows the desktop's dark mode.** Outside Plasma, Qt's
  palette is built from the GTK3 theme, and GNOME's dark mode only
  reaches GTK4 — so the window stayed light however the desktop was set.
  Refrain now reads the setting from the desktop portal and follows it,
  live, and only where the palette contradicts it. A desktop that goes
  back to having no preference gets the choice back, rather than being
  left on whatever Refrain last set.
- **The edit that is playing is the one looked up.** A song released as
  several edits comes back from the catalogue several times, and Refrain
  took whichever came first — the length of a 1:48 edit ended a 2:07
  song nineteen seconds early. The version tag in the title now picks
  the right one; the album's tag helps where the title carries none, but
  no longer stands in for one that contradicts it. A length Refrain
  measured itself is kept per edit instead of being shared between them,
  and the same recording counts as one song whether the album arrived
  from a browser or over Bluetooth. Everything already looked up is
  looked up once more, so the fix reaches the songs you have played
  before.
- **Discord is reached before the first song again.** With nothing
  playing, the Status window claimed the Discord app wasn't running, and
  a refused Application ID stayed hidden until a song started.
- **A private browsing window is named as the reason.** Firefox keeps
  the page to itself there, so Refrain cannot tell what is playing no
  matter how the tabs are arranged. The hint used to send you through
  them; it now says what is going on.
- **Restarting Refrain brings the Status window back.** *Restart Refrain*
  handed every start-up option to the new process, `--silent` among
  them. Started from the autostart entry, Refrain came back without a
  window — and a restart for a new language left nothing to look at.

## [0.5.6] - 2026-10-22

### Added

- **The songs in both lists can be reached without a mouse.** The rows in
  *Recently played* and in the Status window answered to the pointer
  only, so opening a song needed one — and *Remove from history* could
  not be reached at all. Tab now walks the rows and Enter opens the song;
  in *Recently played* the list scrolls to the row you reach and the menu
  key gives the same menu as a right-click. The row the keyboard sits on
  is marked, a screen reader is told its title and artist, and a track
  change leaves the keyboard on the same song — including the song that
  was playing, whose row is rebuilt when it stops being the current one.
- **The links Refrain shows can be reached without a mouse.** The ones in
  the legal notice, in the first-run wizard, under *Settings → Last.fm*
  and in the banner that points at a crash report answered to the pointer
  only. Tab reaches them now and Enter opens them.
- **Developer mode can drop the waits before a song counts as paused or
  gone.** Those waits keep the windows, the recently played list, the
  scrobbler and the Discord card from flickering, and also make them
  tedious to work on: every change takes seconds to show. With developer
  mode on, `grace_waits = false` in `config.toml` skips them. Both
  switches have to be set, so a setting left behind cannot reach a normal
  run.

### Changed

- **PySide6 6.6.1 is now the oldest version Refrain runs on, up from
  6.6.** Refrain's one-shot timers are tied to the object they belong
  to, so they can no longer fire into something that has already been
  taken apart, and that form of the call exists only from 6.6.1 on. On
  6.6.0 quitting would have ended in a `TypeError`. Distributions carry
  far newer versions; this only matters if you pinned 6.6.0 by hand.
- **One User-Agent for every request.** The line Refrain sends with each
  request to Last.fm, iTunes, GitHub and Discord was spelled out in three
  modules and assembled in a fourth, so the four could drift apart. It now
  lives next to the version number and names the project address rather
  than the repository.
- **The AUR packages no longer suggest `libnotify`.** Notifications fall
  back to the desktop's notification service over D-Bus when the
  `notify-send` command it provides is missing, so the optional dependency
  promised something Refrain does not need.

### Fixed

- **Privacy "Off" keeps Refrain away from Discord again.** It still hid
  the status, as it always has, but it no longer kept Refrain from
  opening a connection to Discord at all — new in this release, and not
  what the setting promises. Nothing was ever shared, and the Status
  window said "Off" throughout. Refrain now stays away entirely.
- **The last song leaves your Discord profile when you quit, even if
  Discord is slow to answer.** Quitting sends Discord a last "nothing is
  playing". If Discord took its time, Refrain stopped waiting and closed
  anyway, and the song stayed on the profile. It now waits as long as
  that message may take — but only while actually connected, so quitting
  is as quick as before otherwise.
- **The hint for an empty history pointed at a tab that doesn't exist.**
  With *Recently played* turned off, the window said to turn it on under
  *Settings → History* — the tab is called *Recently played*. In all 15
  translations too.
- **Firefox is no longer told to install Plasma Browser Integration, or
  to use Firefox.** When a browser played something Refrain couldn't
  place, the Status window always gave the same advice — install Plasma
  Browser Integration or switch to Firefox. That advice is for Chromium,
  which doesn't say which page is playing; Firefox, Zen, LibreWolf and
  Floorp do say it. They now get a hint that fits: Refrain recognises
  Apple Music by the page address, so the thing to check is whether the
  Apple Music tab is the one playing.
- **Quitting no longer crashes while a window is being drawn.** A
  `SIGTERM`, or Ctrl+C, took Refrain down from inside Python's signal
  handler, which runs at any point in the code — including inside an
  event the Wayland plugin is still holding a window for. The window
  went away under the frame that was about to read it again, and the
  process died with a segmentation fault. The quit now goes through the
  event loop, so it waits for the event being delivered to finish.

- **The Status window shows the cover again with *Recently played* off.**
  The image only reaches the cache the window reads from once a song
  makes the history, so turning the history off left the window on the
  placeholder for every song. It now also takes the file the cover
  fetcher is still holding.
- **A notification no longer shares a D-Bus connection across threads.**
  Where `notify-send` is missing — which is how the AUR packages stopped
  needing `libnotify` — Refrain asks the notification service itself, and
  did so over the connection the exported MPRIS player is dispatched on,
  from a different thread. Two threads on one dbus-glib connection
  corrupt the heap. It opens its own connection now, as the sources do.
- **A Bluetooth device that stops answering holds Refrain up for
  seconds rather than minutes.** None of the BlueZ calls carried a
  timeout, so each could wait out dbus-python's 25-second default on the
  thread that also serves the tray, Discord and the controls — five of
  them in one poll, against a poll that runs every half second. Two
  seconds each is the limit now.
- **Repaints nobody will see are thrown away as Refrain quits.** One
  still queued for a window was delivered as the event loop wound down,
  and Qt's Wayland client then read through a null pointer, which can
  take Refrain down on its way out
  ([QTBUG-150645](https://qt-project.atlassian.net/browse/QTBUG-150645)).
  The fault is Qt's, and this clears the queue rather than the fault.
- **The warning sign in the tray no longer comes and goes while Discord is
  starting up.** Refrain talked to Discord inside the same poll that follows
  the music, so it could only ever allow the handshake three seconds before
  giving up — longer, and the poll would have stalled with it. Discord
  regularly takes five to ten. Discord is now served from a thread of its
  own, where waiting costs nothing, and the handshake may take fifteen
  seconds. When a connection does take several tries, the log says how long
  it stood and how many; a failure that timed out says so by name instead of
  ending in a colon.
- **A paused song no longer disappears from Discord.** Pausing cleared the
  card entirely, so taking one headphone out — which pauses the music and
  resumes it when you put it back — made it come and go each time. The card
  now stays and says *Paused* in front of the artist, and the timer counts
  the pause from zero — Discord has no clock that stands still, so the song's
  own position would only crawl on past its length. A song reported as paused
  on the way from one track to the next is not labelled, and a song the player
  stops naming, or one left paused for half an hour, still takes the card
  with it.
- **A song is no longer lost from Last.fm when its source goes quiet for a
  moment.** A tab reloading its metadata reports no song for a poll or two,
  which ended the play and restarted the count from zero: 190 seconds of a
  200-second song earned nothing. The scrobbler now bridges such a gap for
  the ten seconds Recently played already allowed, which is also what keeps
  the two agreeing about what was heard.
- **Uninstalling no longer claims to have cleared the keyring when it
  could not.** With the keyring locked, the deletion failed and the message
  said the Last.fm credentials were gone anyway. It now reports what
  actually happened and says what to do about it.
- **Turning the history off now also removes a damaged history file.** A
  file that could not be read was set aside next to the original and kept
  the songs it still held, although the switch promises nothing is kept.
- **A Bluetooth device between apps no longer hides a paused song.** Such a
  device reports itself as playing with no metadata at all, and a playing
  source outranks a paused one — so an Apple Music tab paused mid-song
  disappeared from the tray and the Status window in favour of nothing.
  The rule that a reading without a song is not playing now covers both
  sources.
- **The right-click menu in Recently played no longer dies under itself.**
  The list is rebuilt on every change to the history — a pause, the scrobble
  mark, the next song — and the menu belonged to the row that was thrown
  away, so *Open in Apple Music* could reach for a window that no longer
  existed.
- **An Apple Music tab with nothing loaded no longer counts as playing.**
  Left open on the home page, the tab keeps a media session alive and the
  browser reports it as playing — the state comes from the looping artwork
  video, so the position even runs backwards. Refrain knew the page title
  was not a song but kept the "playing" that came with it: a green tray
  icon, a published MPRIS player telling the desktop a song was on, and
  advice to install the very browser integration that was reporting.
- **A missing system tray is also said in a notification.** Refrain
  showed a dialog with what to install, but a desktop that has no tray
  may not raise a parentless dialog either, and then Refrain simply
  disappeared when started from the menu. The same reason now goes out
  as a desktop notification as well, in all 16 languages.

### Security

- **Every request now goes through the same opener**, which refuses to
  follow a redirect from HTTPS to plain HTTP. Only the update check and
  the AppImage download did so before; the Last.fm calls, the cover
  lookups, the Discord application lookup and the first-run probe
  followed such a redirect and would have carried their answer, and what
  they sent with it, in the clear.
- **The owner's signature now covers the wheel and the source
  distribution too**, along with the zsync file and the third-party
  notices — `SHA256SUMS` listed only the AppImage and the SBOMs. The job
  that uploads to PyPI checks both against it before publishing, so an
  asset replaced between the signing and the release cannot reach PyPI,
  where an upload cannot be taken back.
- **An answer that only trickles in no longer holds a worker forever.**
  The timeout on a request bounded each read on its own, which bounds
  nothing: a server sending one byte before each of them could keep the
  cover, Last.fm or Discord thread busy for as long as it liked. The
  whole request now has a deadline.
- **Every answer is read with a size limit** that fits what the endpoint
  is asked for — a cover may be 2 MB, a JSON answer much less. The update
  check, the checksum files and the AppImage download were bounded
  already; the Last.fm, iTunes and Discord lookups and the first-run
  probe were not, so a redirected or compromised endpoint could have
  answered those until Refrain ran out of memory.

## [0.5.5] - 2026-10-01

### Added

- **Python 3.14 is tested and declared.** Arch and other rolling
  distributions ship it already, so it now runs in the test matrix
  alongside 3.11, 3.12 and 3.13.

### Fixed

- **The AppImage can check for updates and update itself again outside
  Debian and Ubuntu.** Its bundled OpenSSL looks for the root
  certificates where Ubuntu keeps them, so Refrain points it at the
  host's own bundle instead — but it did that a moment too late. Python
  fixes an opener's TLS setup while the opener is built, and the
  updater's one was built as its module was imported, before the search
  for the bundle ran. On Arch, Fedora and openSUSE the download had been
  failing since 0.5.3; in 0.5.4 the update check went the same way, so
  there was no longer even a notice that something new existed.
  Installations from PyPI or the AUR were never affected.
- **A missing system library is named instead of coming out as a
  traceback.** Refrain has always explained which library Qt is missing
  and how to install it, but only once Qt had loaded far enough to be
  asked. When the library is one Qt itself links against — fontconfig,
  for instance — the import failed first, and `refrain` printed a
  Python traceback. The console script now catches that and says the
  same thing it would have said later.

## [0.5.4] - 2026-09-27

### Added

- **The time keeps running after a restart mid-song.** When a song is
  still playing and its player doesn't say where it is, Refrain carries
  on from where it was and marks that as estimated: `~1:08 / 3:20`.
- **The tray icon says what Refrain is doing, in colour.** Green while
  a song plays, amber while it's paused, a grey wave when nothing is.
  Two states are new: a red mark when Discord needs you — no
  Application ID, a rejected one, not logged in, or not answering — and
  a crossed-out triangle while sharing is paused, which outranks the
  red mark. Shape and colour say the same thing, so the state still
  reads without colour. The icons are drawn for a dark panel by
  default, since most panels are dark whatever the app theme is; set
  `tray_icon` in `config.toml` to `"black"` for a light panel, or to
  `"auto"` to follow the system theme as before.
- **Refrain says when Discord is open but not logged in.** That used to
  read as a rejected Application ID.
- **The tray menu is quiet while everything works.** The Discord and
  Last.fm rows said the same thing all day; they moved under
  *Troubleshooting* and appear only when there is something to report —
  Discord isn't running or needs you, the Last.fm sign-in expired, or
  plays are waiting. The Status window still shows both in full.
- **A hint when a browser plays but doesn't say which page.** Chromium,
  Chrome, Brave, Edge, Opera and Vivaldi only publish the page address
  through KDE's Plasma Browser Integration; without it Apple Music can't
  be recognised. The Status window now says so instead of staying empty.
- **The system report lists the media players on the session bus**, with
  the name each one reports and whether it exposes an Apple Music page.
  Never the page itself, never a song title.
- **Last.fm can confirm a length Refrain measured itself**, when Apple
  doesn't know the song and Last.fm is switched on. One read-only
  request per song, and the answer is kept.
- **The Discord status is clickable.** The title, the artist line and
  the cover all open the song in Apple Music, next to the button that
  was already there.
- **A small icon in the corner of the cover.** Refrain's own icon, or
  your application's icon once *Look up the application's name on
  Discord* is on. *Settings → General* turns it off.
- **The member list shows the song**, not the name of your Discord
  application. Without a title the name stays.

### Changed

- **Apple's length wins.** Players that report a growing buffer length
  turned a 2:45 song into 5:23; a player stuck at 1:30 hid the time of a
  3:16 song. The length a player reports now only counts when Apple
  doesn't know the song.
- **Menu icons outside KDE.** Entries such as *Settings* stayed blank on
  GNOME and Cinnamon. Every icon now falls back to the standard
  freedesktop names, and to a bundled one where none fits.
- **Uninstall and Reset ask more carefully.** Enter now cancels instead
  of uninstalling or resetting. The reset question also says that the
  *Recently played* list is kept.
- **A paused song leaves the windows after half an hour.** A Bluetooth
  device that stays connected keeps naming the track it stopped playing,
  so the tray showed a song hours after the music ended. Last.fm and the
  recently played list still see it, so picking a long song back up is
  one listen rather than two.
- **A song no player can be that long.** A browser tab that reports a
  length of days — Chromium does, mid-buffer — stopped the whole tick:
  no Discord, no history, no scrobble, and a traceback twice a second
  until the song changed. Lengths and positions outside a day are now
  read as unknown.
- **Discord could refuse a song for good.** A payload Discord turned down
  twice was never sent again, and that memory survived a Discord
  restart — one bad minute could keep a song off the profile for its
  whole length.
- **"Listen on Apple Music" now checks the address.** A player could
  report any page as the song's and have it published under Apple's
  name; only music.apple.com counts now, in the status and in the
  recently played list.
- **A title full of brackets no longer stalls the poll.** Titles are also
  capped at 512 characters, whichever source they come from.
- **A damaged recently-played file no longer stops Refrain from starting.**
- **Every file Refrain writes is created owner-only and cannot be
  redirected.** The temporary file each save goes through carries a
  predictable name next to the real one; a symlink left in its place is
  now removed rather than followed, and the mode is set as the file is
  created instead of a moment later. Their directories are narrowed to
  the owner as well — never widened, so one you locked down further stays
  as you set it.
- **Reset to defaults resets the Discord preferences too.** Sending the
  status to every client, and looking the application's name up, survived
  a reset although the dialog said otherwise. The Application IDs still do.
- **Control characters and text direction overrides are stripped from
  what a player reports.** A title could otherwise forge a line in the log
  or reverse what a reader sees.
- **Notification text is no longer read as markup.** A title shaped like a
  link showed up as one in the bubble.
- **Discord link fields only accept https**, and a field dropped for being
  too long now says so in the log instead of quietly going missing.
- **The updater refuses to install a version that is not newer**, caps the
  size it will download, and gives up after half an hour.
- **Last.fm's session key travels in the request body**, not in the address.
- **One slow media player can no longer hold up the poll.** A pass over
  the players now has a time budget and picks up where it left off.
- **Without a cover, Discord now shows Refrain's icon.** It used to ask
  Discord for an image that no installation ever had, and Discord
  quietly answered with the application icon.
- **Packaging:** each release now carries an SBOM, the AUR package
  builds from the signed git tag, and both AUR recipes suggest
  `libnotify` for desktop notifications.

### Fixed

- **Songs start once.** An album that arrived a moment after the song
  did looked like a new song: the first play was dropped from the
  history and the catalogue was asked twice.
- **Refrain could abort while quitting**, when a background check
  started as the window closed.
- **The song list was squeezed.** With a song playing, the Status window
  fitted one row too many into the space left and clipped the text.
  Songs are also underlined while the mouse is on them, and the first
  button no longer opens with a focus frame.
- **A short song list was stretched.** With only a few songs, each row
  grew to fill the height of the Status window; the room they don't need
  now stays below them.
- **"&" in a title, artist or album** disappeared from the tray menu.
- **A crash while the song list was rebuilt.** A row with its tooltip
  open took a visible window down with it, which can crash Qt's Wayland
  code ([QTBUG-150645](https://qt-project.atlassian.net/browse/QTBUG-150645)).
- **Developer mode** no longer shows startup times that were never
  measured, and its live-log buttons have readable names.
- **"Discord is open but not logged in" while Discord was still
  starting.** Discord answers the same way in both cases, so the state
  now has to hold for 20 seconds before Refrain shows it, and Refrain
  asks again every 2 seconds meanwhile.
- **A tooltip appeared beside the text it belongs to**, anywhere in the
  empty space the row keeps to its right.
- **Every attempt to reach Discord left three files open.** With Discord
  closed that was three more every 15 seconds.
- **A Discord in a Flatpak or Snap stayed hidden** when a crashed Discord
  had left its socket file behind. The leftover file counted as a working
  one, so the sandboxed client was never bridged.
- **Connecting to Last.fm carried on after the window was gone.** Closing
  Settings with OK, Cancel or Esc left the request running, and a browser
  tab and a dialog could open minutes later.
- **Refrain refused to start at all** when it couldn't write its first
  config file — a full disk or a read-only home. It now starts on
  defaults and says so in the log.
- **The wizard threw away an Application ID** typed but not applied, if
  you closed it with Esc or the window button. It asks first now.
- **The GitHub icon in the Status window** kept its old colour after a
  switch between a light and a dark theme.
- **A song title in Hebrew or Arabic scrolled the wrong way** in the
  Status window, because the scrolling text is painted by hand and that
  skips the direction Qt picks for a label.
- **Notifications no longer need the `notify-send` command.** Without it
  Refrain now asks the same desktop service directly, which is what a
  Flatpak has. While pip or pipx runs, the window also says that it takes
  a while and stays open on purpose.
- **A "|" in a title, artist or album could make two different songs
  look like one**, so the time kept running from the previous song and a
  scrobble could be counted as the same play.

### Security

- **Signature check:** public keys of small order are refused. Releases
  are only ever checked against Refrain's built-in key, so this closes a
  theoretical hole, not an open door.
- The signature cross-check against the `cryptography` package now runs
  in CI, and `bandit` checks every network call again.

## [0.5.3] - 2026-09-20

The first release with an AppImage that works, and a thorough one. Every
AppImage before it stopped at start; this one starts on Ubuntu, Debian,
Fedora, openSUSE and Arch, carries the licences of what it bundles, and
updates itself only with files that match the release's signed
checksums.
Settings take effect the moment you apply them, a typo in config.toml no
longer costs every setting, Last.fm keeps its offline queue through key
and server errors, and Discord gets the status back after a restart.
A new Status window says in plain words whether Discord and Last.fm are
working, and holds the switch that pauses sharing. Refrain now speaks
sixteen languages, Dutch, Swedish, Czech, Turkish, Ukrainian and Korean
among them, uses less CPU while idle, and has a developer mode that times
every step locally and never sends anything.

### Added

- **Six more languages:** Dutch, Swedish, Czech, Turkish, Ukrainian and
  Korean. Every existing translation was checked line by line as well —
  French now says "vous" throughout, Portuguese sticks to one variant, and
  texts quoting what Discord shows keep Discord's English wording.
- **A link to Last.fm in the Last.fm tab**, as Last.fm's API terms ask.
- **Developer mode** for finding slow spots: click the version number in
  *Settings* six times to turn it on. Refrain then measures how long each
  step of a poll, the startup and requests to Apple, Last.fm, GitHub and
  Discord take, its memory use, and which windows, tabs and buttons get
  used. The results show in a new *Developer* tab of the live log and can
  be exported; they are kept in a local file and never sent anywhere. Song
  titles and anything you type are never recorded. It also warns when a
  window shows text that does not fit, and a test renders every window in
  all sixteen languages so that cannot ship. See
  [docs/developer-mode.md](docs/developer-mode.md).
- **A Status window** answers "is it working?": the song playing now,
  whether Discord shows it and whether Last.fm scrobbles it, in plain
  words, with a button only when there is something to do (*Set up…*,
  *Fix…*, *Reconnect…*), the last five songs, *Pause sharing* and
  *Settings…*. It replaces the settings window at start and on a click on
  the tray icon. A start at login opens it only when something needs you;
  after the welcome wizard it says *You're all set*. A title or album too
  long for the window scrolls past twice, as Apple Music does, and while
  the window is open a song notification would only repeat it, so none is
  shown.
- **Pause sharing** in the Status window stops the
  Discord status and Last.fm scrobbling in one click, and *Resume sharing*
  brings back the privacy mode you had.

### Changed

- **Starting Refrain while it runs brings up its Status window**
  instead of a dead-end "Refrain is already running."
- **The tray says what Discord really shows.** It read "Discord: not
  connected" until the first song, even with everything in order, and
  looked the same for a missing Application ID, a closed Discord and a
  rejected ID. It now says *ready — waiting for music*, *showing your
  song*, *hidden while paused*, *hidden — sharing is off*, *app isn't
  running*, *not set up* or *Application ID rejected*, and a rejected ID
  shows before the first song. The Last.fm line follows scrobbling live
  instead of the one check at startup.
- **Song changes reach Discord at once.** Refrain held every update back
  until four seconds after the last one; it now sends straight away and
  only waits once five updates went out within 20 seconds, Discord's
  own limit, sending the newest state then.
- **The tray menu is shorter:** *Live log…* and *Restart Refrain* moved
  into a *Troubleshooting* submenu.
- **Settings no longer lose changes without asking.** *Apply* saves and
  keeps the window open, the new *OK* saves and closes, and closing with
  unsaved changes (*Cancel*, <kbd>Esc</kbd> or the close button) asks
  *Save*, *Discard* or *Keep editing*. *Apply* used to close the window,
  and closing it dropped every change on every tab.
- **No more silent restarts.** Only a new language still needs one, and
  Refrain says so and asks first. A new Discord Application ID takes
  effect without a restart.
- ***Reset all settings to defaults* takes effect at once** instead of
  waiting for another *Apply*.
- **A Last.fm connection is saved the moment it is made** and switches
  scrobbling on, so *Cancel* can no longer lose it; *Disconnect* is saved
  at once too. Settings ask when an account is connected but scrobbling
  is off.
- **Privacy *Off* says what it does:** it pauses the Discord status and
  Last.fm scrobbling. Privacy has its own group now, together with *Look
  up songs in Apple's catalog* (was *Fetch album cover art from iTunes*
  under Notifications), which also gives Discord the song link and the
  progress bar.
- **Song notifications are off for new installs.** A config from an
  earlier version keeps the setting it had.
- **One name for each thing:** *Application ID* everywhere, as in
  Discord's Developer Portal, instead of "Client ID"; the *History* tab is
  *Recently played*, like the window; American spelling throughout. The
  Advanced tab explains the poll interval, the notification delay and the
  log levels, and the developer mode switch stays there once unlocked.
- **Settings fit in every language:** the General tab no longer runs off
  the right edge when the application's name is shown, Sources and
  Advanced fit without a scrollbar, hints are no longer slanted in
  Chinese, Japanese and Korean, and *Turn off history?* has its *Cancel*
  in the chosen language.

- **Connecting to Last.fm waits for your approval.** After *Connect…*
  opened Last.fm's page, an OK clicked before approving there ended in
  an error and the connect had to start over. Refrain now asks Last.fm
  itself every few seconds and connects as soon as access is allowed,
  with a button to open the page again.
- **Installing from PyPI now goes through pipx.** `pip install refrain`
  fails on current distros, which no longer let pip into the system
  Python, and the headers it listed for building dbus-python were not
  enough. The README now gives one tested command per distro: pipx plus
  the distro's dbus-python and PyGObject, which also brings Plasma's
  media controls to pip installs.
- **Disconnecting from Last.fm asks first**, and *Apply* warns when
  scrobbling is switched on without a working connection, which would
  scrobble nothing.

- **Settings apply straight away.** A new poll interval, a fresh Last.fm
  connection or sending to every Discord client only took effect after a
  restart, because the running parts never saw that anything changed.
- **Cover images are only kept for songs in *Recently played*.** Others
  are downloaded for the notification and dropped again, and turning the
  history off removes them all. The cover cache size setting is gone.
- **The in-app AppImage update checks what it downloads**: it only takes
  files from this project's GitHub releases over HTTPS, for your machine's
  architecture, of the announced size and — from this release on — with
  a checksum from a `SHA256SUMS` carrying a valid Ed25519 signature.
  An update whose checksums are missing, unsigned or signed with another
  key is refused.
- **The AppImage is a third of its old size** and ships the licence texts
  of everything it bundles. Qt modules only available under the GPL are
  no longer included.
- **The log file and the cover cache are readable by you only.**
- **Refrain does less work while it waits.** It asks the players on the
  session bus for everything in one call instead of property by property
  and looks for new players less often, a song without a catalog length
  no longer costs twice as much per poll, and a new scrobble is added to
  the offline queue instead of rewriting the whole file.
- **The *Recently played* window keeps only the covers it shows.** With
  the window open, every cover it had ever displayed stayed in memory,
  and each change rebuilt the whole list.
- **The licence** now words its liability terms to hold under German law,
  lets contributors keep authorship while granting the use of their
  work, and allows forks that only prepare a pull request.

- **The Status window plays too**: previous, play/pause and next, the time
  played so far, five recent songs, and a link to the project. Long titles
  scroll past twice instead of ending in "…".
- **Over Bluetooth, Refrain shows Apple Music only.** A song played in
  another service on the phone is left out, and the log says which app it
  was. Apple Music counts under its translated names too.
- **The tray menu lost *Pause sharing* and *Settings…***, because a click
  on the icon already opens the window that holds both.
- **Every link out of Refrain asks first** and names the page it opens.
- **Last.fm gets the album** Refrain looked up, when the browser reports
  none — without it Last.fm shows no cover for the song.
- **The live log opens at the level Refrain logs at**, the one set under
  *Advanced*, instead of always at INFO. Its *Developer* tab reads as
  plain aligned columns now, wide enough for the numbers and without the
  empty boxes.
- **The window with "Refrain is already running" closes itself** after a
  few seconds; there is nothing to decide.
- **Switching sharing off and on again takes a second**, because Discord
  loses track of a status that is cleared and set again at once.

### Fixed

- **The AppImage never started.** Every AppImage up to 0.5.2 stopped with
  `No module named refrain`: the build installed Refrain for Python 3.12
  but bundled Python 3.10. It is now built from Ubuntu 24.04 packages
  with the Python it bundles, carries the Wayland and XCB libraries Qt
  needs, and each release starts it once before publishing it.
- **The live log was hard to read on a light theme.** Its colours were
  made for a dark background — ordinary lines came out light grey on
  white. They now follow the theme, and every level keeps a readable
  contrast on light and dark backgrounds alike.
- **History day headings could come out barely visible.** A window
  built before it got focus took the greyed-out colours of an unfocused
  window, which some styles use, and kept them.
- **A missing system library ended in Qt's crash.** When a pip install
  lacked a library Qt's Wayland or X11 plugin needs, Qt aborted with
  "no Qt platform plugin could be initialized". Refrain now names the
  missing library and the command that installs it on your distro, as a
  desktop notification even where `notify-send` is not installed.
- **With two Bluetooth devices connected, the one playing could go
  unseen.** Without a device chosen in the settings, Refrain took the
  first player BlueZ listed — an idle tablet, say, while music played on
  a phone. It now prefers the device that is playing, then one that is
  paused.
- **Refrain's own restart could fail with "already running".** It
  replaces its own process, and the session bus may still hold the old
  one's name for a moment; the new one now waits up to three seconds
  for it. A second Refrain that really is running is logged now, too.
- **The AppStream metadata named an invalid developer ID** and a
  category the desktop entries no longer carry.
- **A song on repeat in the browser could go on counting past its end.**
  Refrain spots the loop by the song's own length at its start, and
  Plasma sometimes reports that only seconds into the next round — too
  late to count — or reports what it has buffered instead. A late start
  is taken for the loop now when either the length or Refrain's own
  clock says the song had reached its end.
- **A song length Refrain measured itself could come out a few seconds
  short**, and the browser's time then vanished before the song ended.
  Where the player reports its own position, that is what measures the
  song now, and a length the player plays past is measured again.
- **Plasma's media controls often showed no length.** The length a song
  gets from the catalog tends to arrive a poll after its title, and the
  MPRIS entry only announced changes to the title, cover or playing
  state — so the panel went without a total until the next song.
- **The in-app update could install over a source checkout.** A checkout
  installed editable into a virtual environment passed for a pip
  install, so *Update* ran `pip install --upgrade refrain` over it and
  Refrain went on running the release rather than the source. It is
  recognised as a checkout first now, and the update leaves it alone.
- **A development build never heard about a release.** The update check
  read a version like `0.5.3.dev0` as no version at all, so nothing was
  ever newer than it. A pre-release now sorts before the release of the
  same number, and after every earlier one.
- **Uninstalling from the settings hung** instead of quitting.
- **Cancel did not undo the settings form**, so the next *Apply* saved
  what had been canceled — also after *Reset*.
- **Looking up the Discord application's name could freeze or crash the
  settings window** when Discord was slow to answer.
- **A single typo in `config.toml` cost every setting.** The file was
  replaced by defaults on the next save; it is now kept as
  `config.toml.broken`. Values with control characters broke the file too.
- **Some Last.fm errors threw away the whole offline queue.** A key or
  server problem now leaves queued scrobbles in place; only tracks
  Last.fm rejects themselves are dropped.
- **One short play could wipe a learned song length**, and a phone
  repeating one song made Refrain forget it.
- **After Discord restarted mid-song, the status stayed empty** until the
  next song.
- **A moment without a song ended the one playing** in *Recently
  played*, losing its progress and bringing back a song you had removed.
- **A saved Bluetooth device that was not connected turned into
  auto-detect** on *Apply*. Listing devices no longer freezes the
  settings window, and a Bluetooth connection that dropped is opened
  again instead of staying silent.
- **HTTPS failed in the AppImage** outside Ubuntu — no covers, no update
  check. It now uses your system's certificates.
- **Esc during an update download did not cancel it.** *Last checked*
  now updates, the live log's level filter applies to lines already
  shown, and *Privacy → Off* stops the Discord name lookup before *Apply*.
- **Clicking *Check for updates* while the check at startup was still
  running gave no answer at all.**
- **Installs made with `pip install --user` were taken for distro
  packages** and got no in-app update.
- **A second start could delete a running AppImage download**, and a
  hand-edited log level could stop Refrain from starting.
- **A new song could briefly show the Refrain logo in Discord** after a
  skip while the previous song was still waiting for its cover.
- **A song title starting with a dash** could be read as an option by
  `notify-send`.
- **The pointing hand sat on the empty strip beside the tabs**, not only
  on the tabs themselves.
- **The Settings window shows a scrollbar on the Advanced tab** with
  larger fonts; it now opens as tall as its longest tab, within what the
  screen has.
- **The Status window showed no cover with the history turned off** — the
  cover now comes straight from the player's song — and said nothing at
  all about the list being off.
- **Discord could drop a song's status for good.** A refusal can also be a
  hiccup on Discord's side, so Refrain tries once more after 20 seconds.
- **Songs whose title carries a tag** ("- Remix", "(HardTekk)") are now
  also looked up without it, which finds covers and lengths that were
  missed before.
- **A crash went unmentioned.** If Refrain ended unexpectedly, the next
  start says so once and opens the report it already wrote
  (`~/.local/state/refrain/crash.log`) when you click the notice. Nothing
  is sent anywhere.
- **Twelve texts were never translated**, among them every startup error
  ("Refrain is already running", "No system tray", the D-Bus notice) and
  the uninstall report: a shorthand in the code hid them from the
  translation tool. They now speak all sixteen languages.
- **Quitting during an update check could abort Refrain**, because the
  check's thread was still waiting on the network.
- **A song without a length never counted for Last.fm, and nothing said
  why.** The log now names it, and songs under 30 seconds too.
- **With two Apple Music tabs paused, Refrain could switch between them**
  from one poll to the next. It now stays with the one it showed.
- **The live log missed the first lines of a start.** It now shows them.
- **Debug logs contained your Bluetooth device's full address.** All but
  the last two bytes are now replaced with `XX`.
- **The Flatpak manifest could not be built**, and inside the Flatpak the
  MPRIS entry and desktop file name did not match the app.
- **A player that sent its artist as plain text had it spelled out letter
  by letter.**
- **With every Discord client enabled, one that refused the connection
  reported the Application ID as rejected** although the others showed
  the status.

## [0.5.2] - 2026-09-18

A release about the gaps. Songs the iTunes catalog doesn't know — about
one in ten here — were never scrobbled from the browser and had no end
time on Discord; Refrain now measures their length from whole plays. A
stream or video playing over Bluetooth no longer passes for a song,
Discord no longer shows nothing when the tab's address has a space in
it, and Last.fm neither scrobbles a long song twice nor loses one around
a restart, an invalid session or an account switch.

### Fixed

- **The desktop entries named invalid categories.** `Audio` requires
  `AudioVideo`, which was missing — `desktop-file-validate` reports that
  as an error set to become fatal — and `Audio` next to `Network` put
  Refrain in two main categories, so a menu could list it twice. The
  menu entry, the Flatpak entry and the autostart entry now all say
  `AudioVideo;Audio;Music;`, and an autostart entry written by an
  earlier version gets the new categories on the next start. Nothing
  else in it changes — not the launcher it points at, and not a switch
  the desktop set to keep Refrain from starting with the session.
- **The GitHub logo in the Settings footer was hard to see on a dark
  theme.** Qt draws the logo's `currentColor` as black whatever the
  theme; it now takes the theme's text colour, like the version beside
  it, and follows a theme change while the window is open.
- **A long song could be scrobbled twice after a restart.** If the first
  poll after starting saw no song yet, the play saved on quit was thrown
  away, the song counted again from zero and was queued a second time —
  or, not having counted yet, was never scrobbled at all. Quitting
  before that first poll also deleted the saved play.
- **Pausing on a tablet could split the play in two.** Some tablets report
  0:00 for a moment when paused; that was passed to the history and to
  Last.fm as the player's position, which read as the song starting over
  — a second history entry, and on songs over eight minutes a second
  scrobble.
- **The elapsed time could run ahead or fall behind for a whole song.**
  A stream position that stalled and then caught up was taken for a
  seek; a single poll that saw no song made a browser source's next
  segment look like the song's start; and an album that arrived a few
  seconds after the title restarted the clock at 0:00.
- **Scrobbles were lost while the Last.fm session was invalid.** The log
  promised they would submit after reconnecting, but songs played in the
  meantime were never queued. They are now.
- **Queued scrobbles could go to the wrong account.** After connecting a
  different Last.fm account, plays still in the offline queue were sent
  to it; they now stay with the account they were heard under.
- **Quitting could wait on Last.fm for up to ten seconds**, and the
  scrobble queue was written readable by other users — it is owner-only
  now, like the history.
- **Other apps couldn't read what Refrain was playing when the title had
  an umlaut** — or any other letter beyond ASCII. Refrain's MPRIS track
  ID kept it, which a D-Bus object path doesn't allow, and every read of
  the metadata failed.
- **Songs the iTunes catalog doesn't know were never scrobbled from the
  browser.** Since 0.5.1 the media segments plasma reports no longer pass
  for a song's length, and without a catalog match that left none at all —
  no scrobble, no end time on Discord, and nothing in the history under
  four minutes. Refrain now measures such a song itself: a play it watched
  from the start to an end the player reached on its own is as long as the
  song, and two plays that agree settle it. Kept under a hash of the
  title, artist and album, so the file holds no song titles.
- **Discord showed nothing while a song without a catalog match played
  from Apple Music's search page.** Plasma reports the tab's address with
  plain spaces in it, the "Listen on Apple Music" button took it as its
  link, and Discord refused the whole activity over the malformed link.
  The link is encoded now, and one that still isn't valid drops only the
  button.
- **A stream or video playing over Bluetooth passed for a song.** A Twitch
  stream on a tablet went to Discord and, four minutes in, into the history
  under its channel's name. Refrain now reads which app is playing and
  takes music apps only; an app it doesn't know counts when its track has
  a length, which a live stream doesn't.
- **A browser tab with "Apple Music" anywhere in its title counted as the
  Apple Music tab**, so a video about Apple Music could decide whether
  Refrain showed the music as playing or paused.

## [0.5.1] - 2026-09-15

A release about what you played. A new *Recently played* window lists the
last songs Refrain saw, and every play is now one row and one scrobble —
on repeat, across a restart of Refrain, or through a crash. Plasma's
browser integration turned out to report Apple Music's looping artwork
video rather than the music; Refrain now asks the Apple Music tab itself
whether it is playing, which also makes Play work again after a pause.

Also: the crash behind Refrain simply vanishing, Plasma's Stop starting
playback, Settings → Apply restarting a song's Last.fm count, and covers
and lengths for far more songs. (0.5.0 was never released.)

### Added

- **Recently played.** A new window, opened from the tray menu or from
  Settings → History, lists the last songs Refrain saw: cover, title,
  artist and album, the time and day each one started, where it came
  from — Apple Music in which browser, or which Bluetooth device — its
  length, and whether it went to Last.fm. Every song is a link to its
  Apple Music page — or, where Refrain never learned the page, to an
  Apple Music search for it — and opens in the browser it played in
  while that browser is still running; a right-click takes a single song
  out of the list. A song shows up the moment it
  starts playing and stays once it counts as listened: half its length
  or four minutes, the rule Last.fm uses, so skipping through a playlist
  leaves nothing behind. The list lives on this machine only
  (`$XDG_STATE_HOME/refrain/history.json`, owner-only), which is why it
  keeps running with the privacy mode set to *Off*. Settings → History
  turns it off entirely — deleting the stored list — and sets how many
  songs to keep, from 10 to 100; 30 by default. The song playing when
  Refrain stops — or crashes — is saved with how much of it was heard
  and where it was, and carries on as the same row if it is still on,
  further along, when Refrain comes back. A song heard through and
  played again is listed once per play.

### Fixed

- **After a restart mid-song, the elapsed time fell back every ten
  seconds.** Plasma's browser integration reports the media segment the
  page has buffered — position 0 to 10 s, over and over — and at a
  constant segment length nothing gave it away. A source length under
  30 s on a song the catalog knows to be longer is now never taken as the
  song's position: the time counts on from the song's start, or stays
  hidden when Refrain came up in the middle of it.
- **Paused in the browser, Apple Music still counted as playing — and
  Play didn't start it again.** KDE's browser integration takes the
  song's title from the page but its state from whatever video plays on
  it: Apple Music's looping artwork. That kept "playing" through a pause,
  so the time ran on, the history and Last.fm counted the pause as
  listened, and its Play/Pause toggle could only pause. The browser's own
  entry for the Apple Music tab now decides playing or paused, and gets
  Play/Pause first.
- **Settings → Apply started the song's Last.fm count over.** Apply
  sends the whole configuration, and the Scrobbler dropped the play in
  progress on every one of them — for a change on any tab. Applied near
  the end of a song, the song was never scrobbled. The play in progress
  is now only dropped when the Last.fm account itself changes.
- **Restarting Refrain mid-song could scrobble the song twice.** A play
  that counted was queued on quit, and after the restart the Scrobbler
  counted the same song again from zero — a long song got a second
  scrobble for what was heard afterwards, and a shorter one was
  scrobbled under the time of the restart. The play in progress is now
  kept across a restart (`scrobble_current.json`, like the history's):
  the same play carries on, under the time it began, and is never
  queued twice. One that counted before a crash is still scrobbled.
- **"Apple Music – Webplayer" could pass for a song.** With no song
  loaded, KDE's browser integration reports the page's title as the
  track — no artist — and calls it playing. A title like that is no
  longer taken for a song, so it can't reach Discord or the history.
- **A song on repeat was scrobbled only once, and lost its time.**
  Last.fm counts every play, but the Scrobbler saw one long play for as
  long as the title stayed the same. A song that has counted and begins
  again is now a new play, with a scrobble of its own. The player shows
  it: an ordinary one jumps back to zero; Apple Music in the browser,
  through Plasma, reports the song's own length at position zero for a
  moment; a phone over Bluetooth set to repeat-one kept counting its
  position on across the loop (5:13 into a 3:36 song), which hid the
  elapsed time after the first play — it now counts from the start of
  each loop.

- **The tray icon flashed to "paused" at every song change.** Apple
  Music's web player reports a pause for a moment between two songs.
  The icon and the Play/Pause entry now only follow a pause that lasts
  two seconds; going back to playing still shows at once.
- **Plasma's "Stop" started the music when it was paused.** Right-click
  Refrain in the task manager and Plasma offers its media controls;
  Play, Pause and Stop all toggled playback blindly, so each one did the
  opposite of what it said whenever the music was already in the state
  it asked for. They now only act when that gets them there.
- **Refrain could die out of nowhere.** The daemon thread polled the
  players over the same D-Bus connection the main thread dispatches for
  the published MPRIS player, and dbus-glib keeps that connection's
  bookkeeping without locks. Two threads on it at once corrupted the
  heap, and the process aborted with `malloc(): unaligned tcache chunk
  detected` — the "Refrain was simply gone" that the log shows as a
  start without a stop before it. The sources now keep private
  connections of their own, the MPRIS player is only touched from the
  thread that dispatches it, and Plasma's play/pause/skip requests are
  handed to the daemon thread instead of running the sources from the
  main one. Should a crash still happen, `crash.log` next to the log
  now holds every thread's Python stack.
- **About one song in ten had no cover and no length.** The catalog
  lookup asked the US store only, with the title as given — "feat."
  credits, remaster tags and all — and took the first result without
  checking it. German releases missing from the US store, songs
  crediting several artists and titles with a "(feat. …)" found
  nothing; others got a stranger's cover (a Chinese ballad on a German
  rap track). The lookup now asks the store of the desktop's own
  country first, strips those tags, falls back to the first of several
  artists, and only takes a result whose artist *and* title match. A
  lookup that fails because iTunes can't be reached is retried a minute
  later instead of leaving the song without a cover for the whole
  session, a song the catalog doesn't have is asked about again after
  three days instead of never, and covers cached by the old lookup are
  looked up once more.

## [0.4.6] - 2026-08-26

A release about the clock. Apple Music's web player and Plasma's browser
integration each misreport position in a different way, and between them
they made the elapsed time stick, vanish, or fall back to the start every
few seconds. Position is now resolved in tiers, and the question that
settles all of it is whether Refrain watched the track begin.

Also: nine further defects from a pre-release audit, dialog buttons that
had never followed the language setting in any locale, and an opt-in way
to see what your Discord Application ID is actually called.

### Fixed

- **The elapsed time stuck mid-song, and Discord's timer with it.** Apple
  Music's web player does not report a per-track position at all. It
  reports a position in the *stream*: it carries on across track
  boundaries (the change from one song to the next lands one poll tick
  after the previous song's start plus its length), and `mpris:length`
  is a buffer marker rather than a song length — measured live, it grew
  by 135 s over 144 s of playback on one unchanging track. Three songs
  into a session the position read 11:08 on a 2:25 track and the length
  read 6:52. Refrain clamped that to the track length, pinning the tray
  at `2:24 / 2:25 (–0:00)`, and gave Discord a `start` hundreds of
  seconds in the past with an `end` already gone by. The same player
  also stops refreshing its position mid-track while still reporting
  `Playing`. Seeking or restarting the song "fixed" both only by
  dragging the position back to something plausible.

  Position is now resolved through three tiers per poll. The source's
  own value is used while it holds up — non-negative, not past the end
  of the track, actually moving while playing, and not from a source
  already caught carrying its position across a track change. When it
  doesn't hold up, Refrain counts from the track's start itself:
  wall-clock elapsed since a start it witnessed, minus time spent
  paused, following the stream's own timeline through seeks. When there
  is no anchor to count from either — a song already playing when
  Refrain started — the time is hidden entirely rather than shown wrong:
  no tray progress line, no `start`/`end` for Discord, no length
  published to Plasma's applet. The next track change recovers it.

  A stream-relative source's `mpris:length` is no longer used as a song
  length either, so the total comes from the catalog or not at all. When
  the catalog has no match the tray now shows the elapsed count on its
  own instead of dropping the line, which is also what Bluetooth AVRCP
  tracks without a length have always warranted.

  The same player also switches frames mid-track — it counted the stream
  for one song and then, without a track change, started counting the
  song itself. A position that drops to near zero that way is taken as
  the new frame rather than as a seek backwards, which is what it looked
  like at first and what briefly parked the clock's zero in the future.

  New config field `advanced.position_stall_s` (default 4 s) sets how
  long a playing track's position may stand still before the source
  loses the first tier; 0 disables that check. The window only runs
  while playing — a pause is not a source standing still.

- **A wrong catalog match could clear a track that was still playing.**
  The iTunes duration overruled the player's own `mpris:length` whenever
  the two disagreed by more than 15 %. That rule was written for a player
  reporting nonsense, but it also handed the decision to a catalog search
  that can land on the wrong record — 58 s for a 2:45 song, in one live
  session. Idle detection took that as an 88-second deadline and cleared
  Discord and the tray a minute into the song. The player's own length now
  wins wherever it reports one, and the catalog fills the gaps: no length
  at all, or a length under 30 s where the catalog says otherwise (Apple
  Music's preview-clip representation). The case that originally needed
  the catalog to overrule — a length that describes the stream rather
  than the song — is recognised as such now and asks for the catalog
  directly.

- **A length the two sources disagree on is no longer guessed at.** Which
  of the player and the catalog to believe depends on what the player has
  been shown to be, and until a track change settles that — the state at
  startup mid-track — a disagreement is undecidable: a position past the
  catalog length fits a wrong catalog match and a stream position equally
  well. Refrain now treats that as no length rather than picking one, and
  withholds the reported position for a track whose start it didn't see,
  so the time is hidden until the next track change resolves it. A player
  that changes a track's length underneath it — Apple Music's grows as
  its stream buffers — gives itself away without waiting for that.

- **Idle detection now measures silence, not playing time.** Its deadline
  is still the track's duration plus `advanced.idle_grace_s`, but a
  position that moved recently is proof the source is alive — a dangling
  MPRIS handle cannot advance one — and pushes the deadline back. A
  duration that comes out too short can no longer take a playing track
  down with it.

- **The elapsed time fell back to the start every few seconds.** Plasma's
  browser integration is the MPRIS source Refrain picks for Apple Music's
  web player — it is the one that reports a title and an artist at all —
  but its `Position` and `mpris:length` describe the media *segment* the
  page has buffered, not the song. Measured live: position running 0.5 s,
  2.6 s, 1.1 s, 3.2 s, 5.0 s, 0 s while the length moved between 8433,
  9999 and 11033 ms, over and over, on a track four minutes long.

  Three things went wrong at once, and each on its own was defensible.
  A length that shifts mid-track latched the source as stream-relative
  and discarded the anchor with it, on the reasoning that any anchor at
  that point came from having believed a stream position. A subsequent
  return to zero was read as the player changing what it counts — the
  one-off frame switch the web player really does perform — which
  unlatched the source and re-anchored the clock on that zero. And in
  between, each fall back to zero looked like a seek backwards, which
  dragged the clock's own zero forward to the present.

  All three now ask the same question first: did we watch this track
  start? When the source reset its position at the track change, the
  zero we count from is real and stays real however unreliable the
  source's later numbers turn out to be — so the anchor survives the
  latch, a mid-track return to zero is the source misbehaving rather
  than a frame switch, and its jumps do not move our clock. The elapsed
  time now counts up from the track's actual start. The frame switch is
  still believed where it is the only zero on offer: a source that
  carried its position across the track change, which is where that case
  came from.

- **Parts of the window stayed in the desktop's language.** Setting a
  UI language moved Refrain's own strings but not the stock buttons: the
  Legal notice closed with "Schließen" in an otherwise English window,
  the welcome wizard's skip question answered itself "Ja" / "Nein", and
  the Last.fm authorisation offered "Abbrechen". Those come from the
  platform theme, which on KDE reads its text from KDE's own catalogs
  keyed to the process locale — it never consults the translator Refrain
  installs, so no language setting could ever have reached them. Those
  three dialogs now carry Refrain's own translated labels.

- **Setting `position_stall_s = 0` quietly took idle detection's safety
  net away.** The value is documented as disabling the freshness check,
  and the position resolver reads it that way. Idle detection read the
  same value as "the source is never fresh", so the proof-of-life that
  keeps a wrong catalog duration from clearing a playing track was gone
  the moment the check was switched off — the opposite of what turning
  it off asks for. Both now ask the same function.

- **A frame switch mid-track left the song without a total.** When the
  player stops counting the stream and starts counting the track, the
  latch marking it stream-relative comes off — but nothing recorded the
  positive fact that the source had just proved it counts tracks. The
  daemon consults exactly that before it will publish a length, so the
  position was believed again while the total stayed hidden until the
  next track change.

- **A disputed track length silently cost the scrobble.** When the
  player and the catalog disagree about how long a track is, Refrain
  shows no total — a confident wrong number is worse than a blank one.
  That blank reached Last.fm too, where a length of zero falls under the
  30-second floor, so the play was never scrobbled and nothing said why.
  The scrobbler now gets the shorter of the two candidates: guessing
  long loses the scrobble outright, guessing short only lands it early
  on a track that demonstrably was playing.

- **One offline minute cost a track its cover for the whole session.**
  A failed iTunes lookup — a network error, a timeout — was written into
  the cache as an empty result, and an empty result is indistinguishable
  from "there is no cover". Every later poll read it back and never
  asked again, so the track lost its artwork, its Apple Music link and
  its catalog duration until Refrain was restarted. A failure is no
  longer an answer: it is retried after a minute, which is also short of
  the twice-a-second hammering that retrying on every poll would be. The
  in-memory caches are bounded now as well.

- **Picking a language left half the window in another one.** Refrain's
  own strings followed `advanced.language`, but Qt's built-in
  translations for stock widgets kept reading the system locale. On a
  German desktop set to English, Qt's "Abbrechen" sat next to Refrain's
  "Cancel" in the same button row. Both go through one locale now.

- **Reset sent the user back through the welcome wizard.** The dialog
  promises the Discord Application IDs and the connected Last.fm account
  survive a reset, and they do. Whether setup had already run does not
  survive — but that is a record of something that happened, not a
  setting, and the dialog offers no undo for it. It is preserved now.

- **The multi-client Discord notice repeated every five seconds.** The
  set of live clients was recorded so the line could be logged on change
  only; nothing ever read it back. Anyone running two Discord apps
  together got the same INFO line for the whole session, which is most
  of what the live log had to show.

- **`--debug` stopped taking effect a few seconds into the run.** The
  log level is re-applied whenever settings are applied, and an ordinary
  startup config save does that too, so a `--debug` session dropped back
  to INFO before it had logged anything worth reading. The flag now
  outranks the config for the life of the process.

### Added

- **Settings shows what your Discord Application ID is actually called.**
  The Client ID is nineteen digits and the only setting nobody can check
  by looking at it: paste a wrong one and nothing says so — Refrain
  connects, Discord accepts the socket and rejects the application, and
  the status simply never appears. The name Discord has on file now sits
  beside the field, and it is the same word that ends up after
  "Listening to" on the card, so it confirms both that the ID is real
  and that it says what you meant. A malformed ID, an ID Discord doesn't
  know, and a Discord we couldn't reach are three different lines,
  because only the first two are yours to fix.

  **Opt-in, and off until you turn it on** — one checkbox under the
  field. It is the only thing Refrain would send to Discord's *servers*
  rather than to your local Discord client, and "Refrain never transmits
  anything over a network on its own" is a sentence worth keeping
  literally true out of the box. When enabled it carries the Application
  ID and nothing else, and *Privacy → Off* silences it as well.
  `PRIVACY.md` gained a row for it.

  The answer is cached against the ID it belongs to and re-checked at
  startup and every four hours, so opening Settings costs nothing and
  typing an ID costs one request rather than one per digit. An
  unreachable Discord leaves a name already known in place, rather than
  reporting "no such application" for an ID that is perfectly fine.

### Changed

- **Clickable controls now show the pointing-hand cursor throughout.** It
  was set per widget at construction, which meant it was set almost
  nowhere — two buttons in the whole UI had it and everything else kept
  the arrow. Each dialog now makes one `apply_interactive_cursors(self)`
  call that covers every button, checkbox, combo box and tab in it, so a
  control added later is covered by default rather than by remembering.
  Text fields keep their I-beam, and a disabled control drops the hand
  while it is disabled instead of inviting a click it will ignore. The
  confirmation boxes are covered too — Reset and Uninstall each put a
  real decision behind one, and several are built by Qt itself where
  there is no widget to hand us.

## [0.4.5] - 2026-08-24

Credential loss, a Discord connection that failed at random, an entire
untranslated tab, and a legal notice that did not exist.

### Fixed

- **An empty Last.fm field deleted the stored credentials.** `save_from()`
  treated a blank shared secret or session key as "forget this account".
  Two very different situations produce that blank and the config object
  cannot tell them apart: the user pressing Disconnect, and `load_into()`
  having failed to read the values back at startup. The second happens
  whenever the keyring goes away between sessions — a KWallet switched
  off, a collection left locked — so the next Apply wiped the credentials
  for good, including the `0600` file fallback holding them. From the
  user's side the Last.fm login simply kept disappearing. Deletion is now
  explicit and only follows an actual Disconnect.
- **A stale IPC socket hid a running Discord.** pypresence's
  `get_ipc_path()` probes candidates through `test_ipc_path()`, which
  calls `socket.connect()` with no exception handling, so the first dead
  `discord-ipc-N` it touches raises straight out of the scan and any live
  socket behind it is never tried. The order comes from the filesystem,
  so whether the connect worked was luck — and Discord leaves its socket
  behind when it exits. Refrain now probes the slots itself, skips what
  does not answer, and pins the proven slot.
- **The welcome dialog clipped its live diagnostics.** It was
  `setFixedSize`, and Qt never grows an already-shown window: a long
  failure message lost its last lines with no scrollbar to reach them.
  It now grows by exactly the missing height, and only when the layout
  cannot absorb the text on its own.

### Added

- **A startup credential check.** Both credentials used to fail silently
  and late — a rejected Discord Application ID only spoke up once there
  was something to publish, a revoked Last.fm session only at the first
  scrobble. A one-shot check now runs shortly after startup on its own
  thread and reports in the tray, marking every log line with
  `[startup-check]`. It separates what the user must act on from what
  sorts itself out.
- **Optional multi-client Discord support.** Two Discord apps running at
  once are separate programs with separate IPC sockets, so a status sent to
  one is invisible in the other. Settings → Discord can now publish to
  every running client. Off by default; each connection is judged on its
  own, so closing one client mid-song does not drop the status from the
  rest.
- **A legal notice**, in `LEGAL.md` and under Settings → Legal: no
  affiliation with Apple, Discord, Last.fm or KDE, "Refrain" is not a
  registered trademark, which licence applies, and what data leaves the
  machine.

### Changed

- **46 strings are translated for the first time.** The `.ts` files
  reflected a `lupdate` run from before the Last.fm feature landed, so an
  entire tab shipped untranslated in all nine locales — nothing flagged
  it because every file read as 100% complete. The strings simply were
  not in them.

## [0.4.4] - 2026-08-24

Fixed the MPRIS server never registering, so Plasma's media controls
could not reach Refrain even on installs that had PyGObject.

### Fixed

- **MPRIS server never made it onto the session bus.** `dbus.SessionBus()`
  is a process-wide singleton: whoever opens it first decides whether that
  connection carries a main loop, and every later caller gets the same
  object back. `main()` read the Last.fm credentials out of the Secret
  Service — which opens the bus — *before* wiring dbus-python into GLib,
  so `dbus.service.Object` could never export and every start logged
  `MPRIS server start failed: ... D-Bus connections must be attached to a
  main loop`. Plasma's media controls therefore never reached Refrain, and
  installing the advertised `python-gobject` optional dependency made no
  difference. The GLib wiring now runs before anything touches the bus.
- **The GLib loop no longer races Qt for the default main context.**
  `_ensure_dbus_glib_loop()` also started a GLib main loop in a daemon
  thread before `QApplication` existed. That worker acquired the default
  `GMainContext` first, so Qt's own glib dispatcher tripped
  `g_main_context_push_thread_default: assertion 'acquired_context'
  failed` and the process died with a segfault once timers started
  crossing threads. Qt's dispatcher already pumps that context, so no
  loop of our own is needed; one is started only when Qt is not
  glib-backed (`QT_NO_GLIB=1`), and only once `QApplication` is up.

## [0.4.3] - 2026-08-24

Fixed a startup crash on installs that run against the PySide6 wheel's
bundled Qt while the distro ships a newer Qt patch release.

### Fixed

- **No Qt platform plugin could be initialized on a patch-version skew.**
  `_augment_qt_plugin_path()` adds the distro's Qt plugin tree so a
  pip / pipx / AppImage install can still find the system styles, and it
  gated that on Qt's `MAJOR.MINOR` alone. That is not the rule Qt
  enforces: Qt refuses any plugin built against a *newer* Qt than the one
  running. On a rolling distro one patch ahead of the wheel (bundled Qt
  6.11.1, system Qt 6.11.2) the check passed, and because
  `addLibraryPath()` *prepends*, the rejected system `wayland` and `xcb`
  plugins shadowed the wheel's own working copies instead of falling back
  to them — the app aborted with "This application failed to start
  because no Qt platform plugin could be initialized". Two guards now
  apply: the version check mirrors Qt's actual rule (same `MAJOR.MINOR`
  *and* the system Qt no newer than ours), and the plugin tree is
  appended rather than prepended, so the bundled Qt keeps first claim on
  the platform plugin. A mismatched system tree can now only cost the
  themed style, never the ability to start. Installs running against the
  distro PySide6 — the AUR and distro packages — were never affected;
  they short-circuit before any of this.

## [0.4.2] - 2026-08-12

Fixed Apple Music RPC URL handling and Discord buttons,
updated Flatpak versioning and release validation,
and corrected outdated User-Agent version reporting.

### Fixed

- **URL protocol in Discord RPC fixed.** The URL was partially specified
  incorrectly or with the wrong protocols in the RPC. A check is
  now performed to see if the link includes an `https` protocol;
  if it does not, the button is disabled. Discord currently displays
  the button only in the browser version;
  there is currently no way to work around this.
- **Flatpak manifest was pinned to v0.1.4.** Its git source
  (`tag` + `commit`) is never rebuilt by the release workflow (no
  live Flathub channel), so nothing caught it going stale — it sat
  on v0.1.4 from then until v0.4.2. Re-pinned to v0.4.2, and a new
  release-workflow gate now fails the release if the Flatpak
  manifest doesn't pin the release tag + its commit (same class of
  gate as the version / CHANGELOG checks).
- **Outbound `User-Agent` no longer advertises a fake "0.1".**
  `cover_art.py` (iTunes Search + artwork) hardcoded
  `Refrain/0.1`; it (and the Last.fm client) now use
  `Refrain/{__version__}` like the updater, so the version can
  never go stale again.

## [0.4.1] - 2026-05-19

Same-day patch over v0.4.0: makes the Last.fm connection status
honest (no more "Connected as (connected)", no false "Connected"
when the connection isn't actually usable).

### Fixed

- **Last.fm status no longer shows a misleading "Connected".** The
  status keyed off the session key alone, so (a) with no Last.fm
  username it rendered "Connected as (connected)", and (b) when only
  the keyring session survived but the api_key/secret were missing
  it claimed "Connected" while scrobbling was actually inert.
  Connection state is now a usable triple (api_key + shared_secret +
  session_key): "Connected[ as <user>]" only when all three are
  present, an explicit "re-enter the API key + secret, then Connect"
  for a leftover/desynced session, else "Not connected". New pure
  `lastfm_connection_state()` helper, +13 tests.

## [0.4.0] - 2026-05-19

Adds a one-command full uninstall — Refrain can now wipe every file
and credential it created on any distro / install method — plus the
pipx self-update fix and the refreshed tray docs.

### Added

- **Full uninstall.** `refrain --uninstall` (and a *Settings →
  Advanced → Uninstall Refrain…* button) deletes **all** Refrain
  data — config, logs, cover cache, the scrobble queue, the
  autostart entry, the menu `.desktop` + icon — **and** purges the
  Last.fm credentials from the OS keyring, then prints the exact
  one-liner to remove the program itself for the detected install
  type (pip / pipx / AUR / Flatpak / AppImage / system). Works
  headless (one-shot, runs before the GUI/lock), idempotent,
  failure-tolerant, and confirms before deleting (`-y` to skip).
  This is the GDPR "right to erasure" made one command.

### Fixed

- **pipx self-update no longer fails with "No module named pip".**
  A pipx-installed Refrain lives in its own venv (so it looked like a
  plain pip install) but pipx venvs ship without pip, so the update
  ran `python -m pip install -U` and died. `detect_install_type()`
  now recognises pipx (the `/pipx/venvs/` path) and the updater runs
  `pipx upgrade refrain` instead, with an "already at latest"
  no-op guard and a clear hint when `pipx` isn't on PATH.
- **README tray-menu section updated** to current reality: the
  unicode-glyph prefixes were dropped in v0.2.7 (theme icons now),
  the Discord-connection row was missing, and middle-click
  play/pause + the tooltip-vs-menu behaviour weren't documented.

## [0.3.0] - 2026-05-19

Last.fm scrobbling (opt-in, alongside the Discord status), with
credentials kept in the OS keyring instead of plaintext, a
crash-safe offline scrobble queue, the source-priority fix, the
cover-replace notifications, a comment-preserving config writer, and
a Settings reshuffle (Last.fm on its own tab, per-source Discord IDs
behind an opt-in toggle). Folds in the accumulated v0.2.8 fixes
(never separately tagged). A full `PRIVACY.md` documents every data
flow.

### Added

- **Last.fm scrobbling** — opt-in, *alongside* the Discord Rich
  Presence (never a replacement), off by default. Register your own
  free Last.fm API account (same bring-your-own-credentials model as
  the Discord Application ID), enter the key + shared secret in
  *Settings → General → Last.fm scrobbling*, and **Connect** via the
  in-app browser auth flow. A track is scrobbled at Last.fm's standard
  threshold (half the track or four minutes, whichever first; > 30 s
  only), with pause/seek-aware play-time accounting. Optional
  `track.updateNowPlaying`. No new dependency — the signed API surface
  is hand-rolled on `urllib` + `hashlib`. Walkthrough:
  [`docs/lastfm.md`](docs/lastfm.md).
- **Crash-safe persistent scrobble queue**
  (`$XDG_STATE_HOME/refrain/scrobble_queue.jsonl`). A qualifying track
  is queued the instant it earns it, so being offline, a Last.fm
  outage, or quitting Refrain mid-song never loses a scrobble — it's
  submitted (≤ 50-item batches) on the next opportunity. SHA-256
  dedup, 1000-entry cap, atomic writes, corrupt-line tolerant. All
  Last.fm network runs on a worker executor so the poll tick never
  blocks; Privacy `Off` silences scrobbling too.
- **Cover-art replacement notifications.** When iTunes is slow and the
  ~2 s cover-retry window times out, Refrain now fires the
  brand-fallback notification immediately, then re-issues it with
  `notify-send --replace-id` once the cover finishes downloading — the
  album art swaps into the *same* bubble instead of never appearing
  (or a second popup).

### Changed

- **Per-source Discord Client IDs are now opt-in.** The General tab
  showed three Client ID fields; most users need one. The two
  per-source overrides (Apple Music / Bluetooth) are hidden behind a
  *"Use a separate Discord application per source (advanced)"* toggle
  (off by default, auto-enabled when an override is already
  configured so existing setups are untouched).
- **Source priority now prefers the actively-playing source.** A
  stale *paused* Apple Music browser tab no longer masks music
  actively playing over Bluetooth headphones (idle detection is
  PLAYING-only, so the paused tab never cleared either). MPRIS keeps
  the tie-break when neither is playing.
- **Config saves preserve comments and unknown keys.** `Config.save()`
  now rewrites only the `key = value` lines Refrain owns; hand-added
  comments, ordering, and keys written by a newer Refrain survive the
  daily silent update-check that stamps `last_check_ts`.
- **More UI strings localised** — the Updates "last checked"
  timestamp now formats in the active locale (`QLocale`) instead of a
  hard-coded ISO string; the Bluetooth picker labels and the
  live-log "ALL" sentinel are now translatable.

### Fixed

- `welcome_dialog.py` relied on `urllib.error` transitively via
  `urllib.request`; an `except urllib.error.URLError` could have
  raised `AttributeError` during handler matching. Imported
  explicitly; dropped the unused `urllib.parse` import.
- ROADMAP section ordering corrected — forward-looking sections no
  longer sit above shipped releases.
- Settings dialog no longer crushes/overlaps form rows: the Last.fm
  controls moved to their own tab and every tab page is wrapped in a
  scroll area; the default window size fits the tallest tab with no
  visible scrollbar in English and German.

### Security

- **Last.fm credentials are never written to `config.toml`.** The
  shared secret and session token are stored in the OS keyring
  (freedesktop Secret Service — KWallet / GNOME Keyring), encrypted
  at rest, hand-rolled on `dbus-python` (no new dependency). When no
  keyring is reachable they fall back to a `0600`, owner-only file
  separate from the config. `config.toml` itself is now written
  `0600`, and a legacy plaintext secret left by an earlier build is
  auto-migrated into the keyring and scrubbed from disk on the next
  save. Secrets are never logged and only ever leave the machine to
  Last.fm over HTTPS (which is scrobbling itself).

## [0.2.7] - 2026-05-07

Tray-menu polish + Discord-RPC reliability fixes. Every tray action
now carries an icon, song-info rows render in normal menu text
colour instead of greyed-out indented rows, middle-click on the
tray toggles play/pause, and Discord handshake errors no longer
spam the log with unexpected-exception tracebacks.

### Added

- **Middle-click on the tray icon toggles play/pause.** Clicks the
  PlayPause command on whichever MPRIS source Refrain is currently
  attached to — same path as the tray-menu Play/Pause item, but
  reachable without opening the menu. Plain left-click still opens
  Settings; right-click still shows the menu.
- **Tray menu actions now all carry icons.** Once any QMenu item
  has an icon, the menu reserves the icon column for *all* items —
  so adding the red ✕ to Quit Refrain made every previously
  text-only action read as misaligned with blank icon space. Action
  items now use freedesktop theme icons (`configure`,
  `view-list-text`, `view-refresh`, `media-skip-backward`,
  `media-playback-start`, `media-playback-pause`,
  `media-skip-forward`) which match the user's Plasma / GNOME /
  Breeze icon set. Update + Quit keep their bundled coloured-accent
  SVGs. Source strings for the playback / restart actions dropped
  their unicode-glyph prefixes (`⏮ ⏵ ⏸ ⏭ ⟳`) so the new icons
  don't read as duplicates; all 9 .ts files updated to match. The
  Quit ✕ glyph was redrawn to fill its 16×16 viewBox edge-to-edge
  so it visually matches the theme icons' pixel weight.
- **Song-info rows in the tray menu now render with proper icons
  and full-strength text colour.** Title / Artist / Progress /
  Discord-status were `setEnabled(False)` so KDE's DBusMenu
  rendered them muted-grey + indented + iconless next to the white
  action labels below. They're now enabled (a stray click opens
  Settings — their natural "tell me more" target) and carry
  `view-media-track`, `view-media-artist`, `chronometer`, and
  `network-connect` / `network-disconnect` icons. The `♪` prefix
  on the title and the `●/○` prefix on the Discord-status row are
  gone — the icons replace them.

### Fixed

- **Settings → Updates "Latest release notes" QTextBrowser was
  parent-less.** `_build_updates_tab` called
  `notes_group.setLayout(QVBoxLayout())` on a QGroupBox that
  already had a QFormLayout installed by `_new_group`. Qt refuses
  to install a second layout (logs "QLayout: Attempting to add
  QLayout to QGroupBox which already has a layout") so the new
  VBoxLayout was discarded and the QTextBrowser ended up as a
  free-floating top-level widget kept alive only by the Python
  reference. In production it still painted because the parent
  page laid it out somewhere reasonable, but it was outside the
  widget tree (`findChildren(QTextBrowser)` returned 0). The view
  is now added via the existing form layout's `addRow`.
- **Discord handshake errors logged as ERROR-level unexpected
  exceptions with a full traceback every retry.** When Discord
  responded to a `pypresence.Presence.connect()` with an error
  message (e.g. "User logged out" — DiscordError code 1000, or
  "Invalid Client ID"), the bare `except Exception:` clause in
  `_ensure_connected` swallowed it as a programmer bug and emitted
  a noisy traceback every backoff cycle. `pypresence.exceptions.
  DiscordError` is now caught explicitly and logged at INFO; the
  back-off jumps straight to the 15 s ceiling so Refrain doesn't
  retry tightly while the user is signing back into Discord or
  fixing a typo'd client_id.
- **First Discord push after a forced reconnect could be deduped
  out of existence.** The presence-update dedupe cache lived on
  the orchestrator across `Presence` instance replacements; after
  a reconnect with byte-identical payload data, the new pipe
  carried no state on Discord's side but our cache still claimed
  "we already pushed this", so the user saw "no activity" until
  metadata changed. `_last_payload` is now reset to None in the
  successful-connect path of `_ensure_connected`.
- **Empty artist row in tray menu when nothing was playing.** The
  artist QAction stayed visible with empty text whenever no track
  was active, rendering as a tall blank line right under
  "(nothing playing)". Now hidden until a real track populates it.
- **Settings → Updates "Latest release notes" pane stayed empty
  on every Refrain restart within the 24-hour update-check
  cooldown.** `maybe_check_on_startup` short-circuited *before*
  fetching anything when the cooldown was active, so
  `releaseInfoFetched` never fired and `set_latest_release` never
  populated the inline pane. The v0.2.6 workaround — re-fetching
  on Updates-tab activation with `manual=True` — additionally
  fired the "up to date" / "update available" popups on every tab
  visit, which was its own bug. Startup now always fetches the
  release info (silent, no popups) so the pane is populated
  immediately; the cooldown only gates whether that fetch *also*
  triggers the auto-popup. The on-tab-activation fetch is gone.

## [0.2.6] - 2026-05-07

Localization expansion plus a bundle of reliability fixes accumulated
since v0.2.5 across the config layer, restart path, cover cache, IPC
sandbox bridge, and update flow.

### Added

- **8 new UI languages.** Refrain ships full translations (127 / 127
  strings each) for Spanish (`es`), French (`fr`), Portuguese (`pt`),
  Italian (`it`), Russian (`ru`), Polish (`pl`), Japanese (`ja`), and
  Simplified Chinese (`zh_CN`) on top of the existing English source
  + German. The Settings → Advanced → Language dropdown lists each
  language under its native endonym ("Español", "Français",
  "Português", "Italiano", "Русский", "Polski", "日本語",
  "简体中文"). Picking a language restarts Refrain so the
  QTranslator picks up the new `.qm`. Together with English and
  German, this covers roughly 3 billion native speakers.

### Fixed

- **GitHub release bodies were one-line "Full Changelog: …"** — the
  release workflow used `generate_release_notes: true`, which is
  GitHub's auto-generated content (just a compare-link to the
  previous tag). The in-app inline release-notes pane and the
  popup dialog rendered that 79-character body verbatim. The
  workflow now extracts the matching `## [X.Y.Z]` section from
  CHANGELOG.md via awk and feeds it as the release `body_path`.
  Existing v0.1.0 – v0.2.5 release bodies were backfilled out-of-
  band via `gh release edit --notes-file …` against the same
  extraction.
- **Release-notes pane stayed empty after every Refrain restart** —
  the orchestrator's 24-hour startup cooldown blocks
  `maybe_check_on_startup` whenever `last_check_ts` is recent, and
  a fresh process has no cached `_latest`. `SettingsWindow` now
  emits `updatesTabRequested` when the user activates the Updates
  tab; app.py wires that to a slot that triggers
  `updater.check_now(manual=True)` only when no cached release is
  available this session. First visit fetches in the background;
  subsequent visits use the cache.
- **`os.execvp` failure during Restart had no fallback** — if
  `sys.argv[0]` wasn't a runnable script (typical of
  `python -m refrain` source-checkout invocation, where argv[0] is
  `__main__.py`), execvp raised an unhandled OSError. Detect
  unrunnable paths up front and fall back to
  `<sys.executable> -m refrain`, which always works because
  Refrain is currently importable. The fallback is also retried
  from the actual OSError handler if the first execvp fails for
  any other reason.
- **`Config.save` leaked .tmp files on write failure** — a disk-
  full / read-only / permission-denied error during the atomic
  write left a stale `*.tmp` sibling next to the real config
  forever. Now wrapped in a `try/finally` that unlinks the partial
  file before re-raising.
- **`Config._format_value` didn't escape newline / tab / CR** —
  any string value with those characters (extremely rare in our
  schema, but possible via a hand-edited config or a future
  field) would produce broken TOML that tomllib rejects on next
  load, tripping the "config unreadable, using defaults" fallback
  and silently losing every setting. Added `\n` / `\r` / `\t`
  escapes alongside the existing `\\` / `\"`.
- **CHANGELOG link `[0.2.1]` was a 404** — pointed at a non-
  existent `v0.2.1` tag (the v0.2.1 commit was made but never
  tagged or published; its content rolled into v0.2.2). Replaced
  with a commit-hash link to `6b339ba`. ROADMAP gained a matching
  `(rolled into v0.2.2; never separately tagged)` suffix.
- **Settings → Apply with a non-writable config directory crashed
  silently.** `Config.save` raised OSError (read-only home, disk
  full, permissions). PySide6's signal-slot machinery logged
  "uncaught exception in slot" and Apply visibly did nothing.
  Now wrapped in try/except: the user gets a `QMessageBox.critical`
  naming the path + the OS error, and the in-memory daemon state
  still updates so the rest of the session works.
- **`autostart.enable` / `disable` raised on filesystem failure**
  with no user feedback. Now they return a bool and log a warning
  on failure; Settings → Apply continues instead of crashing.
- **Update dialog `_on_update_clicked` could TypeError on a
  re-entered click** — `close_btn.clicked.disconnect()` raises if
  the signal has no connections (unusual but possible during
  fast double-clicks while runner setup is in flight). Wrapped
  in `contextlib.suppress(TypeError)` like the matching
  `_on_runner_finished` path.
- **Refrain crashed at startup when no D-Bus session bus was
  available** — `single_instance.acquire()` propagated
  `dbus.DBusException` past `app.py`'s `except AlreadyRunning`,
  giving the user an unhandled exception traceback instead of a
  message box. New `SessionBusUnavailable` exception type
  surfaces the actual reason ("D-Bus session bus unavailable")
  with hints about `dbus-daemon` / `DBUS_SESSION_BUS_ADDRESS`.
- **`setup_logging(level)` and `_apply_log_level` crashed on
  non-string `log_level`** — a hand-edited config with
  `log_level = false` (boolean) or `log_level = 5` (int) would
  AttributeError on `.upper()`. Now coerced to str defensively.
- **`Config._construct` accepted wrongly-typed values silently** —
  `cover_cache_size = "200"` (string) would survive the dataclass
  __init__ but then crash in `_prune_cover_cache` with TypeError on
  `len(files) - "200"`. The new `_coerce_value()` helper coerces
  primitives where it makes sense (int from numeric string,
  bool from "true"/"false") and drops + warns when it doesn't
  (e.g. `log_level = false` → use the field default). 1 new test
  in test_config.py.
- **Cover-art cache writes leaked .tmp files on disk failure** —
  `cover_art._write_cache` and `download_cover_image` called
  `tmp.write_bytes()` / `os.replace()` without exception
  handling. A read-only `~/.cache/refrain/covers/` left a stale
  `*.tmp` next to the real file forever. Both now wrap in
  try/except, clean up the partial tmp, and log debug.
- **`_bridge_sandboxed_ipc_socket` could raise on locked-down
  sandbox dirs** — a permission-denied `iterdir()` of one of the
  Snap/Flatpak candidate paths used to propagate up through
  `DiscordRPC._ensure_connected` → daemon `_tick`'s except, killing
  the connect attempt every poll. Now wrapped: failures log debug
  and the connect proceeds without sandbox-bridging.
- **iTunes search shape-check.** A malformed response (string
  error, list-not-dict, missing fields) used to AttributeError
  on `data.get("results", [])` or `first.get(...)`. Now both
  layers check `isinstance(...)` first and treat unexpected
  shapes as "no result" — caller falls back to the bundled
  brand icon.
- **`_prune_cover_cache` could crash daemon startup** on a
  permission-denied or corrupt cache dir. Now wraps the
  enumerate/sort in try/except, logs debug, returns 0 — the
  daemon starts normally and lives without prune until next
  session. Plus defensive int() coercion of `max_entries`.

### Tests

- 3 new in `tests/test_config.py` covering newline-escape
  round-trip and the .tmp cleanup-on-failure path.

## [0.2.5] - 2026-05-07

A same-day patch on top of v0.2.4 driven by user feedback that the
AUR / Flatpak update path was effectively unusable from the GUI — the
dialog only displayed the package-manager command in a popup and
expected the user to copy + paste it into a terminal themselves.

### Changed

- **AUR + Flatpak updates now spawn a terminal automatically** with
  the package-manager command pre-typed. The user confirms any sudo
  prompt in the terminal, the package manager retains state, and
  Refrain just needs a restart afterwards. The
  "Refrain never modifies system files directly" guarantee is
  preserved — we only spawn the user's own AUR helper / `flatpak`,
  and only inside a terminal the user can read / cancel.
  - `_run_in_terminal()` walks a probe list (konsole, gnome-terminal,
    xfce4-terminal, kitty, alacritty, foot, xterm, wezterm) and
    spawns the first hit. Falls back to the previous "show command
    in a popup" behaviour when no terminal is on PATH.
  - `_aur_helper()` picks `yay` → `paru` → `trizen` → `pikaur` in
    that order; falls back to `sudo pacman -Syu refrain` when no
    helper is installed.
  - Update dialog button label flips from "Show update command" to
    "Run update in terminal" when the install is AUR or Flatpak.

### Tests

- 4 new tests in `tests/test_updater.py` covering the fallback
  message-box path, terminal-spawn for both AUR + Flatpak, and the
  `_aur_helper` pacman fallback when no helper is installed.

## [0.2.4] - 2026-05-07

A polish + reliability release built on the v0.2.3 distro-portability
work. The headline items are time-display consistency across all
three surfaces (tray / Discord / Plasma panel), Snap/Flatpak Discord
support out of the box, a full inline changelog in Settings, and
~20 % more test coverage to lock the new behaviour in. No breaking
changes — same config schema, same Python floor, same UI layout.

### Added

- **Inline release notes in Settings → Updates tab.** The tab
  previously only had an auto-check toggle, last-checked label and a
  "Check now" button — the actual release notes only showed up in
  the popup when an update was available. The tab now carries a
  QTextBrowser that renders the same Markdown the popup uses, plus
  "Current version" and "Latest known" labels. `UpdateOrchestrator`
  gained a `releaseInfoFetched(release | None)` signal that fires
  after every check (auto or manual, success or failure) so the tab
  refreshes its contents regardless of the result.
- **`docs/bluetooth.md`** — first-time-setup walkthrough covering
  bluez install per distro, pairing recipe, AVRCP verification,
  per-source Discord profile setup, and a Troubleshooting section
  for the common breakage modes (no AVRCP exposed, missing
  control, multiple paired devices, empty dropdown).
- **FAQ entries** for "Refrain isn't picking up my browser"
  (covers the `playerctl` diagnostic, the Snap-confined-browser
  workaround, and the Firefox `about:config` toggle), and
  "How do I add a browser that isn't in the list".

### Changed

- **Tray progress + published MPRIS metadata + Discord activity
  payload all use the iTunes-corrected duration.** v0.2.3 already
  fixed Discord; the tray's "0:42 / 7:21 (-6:39)" ticker and the
  `mpris:length` we publish to Plasma's panel were still using the
  raw `mpris:length` and showed inconsistent numbers when MPRIS
  briefly lied about a song's duration. Hoisted
  `pick_effective_duration_ms` into `_dispatch` so all three
  surfaces see the same value every tick. Tray position is also
  now clamped to duration so a "2:30 / 0:14 (-0:00)" display can't
  happen during a brief MPRIS preview-clip glitch on a longer song.
- **`os.chmod(tmp, 0o755)` on AppImage update replaced by mode
  preservation** — read the running AppImage's mode and mirror it,
  with `0o700` as fallback. CodeQL's `py/overly-permissive-file`
  warning is gone, and an AppImage that the user installed at
  `0o700` stays `0o700` across upgrades.
- **DiscordRPC dedupes identical consecutive payloads** instead of
  hammering the IPC channel on every poll. The daemon ticks every
  500 ms but Discord rate-limits presence updates to 5 per 20 s, so
  ~75 % of those ticks were silently being dropped on the Discord
  side anyway. Now the second-and-on identical payload is a no-op
  on our side too.
- **Cover-wait defer back to 3 polls (~1.5 s)**. v0.2.2 lowered it
  to 1 poll to feel more "live", but that meant Discord briefly
  rendered the `refrain` brand fallback as the *large* image while
  iTunes search returned, then flipped to the cover — visible
  flicker on every track change. With 3 polls Discord typically
  transitions straight from "no activity" to the cover with no
  flash. Bounded: songs that have no iTunes match still update
  after 1.5 s with the brand fallback.
- **Tray menu's "Update available" line now carries a coloured
  icon** (Breeze accent blue, `assets/icons/menu-update.svg`)
  instead of just a unicode `⬆` arrow in the same white as every
  other line. Visually distinguishes the update notification from
  Settings / Live log / Restart in the menu's icon column.
- **Browser hint defaults expanded** with Floorp, Waterfox, Mullvad
  Browser, Tor Browser and ungoogled-chromium. Existing configs
  keep their saved list (no auto-migration); the new entries appear
  unticked in Settings → Sources until the user toggles them.
- **~20 English-only UI strings wrapped in `tr()`** —
  `update_dialog.py` (status labels, button labels, header HTML),
  `log_window.py` (toolbar Level/Auto-scroll/Copy/Clear/Close), and
  `app.py` module-level QMessageBox calls (now via
  `QCoreApplication.translate`). Re-ran `lupdate6` + `lrelease6`
  against `refrain_de.ts`: 127/127 finished German translations.
- **`docs/architecture.md` refreshed** to v0.2.x reality — the
  diagram showed a "1 Hz tick" (default has been 500 ms since
  v0.2.2), the worker-thread block was missing `MPRISServer`, the
  GLib thread for dbus-python signal dispatch was undocumented, and
  the "does not export any custom interfaces" line was wrong since
  the v0.2.2 MPRIS-server publication. Plus a new section on
  Discord IPC sandbox bridging (Snap/Flatpak).

### Fixed

- **Tray tooltip cleared on track change.** After a paused-to-paused
  track switch, the tooltip briefly showed "Song B • 1:30 / 2:11"
  using Song A's elapsed counter while the new track waited for its
  first `progressTick`. `set_track` now drops the stale progress
  line when the title text actually changed.
- **`compute_idle_state` honours the iTunes-corrected duration.**
  Previously the deadline keyed off `track.duration_ms` so a
  7:21-playlist-total-on-a-2:11-song lie made dangling-tab cleanup
  fire 5 minutes too late. New optional `effective_duration_ms`
  parameter; the daemon passes the same value the RPC payload
  uses.
- **Snap and Flatpak Discord builds reachable out of the box.**
  Their IPC socket lives inside the sandbox tree
  (`$XDG_RUNTIME_DIR/app/com.discordapp.Discord/`,
  `~/.var/app/com.discordapp.Discord/config/discord/`,
  `~/snap/discord/current/.config/discord/`), so pypresence's stock
  discovery never finds it. `_bridge_sandboxed_ipc_socket` symlinks
  the first sandbox socket it finds into `$XDG_RUNTIME_DIR` before
  each connect attempt, and sweeps stale symlinks left behind when
  the sandbox path's target is removed (Snap uninstall, Flatpak
  remove, host reboot).
- **Config drops unknown TOML keys instead of nuking the whole
  file.** A single typo or a key written by a *newer* Refrain that
  the user has since downgraded from used to make
  `Config.from_dict` raise `TypeError`, caught by the surrounding
  `except` and falling back to defaults for *every* setting.
  `_construct()` now filters the payload through dataclass fields
  before `**`-splatting; the offending keys get a single WARNING in
  the log naming the section, the rest of the section survives.
- **Stale comments + doc references cleaned up.** Four "1 Hz" call-
  outs in `mpris.py` / `daemon.py` (default has been 500 ms since
  v0.2.2), plus one reference to the AppImage runtime that no
  longer matches the AppRun layout.

### Tests

- **+13 unit tests** covering the new helpers — `DiscordRPC` payload
  dedup (4), `_bridge_sandboxed_ipc_socket` (4), `compute_idle_state`
  with `effective_duration_ms` (2), `cleanup_orphan_downloads` (3).
  Total: 113 → 125, all green, ruff + bandit + pip-audit clean,
  Dependabot 0 outstanding alerts.

## [0.2.3] - 2026-05-07

A reliability + portability pass driven by hands-on testing across
Ubuntu 25.04, CentOS Stream 10, and the existing CachyOS daily driver.
No breaking changes — same config, same UI, same Python floor; the
release just makes Refrain behave correctly on more distros and tightens
a handful of long-standing rough edges.

### Added

- **Sandboxed Discord IPC bridge** — Snap and Flatpak Discord builds
  publish their `discord-ipc-N` socket inside the sandbox tree instead
  of `$XDG_RUNTIME_DIR`, so pypresence's stock discovery never finds it.
  `_bridge_sandboxed_ipc_socket` probes the three known sandbox paths
  (Flatpak instance dir, Flatpak config-dir layout, Snap path) and
  symlinks the first hit into `$XDG_RUNTIME_DIR` before each connect
  attempt. The welcome-dialog probe walks the same paths so first-run
  diagnostics turn green on those installs.
- **Cancel button in the update dialog** — `_apply_appimage` now
  reads in 64 KiB chunks and polls a cancellation callback between
  blocks. The dialog repurposes its "Later" button as "Cancel" while a
  download is running, treats window-close as cancel, and removes the
  partial `.AppImage.new` on abort. `UpdateResult.cancelled` lets the
  dialog suppress the failure popup for user-initiated aborts.
- **Orphan-download self-heal** — `cleanup_orphan_downloads` runs once
  at startup so a `*.AppImage.new` left behind by a SIGKILL or power
  loss mid-download doesn't sit next to the binary forever.
- **Browser hints expanded** — Floorp, Waterfox, Mullvad Browser, Tor
  Browser, and ungoogled-chromium are now in `DEFAULT_BROWSER_HINTS`
  and surface as Settings checkboxes. Existing configs keep their
  saved list (no auto-migration); the new entries appear unticked
  until the user toggles them.
- **iTunes-catalog duration as MPRIS override** — when MPRIS reports
  an obviously-wrong `mpris:length` (Apple Music's preview-clip 14 s,
  the playlist-total instead of the track length, or a stale value
  carried over from the previous track), `pick_effective_duration_ms`
  prefers the iTunes value if the two disagree by more than 15 % or
  if MPRIS sits in the preview-clip band on a song iTunes considers
  full-length. 8 new unit tests in `test_timing.py`. Discord no
  longer briefly flips a 2:11 song's total to 0:14 / 7:21 mid-track.
- **`docs/test-matrix.md`** — eight Tier-1 distros that together
  cover ≈ 95 % of the realistic user base, plus Tier-2 spot-checks,
  Tier-3 desktop / compositor combinations, and a six-step smoke
  check ("tray + theme parity", "settings round-trip", "MPRIS to
  Discord", "Bluetooth", "update-dialog cleanup", "restart cycle")
  per row.

### Changed

- **Qt style plugin path augmentation also walks Debian / Ubuntu and
  Fedora / RHEL / openSUSE layouts** — the v0.2.2 fix only checked
  `/usr/lib/qt6/plugins` (Arch). pip / pipx installs on those distros
  now also pick up the system Breeze plugin instead of falling back
  to Fusion. Detection picks the first existing path among
  `/usr/lib/<arch-triple>/qt6/plugins`, `/usr/lib64/qt6/plugins`,
  `/usr/lib/qt6/plugins`.
- **"No system tray" error** rewritten to cover GNOME, MATE, XFCE,
  Hyprland / Sway / i3 / river, plus a "should work, try logging
  out" hint for Plasma / Cinnamon / LXQt / Budgie. Previously the
  fix advice was GNOME-AppIndicator-only, leaving everyone else to
  guess.
- **`refrain --install-desktop`** rewrites the installed
  `Exec=` line to point at the actual launcher path of the running
  install. Previously the bundled `Exec=refrain` only worked when
  `refrain` was on `$PATH` (distro packages, pipx); AppImage and
  source-checkout users got a broken menu entry. Resolution order
  matches the autostart logic — extracted into the new
  `autostart.resolve_exec_line(extra_args)` helper.
- **MPRIS source duration handling decouples drift-resync from the
  payload's preview-clip flag** — the drift-skip still keys off the
  raw MPRIS-reported duration (because the position-field looping is
  a property of MPRIS' preview-clip mode), but the Discord activity
  payload's start/end fields key off the *effective* duration so a
  brief MPRIS preview-clip glitch on a full-length song doesn't kill
  the progress bar.
- **PyGObject "not installed" warning fires once per startup**
  instead of twice (eager init from `app.py` plus lazy fallback in
  `MPRISServer.start` both used to log). The install hint also lists
  the Fedora / RHEL / openSUSE package name (`python3-gobject`)
  alongside the Arch and Debian ones.

### Fixed

- **Settings / Log / Update windows now carry the Refrain icon
  explicitly** — on GNOME Wayland the title-based heuristic was
  matching "Settings" against `org.gnome.Settings` and rendering the
  gnome-control-center gear icon in the dock. The WelcomeDialog
  already set its own icon; the other three top-level windows did
  not.
- **Bluetooth fast-fail when `org.bluez` is not present** — every
  poll cycle on a VM / minimal install previously triggered a
  `service_start_timeout=25000ms` D-Bus activation timeout, blocking
  the worker thread for the full 25 s. `NameHasOwner` returns
  instantly without triggering activation; the three entry points
  (`read`, `_call_method`, `list_paired_devices`) now short-circuit
  when the owner check returns False.
- **Logging gaps closed in six places** — `setup_logging` runs
  before `Config.load` so the "created default config" /
  "config unreadable" messages reach the file log; toggling the log
  level in Settings now applies to the running root logger via
  `_apply_log_level` on `settings.applied`; the "no system tray"
  early-exit gets a `log.error()`; `os.execvp`-based restarts call
  `logging.shutdown()` first so the file handler's last buffered
  line isn't lost; `Config.load` exception path adds `exc_info=True`;
  `setup_logging` keeps going when the XDG state dir or log
  file can't be opened (console handler always attaches first).
- **Catch-all exception branches in `DiscordRPC._ensure_connected`,
  `MPRISSource._call_method_on`, and `BluetoothSource._call_method`**
  now use `log.exception()` so the traceback lands in `refrain.log`
  for unexpected errors. Previously they only logged `str(exc)`,
  losing the stack exactly when it would matter most.
- **Qt-internal log records routed through `refrain.qt`** instead
  of the bare `qt` logger, so they parent under the project
  namespace and show up alongside everything else when the user
  filters by name.

## [0.2.2] - 2026-05-06

Two roadmap features pulled forward from v0.3 plus a substantial batch
of reliability + UX work driven by live-testing the v0.2.1 build.

### Added

- **Multiple Discord profiles** — per-source `client_id_mpris` and
  `client_id_bluetooth` fields in `Config.discord` plus matching UI in
  Settings → General → Discord. Empty falls back to the default
  Client ID. The daemon reconnects RPC under the source-specific ID
  the moment the active source flips, so each source can render with
  its own application name + uploaded artwork in the user's profile.
- **MPRIS-server mode** — Refrain registers itself as
  `org.mpris.MediaPlayer2.refrain` on the session bus so KDE Plasma's
  panel media-controls applet (and KDE Connect, GNOME Shell, Mako
  notifications, …) drive the same Play/Pause/Next/Previous as the
  tray, and render the same track Discord renders. Implemented with
  `dbus-python` + a daemon GLib main loop running in its own thread
  so it doesn't compete with Qt's event loop. Falls back
  when PyGObject isn't installed.
- **iTunes track duration in the cover-fetcher cache** —
  `trackTimeMillis` from the iTunes Search API rides along with
  `cover_url` / `song_url` in the on-disk cache and exposed via
  `CoverFetcher.get_duration_ms()`. Used as a defensive fallback when
  MPRIS reports an obviously-wrong preview-clip length.
- **Per-player MPRIS timeout blacklist** — if a property `Get` times
  out we banish that bus name for 5 s so a hung player (typically
  plasma-browser-integration on a frozen Apple Music tab) can't keep
  eating the daemon's poll cycle one tick at a time.

### Changed

- **Welcome wizard** redesigned: 56×56 icon-badge + title + subtitle
  header, intro line about tray-driven controls, dedicated diagnostics
  card with two clearly-labelled rows (Discord / iTunes), Discord
  Application ID block with helper text + readable italic styling
  (the previous `palette(mid)` tone went invisible on Plasma Breeze
  dark themes), Skip ghost-style on the left + Apply primary on the
  right.
- **Welcome wizard now opens Settings on confirmation** instead of
  silently dropping into the tray, and reloads the Settings form so
  the just-saved Discord Client ID appears in the input field.
- **`compute_rpc_start_ts` accepts `is_preview_clip=True`** to skip
  the drift-resync path on tracks whose MPRIS Position field loops
  0→8s instead of advancing monotonically. Discord's elapsed counter
  no longer resets every ~8 s on preview-mode playback.
- **Reset-all-settings preserves every Discord Client ID** (default +
  per-source mpris + per-source bluetooth) and the dialog text now
  states this explicitly. Reset-dialog button labels are localised
  (`Reset` / `Zurücksetzen` / `Cancel` / `Abbrechen`) instead of the
  generic Yes / No.
- **Default `notify_delay_ms` lowered from 600 ms to 0 ms** — cover
  cache hits fire instantly, cache misses still get the existing
  retry loop up to 2 s for the iTunes download.
- **Default `poll_interval_ms` lowered from 1 s to 500 ms** — track
  changes, position updates, and tray controls feel noticeably more
  responsive without measurable CPU impact.
- **Idle detection skips preview-clip-length tracks** (duration <
  30 s) — Apple Music keeps reporting the same metadata while a
  preview replays, and clearing Discord under those conditions hid
  the activity mid-listen.
- **Idle-detection log fires once per dangling-track instance**
  instead of every poll tick.

### Fixed

- **Discord RPC connect now happens within ~1 s of the first track
  detection** (was: up to 51 s). Root cause: dbus-python's default
  25 s reply timeout combined with plasma-browser-integration
  introspection hangs blocked the daemon's poll. Fix: pass
  `introspect=False` on every `bus.get_object` and `timeout=0.5` on
  every property `Get` and method dispatch.
- **Discord RPC reconnects eagerly when the user changes their
  Application ID** (welcome wizard or Settings → General). Previously
  the new pipe wasn't established until the next *playing-state*
  poll, so paused users sat there waiting forever.
- **Skip / Previous reach Apple Music reliably**: dispatch tries
  the browser-native MPRIS player (chromium / firefox) first, then
  falls back to plasma-browser-integration. Plasma's wrapper claims
  `CanGoNext=True` on Apple Music but its Next routes through a
  flaky mediaSession path; the browser-native player reaches the
  same handler via a more reliable path.
- **Per-property `_safe_get` inside MPRIS read** — chromium MPRIS
  rejecting one optional property (notably `DesktopEntry`, with a
  generic `Error.Failed`) no longer drops the whole player from our
  candidate list, which previously hid the chromium player entirely
  from the skip-fallback chain.
- **All apple-music candidates** beyond the metadata winner join the
  control-fallback list, so the chromium player is reachable for
  skip dispatches even when plasma wins the metadata pick.
- **Notification fires immediately on cover-cache hits** (50 ms vs.
  the previous unconditional 600-1500 ms `notify_delay_ms` wait).
- **Discord progress bar dropped entirely on preview-clip mode**
  (MPRIS duration < 30 s) — no `start`, no `end` in the activity
  payload — so the elapsed timer doesn't loop nonsensically with
  the 8-second preview.
- **`update_config` invocation from the welcome wizard** now goes
  through `settings.applied.emit(config)` (already QueuedConnection-
  wired to the worker thread) instead of `QMetaObject.invokeMethod
  (… Q_ARG(object, …))`, which PySide6 rejects with "Unable to find
  a QMetaType for 'object'" — that exception was silently breaking
  the post-wizard handshake on first-run.
- **Welcome wizard X / Esc** marks `first_run_complete=True` (via
  `reject()` override) so the wizard doesn't re-appear on the next
  launch when the user dismisses without confirming.
- **Welcome wizard Apply with empty ID** asks for confirmation
  before silently saving "no Discord".
- **Refrain's own published MPRIS bus name skipped** during the
  source read loop — reading our own publish path back was
  circular and added noticeable latency.
- **`_control` exception handling** — a TypeError in
  `getattr(src, action)()` no longer kills the entire dispatch
  before the follow-up polls fire.
- **Reset preserves per-source Discord IDs** (`client_id_mpris` /
  `client_id_bluetooth`), not just the default `client_id`.
- **dbus.proxies / dbus.connection log spam silenced** — their
  Introspect-error tracebacks against unrelated MPRIS players
  drowned the live log in noise that has nothing to do with
  refrain.

### Removed

- **Dead `_diag_label` shim** in `WelcomeDialog` that was only there
  for a backwards-compat path no longer in use.

## [0.2.1] - 2026-05-06

> **Note:** v0.2.1 was never tagged or published as a separate
> release. The changes documented below were rolled into the
> subsequent v0.2.2 release. Kept here for changelog continuity —
> see [v0.2.2](#022---2026-05-06) for the actually-shipped delta.

Polish release built around the v0.2.0 surface. The Settings window got
a UI overhaul, two notification cover-art races are gone, and the
external code-review punch list landed in full (atomic config writes,
AppImage size validation, `.ts` source files no longer ship in the
wheel, dead D-Bus watcher module deleted).

### Added

- **Auto-restart on Discord client_id change** — Apply now triggers an
  in-process re-exec when the client_id field has changed, same
  pattern as the language switch. pypresence binds to the client_id
  at connect time, so a fresh process is the simplest way to re-init
  cleanly.
- **AppImage update size validation** — `_apply_appimage` now compares
  the downloaded file against the GitHub Releases manifest's
  `appimage_size` before replacing the live binary. A truncated
  download is rejected and the tmp file cleaned up instead of
  bricking the next launch.
- **MPRIS dispatch logging** — `Next` / `Previous` / `PlayPause` log
  which player actually received the call (INFO level). Diagnoses
  "Next pauses instead of skipping" type bugs where a fallback
  player handles the action wrong.
- **RPC track-change diagnostics** — log raw `pos`, `dur`, `start_ts`
  on every recompute so duration mismatches (browser MPRIS reporting
  preview-clip lengths, etc.) are visible in the live log.

### Changed

- **Settings window UI overhaul** — every tab uses a consistent
  `QGroupBox` + form-layout with left-aligned titles via stylesheet
  (overrides Plasma Breeze's centered default). Inputs are
  fixed-width: 220 px default, 360 px for the Discord group whose
  Client ID placeholder + privacy-mode labels need more room.
  `FieldsStayAtSizeHint` + per-widget `setFixedWidth` is the only
  combo that holds across both Fusion (offscreen tests) and Breeze
  (Plasma) — `AllNonFixedFieldsGrow` was ignoring fixed-width caps.
- **Discord RPC reconnect cap lowered to 15 s** — autostart launches
  refrain before Discord is ready; the previous 60 s ceiling meant
  the user could sit there for almost a minute after Discord
  finished loading before refrain noticed and connected.
- **Atomic config writes** — `Config.save` now writes to a `.tmp`
  sibling and `os.replace`s into place. A crash mid-write would
  otherwise leave an empty / half-written TOML and refrain
  silently falls back to defaults on parse error, losing every
  setting the user picked.
- **Discord client_id Apply re-init** — wired `restartRequested`
  emission so picking up a new client_id no longer requires a
  manual restart.

### Fixed

- **Notification cover flicker** — `notify-send -i` now carries the
  same image as the `--hint string:image-path:...` payload. KDE
  Plasma briefly rendered the `-i refrain` brand badge (~50–100 ms)
  while it loaded the image-path file from disk; using the same
  file for both makes the transition invisible.
- **Discord activity-card cover flicker** — defer the first RPC
  update for a new track until the iTunes-search cover URL is in
  cache, capped at 3 polls (~3 s). Without this, Discord briefly
  rendered the `refrain` brand fallback before the real cover
  paint, exactly the issue cover-fetcher was supposed to fix.
- **Group titles centered on Plasma Breeze** — explicit stylesheet
  overrides Breeze's default centered `QGroupBox::title`.

### Removed

- **Dead `dbus_watcher` module** — 155 lines of `MPRISWatcher` /
  `BluetoothWatcher` machinery that was never wired up after the
  signal-driven path was abandoned for v0.2.x. The companion
  `_refresh_watchers` and `_on_external_change` slots in
  `Daemon` went with it.
- **`.ts` translation sources from the wheel** — only the compiled
  `.qm` files ship now. Linguist sources stay in the source tree
  for translator PRs.

## [0.2.0] - 2026-05-06

First minor-version bump. Five planned v0.2 features land together
along with a clutch of UX fixes that surfaced during demo recording.

### Added

- **Theme-aware tray icons** — Refrain now reads
  `QStyleHints.colorScheme()` (Qt 6.5+) and switches between bright
  glyphs on dark trays and dark glyphs on light trays automatically,
  including live re-render when the system theme flips at runtime.
  Three new SVG variants under `assets/icons/tray-*-dark.svg`.
- **Idle detection** — when a track has been reported as PLAYING for
  longer than its own duration plus a grace window (default 30 s,
  config field `advanced.idle_grace_s`), Refrain treats the source as
  dangling (typical: closed browser tab whose MPRIS handle never
  released) and clears Discord + tray. Disabled by setting the grace
  to 0. 8 unit tests in `test_daemon_idle.py`.
- **D-Bus PropertiesChanged listeners** for MPRIS and BlueZ via
  `QDBusConnection`. Track switches, pauses, and seeks register
  instantly instead of within the next 1 Hz poll tick. Polling stays
  on as the fallback for source discovery. Lives in
  `refrain.sources.dbus_watcher`.
- **First-run wizard** — single-page welcome dialog that shows the
  tray-icon orientation, runs a live Discord IPC probe + a live
  iTunes Search probe (off the GUI thread) so the user knows whether
  both are reachable, and prompts for the Discord Application ID with
  a direct link to the Developer Portal. Triggers when
  `behavior.first_run_complete` is False AND no client_id is set;
  skipping is fine — Settings still works.
- **Localization infrastructure**, `i18n/refrain_<lang>.ts`. Source
  strings under tray, settings window, log window, update dialog,
  and welcome dialog wrapped in `tr()`. German fully translated
  (62/62 strings). Stub `.ts` files for French, Spanish, Italian,
  Portuguese, Dutch, Polish, Japanese, and Simplified Chinese — all
  ready for community translation PRs. Pre-compiled `.qm` files ship
  in the wheel; `make i18n` regenerates them.

### Changed

- **Discord RPC layout reworked** to one-piece-of-metadata-per-line:
  - line 1 (`details`) — track title
  - line 2 (`state`) — artist (was "artist • album")
  - line 3 (`large_text`) — album, with artist/title prefixes
    stripped so it never echoes line 2
- **Window titles** dropped their manual "Refrain — " prefixes —
  Qt's `applicationDisplayName` already auto-appends "Refrain", so
  the Settings header no longer reads "Refrain — Settings — Refrain".
- **Bandit suppression** for B606 (`os.execvp` in app.py — intended
  Restart implementation, no shell wanted).

### Fixed

- **Flatpak no longer fails with "No system tray available"** — the
  manifest now declares `--talk-name=org.kde.StatusNotifierWatcher`
  and the canonical AppMenu / AppIndicator names, so Qt's tray
  detection can reach KDE / GNOME's tray watcher from inside the
  sandbox.
- **`updater._detect_install_type` try/except/pass** replaced with
  `contextlib.suppress` (B110 cleanup, consistent with the v0.1.2
  sweep).

### Notes

- Flathub submission has been deferred indefinitely after a friction
  with maintainer review; the manifest stays under
  `packaging/flatpak/` for users who want to self-build, and a
  re-submission attempt is listed in the roadmap under "Maybe v0.3+".

## [0.1.5] - 2026-05-06

Three real bugs surfaced during the Flathub demo recording. All
fixed, all covered by new regression tests.

### Fixed

- **Skip Next / Previous now works on Apple Music in Chromium.**
  The browser exposes two MPRIS players: KDE's
  `plasma-browser-integration` (rich metadata, but `CanGoNext=False`
  / `CanGoPrevious=False`) and the browser's own MPRIS (capable of
  skip but with a tab-title-only `xesam:title` and no `xesam:url`).
  v0.1.4 picked the plasma player for both metadata AND control,
  which made skip silently no-op. v0.1.5 keeps plasma for metadata
  but tracks the control-capable browser MPRIS as a fallback target,
  so skip dispatches onto whichever player can actually do the
  action. 5 dedicated unit tests in `test_mpris_dispatch.py`.
- **Discord status now renders as "Listening to &lt;song&gt;"
  instead of "Playing Refrain".** v0.1.4 sent activity payloads
  without an `activity_type`, defaulting to `PLAYING`, which made
  the status look wrong for a music app — easy to mistake for
  "Discord status missing" entirely. Now defaults to
  `ActivityType.LISTENING`. 2 unit tests in
  `test_discord_listening.py`.
- **Tray-icon tooltip mirrors live progress.** The progress line
  in the tray menu visibly froze mid-song because KDE's DBusMenu
  doesn't propagate action-text changes while the menu is open.
  The tooltip DOES refresh in real time, so hovering the tray icon
  now gives users a working "0:42 / 3:45 (–3:03)" ticker. The menu
  line stays as a "near-current" indicator that's accurate at the
  moment the menu is opened.

## [0.1.4] - 2026-05-06

A same-day follow-up to v0.1.3 that fixes the two issues v0.1.3 shipped
with (broken AppImage filename + broken icon bundling), plus the
distribution-side bookkeeping that v0.1.3 enabled but didn't complete.

### Fixed

- **AppImage filename** — v0.1.3 shipped as
  `Refrain-.version.-x86_64.AppImage` because appimage-builder rendered
  the `{version}` placeholder as the literal string `.version.`.
  Dropped the custom `file_name:` override; appimage-builder's default
  filename template uses `app_info.version` directly and resolves
  correctly.
- **AppImage icon bundling** — v0.1.3's release CI crashed on
  `IconBundler.Error: Unable to find any app icon named: refrain`
  because `files.include:` copies into AppDir but to a path the
  icon_bundler never inspects. The icon now ships at
  `AppDir/usr/share/icons/hicolor/scalable/apps/refrain.svg`, the
  canonical XDG icon-theme path.

### Added

- **AUR `refrain` and `refrain-git` published.** Both PKGBUILDs are
  live on aur.archlinux.org under maintainer `Rockykln`. The stable
  `refrain` package pins the v0.1.3 source tarball's SHA-256;
  `refrain-git` auto-bumps via `pkgver()`.
- **Flatpak manifest validated locally.** Builds + runs cleanly with
  `flatpak-builder` against KDE Platform 6.10 + the
  `io.qt.PySide.BaseApp//6.10` BaseApp. Includes an inline patchelf
  0.18.0 module (KDE SDK doesn't ship it; meson-python needs it for
  dbus-python's build) and a `python-deps.json` generated via
  `flatpak-pip-generator` so Flathub's offline build can resolve every
  transitive dep.

### Changed

- **README install table** now leads with `pip install refrain` and
  marks AUR + AppImage as live (no longer "until first tag" caveats).
- **`packaging/README.md`** rewritten with per-channel runbooks: PyPI
  Trusted Publisher setup gotcha (`environment: pypi`, not `phpi`),
  step-by-step AUR push, Flathub manifest refresh recipe.
- **Bug-report issue template** version placeholder bumped from
  `0.1.0` to `0.1.4`.
- **AppImageBuilder.yml** drops the broken `file_name:` line and
  documents why in a comment.

## [0.1.3] - 2026-05-06

The "you should not need a clone to install Refrain" pass. Wires up
PyPI publishing in CI and tightens autostart for non-system installs.

### Added

- **PyPI publishing in the release workflow** via PyPA Trusted
  Publishers (OIDC, no token to manage). A `v*.*.*` tag now uploads
  the wheel + sdist to PyPI alongside the GitHub release, so
  `pip install refrain` becomes the canonical install path. Requires
  a one-time pending-publisher setup on pypi.org.
- **AppImage version auto-sync.** The release workflow now rewrites
  `version:` in `packaging/appimage/AppImageBuilder.yml` from the git
  tag, so the AppImage filename always matches the release.

### Fixed

- **Start on Login now works for venv / pipx / pip --user installs.**
  The autostart `.desktop` file used a bare `Exec=refrain --silent`,
  which fails when `refrain` is not on the desktop session's `$PATH`
  (the common case for any non-system install). Refrain now resolves
  the launch command in this order: `$APPIMAGE` → `shutil.which`
  → `sys.argv[0]` → `<sys.executable> -m refrain`, and writes the
  absolute path into `Exec=` with proper quoting.
- **Noisy `qt.qpa.services: Failed to register with host portal`
  warning is suppressed.** Installed a `qInstallMessageHandler` that
  routes Qt log messages through Python's `logging` (under the `qt`
  logger) and drops this one specific harmless line so the live-log
  window isn't confusing on first open.

## [0.1.2] - 2026-05-05

A second polish pass after v0.1.1 — focused on real production-readiness.
No breaking changes.

### Added

- **Discord connection indicator** in the tray menu — `●  Discord:
  connected` / `○  Discord: not connected` so you can tell at a glance
  whether the RPC channel is live.
- **Reset all settings to defaults** button in *Settings → Advanced*.
  Preserves your Discord client_id and resets everything else to its
  shipped default. Click *Apply* afterwards to persist.
- **Open log folder** button in *Settings → Advanced* — opens
  `$XDG_STATE_HOME/refrain/` in the file manager for easy log access.
- **`prepare_release_notes()`** in `refrain.updater` — preprocesses any
  Markdown body so bare GitHub compare URLs (containing `...`) stay
  one indivisible link in the update dialog. 7 unit tests.

### Fixed

- **Empty Discord `client_id` no longer log-spams.** When the field is
  empty (the default for new installs), `DiscordRPC` short-circuits the
  reconnect loop and logs the disabled state once instead of retrying
  on every poll with exponential backoff.
- **Notification respects `cover_art = off`.** Previously the
  refrain.svg fallback was emitted regardless of the user's toggle —
  now the big-image hint is only added when cover art is enabled.
- **AppImage restart picks the right binary.** Inside an AppImage
  `$APPIMAGE` is the original mount path, which is what `os.execvp`
  needs; falls back to `sys.argv[0]` for venv / system installs.
- **AppImage build recipe** — `pip install` step failed in CI because
  Python 3.12's `ensurepip` no longer creates a `bin/pip` launcher.
  Switched to `python3 -m pip` everywhere.

### Changed

- **Update-dialog release notes** are now passed through
  `prepare_release_notes()` so bare URLs become Markdown autolinks
  before Qt's parser sees them — fixes the "clickable link ends at
  the `...`" problem on GitHub-generated release bodies.
- **`is_newer()` variable rename** (`l` → `loc`) so the linter no
  longer needs an `E741` suppression.

### Removed (dead code)

- One more `try/except/pass` block in `updater._apply_appimage` →
  `contextlib.suppress(Exception)`.
- One more `try/except/pass` block in `discord_rpc.close` → same.

## [0.1.1] - 2026-05-05

A reliability + polish pass over the initial release. No breaking changes.

### Added

- **Restart Refrain** entry in the tray menu and **Restart Refrain**
  button in *Settings → Advanced*. Both flag a clean shutdown
  (daemon stop, Discord status cleared, D-Bus name released) and then
  `os.execvp` the same binary, so the new process always claims the
  single-instance lock cleanly.
- **All-in-GUI settings.** Three formerly hardcoded values now have
  fields in the settings window:
  - *Browser hints* (Sources tab) — comma-separated MPRIS player-name
    substrings, formerly hardcoded in `mpris.py`.
  - *Notification delay* (Advanced tab) — initial wait before firing
    `notify-send`, in milliseconds.
  - *Cover cache size* (Advanced tab) — pruning cap for the on-disk
    cover-art cache.
- **AppImage** built by the release workflow and attached to GitHub
  releases, so end users can grab one binary instead of cloning the
  whole repo.
- **Contact channels** — `contact@rockykln.com` for general questions /
  feedback / Code-of-Conduct reports; `report@rockykln.com` for security
  vulnerabilities (alongside GitHub Private Advisories).
- **First-time setup** section in the README that walks new users
  through registering their own Discord application.

### Changed

- **License** changed from MIT to the **Refrain License (Use-Only)**:
  source-available, anyone may use and redistribute the unmodified
  Software, no modifications or derivative works permitted.
- **Notification cover image** now reaches `notify-send` via the
  spec-compliant `--hint=string:image-path:<path>` (KDE Plasma 6
  silently ignored `-i <abs path>`, so covers never showed). Added the
  `x-kde-iconName` hint as belt-and-braces.
- **Notification timing** — when the initial delay fires but the cover
  hasn't finished downloading yet, Refrain now polls every 250 ms for up
  to 2 s before notifying. Worst case: notification arrives ~3.5 s after
  the track change, but always with the album cover.
- **Notification fallback image** — when iTunes has no match, Refrain
  embeds the bundled `refrain.svg` as the notification image so the
  visual style stays consistent across all tracks.
- **Discord ID** — the default `discord.client_id` is now empty; users
  register their own Discord application and paste the ID in
  *Settings → General*. The previously hardcoded ID is gone from the
  source, README, and screenshots.
- **GitHub Releases API button** in the update dialog now uses
  `--hint=string:image-path:` for the new-release dialog cover image —
  see "Notification cover image" above (same root cause).
- **`compute_rpc_start_ts`** extracted into `refrain.timing` so the
  pause/resume + seek correctness is unit-testable without Qt or D-Bus.

### Fixed

- **Discord elapsed timer** drifted off the actual track position after
  pause/resume or user seek. The new drift detector resyncs `start`
  whenever the wall-clock view diverges from the source's reported
  position by more than 3 s. 17 dedicated tests in `test_timing.py`.
- **`pip-audit` workflow** failed to install `dbus-python` for CVE
  scanning because libdbus headers were missing on the runner.
- **Hosted CI test** (`test_detect_install_type_pip_for_venv`) flipped
  to "system" on `setup-python` runners; the assertion now accepts the
  hosted-toolcache `system` bucket too.
- **CodeQL false positives** — the `_qt_bridge` lazy-init memo and the
  `chmod 0o755` on the in-place AppImage replacement no longer surface
  as alerts.

### Removed

- `cover_art.lookup_cover_url` backwards-compatibility facade (only
  callers were tests; rewritten to test `lookup_track_info` directly).
- `TrackLookup.is_empty` property (unused).
- `DiscordRPC.connected` property (unused).
- Two `try: ... except Exception: pass` blocks in `daemon.cleanup`
  replaced with `contextlib.suppress(Exception)`.

### Security

- `report@rockykln.com` mailbox set up specifically for vulnerability
  reports; security policy in `SECURITY.md` updated.
- `LICENSE` now bundles a third-party-deps notice (PySide6 / pypresence
  / dbus-python).

## [0.1.0] - 2026-05-05

Initial public release. Refrain replaces the original `played_music.py` script
with a proper, installable Linux app.

### Added

- **GUI settings window** (PySide6 / Qt 6) with four tabs: General, Sources,
  Privacy, Advanced. Hitting *Apply* saves the config and hides the window;
  the daemon and tray keep running.
- **System tray icon** (`QSystemTrayIcon`) — always visible, follows playback
  state (playing / paused / stopped). Tray menu shows the current track and
  hosts player controls.
- **Player controls** — Play / Pause, Next, Previous routed to the active
  source via D-Bus (MPRIS `Player` interface for browsers, BlueZ
  `MediaPlayer1` for AVRCP).
- **MPRIS source** — picks up Apple Music Web in Firefox, Zen, Chromium,
  Chrome, Brave, Edge, Vivaldi, Opera. Highest-scoring `music.apple.com`
  player wins.
- **Bluetooth (AVRCP) source** — auto-detects the active player via
  `org.bluez.MediaPlayer1`. Settings window can pin to a specific paired
  device.
- **Discord Rich Presence** with optional cover-art lookup via the iTunes
  Search API (cached on disk, including negative results) and a "Listen on
  Apple Music" button when the source is the browser.
- **Privacy modes** — Full / Minimal / Off.
- **Autostart toggle** — writes `~/.config/autostart/refrain.desktop`.
- **Single-instance lock** via D-Bus name acquisition (`io.github.Rockykln.Refrain`).
- **Exponential backoff** when the Discord IPC socket is unreachable.
- **Asynchronous cover-art prefetch** — `CoverFetcher` runs the iTunes Search
  lookup in a background thread so the daemon's polling tick is never blocked
  by network I/O.
- **Distribution packaging** — AUR (`refrain` + `refrain-git`),
  Flatpak manifest (`io.github.Rockykln.Refrain`), and AppImage recipe.
- **`--install-desktop` / `--uninstall-desktop` flags** — when installed via
  pip, copies the `.desktop` file and icon to `~/.local/share/` so Refrain
  appears in the application menu.
- **XDG-compliant paths** — config in `$XDG_CONFIG_HOME/refrain/`, logs in
  `$XDG_STATE_HOME/refrain/`, cover-art cache in `$XDG_CACHE_HOME/refrain/`.
- **Rotating log file** (`refrain.log`, 1 MiB × 3 backups).
- Public-repo scaffolding: GitHub Actions (tests, lint, CodeQL, bandit,
  pip-audit, trufflehog, release), Dependabot, issue + PR templates,
  `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`.

[Unreleased]: https://github.com/Rockykln/refrain/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/Rockykln/refrain/compare/v0.5.6...v0.6.0
[0.5.6]: https://github.com/Rockykln/refrain/compare/v0.5.5...v0.5.6
[0.5.5]: https://github.com/Rockykln/refrain/compare/v0.5.4...v0.5.5
[0.5.4]: https://github.com/Rockykln/refrain/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/Rockykln/refrain/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/Rockykln/refrain/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/Rockykln/refrain/compare/v0.4.6...v0.5.1
[0.4.6]: https://github.com/Rockykln/refrain/compare/v0.4.5...v0.4.6
[0.4.5]: https://github.com/Rockykln/refrain/compare/v0.4.4...v0.4.5
[0.4.4]: https://github.com/Rockykln/refrain/compare/v0.4.3...v0.4.4
[0.4.3]: https://github.com/Rockykln/refrain/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/Rockykln/refrain/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/Rockykln/refrain/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/Rockykln/refrain/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Rockykln/refrain/compare/v0.2.7...v0.3.0
[0.2.7]: https://github.com/Rockykln/refrain/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/Rockykln/refrain/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/Rockykln/refrain/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/Rockykln/refrain/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/Rockykln/refrain/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/Rockykln/refrain/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/Rockykln/refrain/commit/6b339ba
[0.2.0]: https://github.com/Rockykln/refrain/compare/v0.1.5...v0.2.0
[0.1.5]: https://github.com/Rockykln/refrain/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/Rockykln/refrain/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/Rockykln/refrain/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/Rockykln/refrain/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Rockykln/refrain/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Rockykln/refrain/releases/tag/v0.1.0