# Decisions

A dated log of design decisions for the Enamel design system. Newest first.

Kettle is the family of apps Enamel was built for; Kettle Video is the first of them and the first app built on Enamel.

## 2026-12-24, Button / Default solid again, its see-through fill as On row (0.27.0, #99)

**The row picks the variant, by a rule of its own.** `.en-row__actions .en-button` takes the On row fill, so apps that already use a row's actions change nothing; `.en-button--on-row` is a separate rule with the same fill, kept apart so every rule naming a row's actions still needs them. Both come before the primary, focused, pressed and disabled rules, which therefore win, so an On row button looks like Default in every state but rest.

**On a resting row, the Components page shows the variant by its class.** A resting row's actions are hidden, so a resting row with actions would show nothing; the example puts `.en-button--on-row` on a button at a resting row's end instead. Nothing in the components uses the class.

## 2026-12-22, a row's actions and its message at the end (0.26.0, #93)

**The classes are `.en-row__actions` and `.en-row__message--trailing`.** The message is a variant of the message in a row, as the issue allows, so it keeps that message's error style, its mark, its colours on a destructive row and its announcement, and only its place changes.

**With actions, the row's title, badge and meta share one plain `<span>`,** as a tab's label and second line do. Left loose in the row, a long title would push the buttons onto the next line instead of wrapping beside them. A plain element needs no third class.

**The text keeps at least half the row; when the buttons don't fit in the other half, they go under it.** So the switch comes from the buttons themselves, and grows with larger text. Rows with the same buttons in one list switch together, since rows in a list are equally wide. A switch for the whole list at once would need a fixed width, which can't be written with tokens and wouldn't know how wide the buttons are.

**With the message at the end, the text shares one plain `<span>` too, and the message is centred in the row's whole height.** Testing asked for it beside the row's text and in the middle of the row's height, and, when the row is too narrow, under the text, starting where the text starts. That needs the text as one block beside it, as with buttons; an earlier build kept the message in the row's own flow, on the meta's line, with no `<span>`. The text keeps at least half the row, as with buttons, and grows to fill the rest, so the message beside it is at the end and, alone on a line of its own, at the start. Centring in the row's height, rather than against the text, was the correction to the first feedback; the two differ only when the row is taller than its text.

**Both are hidden with `visibility`, not removed,** so their space is kept on every row and a hidden button can't be focused, tapped or read. A row with actions also lifts while one of its buttons has the focus, a tap's included, so a shown button stays shown while it is pressed.

**The title and meta keep the row's own layout:** the meta sits beside the title when there is room, as on every other row. Both designs draw every row's meta under its title, rows without buttons included; that would change every list row, and isn't part of this issue.

**Version 0.26.0, marked feature.** It was built as 0.23.0, then as 0.24.0; the section header (#91) took 0.23.0 and the top bar (#90) 0.24.0, both released first. It was then to share 0.25.0 with the content column and the section band (#92), but needed another fix once brought up to date, so 0.25.0 was released without it. It ships alone in 0.26.0, and its merge tags that version.

## 2026-12-22, the content column and the section band (0.25.0, #92)

**The names are the ones the issue suggests: `.en-column`, `.en-sectionband`, `--en-size-column`, `--en-surface-sunken` and `--en-grey-8`.** The section band's class is far from `.en-band`, the old group band, so the two are never confused. "Sunken" puts the section band's surface where it sits among the surfaces, one step below the page, as "raised" is one above it.

**`--en-grey-8` is labelled Enamel, in Group B, not Steam baseline.** Its value, `#0B0F12`, comes from the design, which draws the darker band Gaming Mode shows in a game's controller settings; it was never measured there. Group A holds only values matched to Gaming Mode, so the step goes with Enamel's own colours, and the token reference says so.

**The column is two thirds of its space until that would be narrower than 30rem (`--en-c-column-min`), then the space less a gutter at each side.** 30rem holds a list row's title and a button side by side. It is in rem, so with larger text the column fills its space sooner: at twice the text size a space 40rem wide still gives a row the whole width less the gutters. The switch is worked out from the column's own space with `min()` and `max()`, with no container query, so the column and the section band need nothing set on the element around them.

**The section band keeps its content in the column with its own side padding,** worked out from the same width, so its content lines up with a column next to it and needs no `.en-column` inside it. A column inside the section band would be two thirds of two thirds.

**#91's check that nothing of the old group band is left lets the word through only as part of "section band".** The two changes passed on their own and clashed only once both were on `main`. The old classes, their parts, the old title and the word on its own still fail the check, so this layout part is always called the section band, never just the band.

**Version 0.25.0.** It was built as 0.23.0, alongside #90 and #91, then as 0.24.0; #91 took 0.23.0 and the top bar (#90) 0.24.0, both merged first, so this takes the next number. It is released on its own; the list row's trailing parts (#93), meant to ship with it, needed another fix once on `main` and come in the next version.

## 2026-12-22, the Top bar (0.24.0, #90)

**The names are `.en-topbar`, `.en-topbar__title` and `.en-topbar__tabs`, after the action bar's `.en-actionbar`.** The stages are one attribute, `data-stage`, with `"pinned"` and `"under"` and none at rest, so a bar is in exactly one stage. Whether L1 and R1 fit is `data-glyphs-fit`, the name Kettle Video's Home already uses; only `"false"` changes the look, so a bar without the script keeps its glyphs.

**The see-through black is 60%, as measured on Gaming Mode, and with content under the bar its own text turns white.** It was first 85%, so that muted text, such as a drive tab's second line, kept 4.5:1 over white content scrolled under the bar. Tried on a test device, 85% with the blur hid almost everything under the bar, so it read as solid black. At 60%, white content seen through the bar is a mid grey, and only white text keeps 4.5:1 there (5.74:1, against 4.25:1 for the light grey and 1.83:1 for the muted grey), so everything drawn straight on the bar turns white while content is under it: the unselected tabs' labels, icons, counts and second lines. The accent new dot and the keyboard focus ring would fall to about 2.3:1 there, under the 3:1 a graphic needs, so they turn white too. The selected tab keeps its own pill and colours. One amount serves both stages: over the near-black page, 60% black still reads as near black when pinned, and the lighter fallback's solid bar is that same near black. The blur is 8px, enough to soften text under the bar so it never competes with the tabs; the backdrop's 3px is Steam's value for a whole-screen layer.

**The light shadow of stage 2 is `--en-shadow-2`.** `--en-shadow-1` hardly shows on a near-black page; stage 3 uses `--en-shadow-3`, as Home does.

**The baseline look keeps the bar's shadows and blur.** Both come from Gaming Mode itself (the shadows are Steam's tokens), while the baseline look drops Enamel's own soft shadows. The lighter fallback drops them, and the bar is solid: the near black it is when pinned over the page.

**The script keeps the scroll padding under the bar.** Home sets it in its own stylesheet from a measured height; in Enamel the bar's height changes with the title, the tabs that wrap and the text size, so the script measures it, as it measures the hint bar.

**"Previous tab" and "next tab" take the key event that asked.** Kettle Video ignores a held key's repeats in its own handler; with the event, Enamel does it for every app, and an app that reads buttons some other way calls them once per press.

**Version 0.24.0, a feature.** The top bar was built for 0.23.0, but the section header (#91) was released as 0.23.0 while the bar was being tested, so the bar comes in the next version. It renames and removes nothing.

## 2026-12-22, the section header (0.23.0, #91)

**The classes are `.en-sectionheader`, `.en-sectionheader__name` and `.en-sectionheader__detail`.** A component's name of two words is written as one in its class, as in `.en-steplabel`, `.en-statpanel` and `.en-hintbar`. The name keeps the icon inside it, as the group band's did, so the two stay together when the detail moves onto its own line.

**After other content, a header has `--en-space-inset` above it; under it, `--en-space-gap`.** The design asks for more space above a header than below, so each header stays with its own rows, without naming a size. Without a box of its own, a header right under a row would sit as close to that row as to its own. The inset keeps about the proportion the design draws.

**What replaces each removed class is listed in the changelog, not in MIGRATION.md.** MIGRATION.md is the table of the old "kt" names and their "en" names, and never listed the band's classes, which came after that rename.

**Version 0.23.0, marked breaking.** The group band and its classes are removed, as the issue asks, so apps that use it must change.

## 2026-12-21, a tab's icon and second line (0.22.0, #87)

**The second line's class is `.en-tab__meta`, after a list row's `.en-row__meta`.** It holds the same kind of text, such as a number of videos, in the same size, and turns from muted to soft the same way. The icon needs no class of its own: `.en-icon` already has the size and takes the colour of the text around it.

**The label and the second line share one plain element,** as a picker row's label already is one. The icon, the text and the count, dot or badge then stay the tab's own parts, side by side as before, and no second class is needed for the pair.

**The tab is as tall as a list row with `--en-space-tight` above and below,** 72px at the normal text size, the height the design draws. It is a minimum built from tokens Enamel has, so it grows with larger text, and it is never below the touch target.

**In a tab with an icon and a badge, only the badge moves to another line.** Left to the badge's own wrapping, a long label in a narrow space would drop under its icon.

**Version 0.22.0.** 0.21.0 belongs to #86, which waits for testing, so this change takes the next free number.

## 2026-12-21, a button's see-through fills (0.21.0, #86)

**A resting button is see-through white at 15%, and a disabled one see-through black at 20%.** A resting button shared its grey with a focused row and disappeared on it. A see-through fill is always a step lighter, or darker, than whatever is behind it. It also matches Gaming Mode's own buttons, measured in screenshots. Chosen over another solid grey, because the grey measured on a row there is almost the same as Enamel's focused row.

**The two fills are component variables, mixed from `--en-text-strong` and `--en-surface-bar`.** They sit with the button's other variable in the components file. No colour is written outside the tokens there, so the white and the black are those two tokens at 15% and 20%, as the dialog's backdrop already mixes its own.

**A disabled button's label is held to 3.8:1 on a focused row, and to 4.5:1 everywhere else.** A control that is off has no minimum in the accessibility guidelines, and the check used to let any value pass. On the black of the action bar the disabled fill can't show at all, so there the label carries it alone.

## 2026-12-13, tokens for font weights and a tight line height (0.20.0, #68)

**The four tokens are in Group C, labelled Enamel.** They sit with the font, type sizes and caps tracking, which apps already use. They are labelled Enamel, not Steam baseline, because these weights and this line height were never measured from Gaming Mode; `--en-line-height` stays the baseline one in Group A.

**Version 0.20.0.** 0.17.0, 0.18.0 and 0.19.0 belong to work that waits to be merged, so this change takes the next free number. Chosen again on 2026-12-15, once 0.19.0 was released: 0.20.0 is the next version after it, so it stands.

## 2026-12-13, the message (0.19.0, #67)

**The error message is marked with the error mark of a message in a row, not a red bar at its start.** The mark already tells an error apart without its colour, apps know it from the message in a row, and it needs no new size. A bar is a line, so it would need a px size, and Enamel has none for it; this way no token is added.

**It has no motion.** It stays until the problem is gone, so there is no leaving to show, and a message that fades in above a list would draw the eye away from the focus. It simply appears, in full and reduced motion alike.

**It is version 0.19.0.** Versions 0.17.0 and 0.18.0 belonged to two series of issues that waited to be merged, so this one, built on main beside them, took the next free number. Chosen again on 2026-12-14, once 0.17.0 was released: 0.18.0 still belongs to the "how to read the guide" series, which waits to be merged, and 0.20.0 to #68, which waits for testing, so 0.19.0 stands.

**The error mark's box is one line of the message tall** (added 2026-12-14), with the drawing in its middle, so the mark sits in the middle of the first line whatever the text size. Pinned to the top of a shorter box, it sat a few pixels above it. Chosen over a margin worked out from the line, because the box needs no newer CSS unit.

**The style guide launcher tells the browser not to keep any file it serves** (added 2026-12-14). When the message was first tried, the browser kept main's stylesheets after the launcher switched to the branch, since the same address serves both, so the branch's page showed the error mark as a plain grey circle. The checks never saw it: they open every page in a fresh browser straight from one folder. A check now switches the launcher from main to a branch and back, and the message check photographs the mark.

## 2026-12-13, one page frame for the style guide pages (#64)

**The style guide pages share one frame, in `tools/page_frame.py`.** The Components, Motion, Resize and App artwork pages are wrapped by one function there, with the text-escaping helper and the 16 pixels per rem the builders shared, so a change to the frame is made once. Chosen over keeping it in `tools/components_page.py`, because the frame is not part of the Components page. The token reference keeps its own frame, since its styling differs and it loads no component script. A change to the new file checks every page it builds in the quick check.

## 2026-12-12, glossary links (#57)

**Which words count as a use of a term is listed in the glossary file, entry by entry,** and the everyday words are narrowed so a link always leads to the meaning the word has where it stands: "Row" counts as "rows", "list row" and "list rows" (a single "row" is often a table row or a line of things), "Gap" as "gap" only ("gaps" also means problems), "Rim" as "rims" only (the App artwork page's "coral rim" is the artwork's plate), "Lift and press" only as the whole phrase (rows also "lift", which that entry doesn't describe), and the change log labels only as "marked visual" and the like. At one place in the text the longest wording wins, so "destructive row" is never a use of "Row".

**The links are added when the pages are built, not written into each page's text,** so a page that changes keeps its links right: `tools/glossary_links.py` reads the page the build made and links the first use of each term in its ordinary text. The hand-written Overview page had the same links added by hand, and the check holds it to the same rule.

**On the glossary page, the links between entries stay wherever an entry leans on another term,** with the same dotted underline; only the other pages are held to one link per term, which keeps the number of stops for a keyboard or a controller down.

## 2026-12-12, how to read this guide (#56)

**The glossary is one JSON file, `docs/glossary.json`, and its examples never type in a value.** A placeholder reads each value from the tokens, the version or the change log when the page and DESIGN.md are built, so an example can't go out of date; the check fails on a number with a unit, a hex colour or a version number typed into an example.

**Every value format the token tables use has an entry, found by reading the values themselves,** not from a list kept by hand: a new unit, colour format or curve in the tokens fails the check until the glossary explains it. That is why the glossary also explains seconds (`s`), `clamp(...)` with `vw`, `linear-gradient(...)` with `deg`, the word `transparent` and the named curve `ease-in-out`, which the issue's list didn't name.

**"Attribute" has an entry of its own,** because eight other entries explain a term as an attribute, and an entry never explains one term with another that has none.

**Three terms from the issue's list are left out, because the guide doesn't use them:** hairline, the reference screen and base tokens. "Scaling to the screen" is called "Scaling to the page", because Enamel's sizes follow the page's own width and nothing reads the screen.

**The release tag test skips a version whose change log entry isn't on `main` yet.** A branch built on another series that hasn't been merged (this one, on #60's 0.17.0) can't have that version's tag yet, since only its merge step on `main` tags it; once the entry reaches `main`, the tag is required as before.

## 2026-12-12, getting started (#60)

**The README's section is called "Use Enamel in a project".** The issue's name for it spoke to the reader in the second person, which Enamel's public text never does, so the heading says the same thing in the project voice.

**The CDN lines load a release by the full id of the commit its tag points at,** with the version named beside them, rather than by the shorter version address (`@v0.16.0`). While this was built, jsDelivr answered every version address for Enamel with "Failed to fetch version info", tags and `@latest` alike, though GitHub served the tags and jsDelivr's own data service listed the versions; the same files at the tag's commit loaded at once. jsDelivr's maintainers recommend a full commit id as the address that skips that step, and it never changes. A test checks that the commit is the one the named version's tag points at. If jsDelivr serves version addresses for Enamel later, the guide can move to them.

**The guide and the example load the newest version released before the one being built.** jsDelivr serves a release's files only once its tag exists, so they can't load the version in progress. A test fails as soon as `VERSION` moves past a release they don't load yet, so the first issue after a release moves them, as the release steps in `docs/release-files.md` say.

**The guide is written once, in Markdown, and the style guide page is made from it.** Links in the guide are written relative to `docs/`, so they work on GitHub; on the page, a link to a Markdown file or the licence opens it on GitHub, where it is shown as a document, instead of the raw text the published site would show.

**The screenshots are taken from the example page with the repo's own files,** by `tools/getting_started_shots.py`, run by hand when the look changes, and never by the build: two runs of a browser screenshot are not always byte for byte the same, and the build must change nothing on a second run.

**On the Getting started page, the two screenshots stand one above the other** (added 2026-12-14), each across the text column and never drawn larger than the image itself. Side by side, in the App artwork page's grid, each was drawn at well under half its size, too small to see the focus fill, the underside and the corners that tell the two looks apart; one above the other, each is drawn at about nine tenths of its size at a common screen width.

## 2026-12-12, release files (#59)

**The files keep the repo's names on every release:** `enamel.css`, `enamel-components.css`, `enamel-components.js`, and `enamel-tokens.json` for the tokens as JSON. Chosen over names with the version in them, so the same link works for any release and a project's copy keeps the name its pages already use; the version is in each file's header and in the JSON.

**The JSON keeps each token's value exactly as the tokens file writes it,** references such as `var(--en-grey-1)` included, with a `format` number for the layout itself. Chosen so the JSON can never disagree with the CSS, and a tool that reads it can tell when the layout changes.

**Publishing is written down as the step right after the tag, run by hand on `main`, until the workflow settings name it.** The settings' after-release command is the place for it, but those settings are changed outside an issue's build.

## 2026-12-11, the baseline look in the style guide (#54)

**The menu's Look switch chooses Enamel or Baseline, and the lighter fallback's switch is labelled Lighter fallback.** Both were about to be called Look. The word now means one thing, and `data-en-lighter` keeps its name.

**The Components page draws each component's main states in both looks, not every example.** Two of everything would double a page that is already long, and the Look switch shows any other state in either look.

**A pair keeps its two looks whatever the switch says.** Inside the baseline look nothing can switch back, so the page's own styles, written by the build script from the tokens, put the Enamel values back on those examples only. Chosen over adding a rule to the files apps copy, because no app needs one.

## 2026-12-11, the workflow comes from the handbook plugin (#66)

**Enamel keeps no copy of the workflow.** The commands, the helper agents, their guard and the workflow scripts, with their tests, are the Enamelware handbook plugin's, version 2.0.0. Chosen because a copy in each repo drifts from the others. Enamel keeps its own checks, its settings, and a short section in CLAUDE.md for what is only its own. Older entries in this log name files that are now gone.

**Each gap an app finds is its own issue, labelled `gap`.** The standing list (#7) is closed. An issue of its own can be sized, built and waited for like any other.

## 2026-12-11, the baseline look (0.16.0, #53)

**The baseline look gives existing tokens other values, in one rule.** `[data-en-look="baseline"]` in `tokens/enamel.css` sets every token that differs. Chosen over a second set of "look" tokens because components and apps already use these names, so both follow the look without changing anything, and the Penpot file can hold the same list as a theme.

**Four tokens are new, only where no token held the difference:** `--en-focus-rise`, `--en-focus-glow`, `--en-focus-fill-pressed` and `--en-toggle-knob`. `--en-lift` keeps its value in both looks, because it also sets the space between picker rows, and sizes are the same in both.

**A pressed button or row turns light grey in the baseline look.** Its pressed colour was cream, which the look leaves out, and with no movement the colour is the only sign of a press.

**A toggle's knob turns white too.** A cream knob would be the only cream left on a page whose focus is white.

**Pills, round marks and the L1 and R1 glyphs keep their shape.** Only the corners Enamel's own look had rounded go back to 2px.

## 2026-12-02, the app artwork kit (0.15.0, #44)

**The hero keeps its left half and its bottom quarter clear.** Steam lays an app's logo over the hero on the left or at the bottom, depending on the page, so nothing but the ground (its colour, the faint speckle and the faint top light) goes there. The plate sits in the top right, cropped off the right edge.

**The logo's wordmark stays inside the middle four fifths.** Steam scales and places the logo itself, so a margin of a tenth on every side keeps the letters off the edges wherever it lands.

**The icon is the plate alone on a transparent ground.** The same file serves as the app-menu icon, where a square of page colour around the plate would show as a dark box.

**The files are named capsule.png, wide-capsule.png, hero.png, logo.png and icon.png.** Plain names matching the page's captions, so an app can see at a glance which upload each one is.

**The example uses the system font.** Enamel ships no third-party font, so the invented example app (LANTERN RADIO, with a plain diamond as its motif) leaves the font out and the kit falls back to the system font, in bold. An app's own font file and its licence stay in the app's repo.

**Steam's artwork sizes are an exception to the 4px rule, for these images only.** They are image sizes Steam sets, not screen sizes, so the check that no file names a screen size allows exactly these five, read from the kit itself.

**App artwork is a page in the style guide menu.** It is linked from the Components page as the issue asks, and also listed in the menu like every other page, so it can be found from anywhere in the guide.

## 2026-12-02, a touch-friendly base (0.14.0, #42)

**Every page that links the components stylesheet selects nothing, shows no scrollbars and scrolls by finger.** Text fields stay selectable, and anything an app marks with `data-en-selectable`. Chosen because apps would otherwise each fix this their own way, and a selected word or a desktop scrollbar makes an app read as a web page.

**The long-press menu is stopped by the behaviour script, for touch only.** A stylesheet can't stop it in Firefox or Chromium, so the script cancels the menu when the press came from a finger or a pen, outside text fields and marked text. A mouse's right click is left alone, for people who use a mouse on purpose. Without the script, only the menu may still appear.

**A shelf pans both ways.** A finger drag along a shelf scrolls it sideways, and a drag up or down on it still scrolls the page, so a page of shelves never traps the finger. A swipe past a shelf's end stops at the shelf. A two-finger pinch still zooms over lists and shelves, for people who need a closer look.

**The pointer switch only hides.** `data-en-pointer="hidden"` on `<html>` hides the pointer and changes nothing else. When to set and clear it belongs to the app, which knows whether the controller or the mouse is in use.

**The style guide keeps its code selectable.** Its own stylesheet makes `code` and `pre` selectable, since visitors copy token names and HTML from it; everything else in the guide follows the base like an app.

## 2026-12-01, nothing reaches main until it is tested (#41)

**A build ends with an open pull request; moving the card to Done is what merges it.** Enamel follows the Enamelware handbook 1.2.0 ("Testing before main"). /next builds and checks an issue, opens a pull request whose description says `Refs #N` (never "Closes"), and moves the card to Ready for testing with nothing merged. The designer tries the branch with the launcher's "Try a branch" (#40). The merge step, first in every /next, merges what is in Done, then closes it. Chosen because `main` is what apps copy and what the published style guide shows, so only tested work belongs there.

**Pull requests change only through the board script.** It opens, merges and retargets only this repo's pull requests from issue branches, and merges only when every card a pull request refers to is in Done. Reading pull requests is allowed directly; creating, merging, editing or closing one directly asks first. Chosen because one narrow rule then covers every change, and the Done check can't be skipped by mistake.

**A bundle still lands as one commit per issue.** Its last issue's commit is made as a merge of the branch, holding that issue's work, so GitHub shows the bundle's pull request as merged without an extra commit.

**A pull request built on another moves onto main without conflicts.** Once the one below it is squashed into `main`, its branch still holds that issue's work-in-progress commits, not the squashed commit, so a plain merge of `main` would conflict on every line both issues changed. `scripts/restack.sh` first takes the lower issue's final commit, then records the squashed commit as already included without changing any file (its files are exactly that final commit's, which the script checks), then merges the rest of `main`. Chosen because series and dependent issues usually change the same files, and tested work shouldn't bounce back over a conflict that isn't real.

**A branch that couldn't be moved onto main is held back, never merged the plain way.** Its issue gets the `restack` label, which keeps its pull request out of the merge step's list. A stop that may go away (a push that failed) is tried again on the next run. A real conflict (the issue below changed after this one was built on it) sends the card to More to do, and the rework resolves it by hand. The resolved branch is then tested again. The designer chose this on #41.

**When an approved issue can't be merged cleanly, it goes back, not forward.** A conflict that can only be fixed by changing what was tested sends the card back to Ready for testing. Quick checks that fail once `main` is brought in send it to More to do. Either way nothing is merged and the issue gets a comment headed "Not merged". A version whose pre-release check (the full check on `main`) fails stays merged but untagged until a fix passes. Chosen because apps only take tagged versions, so an untagged version reaches no app.

**Idle work follows the same route.** /tidy's improvements are made one at a time on one branch, each with its own checks, and end as one pull request on the "tests" issue. An improvement that still fails its checks is taken back off the branch with a revert, never by rewriting history.

**This issue itself was built and merged the old way.** Issues already merged and waiting in Ready for testing are only closed when they reach Done. The first issue built after #41 is the first real test of the new route.

## 2026-12-01, the launcher can show an issue's branch (#40)

**Main opens first, and a branch is picked on a page of its own.** The launcher still opens the style guide on main, exactly as before. Pressing Enter in its window, or opening the "Try a branch" address it prints, opens a page listing the issue branches on GitHub as buttons; picking one fetches it and shows it. Chosen because main stays the default without an extra step on every start, and a page of buttons works with a controller where typing a name in a terminal doesn't. Nothing is fetched until a branch is picked, and only branches named like `issue-12` can be picked.

**The branch copy is one folder next to the repo folder, named after it with "-try-branch" (`enamel-try-branch`).** It is made the first time a branch is picked and reused after that. A folder of that name the launcher didn't make is left alone, with a message. Chosen because the issue asks for one copy outside the repo folder, and a fixed, plainly named folder beside it is easy to find and to remove. The repo folder's branch and files are never changed; git only records the copy inside the repo's own history folder.

**The strip is a bar across the bottom of every page, in the warning yellow.** It names the branch and its commit, says "Not main", and holds "Try another branch" and "Back to main". It is added as each page is sent, so it can't reach a committed file or GitHub Pages, and the left menu stops above it. Chosen because the bottom edge is free on every page, and the warning colour reads as "not the real thing" without looking like part of the design system.

## 2026-11-25, decisions follow the handbook's three levels (#36)

**Only decisions worth the designer's look are flagged.** Until now every choice made without asking got a "Decided:" comment and the `decided` label, so routine choices (how code is arranged, which test cases to write, how a doc is worded) hid the few the designer may want to change. Enamel now follows the three levels of the Enamelware handbook's decisions skill: a plain **decide** is just made, with a `DECISIONS.md` line only if a future reader would ask "why?"; a **decide and flag** choice (a default the spec didn't give, a small visible detail needed to meet the spec, a source that disagrees with a recorded decision) keeps the comment and the label; **escalate** is the hard stops, unchanged. Chosen because the label is only useful when it points at what matters, and because Enamel's rules should follow the handbook rather than restate it differently.

**CLAUDE.md keeps only what is Enamel's own**: the comment's wording and the `decided` label. The levels themselves are the handbook's, and `/next` ("Decide or block") and the public page on how this repo is built say the same. Past issues keep the labels they have.

## 2026-11-25, the builder's report names the commit it hands over and the checks' result on it (#35)

**A report can say no more than the code supports.** In #32 a builder's report said the quick checks passed, but they failed on the code it had committed. Now the builder runs the quick checks on the exact commit it hands over, after its last change, with nothing uncommitted, and its report ends with `Handed over: commit <short>, quick checks exit code <n>.` A pass on an earlier commit doesn't count. Chosen because the report is what the reviewer and the designer trust, and a commit and an exit code can be checked where a plain "passed" can't.

**The reviewer compares.** It checks the handed-over commit against the latest commit on the issue's branch. If they differ, anything is uncommitted, or the exit code is missing, it runs the quick checks itself, uses that result, and names the mismatch in its answer, which /next posts on the issue headed "Report check". The reviewer posts nothing itself, so its tools stay read-only apart from its tidy-ups. The rule lives in `/next` (step 7 and the batch builder's prompt) and the reviewer's instructions, not in CLAUDE.md.

**The checks' memory of a pass follows the exact files.** It was already tied to the commit's file tree and reused only when nothing is uncommitted; tests now prove it. An edited, new, deleted or staged file, or a commit with different files, makes the checks run again. Files git ignores (temporary and generated files kept out of version control) are not part of the code and don't stop a pass being reused. Two commits with exactly the same files are the same code, so a pass on one counts for the other. Every run now names the commit it checked in a "Code checked:" line, so the report can quote it.

## 2026-11-25, CLAUDE.md holds only what every Enamel session needs (#34)

**CLAUDE.md is read at the start of every session, so it keeps only what a session building any Enamel issue would get wrong without it.** What the Enamelware handbook already says (the sizes and their checks, when to decide or stop, the 30-minute limit, the voice and privacy principles, installing nothing, layouts tied to no screen) is left to the handbook; Enamel's additions to it stay. Rules only one command or agent needs moved there: how commands are run, permission rules, removing files, memory notes and closing issues into `/next` step 0 and step 1; the release and tagging rules into `/next` steps 6 and 9; the full Valve rule into the reviewer's checks; the issue headings into `/draft`. No rule changed meaning, and the tests that read a moved rule now read it where it lives.

**The "#N failed" phrase stays in CLAUDE.md, as a rule of its own.** The designer types it in any session, not only during `/next`, so a session must know it without opening a command file.

**The start of a session got lighter:** CLAUDE.md went from about 5,100 to about 2,500 tokens by Claude Code's own context report, the same measure as #28. The aim of 1,200 to 1,500 is not reached without losing a rule; the lines holding it up are listed on #34.

## 2026-11-25, where CLAUDE.md and the handbook disagreed, Enamel follows the handbook (#28)

The designer chose the handbook on each disagreement listed on #28.

**Hard stops are the handbook's list.** CLAUDE.md, the /next and /draft commands and the reviewer point to the handbook's decisions skill and keep only Enamel's additions: copying anything of Valve's, adding, renaming or removing a token, class, state attribute or script function nobody asked for, files outside the repo, anything a git revert can't undo, security, and the issue contradicting CLAUDE.md. A spec that can be read two ways is still decided, unless the readings would look different to the user; then it is a question.

**Questions name numbered options and a recommendation**, inside /next as well as outside it.

**Data formats and the settings format** count among the limits of a small issue, as in the handbook's sizes.

## 2026-11-24, the size rules follow the handbook's table (#31)

**Tests and the decision log no longer count towards an S.** Like the changelog, the version file and generated pages, they are left out of its limit of about three files, as in the handbook's operations skill. A new component or style guide page makes an S an M wherever the upgrade rule is written.

**The full check runs once, by the builder, just before merging.** It runs on the final code, after the checks and any tidy-ups, on a size L issue or whenever the version is bumped. test-checker no longer runs it, so a large issue no longer waits for it twice.

**The commands point to the handbook for the sizes.** CLAUDE.md keeps Enamel's own additions to them (tokens, the style guide launcher and its server, privacy, licences).

## 2026-11-24, the shared rules come from the Enamelware handbook (#28)

**The Enamelware handbook is added as a Claude Code plugin for this repo only.** The shared settings name its public repo and switch it on, so every session here has its five skills (decisions, product, design, development and operations). The plugin was allowed for this issue although CLAUDE.md says "Install nothing", by a "Decision:" comment on the issue.

**CLAUDE.md keeps only what is specific to Enamel.** Rules the handbook already states (closing issues only from Done, no force-push on commits, plain-language reports, bundles and series in general) now point to it instead of repeating it. Where Enamel is stricter or more specific, CLAUDE.md keeps its own line; the rule that a pushed tag is never moved or deleted stays word for word, because a release test reads it, and so does the 30-minute time limit, because CLAUDE.md lists its own reasons to stop. Where CLAUDE.md and the handbook disagree, the lines stay as they are and the disagreements are listed on #28 for the designer to decide.

## 2026-11-24, public files name no folders on the development machine (#30)

**The Kettle Video repo is named only as "the Kettle Video repo".** CLAUDE.md no longer gives its folder, where that folder sits, whether the repo is private or what it used to be called; it says the repo is read only through `scripts/peek.sh`. The older entries in this log, such as the one of 2026-10-09 about independence from apps, stay as they were written.

**The read-only helper looks for the Kettle Video repo under its current folder name only.** The fallback to the folder's name before 2026-10-28 is gone, because nothing uses that name any more. The current folder name stays in the helper, the one place that needs it to find the repo.

**The launcher and the portfolio material are described without a location.** The launcher is a shortcut called "Enamel style guide", and case-study and portfolio material is kept outside this repo; neither names a folder on the development machine.

**"Until Kettle Watch ships" in the entry of 2026-10-08 is history.** The current wording is in README.md: token names may change until Kettle Video ships.

**Kept on purpose.** `.claude/board.json` names the public organisation and a board that gives nobody else access, so it stays. The deny rules in `.claude/settings.json` that protect credential folders and removable media name no person, so they stay too.

## 2026-11-24, the checks script's last line matches its result (#29)

**Only the checks script says "All checks passed."** The style guide check runs last in a quick or full run and used to end with "All checks passed." about its own checks, so a run whose unit tests had failed still ended with that line. The exit result was already a failure and no pass was remembered, but anyone reading the last line saw a pass. The style guide check now ends with "Style guide checks passed.", and the checks script ends every quick or full run with its own summary: "All checks passed." only when every step passed, otherwise "FAILED:" and the name of each failed check. Chosen so the last line and the exit result can never disagree.

**A pass is remembered only after every step passed.** This was already so; a test now runs the checks script in a temporary folder with a deliberately failing unit test, a failing style guide check and a failing slower check, and fails if any of them is remembered as a pass.

**The workflow's next command, reviewer and test-checker stay as they are.** None of them judges a run by the words "All checks passed."; they go by whether a run passes or fails, and the last line now always agrees with the exit result.

## 2026-11-17, existing text in the project voice (#24)

**The known list is empty.** Since the rewrite, the public-text check fails on every finding, and the settings exception covers only the deny rules for the secret folders in `.claude/settings.json`.

## 2026-11-14, public writing and the public-text check (#23)

**One scan, two lists.** The public-text check lives in the release check and reads the same list of published files, with its own list of what counts as a finding: home folder paths written with a tilde, "owner" wording, the old account name, the commit email address, claude.ai links, and links to private repos or the private planning board. The release check still fails on full home paths and every other email address, so nothing is searched for twice. The old-name test takes the old account name from the check, so it is written down once.

**Every published file counts, with two explained exceptions.** CLAUDE.md and `.claude/` are covered like everything else. Only two lines of the workflow need a flagged text to work, and each is listed in the check with the reason: the deny rules in `.claude/settings.json`, which name secret folders in the home folder of whoever runs Claude Code, and the board's own address in `.claude/board.json`. Tests that name what is searched for build those words from parts instead of needing an exception.

**Today's findings are a known list, not a warning.** Chosen because it blocks new private text from the first day while letting this issue merge: each file may keep at most its current number of each kind of finding, one more fails the quick checks, and the known ones are listed in the check's output. The rewrite (#24) brings the list to zero.

**Issues from /draft use the public ticket headings.** Problem, Why it matters, Proposal (with what to watch for), Done when, and Manual checks on the reference devices. Issues the workflow files by itself (a tests run, refactor proposals, a series follow-up) keep the headings their later steps read, so nothing the workflow does changes.

## 2026-11-14, the destructive row is plain until focused (#22)

**Red only with the focus.** Chosen: a destructive row looks like the rows around it and turns red only when it has the focus, after the 0.12.0 row was tried on Kettle Video's Quit (reported in one of Kettle Video's own issues). Unfocused, a destructive row is now a plain row of its kind, message and icon included; focused or pressed it takes the red face, white text, bold meta or description and the rise onto the coral underside it had before. The classes keep their names.

**The red replaces the usual focus look.** A focused destructive row turns red instead of taking a list row's grey lift or a picker row's cream fill, and it still rises onto the underside, so focus reads the same way in a list and in a picker. The face changes colour at once, as a picker row's cream does, while the rise keeps its motion.

## 2026-11-12, the destructive row (#21)

**A red face with white text, not red text.** Red text fails on every Enamel grey, and a red light enough to pass on the dark rows turns into a salmon next to the coral accent. Chosen: the error red as the row's face, with Enamel's white for the text and icon, because there is then still one red and one accent.

**One text pair is judged by APCA.** White on the error red is 4.44:1, just under the 4.5:1 every other text pair needs. Under APCA it is Lc 75, and its text is large (the row's own size) or bold (its meta or description), so the contrast check holds this pair, and only this pair, to APCA's Lc 60 for large or bold text. Chosen: today's red, rather than an added, slightly darker one.

**Focus is a rise onto the underside.** A face that stays red can't show focus by turning grey or cream, so a focused destructive row rises onto the coral underside and drops when pressed, as a picker row does, in a plain list too. Reduced motion keeps the underside without the movement. There is no darker red for a press: the drop is the press.

**It is a modifier, one per kind of row.** `.en-row--destructive` and `.en-picker__row--destructive`, like `.en-button--primary`: a kind of row, not a state. In a picker an icon sits in front of the title and its description.

## 2026-11-11, Enamel goes public with only its own work

**Sources are "Steam baseline" or "Enamel".** Values chosen to sit naturally beside Steam's Gaming Mode are labelled Steam baseline and recorded under Enamel's own names only; everything else is Enamel's choice. Nothing taken from the Steam client's files is kept, so the reference folder and the tools that read the Steam client are gone, and a release check keeps it that way (#19).

**The browser check keeps its own connection.** It starts a private headless Firefox and drives it over a small websocket client, now called `tools/browser_session.py`. Only the part that pointed at the Steam client was removed. The release check looks for a connection to the Steam client, not to that Firefox.

**The before-and-after story is case-study material.** It now lives outside the repo; the eight guidelines it ended with are the system's rules, so they stay on the Overview page under Rules.

**The history starts again at 0.11.1.** To publish nothing from before, the history was replaced by one first commit and every older branch and tag was removed, v0.11.0 included. Chosen: this one exception to "a pushed tag is never moved or deleted" (#19, "yes, rewrite"), because nothing from before going public was to be published; from 0.11.1 on that rule holds again. The first commit is tagged v0.11.1, so apps always have a release to compare against.

**Examples use made-up titles.** Film and show names in examples, tests and docs are invented, never taken from anyone's library.

## 2026-11-06, Enamel's own look: where it comes from

Enamel looked like Steam with one accent on top, which made it familiar and also anonymous. The new material comes from enamel kitchenware: speckled camp plates, cream-rimmed pans, rimmed pie dishes. Hard, soft-shining, a little imperfect, with a lip that can be felt. Every new value is Enamel's own; nothing is copied from Valve. Two boards of the designer's material studies, kept outside the repo, were the reference (#18).

## 2026-11-06, the grid unit rule

Every size is a multiple of 4 in its own unit, 0.25rem if it grows with text and 4px if it does not, because one rule that a check can enforce keeps sizes consistent without anyone having to remember. The shadows, focus value and blur matched to Steam's Gaming Mode are exceptions rather than being rounded, since rounding them would make them no longer match. The check lists every exception it allows.

## 2026-11-06, two corner sizes, and new tokens rather than a changed one

8px on rows, buttons and tiles, 12px on panels, pickers and toasts, because the new surfaces need a softer edge and a panel holds faces, so its corner must be larger than theirs. `--en-radius` stays at Steam's 2px under its name, since it records a Steam baseline value and apps may use it; the components use the two new tokens.

## 2026-11-06, satin surfaces

A very faint light, a soft rim, a dark lip and a short soft shadow on every raised surface, so it reads as satin enamel and not car paint. The strongest light is a tenth of white, and a test holds it there.

## 2026-11-06, cream focus on a coral underside

Cream is Enamel's white, used through the existing `--en-focus-fill`, so anything using that token follows. The underside gives focus a physical reading that a fill alone doesn't. Tiles keep a ring because a picture can't be filled, and rows keep their lift because a list of cream rows would shout. The hint glyphs go cream too, since they use the same token and cream is the neutral.

## 2026-11-10, focused text looks semibold without getting wider

The issue asks for semibold text on cream focus. Switching the font weight makes the text wider, so a focused button pushed its neighbours along and a picker row with a badge grew 26px wider and 50px taller, breaking the badge rule that a row never changes size. Focused text is instead drawn with a 1px outline in its own colour (`--en-c-focus-stroke`), which reads as semibold and takes no extra room. A check holds buttons and picker rows to the same size focused and unfocused.

## 2026-11-10, the hint bar is measured in the page's own units

With the interface size now working through zoom, the script measured the hint bar after zoom and wrote that height back into the zoomed page, enlarging it twice: at 125% the toast stopped about 19px short of the bar. It now divides by the zoom in effect, and the hint bar check runs once at 125% too.

## 2026-11-06, a primary button is the accent colour at rest

It used to look like any other button until focused, when it turned accent. Focused, every button is now cream, as the issue asks, so without this nothing would mark a primary button at all. The material studies draw it this way, and the Overview already showed it this way.

## 2026-11-06, progress bars

A sunken track with a speckled fill, because a bar is the one place where the material can show a texture without getting in the way. 8px under tiles and 12px in toasts as asked; the scanning bar also takes 12px, since it is the same bar on its own. All in px, since a bar holds no text. A toast gains a bar simply by holding a `.en-progress`, with no new class.

## 2026-11-06, the speckle is built into the tokens

Three SVG images written into `tokens/enamel.css` by `tools/build_speckle.py`, from fixed seeds, so running it again changes nothing. Apps sync three main files, and separate images would have meant changing each app's sync script. The price is three long token values, which the token reference shows in a small scrolling box. SVG keeps the flecks sharp at any interface size.

## 2026-11-06, the page speckle is a class an app chooses, and its coloured flecks follow the accent

A stylesheet can't know which areas are empty, so `.en-speckle` goes on an empty area, by choice, and never behind list text. Text that stands beside it still passes the contrast check against its strongest fleck, which is why the flecks are no stronger than a tenth. The coloured flecks are a mask filled with the active accent, not coral drawn into the image, because components never name a specific accent and another app may use another one.

## 2026-11-06, lift and press

Buttons and picker rows rise and drop, and nothing else moves physically: a list of rows bobbing would be tiring, and a tile already has its growth. A press from a keyboard, mouse or touch needs nothing from an app; a controller's press can't be seen by a stylesheet, so `data-pressed="true"` is a new state an app sets while A is held. Without it, things still work.

## 2026-11-06, picker rows are 4px apart, inside a panel with 4px of padding

A row that rises 4px and sits on a 4px underside would otherwise cover its neighbours and be cut off. The panel's 12px corner minus its 4px padding gives the rows' 8px corner, so the two line up. Rows stay in the panel's colour at rest, so only the focused one stands out.

## 2026-11-06, the toast's right corners stay square

The toast sits flush with the right edge, as Steam's does. Rounded corners there would show a notch of the page behind them, so only its left corners take the 12px.

## 2026-11-06, the lighter fallback

`data-en-lighter="true"` drops the soft shadows and the lift and press movement, because those are what a small device may struggle with, and keeps everything else. It works by emptying four component variables rather than by a second set of rules, so nothing can drift out of step. The blur behind a dialog stays, as the issue keeps everything else; if that also proves costly it can be added.

## 2026-11-06, the root size token drives zoom

Enamel no longer sets the root font size, so 1rem stays the user's own text size. `--en-root-size` keeps its name and its job, scaling the whole interface, but through zoom, so it scales pixels too. At 100% it does nothing. Option A, chosen on #15, is kept in spirit: one setting still scales everything. It also means sizes in px are no longer a floor at other interface sizes: at 50% the 44px target is 22px, as with browser zoom.

## 2026-11-06, rem or px by one question

Should this grow when the user makes text bigger? The side padding of buttons, tabs and picker rows moved to px, since growing it would squeeze the text it holds. The gutter and inset tokens stay in rem, because they are Steam's measured values, also serve as vertical space, and hold up at 200% text; moving them would change every app's layout for little gain.

## 2026-11-06, the Overview page was edited by hand, with the designer's permission

For this issue only (#18, question 2): a new section, the guideline wording, and the few words the new look made untrue ("white fill", "3px wide"). Nothing was regenerated and nothing already there was restyled. Other old figures on that page are left alone, as they were before.

## 2026-11-05, stat panel, stat pair and note

**A stat panel is one item for screen readers through `role="img"` and a label** (#17). The spec asks for each panel to be read as one item, "124 movies, SD card › Films". This role treats everything inside as one item and carries that exact text, comma included. The cost is that some screen readers add "image" or "graphic" after it, and the app has to write the label.

**A "Not set" panel's second line says which kind it is.** Two panels that both say only "Not set" can't be told apart, by eye or by screen reader, so the line under it names the kind ("Movies"), and its label says "Movies, not set".

**A pair stacks below two panels at 18rem each.** The minimum is `--en-c-statpanel-min`, 18rem, which holds a usual path such as "Internal storage › Videos" on one line. It is a wrapping container with no query, so it follows its own space.

**The number uses the title size.** Enamel's heading and body sizes are the same, so only the title size makes the number read as large.

**The note uses soft text only.** The spec allows soft or muted. One colour keeps every note alike, and soft reads better at the small size. No variant was added.

**The › is part of the text.** Enamel has no separator token or class, and every existing example writes it as text.

**Two component variables, no tokens.** `--en-c-statpanel-min` and `--en-c-note-gap` hold the two sizes no token gives. The new classes follow `.en-steplabel` in joining their words.

**The satin surface waits.** The spec gives a stat panel the satin surface once Enamel's own look lands. That look isn't in the repo yet, so the panel uses the plain raised surface like every other raised surface today.

**Style guide paragraphs leave notes alone.** The site's paragraph style no longer reaches a note, so it shows exactly as in an app. Apps see no change.

## 2026-10-30, five small components for onboarding

**The error style is white text after a red disc** (#16). Enamel's red is too faint as text on the greys (about 3.4:1 on a row and 2.2:1 on a focused row, where text needs 4.5:1), so a message inside a row is white, bold small text, and the red is carried by its icon: a filled red disc with a dark exclamation mark (about 4.2:1, where a graphic needs 3:1). It reads the same on a focused row and on a row that isn't.

**A message is a live region that waits in the row.** Screen readers announce a polite live region reliably only when text arrives in one that is already there, so the message element stays in the row, empty, and takes no space until the app puts the icon and text in it. Showing and hiding it, and moving focus, is the app's job.

**The two group bands differ by fill and by icon.** The filled band, with a drive, is for storage on the device itself; the outlined band, with a card, for storage that can be taken out. The outline is drawn as thick as the icon's line (`--en-c-icon-stroke`) in the muted grey, so it passes 3:1 against the page. Both icons are Enamel's own drawings.

**The badge only changes colour.** Muted soft text in capitals on the control grey; on a focused row or a selected tab, which are that grey themselves, it turns to the page colour. Its size never changes, so neither does its row or tab. A badge that doesn't fit beside a row's title or a tab's label moves under it, so the title keeps whole words.

**Numbered steps reuse the glyph's size.** Each number sits in a round mark as big as a button glyph (`--en-c-glyph-size`), on the control grey rather than the glyph's white, so it can't be taken for a controller button.

**Nothing new in the tokens.** All five use existing tokens and component variables, so no token or variable was added. The new classes are `.en-steplabel`, `.en-band` (with `.en-band--outline`, `.en-band__name`, `.en-band__count`), `.en-badge`, `.en-row__message` and `.en-steps`, named like the existing ones.

**Style guide headings leave components alone.** The style guide's own heading style no longer reaches headings that are components (the group band and the picker's question), so they show exactly as in an app. Apps see no change.

## 2026-10-29, the interface scales from one root size

**Every size follows one root size, and nothing reads the screen.** Chosen: option A on #15, because Kettle Video's sizing report found that Firefox draws one to one on both reference devices, Steam Deck (SteamOS) and Retroid Pocket Nova (Armada), and that Steam itself doesn't scale by the screen's height (on the taller Retroid Pocket Nova it is about 4% bigger, where height would have made it 20% bigger). So Enamel keeps every size in rem, and the root size is the page's root font size. The components stylesheet sets it from a new token, `--en-root-size`, at 100%: the browser's own font size, exactly as before. An app that needs the whole interface bigger or smaller sets that one token on `<html>`. A percentage of the browser's font size, rather than a multiplier inside every token, keeps every token's value readable and keeps a larger browser font working the same way.

**Lines don't scale.** Hairlines, the focus ring, corners, the icon stroke, the backdrop blur, shadows and the 44px touch target stay in px. Everything else that was in px (the toggle's padding, the progress tracks, the L1 and R1 glyph's corners, the side menu's focus bar) now follows the root size in rem.

**Every size except text is a multiple of 4px at 16px per rem.** Sizes the report didn't measure were moved to the nearest multiple of 4: the glyph 32, the "new" dot 12, the toggle 60 by 36 with a 4 padding (its 28 thumb unchanged).

**No device preview in the style guide.** The issue asked for a preview switch at another device's screen size, but CLAUDE.md doesn't let the style guide name a device or a screen size, and with nothing reading the screen that preview would show the same sizes. The token reference shows each size's pixels at the normal font size instead, and the Resize page's frames cover narrower, shorter and wider spaces.

## 2026-10-29, Gaming Mode measured larger than Enamel's old sizes

**Enamel's sizes are raised to Steam's Gaming Mode** (#15). Kettle Video's sizing report (both of its measuring passes) measured Steam next to Kettle Video on the same screens: Enamel's rows were about 12% shorter, its text about 17% smaller and its buttons about a quarter shorter, and none of that came from scaling. Every measured size is now the report's baseline: rows 64, rows with a control 96, buttons 60, body text about 24, caps 17, small text about 18.7, the page title about 33, the list inset 20, the picker inset 24, tab padding 28, the side menu item 72 with an 8 focus bar and a 360 width, the large tile up to 452, tiles 20 apart, list rows 12 apart, and an icon 16 from its text. The hint bar, the picker row, the button padding, the list gutter, the section heading and the gap between hints already matched.

**New tokens, as #15 asked:** `--en-size-button`, `--en-size-row-control` (used by a row with a toggle or a button at its end), `--en-space-gutter-grid` (grids and shelves; lists keep `--en-space-gutter`), `--en-size-tile-portrait` (Enamel has no portrait tile component yet; this is the width one would use), `--en-space-icon` (between an icon or a button glyph and its text) and `--en-root-size`. Two component variables were added: `--en-c-menu-width` and `--en-c-shelf-gap`. Nothing was renamed or removed.

**Rounding follows the report.** The report rounds each Steam size up to a multiple of 4. Where Steam was within a pixel of Enamel, that alone moves Enamel's size: the list inset (18 to 20), the picker inset (21 to 24) and the tab padding (24 to 28). They follow the report, as asked on #15.

**The hint bar's labels stay at the small text size.** The report's "caps labels" came from the hint bar, whose labels use `--en-text-small`, not `--en-text-caps`. At the new small size they measure close to Steam's (about 18.7 against Steam's about 17 to 19.5, depending on the reading); `--en-text-caps` is still raised to the report's 17 for the other caps labels.

## 2026-10-28, checks scale with the issue's size

**Why.** A retro of the first 13 issues: test-checker never failed anything (its value was the tests it wrote), the reviewer's failures on medium issues were tidy-ups that cost a whole round, and the full check found nothing in four runs. Kettle Video's retro agreed, and added that re-running the agents after a pause never found anything. So the builder writes the tests, S and M go to the reviewer alone, and only L gets test-checker and the full check. The rules are in CLAUDE.md ("Sizes", "Checks by size") and `.claude/commands/next.md` ("Size and path").

**What "screen", "launch" and "data" mean here.** The sizes were written for the apps. In this repo a screen is a component or a style guide page; launch is the style guide launcher and `tools/serve.py`; there is no data folder or settings file, and tokens take their place in the list that turns an S into an M.

**An item that can't be split stays one L.** /draft still splits an item into one issue per feature or screen, but a change across the design system that isn't useful in pieces is one `size:L` issue rather than several pieces that only make sense together.

**The reviewer may commit, in a narrow lane.** To fix tidy-ups itself, the reviewer can now edit tests, tools, scripts, the workflow's commands and agents and the hand-written docs, and make one `WIP issue-N:` commit on an issue branch; the guard refuses a commit on `main` and any edit to tokens, components or the style guide pages, whose tidy-ups come back to the builder instead.

**A bundle still lands as one commit per issue.** Each bundled issue's work ends with a marker commit on the shared branch, and the merge rebuilds `main` one issue at a time from those markers, so every issue keeps its own `Refs #N:` commit.

**A series' follow-up goes straight to Ready for dev.** It only fixes what the designer already approved, and in Drafted it would hold the whole series in Building until the designer moved it.

**/tidy keeps both agents.** Its improvements are tests written by test-writer, which is exactly where test-checker earns its place.

## 2026-10-28, a faster focus check; the quick check aims for under 2 minutes

**The focus and motion probe settles motion instead of waiting it out.** After recording each example's motion, the probe used to wait nearly half a second, so a page of about 58 examples took about 30 seconds in each motion mode. It now finishes every running motion at that point: this example's focus and the previous one's leaving, both already recorded. Run both ways on every page, in full and reduced motion, every result was identical (each look, every motion recorded, every pulse end, every reduced-motion finding); only the pulse-restart times varied by the browser's usual fraction of a millisecond, far inside their 100 ms limit. A page now takes about 5 seconds per mode. The slowest quick check (a change to the checker itself, so every page) fell from about 5 minutes to about 1 minute 30 seconds. A component change's quick check, which took about 2 minutes 40 seconds, checks fewer pages than that, so every quick check now fits in 2 minutes. The complete check gains the same per page.

## 2026-10-27, renamed to Enamel for the public launch (0.7.0, #13)

**The design system is called Enamel.** A thin coat of colour over a solid base, as the one accent sits over Steam's own baseline. The prefix changed now (#12), while one app uses it and the version is below 1.0, so the cost of the break is one switch issue in Kettle Video. Both parts ship together as 0.7.0, marked breaking, with MIGRATION.md listing every old name.

**"Kettle" alone stays.** The shared Kettle board, Kettle Video and the Kettle wordmark keep their names. The token source label "Kettle" (this system's own choice) is now "Enamel", and the sample sentence in the picker demo ("Only Kettle's list changes") stays, since it is Kettle Video's own wording.

**What keeps the old name, and why.** The local folder stays where it is, and Kettle Video keeps its copy in a folder with the old name until its switch issue; the check allows exactly that folder spelling. The progress-comment marker the workflow uses (`kettle-progress`) stays, because the progress comments already on GitHub are found by it. Old dated history entries keep the names they were written with.

**The repo moved to `enamelware/enamel`.** GitHub forwards the old address. The board settings name the new repo, because the board script picks this repo's cards by it.

## 2026-10-27, the names move to the en prefix (part 1 of the rename to Enamel, #12)

**Every public name takes the `en` prefix, and the main files take the new name.** Tokens and component variables (`--en-…`), component classes (`en-…`), the two state attributes (`data-en-accent`, `data-en-motion`), and the behaviour script's global (`EnamelUI`) and events (`en-select`, `en-cancel`). The animation names and the two properties the script keeps on elements follow, so nothing in the system is left with the old prefix. The files are `tokens/enamel.css`, `components/enamel-components.css` and `components/enamel-components.js`, and the tokens module in tools/ is `enamel_tokens.py`. No value changed. This breaks apps on purpose, while Kettle Video is the only one and the version is below 1.0; it ships together with part 2 (#13) as one breaking version.

**MIGRATION.md is written from the rename itself.** `tools/build_migration.py` holds the rename's rules and writes MIGRATION.md from the names the system has now, each with the old name the rules give back, so no renamed name can be missed and rebuilding changes nothing. That script, MIGRATION.md and the history entries dated before this one are the only places the old names stay; `tests/test_old_prefix.py` keeps it that way.

**Source notes follow too.** Wherever this system's own tokens are named next to the Steam values they match, the token names are now the new ones, so a reader can find them.

**Brand words wait for part 2.** "Kettle" in titles, headers, page markers, the style guide launcher and the repo name are renamed by #13, not here.

## 2026-10-21, a release is a written changelog entry and a pushed tag (#10)

**Released means tagged.** Kettle Video's check compared its copy with `main`, so it failed whenever a version was being built over several issues, even though Kettle Video was on the version it had been told to use. From now on a version counts as released only when its changelog entry is written and its annotated tag (`v` plus the version) is pushed, and an app compares its copy with the files at the tag for the version it records. The issue that finishes a release tags its `Refs #N:` commit on `main` (next.md step 9). Tags are pushed one at a time with a plain push and never moved or deleted, because apps rely on them; a mistake is fixed by releasing the next version.

**Each changelog entry says who should adopt it and when.** The older entries now say what Kettle Video did with them: it started at 0.3.1, went from there to 0.5.0, and goes from 0.5.0 to 0.6.0.

**Past versions are tagged from v0.3.0, and v0.6.0 is on the commit that released it.** Chosen on #10, because an app that compares its copy with a tag must find the files it adopted. v0.3.0 to v0.5.1 are on the one commit that set each version, the rule Kettle Video's check used until tags existed, so it gets the same files. v0.6.0 is on the commit that finished 0.6.0, not the earlier one where VERSION first said 0.6.0 part-way through the series: an app that adopts 0.6.0 gets the finished files. 0.1.0, 0.2.0 and 0.2.1 have no changelog entry and no app ever used them, so they have no tags.

## 2026-10-21, a check for devices and screen sizes; 0.6.0 ships (#6)

**A structure check keeps the responsive rule.** `tools/check_guide.py` now fails if a device name, an aspect ratio or a screen size appears in `tokens/`, `components/`, the style guide pages and their styles in `docs/` (the Overview page included), `DESIGN.md` or `README.md`, exactly the files agreed on #2. It needs no browser, so it runs on every issue. The history, the workflow files and `NOTICE.md` are not read. The trademark line and the tile frame's 16:9 picture shape (in the tile frame's own rule, or on a line about the tile frame) are allowed.

**It looks for screens, not numbers.** A ratio counts only when it is a known screen shape (16:10, 4:3, 16:9, 21:9 and the like, either way round, or the same as a decimal in `aspect-ratio`), so a contrast ratio such as 4.5:1, a time such as 19:15 and a fraction in `calc()` pass. A screen size is two pixel sizes joined by "by", "x" or "×", a resolution name (1080p, 4K), a size in inches, a pixel size followed by "screen" or "display", "at 1280" with a common screen width, or a media query on the device or the orientation, or in px at a common screen width or height. A font weight of 800 or a width given in rem with its pixels ("20rem wide (320px)") passes. A time that happens to read 16:10 would be a false alarm; none is in the checked files.

**DESIGN.md's smallest box gives its pixels one at a time.** The rule said "(320 by 240 at the browser's normal font size)", which reads as a screen size. It now says "(320px wide and 240px tall ...)", like the Resize page's labels. The rule and the box are unchanged. Nothing else was found: #3 and #4 had already removed every device and capture size, and the Overview page needed no change beyond the sentences agreed on #2.

**0.6.0 ships.** Its changelog entry now says what every app must do, that nothing was renamed or removed, and that Kettle Video should adopt it now. Its git tag comes with #10.

## 2026-10-21, the picker and toast clear the hint bar however tall it is (0.6.0, #9)

**A small piece of the behaviour script measures the hint bar; CSS alone could not do it robustly.** Since #4 the hint bar only has a minimum height and wraps, but the picker's layer and the toast are fixed in place and stopped one minimum bar height above the bottom. CSS has no way to give a fixed element another element's height. Anchor positioning could place them against the bar, but it is too new to rely on in every Firefox the apps may run on, and with several hint bars on a page (the style guide has dozens) each picker would need its own anchor name. Making the bar's height fixed again would bring back cut-off hints. So the stylesheet places both against a new component variable, `--kt-c-hintbar-height`, which defaults to `--kt-size-bar` (exactly the old placement, so the styles still work without the script), and the behaviour script keeps it in step with the real bar using a ResizeObserver, which reports a new height before the next paint, so nothing is ever drawn over the bar. A MutationObserver picks up hint bars added later. The script still sets no colour or timing; this one measurement is written in its header and in DESIGN.md.

**The variable goes on the hint bar's parent element.** The picker dialog and the toast inherit it from there, so a page with several screens (the style guide's frames, a split view) gets the right height in each, and an app whose hint bar is directly in `<body>` (as Kettle Video's is) covers its pickers and the toast the script makes in `<body>`. One hint bar per parent. No token was added and no name changed.

**A hidden hint bar keeps the old one-bar gap.** When an app hides its hint bar (not drawn at all, for example during playback) or removes it, the script takes the variable off the bar's parent, so the picker's layer and the toast stop `--kt-size-bar` above the bottom, exactly as before #9. Only a hint bar that is showing moves them, to its real height. Chosen on #9 ("1 is fine"), because apps that hide their hint bar then see nothing new; measuring a hidden bar as 0 tall would have dropped the layer to the bottom of the screen and put the toast in the corner.

**The browser check covers one-line and two-line bars.** In every frame from the smallest supported box to very wide, the picker's layer must meet the top of the hint bar and the toast sit just above it, with Select and Back on one line and again with Select and Cancel and, in wider frames, more hints until it wraps onto two lines; the toast must follow the bar when it changes height while showing, and with the bar hidden the layer and the toast must keep the one-bar gap. This runs in full and reduced motion and with a larger browser font. The same rule applies to every frame on the Resize page.

## 2026-10-20, the Resize page (0.6.0, #5)

**A style guide page for seeing every component at any size.** `docs/resize.html`, generated from `tools/resize_page.py` like the Components and Motion pages, is in the left menu of every page. Each component sits in a frame resized by dragging its corner (the browser's own resizable box), and a row of fixed frames shows them at set widths. Plain HTML and CSS; the live picker and toast use the same behaviour script as the Motion page. A live picker is modal, so it covers the whole window, as it covers the whole screen in an app; the picker drawn in its frame shows how it fits a smaller space.

**Fixed frames are labelled by width only, in rem with the pixels at the browser's normal font size** ("20rem wide (320px)"), never by a device or a ratio. Their widths are the ones the browser check already puts the components in, from the smallest supported box (20rem) to 150rem, so the page shows what is checked.

**A frame's edge is drawn as an outline, so the components get the whole labelled width.** The page sets its text size on the body only, so 1rem on it is the browser's own font size and a frame labelled 20rem really is 20rem.

**The frames use two hints, Select and Back, as the smallest supported box does.** At exactly 20rem, a bar with Select and Cancel wraps onto two lines, and the picker and the toast, which then sat one bar height above the bottom, ran 12px over it; the same happened when a frame was dragged narrower than 20rem. That was a gap in the components, not fixed here: #9 fixed it (see its entry above), before #6 ships 0.6.0. The frames keep Select and Back, and since #9 the narrowest fixed frame also shows Select and Cancel on two lines. The browser check now fails if an open picker or a toast runs over a hint bar in any frame on the page.

## 2026-10-20, text and spacing in rem, every other component, the smallest supported box (0.6.0, #4)

**Text and spacing follow the browser's font size and grow a little on very wide pages, exactly as agreed on #2.** Each growing token is one `clamp()`: its base size in rem, then a straight line that reaches a fifth more at a page 160rem wide, starting at 100rem. The line is written as rem plus vw (for example `1.25rem + 0.625vw` for the title), which is the only way a token can follow the page's width; the numbers are worked out so the growth starts and stops at those widths in rem whatever the browser's font size. Gap and tight are plain rem; row and hint bar are plain rem used as minimums. The picker and toast detail text is 17/15 of the small text, so it grows with it without a screen unit in the components file. No token was added, renamed or removed.

**Tiles take their width from their shelf.** The shelf is a size container; a tile is two fifths of it and a large tile three quarters, each between a narrowest size (10rem, 12rem) and today's size (16rem, 28rem), so at the normal font size a roomy shelf looks as before and a narrow one shows smaller tiles instead of cutting them. The shelf's padding is worked out from the widest large tile (a new `--kt-c-tile-large-max`), and the same amount is its scroll padding (a new `--kt-c-shelf-room`), so a focused tile scrolled into view keeps its thick ring and growth inside the shelf at any size. Both new names are component variables, which may be added.

**Wrapping instead of cutting.** The hint bar and tabs wrap onto another line, and heights that held text (hint bar, tab, side menu item, icon button) became minimums, so a larger font makes them taller rather than spilling. Hairlines, the focus ring, the progress tracks and the 44px touch target stay in px, as the audit said.

**The smallest supported box is 20rem by 15rem, as agreed.** Measured in Firefox, a list row with its title and a focused toggle above a hint bar with two hints needs about 18.8rem by 11.75rem (the same in rem with a 24px browser font), so the agreed box fits it with room to spare; the height especially is generous. The box stays 20rem by 15rem, as agreed, and is written into DESIGN.md as a content rule. The browser check confirms it at both font sizes, and that a smaller box scrolls instead of overlapping.

**Matched values name no device.** The tokens say they are matched to Steam's Gaming Mode; DESIGN.md's source label and the token reference say the same, without naming a device.

**The style guide's menu breakpoint is named by what it does.** The menu moves above the page when the menu (17.5rem) and the narrowest readable page (38.75rem) cannot sit side by side, written as 56.25rem, the same 900px at the normal font size. Its layout widths are in rem.

## 2026-10-19, picker, toast and action bar adapt to their space (0.6.0, #3)

**The picker's limits come from its dialog, not the screen.** `.kt-dialog` is a size container, and the picker's narrowest and widest sizes are a quarter and two thirds of the dialog's inner width (`25cqi` and `66.667cqi`). The values were measured as a quarter and two thirds of a whole screen; inside a full-window dialog that is nearly the same, and inside a smaller frame (a style guide example, a split view) the picker now follows the frame. A picker used outside a dialog falls back to the browser's viewport, as before.

**The toast hugs its text, up to 28rem.** The toast width matched to Steam's Gaming Mode (448px) becomes its limit, written as 28rem so it is 448px at the browser's normal font size and grows with a larger font. It also never grows wider than its space less one gutter, so it leaves a margin on a narrow window. No token was added: the limit stays in the existing `--kt-c-toast-width`, whose meaning changes from "the width" to "the widest".

**The action bar wraps.** As agreed on #2, its buttons move onto a new line and the bar gets taller; a button alone wider than the bar wraps its own label. No label is ever cut short, so its full name is always both on screen and given to screen readers.

**The stylesheet names no capture.** The picker and toast values are matched to Steam's Gaming Mode, and the stylesheet names no device or capture size. The tokens' comments follow in #4.

## 2026-10-19, the responsive rule

**No layout is tied to a screen size, a device or an aspect ratio.** This replaces the rule "Layouts must work at 16:10 and 4:3." Layouts adapt to the space they are given (relative units, min(), max() and clamp(), intrinsic sizing, wrapping, and container queries, so a component responds to its own box rather than to the whole screen). Breakpoints, where needed, come from the content and are named by what they do, never by a device. Devices are for testing, never targets. No file names a capture size or a device as the source of a value. The rule is in CLAUDE.md (Hard rules) and DESIGN.md Part 2, and the style guide copies it. The whole proposal was accepted on issue #2; the answers, which the rest of the responsive series (#3 to #6) builds on:

- **Text and spacing are written in rem, with capped growth.** At the browser's normal font size every size stays where it is today; a larger browser font makes them larger. Above a page width of 100rem they grow by at most a fifth, reaching the limit at 160rem: title 1.875rem to 2.25rem, heading 1.5rem to 1.8rem, body 1.25rem to 1.5rem, small 0.9375rem to 1.125rem, caps 0.8125rem to 0.975rem, picker and toast detail text 1.0625rem to 1.275rem, gutter 2.25rem to 2.7rem, inset 1.125rem to 1.35rem. Gap 0.75rem and tight 0.25rem do not grow. Row and hint bar become minimums of 3.5rem and 3.75rem. No new tokens. The values change in #3 and #4, not here.
- **When the action bar runs out of room, it gets taller.** Buttons wrap onto a second line and every label stays readable. Cutting labels short was turned down: on a controller there is no pointer to reveal the rest of a cut-off label.
- **The smallest supported box is 20rem wide by 15rem tall**: a list row with its title and the hint bar fit without overlapping, every focus ring stays fully visible, and the hint bar shows at least two hints on one line (more wrap). Below that the page scrolls. #4 writes this into DESIGN.md and measures it in Firefox.
- **Sources name no device**, from #3 and #4: the device and capture-size comments in the tokens and components files go, and each value is simply labelled as matched to Steam's Gaming Mode.
- **The new check (#6) covers** `tokens/`, `components/`, every style guide page and its styles in `docs/` (the Overview page included), `DESIGN.md` and `README.md`. It leaves alone `CHANGELOG.md` and `DECISIONS.md` (history), `CLAUDE.md`, `.claude/` and `scripts/` (they name the test devices) and `NOTICE.md`. The trademark line and the tile frame's 16:9 picture shape are always allowed.
- **The Overview page's sentences follow the rule.** Its rule now reads "Layouts adapt to the space they are given, never to a screen size, a device or an aspect ratio.", and "A small set of measurements, matched to Steam Deck screens." no longer names the device. Its measurement labels change with the values in #3 and #4. Its drawn home screen stays as it is: a fixed picture of an example screen, not a component.

No token, class, state attribute or script function changed, and apps see nothing yet, so there is no version bump.

## 2026-10-19, the toast fades out in place (0.5.1)

**The toast now leaves by fading out where it is, instead of sliding back out to the right.** This replaces the 0.5.0 choice ("slides out, as first specified"). Steam's own toast fades out in place: in Gaming Mode it fades over 300ms with the same curve it slides in with. Following Steam's motion is the rule everywhere else, so the toast follows it too. It still slides in from the right. The fade uses the existing tokens, `--kt-motion-slow` and `--kt-ease-enter`, so no token was added; the leaving state `data-closing="true"` and the script's timing are unchanged. In reduced motion it still simply disappears. The old slide-out keyframes stay in the stylesheet, unused, so nothing an app might use is removed.

## 2026-10-19, app names

**Kettle apps are named Kettle plus their medium, with no verbs.** Kettle Watch is now Kettle Video, and Kettle Listen is now Kettle Audio. Current docs, the style guide and the workflow files use the new names; older entries below keep the names used at the time. Only the names changed: no token, class, state attribute, file or folder was renamed, and Kettle Video's repo keeps its old folder and repo name.

## 2026-10-14, action bar, picker dialog and toast (0.5.0)

**kettle-ui now ships one small behaviour script, `components/kettle-components.js`.** The picker dialog and the toast need behaviour: focus kept inside, Up and Down stopping at the ends, select, cancel, focus returned, and the toast's timer and one-at-a-time rule. Without a shared script every app would write it again, slightly differently, and the style guide needed it for its own demos anyway. It is plain JavaScript with no dependencies and no build step, knows nothing about controllers, and only sets state attributes. The CSS still works without it: a picker or toast written by hand in HTML looks right even if the script is never loaded. Its functions and attributes are part of the system, so renaming one is a breaking change.

**Inside a picker dialog the focused row fills white; rows on a page lift.** Steam fills white in dialogs and lifts on pages. A white bar moving down a long list would be too strong, so list rows keep lifting to the control grey; in a short picker over a darkened page, the white fill makes the choice unmistakable. On white, the title and description both use the dark focus ink, because muted or soft text on white would fail contrast.

**Where Steam's Gaming Mode and the existing values disagree, Steam's value wins, as a component variable.** Picker rows are 72px or 96px (the row token is 56px), text starts 21px in (the inset token is 18px), descriptions and toast text are 17px (no type token), and the toast is 35% of the screen wide. Colours within one step of a token use the token: rows #23262F are `--kt-surface-raised`, the current choice #3D434F is `--kt-surface-control`, the toast #0D141C is `--kt-surface-page`. The gap before Cancel uses `--kt-space-tight` (4px) for the measured 3px. The action bar keeps the system's button (`--kt-surface-control`) rather than Steam's #46494E, so there is one button style.

**Dialog and toast motion follow Steam's.** The darkened, blurred layer (Steam's own 85% black and 3px blur) appears at once; the panel fades in over 500ms with the standard curve, as Steam's dialogs and menus do (`--kt-motion-dialog`, added, matched to Steam's Gaming Mode). Steam's dialogs have no closing animation, so closing mirrors opening. The toast slides in from the right over 300ms with `--kt-ease-enter`, as Steam's does, and, as first specified, leaves the same way; Steam's own toast fades out in place instead.

## 2026-10-10, motion tuning (0.4.1)

**The focus ring follows Steam more closely.** It breathes with Steam's own in-and-out curve (`--kt-ease-pulse`, ease-in-out), so it dims and brightens smoothly. On focus it appears 12px thick and narrows to its width over 400ms, as in Gaming Mode (`--kt-focus-ring-start`, `--kt-motion-ring`), instead of fading in; the narrowing uses `--kt-ease-standard`, since Steam's plain "ease" has no token. The breathing starts once the ring has narrowed and still ends about five seconds after focus arrives (5.2 seconds). In reduced motion the ring simply appears.

**A tile grows over Steam's 300ms and returns over `--kt-motion-fast`.** `--kt-motion-slow` is now 300ms, matched to a tile moving towards the viewer on focus in Gaming Mode, replacing Kettle's 360ms. The progress fill also uses it and now glides slightly faster.

**Steam's sheen is left out on purpose.** A focused Gaming Mode tile also has a light sheen sweeping across it once. Kettle leaves it out because motion marks focus or a change of state only, and the ring already marks focus.

**The side menu keeps its bar and glow** instead of Steam's 10% growth of the focused item, which has no token and would push past the menu's edge.

**Rows fade over `--kt-motion-fast`** instead of Steam's 0.5 seconds, so focus stays quick to follow when moving through long lists.

**The two Settings greys match Steam.** In Gaming Mode's settings, the content column is #1A1C21 and the page list column is #2B2D33. Both are one step from the values first matched (#1B1C21 and #2C2D32), so no token was changed.

## 2026-10-10, motion (0.4.0)

**Motion values match Steam where found.** Where Gaming Mode has a clear match, the token matches it, so moving into an Enamel app feels familiar: a focused tile returns over 100ms (`--kt-motion-fast`); the toggle thumb and slider handle move over 200ms (`--kt-motion-medium`); tiles gain and lose focus with `cubic-bezier(0.16, 0.86, 0.43, 0.99)` (`--kt-ease-standard`); toasts slide in with `cubic-bezier(0, 0.73, 0.48, 1)` (`--kt-ease-enter`); a focused landscape tile shows at 1.024 times its size (`--kt-focus-scale`); one breath of the focus ring is 1.2s (`--kt-pulse-duration`) and dims it to 0.4 of its strength (`--kt-pulse-min`). Progress bars have no single duration in Gaming Mode, so `--kt-motion-slow` stays Kettle's 360ms.

**The pulse stops after about five seconds.** Gaming Mode's ring breathes 20 times (24 seconds). Kettle's breathes `--kt-pulse-count` times, 4, so it ends 4.9 seconds after focus arrives and then rests fully visible. This is a Kettle decision, whatever Steam does.

**Where Steam moves differently from the original motion spec, Kettle follows Steam.** A focused toggle shows its ring at once and does not breathe, and a button's focus fill changes at once, as in Gaming Mode. The side menu keeps its own bar and glow motion: Gaming Mode grows the focused item by 10%, which has no token and would push past the menu's edge.

**Reduced motion is honoured from the device and can be forced by an app.** `prefers-reduced-motion: reduce` or `data-kt-motion="reduced"` removes the pulse, the growth and every slide; colour fades stay at `--kt-motion-fast`, and focus is exactly as visible. `data-kt-motion="full"` on `<html>` forces full motion, for apps with their own setting. Gaming Mode itself keeps its focus ring breathing under both its own Reduce Motion setting and the device preference; Kettle does not copy that.

**Performance was deliberately not considered.** Motion animates whatever properties read best (transform, width, margin, outline colour, inset). This is to be checked on the reference devices, Steam Deck (SteamOS) and Retroid Pocket Nova (Armada), before Kettle Watch adopts this version.

## 2026-10-09, MIT licence (0.3.1)

**Kettle UI is MIT licensed, so the system can be reused freely and included in the GPL apps.** MIT code can be combined into a GPL-3.0-or-later app such as Kettle Watch.

**The Kettle name and wordmark are kept separate from the code licence.** The MIT licence covers the code and documentation only; `NOTICE.md` says so.

## 2026-10-09, independence from apps

**This repo stays independent of any app; apps depend on it, never the other way round.** Kettle Watch (in its own repo, in a folder next to this one) keeps an unmodified copy in its `vendor/kettle-ui/` folder and updates it with its own sync script after a new VERSION here. Nothing here reads, writes or refers to an app's files. Gaps an app finds are fixed here first, then the app re-syncs.

## 2026-10-09, the accent becomes a slot (0.3.0)

**Menus, the Components page and tab focus are as recorded in the 0.2.1 entry below.** Each page's menu is written with its own page marked, so it works without scripts. The Components page is generated from one source per example. Tabs get a keyboard-only focus ring.

**The accent is a slot.** Components use only the active accent: `--kt-accent`, `--kt-accent-ink` and `--kt-accent-glow`, whose names do not change. An accent is two values, a colour and its ink, plus a passing accent check: 4.5:1 on the page and on rows, 3:1 on the control surface, its ink 4.5:1 on it, and at least 25 (CIE76 Delta E) away from green, yellow and red. `data-kt-accent="<name>"` on `<html>` or on any element switches it.

**The glow is calculated from the active accent.** `--kt-accent-glow` is the active accent at 42% strength, mixed with `color-mix`, which renders correctly in Firefox on the Steam Deck (SteamOS). It and the focus ring are declared again on every `[data-kt-accent]` element, so they follow the accent chosen there instead of inheriting the default.

**Coral is the default; Sage is an example alternate, not a shipping decision.** Sage (#B7CC94, dark ink) is there to prove the slot works and passes the check.

**Still open: whether Kettle tools share one accent or each have their own.**

## 2026-10-09, tidy-up (0.2.1)

**Each page's menu is written with its own page marked, so it works without scripts.** The build script writes every style guide page's menu with that page already marked `aria-current="page"` and only its own sections listed. The menus are no longer identical across pages. `docs/site.js` only marks the section in view while scrolling.

**The Components page is generated from one source per example.** Each example's HTML is written once, in `tools/components_page.py`. The build script writes both the live example and the escaped "HTML to copy" from it, so they cannot differ.

**Tabs get a keyboard-only focus ring.** On a controller, tabs are switched with L1 and R1 and still show no focus. For keyboard use, `:focus-visible` (but not `data-focused`) shows the accent ring, as on a tile. This replaces "tabs have no focus style" from the entry below.

## 2026-10-09, first components (0.2.0)

**State comes from standard attributes.** Components read `aria-selected`, `aria-pressed`, `aria-current` and `disabled` instead of extra classes, so the markup that styles a component is also the markup that tells assistive tools its state.

**Focus works on `:focus-visible` and on `data-focused="true"`.** Keyboard focus shows on its own. Apps that move focus themselves (for example with a controller) set `data-focused="true"`, and the style guide uses it to show focus in static examples.

**A primary button only shows the accent when focused, as SteamOS does.** Unfocused, it looks like any other button. This keeps the accent rare and matches Gaming Mode.

**Tabs have no focus style, because L1 and R1 switch them.** Focus never lands on a tab during controller use, so a focus style would never be seen there.

**The style guide menu is built from the system's own side menu.** Its left menu uses `.kt-menu`, so the guide uses the component it documents. The menu is written into every page by `tools/build_styleguide.py`, from one list, so it is the same on every page.

## 2026-10-08, overview page and contrast rules

**The overview is the front door; the token reference is the catalogue.** `docs/overview.html` is the readable introduction: what Kettle looks like and why, written by hand. `docs/index.html`, now titled "Token reference", is the complete catalogue of every token, generated from `tokens/kettle.css`. Each page links to the other.

**No accent-coloured text on the control surface.** Coral on `--kt-surface-control` measures 3.98:1, below the 4.5:1 that text needs. Status text in coral stays on the page or on a row, never on a control or a focused row.

**Muted text steps up on a focused row.** Muted text on `--kt-surface-control` measures 3.12:1, also below 4.5:1. When a row is focused and lifts to the control surface, the muted text inside it switches to `--kt-text-soft`, which measures 5.13:1 there.

## 2026-10-08

**Baseline greys match Steam's Gaming Mode.** The seven greys, the three status colours, the four shadows, the 2px corner, the 12px gap, the 10px focus space and the 1.4 line height are matched to Steam's Gaming Mode, so an app sits naturally beside it.

**The accent replaces Steam's blue, and nothing else changes.** Wherever Gaming Mode uses its blue, Kettle uses its accent. Every other part of the look (greys, status colours, shadows, spacing) stays as Steam has it, so Kettle tools feel at home on the Steam Deck (SteamOS).

**Focus has two styles.** Tiles and toggles get an accent ring (3px wide, 4px from the edge). Buttons and fields get a white fill with dark text. A focused row lifts to the control surface colour. Only one element shows focus at a time.

**The accent is coral, #EE8A72, with dark labels.** It was chosen over brick, sage, mustard and hot pink on contrast. Labels on the accent use the darkest grey (`--kt-accent-ink`), never white.

**System font only, nothing bundled.** Kettle uses the device's own font. No web fonts and no font files are shipped, so letter shapes differ between devices.

**Token names are version 0.** Names may change until Kettle Watch ships. Apps copy a dated version of the tokens, so a rename never breaks them silently.

**DESIGN.md exists so AI coding tools follow the same rules as people.** Its token tables are generated from `tokens/kettle.css` by `tools/build_design_md.py`, so the file and the tokens can't drift apart. The rules underneath are written by hand.

**The pill radius is a Kettle value, not a Steam one.** `--kt-radius-pill: 999px` was first specified as part of the Steam baseline. Steam's Gaming Mode only uses 1px, 2px and 3px corners, so it moved to the brand group and is labelled as Enamel's own choice (then called Kettle).
