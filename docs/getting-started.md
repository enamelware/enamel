# Getting started

Enamel is a design system for web pages that are used with a controller, a keyboard or a touchscreen and feel at home beside Steam's Gaming Mode: two stylesheets and one small script, with nothing to install and no build step. This guide adds it to any web page in a few minutes. It is also a page of the style guide, made from `docs/getting-started.md`.

## Loading Enamel

Enamel is three files, loaded in this order: the tokens stylesheet, the components stylesheet, then the behaviour script. Copy these three lines into the page's `<head>`. They load Enamel 0.16.0 from jsDelivr, a free public content delivery network (CDN) that serves files straight from Enamel's GitHub repo. The long number in each line is the full id of the commit that release's tag, `v0.16.0`, points at: it never changes, and jsDelivr serves it reliably, while it doesn't serve Enamel's shorter version addresses, such as `@v0.16.0`, at the time of writing.

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/tokens/enamel.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/components/enamel-components.css">
<script src="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/components/enamel-components.js" defer></script>
```

- **The tokens stylesheet** holds every colour, size, corner and timing as CSS custom properties starting with `--en-`.
- **The components stylesheet** draws the components: rows, buttons, a toggle, tabs, tiles, a picker, a toast and more. Their classes start with `en-`.
- **The behaviour script** opens and closes the picker and shows the toast. Everything else works without it.

**Loading from the CDN means each visitor's browser contacts jsDelivr** (`cdn.jsdelivr.net`), which receives the visitor's address and the page that asked. To keep every request on the project's own site, copy the files instead:

1. Download `enamel.css`, `enamel-components.css` and `enamel-components.js` from the [latest release](https://github.com/enamelware/enamel/releases/latest), or take `tokens/enamel.css` and the two files in `components/` from the repo at the version's tag.
2. Keep them together with Enamel's [`LICENSE`](../LICENSE) and [`NOTICE.md`](../NOTICE.md), and note the version beside them.
3. Link them from the page in the same order, with paths of the project's own.

From 0.17.0 on, each release carries the three files and the tokens as JSON; [Release files](release-files.md) describes them.

## The smallest page that works

A page needs the three files, a background and text from the tokens, and Enamel's components. This one shows a list with a toggle, a button and the hint bar along the bottom:

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Seed library</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/tokens/enamel.css">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/components/enamel-components.css">
<script src="https://cdn.jsdelivr.net/gh/enamelware/enamel@f5784b5f76179bc56193fc6211078b6ea443f86a/components/enamel-components.js" defer></script>
<style>
  body { margin: 0; background: var(--en-surface-page); color: var(--en-text);
    font-family: var(--en-font); line-height: var(--en-line-height); }
  main { padding: var(--en-space-gutter); }
</style>
</head>
<body>
<main>
  <ul class="en-rows">
    <li><button class="en-row">Runner beans <span class="en-row__meta">12 packets</span></button></li>
    <li><div class="en-row">Sowing reminders
      <button class="en-toggle" aria-pressed="false" aria-label="Sowing reminders"></button></div></li>
  </ul>
  <p><button class="en-button en-button--primary">Save the list</button></p>
</main>
<footer class="en-hintbar"><span class="en-hint"><span class="en-glyph">A</span>Select</span></footer>
</body>
</html>
```

[The example page](../examples/minimal.html) goes one step further, with a picker, a toast and a few lines of plain JavaScript that move focus with the arrow keys. Copy it as a starting point. The [Components page](components.html) has every component in every state, each with the HTML to copy, and [`DESIGN.md`](../DESIGN.md) has the rules for using them.

## Marking focus

Enamel draws focus clearly, because on a controller focus is the only pointer. It shows focus in either of two ways, and looks the same in both:

- **The browser's own keyboard focus.** An element focused from the keyboard matches `:focus-visible`, and Enamel styles it. Moving focus with `element.focus()` from a key handler counts too.
- **Enamel's focus attribute.** `data-focused="true"` on an element shows it as focused, whatever the browser thinks. It is for pages that keep track of focus themselves, for example to show focus after a tap or a click, which the browser doesn't mark. Only one element on a screen should have it at a time.

The example page does both: its arrow keys move the browser's focus, and it marks the focused element with `data-focused="true"`.

## Accent, motion and look

Three switches, each an attribute on `<html>`, or on any element for everything inside it:

- **Accent:** `data-en-accent="sage"` picks one of Enamel's named accents; coral is the default. A project can also use an accent of its own, without editing Enamel's files, by giving the accent and its ink in its own styles, after the tokens stylesheet:

  ```css
  :root { --en-accent: #7FB7E6; --en-accent-ink: #10243A; }
  ```

  The focus ring, the glow and the fills follow it, in both looks. The accent must still pass Enamel's accent check, so that text and focus stay readable: the Accents section of [`DESIGN.md`](../DESIGN.md) says what it asks, and from 0.17.0 on, `python3 tools/check_accent.py 7FB7E6 10243A`, run in a copy of the repo, checks any pair.
- **Motion:** Enamel follows the device's reduced-motion setting. `data-en-motion="reduced"` turns motion down whatever the device asks, and `data-en-motion="full"` turns it back on, for a page with a motion setting of its own. Focus is just as visible in both.
- **Look:** Enamel has two looks. The Enamel look, the default, has its own material: satin surfaces, a faint speckle, a cream focus fill on an accent underside, rounded corners and a lift. `data-en-look="baseline"` turns on the baseline look instead: flat and quiet, with a white focus fill, small corners and nothing that rises. Sizes, colours, motion and the accent stay the same.

![The example page in the Enamel look: a list, a focused cream button on its accent underside, and the hint bar.](getting-started/enamel-look.png) ![The same page in the baseline look: flat surfaces, small corners and a white focus fill.](getting-started/baseline-look.png)

## What Enamel does and doesn't do

Enamel does:

- **Style every component and its states,** from tokens, in the Enamel look or the baseline look, with any accent that passes the accent check.
- **Style and animate focus,** and turn every animation off in reduced motion.
- **Give the picker and the toast their behaviour** (the behaviour script): opening and closing the picker, keeping focus inside it, moving between its rows, and showing a toast for a few seconds, one at a time. The same actions are plain functions on `window.EnamelUI` for pages with input of their own.
- **Scale with the person's text size,** and adapt each component to the space it is given, never to a screen size.

Enamel doesn't:

- **Read controllers.** Each app reads its controller itself, for example through the browser's Gamepad API, or lets the system turn the controller into keys.
- **Move focus.** Enamel shows focus; each app decides where it goes next, as the example page does with the arrow keys.
- **Lay out screens or keep data.** It has no grid, no router and no storage, and it loads nothing from anywhere else.

## Pinning a version

Always load a fixed version, as the lines above do with the commit of `v0.16.0`, never a branch such as `@main`. Enamel's version is still below 1.0, so the name of a token, class, attribute or function may still change in a new version. A pinned page keeps working until it is moved to a new version on purpose.

To move to a new version, read its entry in [`CHANGELOG.md`](../CHANGELOG.md) first: it says what changed and what a project must change for any rename or removal. Then put the new release's commit id in all three lines. The release's tag on GitHub links to its commit, and in a copy of the repo `git rev-parse "v0.16.0^{commit}"` prints the full id these lines use, as it does for any tag. A version can only be loaded from the CDN once it is released, and released versions never change.

## Where to get it

- **The files:** the CDN lines above, or the [latest release](https://github.com/enamelware/enamel/releases/latest) on GitHub, which has every version's notes. Enamel isn't on npm, or in any other package registry.
- **The style guide:** [enamelware.github.io/enamel](https://enamelware.github.io/enamel/), with every token and component, in both looks.
- **The Penpot file:** "Enamel - Design System", with Enamel's tokens and components for designing screens before they are built. (Penpot link to come.) [Enamel in Penpot](penpot.md) says what it holds.
- **The source:** [github.com/enamelware/enamel](https://github.com/enamelware/enamel), where gaps and problems are filed as issues.

## Tested in

Enamel is checked in the browsers installed where it is built, and nothing else is claimed.

- **Firefox 153 (Linux, Flatpak):** every style guide page and the example page load with no errors, in both looks and in full and reduced motion. Focus shows on every component, the picker and the toast work, and the example's arrow keys move focus. Calculated colours (`color-mix()`), CSS zoom, container queries and `:has()`, which Enamel uses, all work.
- **Chromium browsers (Chrome, Edge and others):** untested. No Chromium browser is installed where Enamel is checked.
- **Safari:** untested.

What depends on newer CSS, for a browser that lacks it:

- **Calculated colours (`color-mix()`):** without them, the glow around a focused tile and the current menu item, and the darkened layer behind an open picker, don't show. Focus itself still shows. There is no fallback.
- **CSS zoom:** `--en-root-size`, which scales the whole interface, uses it. Without zoom, a size other than 100% does nothing. The fallback is the browser's own zoom, or the person's text size, which Enamel follows anyway.

## The notice

Enamel is released under the MIT licence ([`LICENSE`](../LICENSE)); [`NOTICE.md`](../NOTICE.md) covers the values matched to Steam's Gaming Mode and the names the licence doesn't cover. Enamel is designed to match Steam's Gaming Mode, and is not affiliated with Valve. It contains no Valve name, logo, icon, font or other asset, and every example in it uses invented content. Steam and Steam Deck are trademarks of Valve Corporation.
