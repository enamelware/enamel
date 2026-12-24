# Enamel in Penpot

Enamel has a Penpot file, "Enamel - Design System", for designing an app's screens before they are built. It holds Enamel's tokens as Penpot design tokens and every component in the style guide that Penpot can draw, with the same names as in Enamel, laid out like the style guide.

## The rules

- **The repo is the source of truth.** `tokens/enamel.css` and `components/enamel-components.css` decide every value. The Penpot file is updated from them after each Enamel release, never the other way round: nothing designed in Penpot changes Enamel until it is an issue here and built.
- **New components start in "Enamel - Explorations"**, a private file where they are tried. One that works becomes an issue in this repo; once it is built, it is drawn in the design system file.
- **The design system file holds no app screens and no app marks.** An app's screens and brand live in that app's own file. A usage example is added only when one is asked for.
- **Every difference from the code is marked.** A board shows a "Differs from code" tag with its reason wherever the file does not match the code, and the Read me page gathers them all. The list is also below.

## The Penpot set-up

Enamelware's Penpot team, "Enamelware", has three projects:

| Project | File | Who can see it |
|---|---|---|
| Enamel | "Enamel - Design System": the tokens and components, published as a shared library in the team | Public, through a View mode share link and the .penpot export with each release |
| Enamel | "Enamel - Explorations": new components being tried | Private |
| Kettle Video | "Kettle Video - App": Kettle Video's own screens, using the design system as a library | Private |
| Kettle Storage | none yet | |

An app's file uses the design system by connecting it as a library (Assets, Libraries, Connect). When the design system is updated, Penpot offers the update in the app's file.

## The pages

The pages follow the style guide's pages, in the same order, with one board per section and the same headings. A Read me page comes first.

On the Overview, Token reference and Components pages the section boards sit inside one outer board, named after the page ("Components sections"), which stacks them with a 120px gap. When a section grows, the ones below it move down, so sections never overlap. A new section goes inside the outer board, at its place in the order, never next to it on the page.

| Style guide page | Penpot page | Boards |
|---|---|---|
| (none) | Read me | Read me, Skipped sections, Differences from the code |
| Overview | Overview | Colour, Focus, Type, Space and shape, Baseline look |
| Token reference | Token reference | Colour (the contrast grid), "Satin, lift and speckle", Shadows |
| Components | Components | Hint bar, Tabs, List row, Tile, Button, Toggle, Progress, Side menu, Action bar, Picker dialog, Toast, Step label, Group band, Badge, Message in a row, Destructive row, Numbered steps, Stat panel, Note, Page speckle, Lighter fallback. Every section but Lighter fallback ends with an "In both looks" row, as in the style guide |
| Motion | none | |
| Resize | Resize | Resize by hand |
| App artwork | App artwork | The five images (empty templates at the real sizes, with the guides the artwork script uses) |

### Skipped

| Section | Why |
|---|---|
| Overview: Rules | Rules for writing apps with Enamel. They live in DESIGN.md; a copy in Penpot would drift. |
| Token reference: Accents | The Accent theme in Penpot's Tokens panel switches between Coral and Sage; the accent check runs in the code. |
| Token reference: Surfaces and text, Focus, Type, Spacing and sizes, Radius | Token tables: Penpot's Tokens panel shows the same names and values. Samples are on the Overview page. |
| Token reference: Motion | Penpot cannot show motion. |
| Token reference: Rules | The same rules as the Overview's, kept in DESIGN.md. |
| Components: Base | How pages behave under a finger (no selecting, no scrollbars, drag to scroll, hiding the pointer): nothing to draw. |
| Motion (the whole page) | Penpot cannot show motion, the focus pulse or any animation. |
| Resize: Fixed widths | The frames under Resize by hand can be dragged to any width; fixed-width frames would be close to full screens, which the file does not hold. |
| App artwork: What an app provides, Steps for an app | About an inputs file and a command, with nothing to draw. |

## Differences from the code

Each of these is marked on its board with a "Differs from code" tag.

**Everywhere**

- **The font.** Penpot cannot load the system font, so `en-font` is "Noto Sans" in Penpot, which is what system-ui shows on SteamOS. In the code it is `system-ui, sans-serif`, and other devices show their own system font.
- **Font weights** (400, 700 and 800) are set raw on each text. Enamel has had weight tokens since 0.20.0 (#68); the next update of the file binds them.
- **Sizes are px** at a 100% root size. In the code most are rem, and some grow a little with the screen (`clamp()`). The token tables below say which.
- **Focused faces are drawn in place.** In the code they rise by `--en-c-rise` as focus arrives: 4px in the Enamel look, nothing in the baseline look or with the lighter fallback.
- **Two layers for one face.** A Penpot shape takes one shadow token, while the code puts the satin edge and the soft shadow on one element. A raised face in Penpot carries `en-c-satin-shadow` and holds a "Satin" layer with `en-satin-edge`.
- **The satin light** is a gradient set raw on the Satin layer, because a Penpot token cannot hold a gradient (`--en-satin-light`).
- **The satin light and the speckle switch with the Look variant, not the Look theme.** Neither is a token in Penpot, so the Baseline variant of each component that has them hides them ("Switching the look" below).

**Overview**

- Type, and Space and shape: the font, weights and px sizes, as above.

**Token reference**

- Colour: the contrast ratios are written in for the default accent, Coral. Penpot does not work them out; with Sage the accent row's colours change but its numbers do not.
- "Satin, lift and speckle": the two layers and the raw satin light, as above. The samples are drawn by hand, not from a component, so in the baseline look their satin light stays.

**Components**

- Hint bar and Numbered steps: glyph letters and step numbers use a line height of 1, set raw. Enamel has had a token for it since 0.20.0 (`--en-line-height-tight`, #68); the next update of the file binds it.
- Tabs: a tab's optional icon and second line (`.en-tab__meta`), in Enamel since 0.22.0 (#87), are not drawn yet; the next update of the file adds them to Tabs / Tab.
- Group band: since 0.23.0 (#91) the code has Section header in its place, plain capitals with no fill or outline, an optional icon and an optional detail (`.en-sectionheader`), and the semibold weight it uses (`--en-weight-semibold`). The file still has Band / Filled and Band / Outline; the next update of the file replaces them by Section header, with the icon and the detail as options, and moves its board to the new name.
- List row: a row's actions at its end and its message at its end (`.en-row__actions`, `.en-row__message--trailing`), in Enamel since 0.26.0 (#93), are not drawn yet; the next update of the file adds both variants to List / Row.
- Tile: widths are the code's widest (`en-c-tile-width`, `en-c-tile-large-max`); in the code a tile is a share of its shelf, between limits. A focused tile does not grow to `--en-focus-scale` and has no soft glow, since Penpot cannot scale a variant or bind a shadow's colour to `en-accent-glow`. The ring's corner is set raw, 16px in the Enamel look and 10px in the baseline look: it is `en-radius-face` plus the ring's offset and width.
- Button: the style guide's Pressed example is not drawn; the buttons in Penpot have no Pressed state. The resting Default and Icon buttons are filled with `en-surface-control`, and there is no Disabled state. Since 0.27.0 (#99) the resting Default fill is that grey again in the code too, and the see-through white (`--en-c-button-fill`) is the fill of the On row variant (`.en-button--on-row`), which the buttons in a row's actions take; a disabled button is see-through black (`--en-c-button-fill-disabled`, #86). The next update of the file adds the On row variant to Button / Default, used in the Row variants, with both fills and the Disabled state.
- Progress: the fill's cream speckle (`--en-speckle-fill`) is not drawn.
- Side menu: the current item's glow is flat `en-accent-glow`; in the code it fades to transparent.
- Top bar: in Enamel since 0.24.0 (#90), not drawn yet; the next update of the file adds it, with its title strip and its three stages, and its blur set by hand as the picker backdrop's is.
- Picker dialog: the backdrop's 3px background blur is set by hand in Penpot, because the plugin tools can only set a layer blur and Penpot has no blur token. The picker's width is fixed; in the code it is a quarter to two thirds of its dialog.
- Destructive row: the optional icon in front of the title is not drawn.
- Page speckle: drawn as small circles from the code's two images, as one 640px tile that the code repeats. The cream flecks' opacities are set raw, as they are inside the image; the accent flecks use `en-accent` and `en-c-speckle-accent`.
- Layout: the content column and the section band (`.en-column`, `.en-sectionband`) and their tokens (`--en-grey-8`, `--en-surface-sunken`, `--en-size-column`), in Enamel since 0.25.0 (#92), are not in the file yet; the next update of the file adds them after that release.
- Lighter fallback: Off and On cannot be shown side by side, because the Lighter fallback theme switches the whole file.
- In both looks (every section): the Look theme switches the whole file, so side by side only the satin, the speckle and the tile's ring corner differ. Corners, focus colours and shadows follow the theme; set Look to the side being read. The style guide's standalone message (Error, Neutral) is not in the file yet.

**Resize**

- Resize by hand: long titles and labels do not wrap inside rows, bands, buttons and hints; their texts keep their width. In the code they wrap, and the row or bar grows taller.

## Themes

Penpot allows one active theme in each group, and the code sets each attribute on its own, so each attribute has its own group and every combination the code allows can be shown.

| Theme group | Themes | Default | Mirrors | Its sets |
|---|---|---|---|---|
| Accent | Coral, Sage | Coral | `data-en-accent` | "Accent/coral", "Accent/sage": `en-accent`, `en-accent-ink` and `en-accent-glow` |
| Look | Enamel, Baseline | Enamel | `data-en-look` (`"baseline"`; `"enamel"` is the same as none) | "Look/Enamel", "Look/Baseline": the look tokens, below |
| Lighter fallback | Off, On | Off | `data-en-lighter` (`"true"` is On) | On: "Lighter fallback/On", which makes `en-c-satin-shadow`, `en-c-lift-shadow` and `en-c-press-shadow` transparent and `en-c-rise` 0. Off has no set |

### Switching the look

- **The whole file:** in the Tokens panel, open the themes menu and choose Look: Enamel or Baseline. Corners, focus fills, the accent underside, the rise and every soft shadow switch at once. The lighter fallback is chosen the same way and works with either look; with Baseline it changes nothing more, as in the code.
- **The parts a theme cannot switch:** the satin light, the speckle and the tile's ring corner. The components that have them have a variant property **Look** (Enamel, Baseline): choose Baseline on a copy together with the Baseline theme. Every other property, Focused included, exists in both looks.

| Penpot component | What its Baseline variant changes |
|---|---|
| Tabs / Tab, List / Row, Button / Default, Button / Primary, Button / Icon, Toast, List / Destructive row, Stat panel, Picker / Panel, Band / Filled, Numbered steps / Step | hides the Satin layer |
| Tile | hides the Satin layer of its frame; a focused tile's ring has a 10px corner |
| Page speckle | hides the cream and the accent flecks |

A component made of others (Tabs, Action bar, Picker / Dialog, Numbered steps, Stat pair, Side menu) has no Look property of its own: its copies inside take Baseline one by one. The examples under "In both looks" on the Components page are set this way.

Every theme switch makes Penpot reapply the tokens on every board, so a switch on this file can take a moment.

## Components

Every component that can take focus has a separate focused variant, because Penpot cannot show focus moving or the focus pulse. Example text is invented.

| Penpot component | Variants | Enamel component (DESIGN.md Part 3) | Enamel classes and state |
|---|---|---|---|
| Hint bar | none | Hint bar | `.en-hintbar` |
| Hint bar / Hint | none | Hint bar | `.en-hint` |
| Hint bar / Glyph | Button: A, B, X, Y, L1, R1 | Hint bar | `.en-glyph`, `.en-glyph--shoulder` (L1 and R1) |
| Tabs / Tab | State: Default, Selected, Focused; New: No, Yes; Look: Enamel, Baseline | Tabs | `.en-tab`, `aria-selected="true"`, `.en-tab__count`, `.en-dot`; Focused is keyboard focus |
| Tabs | none | Tabs | `.en-tabs` |
| List / Row | State: Default, Focused; Message: No, Yes; Look: Enamel, Baseline | List row, Message in a row | `.en-row`, `.en-row__meta`, `.en-row__message` |
| Tile | Size: Default, Large; State: Default, Focused; Look: Enamel, Baseline | Tile | `.en-tile`, `.en-tile--large`, `.en-tile__frame`, `.en-tile__title` |
| Button / Default | State: Default, Focused; Look: Enamel, Baseline | Button | `.en-button`; focus is `:focus-visible` or `data-focused="true"` |
| Button / Primary | State: Default, Focused; Look: Enamel, Baseline | Button | `.en-button.en-button--primary` |
| Button / Icon | State: Default, Focused; Look: Enamel, Baseline | Button | `.en-button.en-button--icon` |
| Toggle | On: No, Yes; State: Default, Focused | Toggle | `.en-toggle`, `aria-pressed` |
| Progress | Size: Default, Thin | Progress | `.en-progress`, `.en-progress__fill`, `.en-progress--thin` |
| Progress / Head | none | Progress | `.en-progress__head` |
| Side menu / Item | State: Default, Current, Focused | Side menu | `.en-menu__item`; Current is `aria-current="page"` |
| Side menu | none | Side menu | `.en-menu` |
| Action bar | none (its buttons have their own) | Action bar | `.en-actionbar` |
| Picker / Row | State: Default, Current, Focused; Description: No, Yes | Picker dialog | `.en-picker__row`, `.en-picker__desc`; Current is `aria-current="true"` |
| Picker / Panel | Look: Enamel, Baseline (its rows have their own) | Picker dialog | `.en-picker`, `.en-picker__title`, `.en-picker__rows`, `.en-picker__cancel` |
| Picker / Dialog | none | Picker dialog | `.en-dialog` with its `.en-picker` |
| Toast | Kind: Text, Icon, Progress; Look: Enamel, Baseline | Toast | `.en-toast`, `.en-toast__icon`, `.en-toast__text` |
| Step label | none | Step label | `.en-steplabel` |
| Band / Filled | Look: Enamel, Baseline (never takes focus) | none since 0.23.0: Section header replaces it | `.en-sectionheader` replaces it ("Differences from the code") |
| Band / Outline | none (never takes focus) | none since 0.23.0: Section header replaces it | `.en-sectionheader` replaces it ("Differences from the code") |
| Badge | Ground: Default, Focused row | Badge | `.en-badge` (on a focused row it turns to the page colour) |
| List / Destructive row | State: Default, Focused, Pressed; Look: Enamel, Baseline | Destructive row | `.en-row.en-row--destructive`; Pressed is `data-pressed="true"` |
| Numbered steps / Step | Look: Enamel, Baseline | Numbered steps | `.en-steps > li` |
| Numbered steps | none | Numbered steps | `.en-steps` |
| Stat panel | Kind: Counts, Not set | Stat panel | `.en-statpanel`, `.en-statpanel__number`, `.en-statpanel__path`, `.en-statpanel__notset` |
| Stat pair | none | Stat panel | `.en-statpair` |
| Note | Icon: No, Yes | Note | `.en-note` |
| Page speckle | none | Page speckle | `.en-speckle` |

The annotation component "Read me / Differs from code" is the tag on the boards; it is not part of Enamel.

Not drawn: Enamel has no text or path field; onboarding chooses folders with the system's folder dialog, so it needs none.

## Tokens

Every token keeps its Enamel name without the leading `--`. Tokens that refer to another token in Enamel refer to it in Penpot too. Penpot sizes are in px, so a rem value is written out at 16px to 1rem, the browser's default text size; a value that grows on wide pages (written as `clamp()`) keeps its base size. Each such token says so in the Note column.

Left out, because Penpot has no place for them: the motion tokens (Group D), the speckle images (`--en-speckle-fill`, `--en-speckle-page`, `--en-speckle-page-accent`, drawn as shapes instead), the satin light gradient (`--en-satin-light`), the interface size (`--en-root-size`), the backdrop blur (`--en-c-backdrop-blur`, as Penpot has no blur token), the component tokens that depend on the screen (`--en-c-picker-min`, `--en-c-picker-max`, `--en-c-shelf-room`, `--en-c-hintbar-height`), and `--en-c-underside-spread`, which keeps the accent from showing at a face's corners when the underside is gone: Penpot draws the underside as a bottom stroke, which has no corners to hide.

### Token set "Enamel"

| Penpot token | Penpot type | Value in Penpot | Enamel token | Value in Enamel | Note |
|---|---|---|---|---|---|
| `en-grey-1` | color | `#DCDEDF` | `--en-grey-1` | `#DCDEDF` |  |
| `en-grey-2` | color | `#B8BCBF` | `--en-grey-2` | `#B8BCBF` |  |
| `en-grey-3` | color | `#8B929A` | `--en-grey-3` | `#8B929A` |  |
| `en-grey-4` | color | `#67707B` | `--en-grey-4` | `#67707B` |  |
| `en-grey-5` | color | `#3D4450` | `--en-grey-5` | `#3D4450` |  |
| `en-grey-6` | color | `#23262E` | `--en-grey-6` | `#23262E` |  |
| `en-grey-7` | color | `#0E141B` | `--en-grey-7` | `#0E141B` |  |
| `en-green` | color | `#59BF40` | `--en-green` | `#59BF40` |  |
| `en-yellow` | color | `#FFC82C` | `--en-yellow` | `#FFC82C` |  |
| `en-red` | color | `#D94126` | `--en-red` | `#D94126` |  |
| `en-accent-coral` | color | `#EE8A72` | `--en-accent-coral` | `#EE8A72` |  |
| `en-accent-coral-ink` | color | `#0E141B` | `--en-accent-coral-ink` | `#0E141B` |  |
| `en-accent-sage` | color | `#B7CC94` | `--en-accent-sage` | `#B7CC94` |  |
| `en-accent-sage-ink` | color | `#0E141B` | `--en-accent-sage-ink` | `#0E141B` |  |
| `en-accent` | color | `{en-accent-coral}` | `--en-accent` | `var(--en-accent-coral)` |  |
| `en-accent-ink` | color | `{en-accent-coral-ink}` | `--en-accent-ink` | `var(--en-accent-coral-ink)` |  |
| `en-accent-glow` | color | `#EE8A726B` | `--en-accent-glow` | `color-mix(in srgb, var(--en-accent) 42%, transparent)` | a colour mix: written out as the coral at 42% opacity |
| `en-cream` | color | `#F2EBDA` | `--en-cream` | `#F2EBDA` |  |
| `en-cream-pressed` | color | `#E6DDC8` | `--en-cream-pressed` | `#E6DDC8` |  |
| `en-surface-page` | color | `{en-grey-7}` | `--en-surface-page` | `var(--en-grey-7)` |  |
| `en-surface-raised` | color | `{en-grey-6}` | `--en-surface-raised` | `var(--en-grey-6)` |  |
| `en-surface-control` | color | `{en-grey-5}` | `--en-surface-control` | `var(--en-grey-5)` |  |
| `en-surface-bar` | color | `#000000` | `--en-surface-bar` | `#000000` |  |
| `en-text-strong` | color | `#FFFFFF` | `--en-text-strong` | `#FFFFFF` |  |
| `en-text` | color | `{en-grey-1}` | `--en-text` | `var(--en-grey-1)` |  |
| `en-text-soft` | color | `{en-grey-2}` | `--en-text-soft` | `var(--en-grey-2)` |  |
| `en-text-muted` | color | `{en-grey-3}` | `--en-text-muted` | `var(--en-grey-3)` |  |
| `en-focus-ring` | color | `{en-accent}` | `--en-focus-ring` | `var(--en-accent)` |  |
| `en-focus-fill-ink` | color | `{en-grey-7}` | `--en-focus-fill-ink` | `var(--en-grey-7)` |  |
| `en-success` | color | `{en-green}` | `--en-success` | `var(--en-green)` |  |
| `en-warning` | color | `{en-yellow}` | `--en-warning` | `var(--en-yellow)` |  |
| `en-danger` | color | `{en-red}` | `--en-danger` | `var(--en-red)` |  |
| `en-font` | font family | `Noto Sans` | `--en-font` | `system-ui, sans-serif` | stand-in: Noto Sans, what system-ui shows on SteamOS; Penpot cannot load the system font |
| `en-text-title` | font size | `33` | `--en-text-title` | `clamp(2.0625rem, 1.375rem + 0.6875vw, 2.475rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-text-heading` | font size | `24` | `--en-text-heading` | `clamp(1.5rem, 1rem + 0.5vw, 1.8rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-text-body` | font size | `24` | `--en-text-body` | `clamp(1.5rem, 1rem + 0.5vw, 1.8rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-text-small` | font size | `18.67` | `--en-text-small` | `clamp(1.16667rem, 0.77778rem + 0.38889vw, 1.4rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-text-caps` | font size | `17` | `--en-text-caps` | `clamp(1.0625rem, 0.70833rem + 0.35417vw, 1.275rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-line-height` | number | `1.4` | `--en-line-height` | `1.4` |  |
| `en-caps-tracking` | letter spacing | `1.02` | `--en-caps-tracking` | `0.06em` | em: worked out at the caps size, 17px |
| `en-space-gap` | spacing | `12` | `--en-space-gap` | `0.75rem` | rem: at 16px to 1rem |
| `en-space-gutter` | spacing | `36` | `--en-space-gutter` | `clamp(2.25rem, 1.5rem + 0.75vw, 2.7rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-space-gutter-grid` | spacing | `48` | `--en-space-gutter-grid` | `clamp(3rem, 2rem + 1vw, 3.6rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-space-inset` | spacing | `20` | `--en-space-inset` | `clamp(1.25rem, 0.83333rem + 0.41667vw, 1.5rem)` | rem, grows on wide pages: Penpot keeps the base size at 16px to 1rem |
| `en-space-tight` | spacing | `4` | `--en-space-tight` | `0.25rem` | rem: at 16px to 1rem |
| `en-space-icon` | spacing | `16` | `--en-space-icon` | `1rem` | rem: at 16px to 1rem |
| `en-size-row` | sizing | `64` | `--en-size-row` | `4rem` | rem: at 16px to 1rem |
| `en-size-row-control` | sizing | `96` | `--en-size-row-control` | `6rem` | rem: at 16px to 1rem |
| `en-size-bar` | sizing | `60` | `--en-size-bar` | `3.75rem` | rem: at 16px to 1rem |
| `en-size-target` | sizing | `44` | `--en-size-target` | `44px` |  |
| `en-size-button` | sizing | `60` | `--en-size-button` | `3.75rem` | rem: at 16px to 1rem |
| `en-size-tile-portrait` | sizing | `200` | `--en-size-tile-portrait` | `12.5rem` | rem: at 16px to 1rem |
| `en-radius` | border radius | `2` | `--en-radius` | `2px` |  |
| `en-radius-pill` | border radius | `999` | `--en-radius-pill` | `999px` |  |
| `en-focus-ring-width` | border width | `4` | `--en-focus-ring-width` | `4px` |  |
| `en-focus-ring-offset` | dimension | `4` | `--en-focus-ring-offset` | `4px` |  |
| `en-lift` | dimension | `4` | `--en-lift` | `4px` |  |
| `en-focus-affordance` | dimension | `10` | `--en-focus-affordance` | `10px` |  |
| `en-shadow-1` | shadow | `the same layers, in px` | `--en-shadow-1` | `0px 2px 2px 0px #0000003D` |  |
| `en-shadow-2` | shadow | `the same layers, in px` | `--en-shadow-2` | `0px 3px 6px 0px #0000003D` |  |
| `en-shadow-3` | shadow | `the same layers, in px` | `--en-shadow-3` | `0px 12px 16px 0px #0000003D` |  |
| `en-shadow-4` | shadow | `the same layers, in px` | `--en-shadow-4` | `0px 24px 32px 0px #0000003D` |  |

### Token set "Enamel components"

| Penpot token | Penpot type | Value in Penpot | Enamel token | Value in Enamel | Note |
|---|---|---|---|---|---|
| `en-c-hint-gap` | spacing | `28` | `--en-c-hint-gap` | `1.75rem` | rem: at 16px to 1rem |
| `en-c-button-padding` | spacing | `36` | `--en-c-button-padding` | `36px` |  |
| `en-c-picker-inset` | spacing | `24` | `--en-c-picker-inset` | `24px` |  |
| `en-c-note-gap` | spacing | `8` | `--en-c-note-gap` | `0.5rem` | rem: at 16px to 1rem |
| `en-c-glyph-size` | sizing | `32` | `--en-c-glyph-size` | `2rem` | rem: at 16px to 1rem |
| `en-c-glyph-shoulder-width` | sizing | `48` | `--en-c-glyph-shoulder-width` | `3rem` | rem: at 16px to 1rem |
| `en-c-glyph-shoulder-height` | sizing | `36` | `--en-c-glyph-shoulder-height` | `2.25rem` | rem: at 16px to 1rem |
| `en-c-progress-height` | sizing | `12` | `--en-c-progress-height` | `12px` |  |
| `en-c-progress-thin` | sizing | `8` | `--en-c-progress-thin` | `8px` |  |
| `en-c-icon-size` | sizing | `24` | `--en-c-icon-size` | `1.5rem` | rem: at 16px to 1rem |
| `en-c-picker-row` | sizing | `72` | `--en-c-picker-row` | `4.5rem` | rem: at 16px to 1rem |
| `en-c-picker-row-tall` | sizing | `96` | `--en-c-picker-row-tall` | `6rem` | rem: at 16px to 1rem |
| `en-c-toast-width` | sizing | `448` | `--en-c-toast-width` | `28rem` | rem: at 16px to 1rem |
| `en-c-statpanel-min` | sizing | `288` | `--en-c-statpanel-min` | `18rem` | rem: at 16px to 1rem |
| `en-c-dot-size` | sizing | `12` | `--en-c-dot-size` | `0.75rem` | rem: at 16px to 1rem |
| `en-c-menu-width` | sizing | `360` | `--en-c-menu-width` | `22.5rem` | rem: at 16px to 1rem |
| `en-c-menu-item-height` | sizing | `72` | `--en-c-menu-item-height` | `4.5rem` | rem: at 16px to 1rem |
| `en-c-glyph-text` | font size | `16` | `--en-c-glyph-text` | `1rem` | rem: at 16px to 1rem |
| `en-c-text-detail` | font size | `{en-text-small}` | `--en-c-text-detail` | `var(--en-text-small)` |  |
| `en-c-glyph-shoulder-radius` | border radius | `4` | `--en-c-glyph-shoulder-radius` | `4px` |  |
| `en-c-icon-stroke` | border width | `2` | `--en-c-icon-stroke` | `2px` |  |
| `en-c-focus-stroke` | border width | `1` | `--en-c-focus-stroke` | `1px` |  |
| `en-c-tab-padding` | spacing | `28` | `--en-c-tab-padding` | `28px` |  |
| `en-c-toggle-width` | sizing | `60` | `--en-c-toggle-width` | `3.75rem` | rem: at 16px to 1rem |
| `en-c-toggle-height` | sizing | `36` | `--en-c-toggle-height` | `2.25rem` | rem: at 16px to 1rem |
| `en-c-toggle-padding` | spacing | `4` | `--en-c-toggle-padding` | `0.25rem` | rem: at 16px to 1rem |
| `en-c-toggle-thumb` | sizing | `28` | `--en-c-toggle-thumb` | `1.75rem` | rem: at 16px to 1rem |
| `en-c-menu-bar` | sizing | `8` | `--en-c-menu-bar` | `8px` |  |
| `en-c-shelf-gap` | spacing | `20` | `--en-c-shelf-gap` | `1.25rem` | rem: at 16px to 1rem |
| `en-c-tile-glow` | dimension | `8` | `--en-c-tile-glow` | `8px` |  |
| `en-c-tile-width` | sizing | `256` | `--en-c-tile-width` | `clamp(10rem, 40cqi, 16rem)` | a share of the shelf's width, between limits: Penpot has the widest |
| `en-c-tile-large-max` | sizing | `452` | `--en-c-tile-large-max` | `28.25rem` | rem: at 16px to 1rem |
| `en-c-tile-width-large` | sizing | `{en-c-tile-large-max}` | `--en-c-tile-width-large` | `clamp(12rem, 75cqi, var(--en-c-tile-large-max))` | a share of the shelf's width, between limits: Penpot has the widest |
| `en-c-backdrop-strength` | opacity | `0.85` | `--en-c-backdrop-strength` | `85%` | a percentage: written as an opacity |
| `en-c-speckle-accent` | opacity | `0.1` | `--en-c-speckle-accent` | `0.1` |  |
| `en-c-rise` | dimension | `{en-focus-rise}` | `--en-c-rise` | `var(--en-focus-rise)` |  |
| `en-c-satin-shadow` | shadow | `{en-satin-shadow}` | `--en-c-satin-shadow` | `var(--en-satin-shadow)` |  |
| `en-c-lift-shadow` | shadow | `{en-lift-shadow}` | `--en-c-lift-shadow` | `var(--en-lift-shadow)` |  |
| `en-c-press-shadow` | shadow | `{en-press-shadow}` | `--en-c-press-shadow` | `var(--en-press-shadow)` |  |

### Token sets "Look/Enamel" and "Look/Baseline"

The tokens that differ between the two looks, under the code's names. They are in these two sets only, not in "Enamel"; the Look theme makes one of the two active. `en-focus-rise` (through `en-c-rise`) and `en-focus-glow` are bound to no shape, because Penpot does not draw the rise or the tile's glow; `en-focus-fill-pressed` is on the Pressed sample of the Token reference page and `en-toggle-knob` on the knob of a toggle that is off.

| Penpot token | Penpot type | Value in "Look/Enamel" | Value in "Look/Baseline" | Enamel token | Note |
|---|---|---|---|---|---|
| `en-radius-face` | border radius | `8` | `{en-radius}` | `--en-radius-face` |  |
| `en-radius-panel` | border radius | `12` | `{en-radius}` | `--en-radius-panel` |  |
| `en-satin-edge` | shadow | the same layers, in px | a transparent shadow | `--en-satin-edge` |  |
| `en-satin-shadow` | shadow | the same layers, in px | a transparent shadow | `--en-satin-shadow` |  |
| `en-lift-shadow` | shadow | the same layers, in px | a transparent shadow | `--en-lift-shadow` |  |
| `en-press-shadow` | shadow | the same layers, in px | a transparent shadow | `--en-press-shadow` |  |
| `en-sunken` | shadow | the same layers, in px | a transparent shadow | `--en-sunken` |  |
| `en-focus-underside` | dimension | `4` | `0` | `--en-focus-underside` |  |
| `en-focus-rise` | dimension | `{en-lift}` | `0` | `--en-focus-rise` |  |
| `en-focus-glow` | opacity | `1` | `0` | `--en-focus-glow` | a percentage: written as an opacity |
| `en-focus-fill` | color | `{en-cream}` | `#FFFFFF` | `--en-focus-fill` |  |
| `en-focus-fill-pressed` | color | `{en-cream-pressed}` | `{en-grey-1}` | `--en-focus-fill-pressed` |  |
| `en-toggle-knob` | color | `{en-cream}` | `#FFFFFF` | `--en-toggle-knob` |  |

Left out of the two sets, because Penpot has no place for them: the satin light and the three speckle images, which the Look variant hides instead.

### Token sets "Accent/coral", "Accent/sage" and "Lighter fallback/On"

| Penpot token | Value in "Accent/coral" | Value in "Accent/sage" | Enamel |
|---|---|---|---|
| `en-accent` | `{en-accent-coral}` | `{en-accent-sage}` | `--en-accent`, switched by `data-en-accent` |
| `en-accent-ink` | `{en-accent-coral-ink}` | `{en-accent-sage-ink}` | `--en-accent-ink`, switched by `data-en-accent` |
| `en-accent-glow` | `#EE8A726B` | `#B7CC946B` | `--en-accent-glow`, a colour mix of the accent at 42% |

| Penpot token | Value in "Lighter fallback/On" | Enamel |
|---|---|---|
| `en-c-satin-shadow`, `en-c-lift-shadow`, `en-c-press-shadow` | a transparent shadow | `0 0 transparent` under `data-en-lighter="true"` |
| `en-c-rise` | `0` | `0px` under `data-en-lighter="true"` |

## Keeping it in step

The file is not built by a script. After each Enamel release, every token or component that changed is changed in Penpot the same way, its flags are checked, and this page is updated with it. Then the file is published again as a shared library, and a .penpot export goes with the release.

### The .penpot export

The export is made by a tool, through Penpot's own API:

```
python3 tools/penpot_export.py
```

It writes `exports/enamel-design-system-<version>.penpot`, named after the version in `VERSION`, for example `enamel-design-system-0.17.0.penpot`. The `exports` folder is ignored by git, so an export is never committed; `--out` writes it to another folder. The tool checks the export before keeping it: it must be a zip with a manifest, the form Penpot's import reads, and it must hold the same pages as the file. The tool doesn't try a real import; that is done by hand. The file is chosen by its id, kept in one place at the top of the tool, so renaming it in Penpot changes nothing.

The export is then attached to the version's GitHub release by hand, next to the release files ([release-files.md](release-files.md)).

```
python3 tools/penpot_export.py --check
```

says whether the export for the current version is there and was made after the file last changed in Penpot. It flags a missing export, and one older than the file, which means the file changed after the export was made and the export should be made again.

**The access token.** The tool signs in to Penpot with an access token, read from the environment variable `PENPOT_ACCESS_TOKEN`; "Set up the token" below says how to make and set it. When it is missing, the tool says so, says where to make one, and stops without writing anything; the check can still flag a missing export but can't tell whether one is up to date. If Penpot refuses the token, it has expired or been removed: make a new one. If it was copied with a line break or a stray character in it, the tool says so, without repeating it, and sends nothing. A request can also be stopped by the protection against bots in front of Penpot; the tool then says so, and the token is not the cause. `PENPOT_URL` points the tool at another Penpot server than design.penpot.app.

### Set up the token

1. **Make the token** in Penpot › Your account › Integrations › Personal access tokens. Give it a name that says what it is for, such as "Enamel export", and copy it: Penpot shows it only once.
2. **Set it for every new terminal.** On SteamOS the terminal (Konsole) runs bash, which reads the file `.bashrc` in the home folder each time a terminal opens. Add this line at the end of that file, with the token in place of the dots:

   ```
   export PENPOT_ACCESS_TOKEN="..."
   ```

   Then open a new terminal. `.bashrc` is in the home folder, outside the repo, and it stays there through SteamOS updates.
3. **Or set it for one run only**, by putting it in front of the command. Nothing is kept once the command ends:

   ```
   PENPOT_ACCESS_TOKEN="..." python3 tools/penpot_export.py
   ```

**Keep the token private.** It signs in as the person who made it. It never goes in the repo (not in a file, a commit, an issue or a comment) and never in a chat, Claude Code's included: it is set in the terminal by hand. The tool never prints it or writes it anywhere. If a token is ever seen by someone else, remove it in the same place in Penpot and make a new one.
