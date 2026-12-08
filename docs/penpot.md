# Enamel in Penpot

Enamel has a Penpot kit for designing an app's screens before they are built, starting with onboarding. It holds Enamel's tokens as Penpot design tokens and the components onboarding screens use, with the same names as in Enamel. The code is the source: `tokens/enamel.css` and `components/enamel-components.css` decide every value, and the kit follows them.

## Where it is

The kit is a Penpot file called "Enamel design system", kept by the project and not public. It has:

- **Token sets** "Enamel" (the tokens apps use, and the ones they refer to), "Enamel components" (the component tokens the kit's parts need), and "Accent/coral" and "Accent/sage" (the accent slot).
- **A theme group** "Accent", with the themes "coral" (the default) and "sage". Switching theme does what `data-en-accent` does in code: `en-accent`, `en-accent-ink` and `en-accent-glow` change, and everything that uses them follows.
- **A page** "Components", with every component below. Each one uses tokens for its colours, sizes, spacing, radii, shadows and strokes; none has a raw value where Enamel has a token.

An app's own Penpot file uses the kit once it is published as a shared library in Penpot and connected to that file.

## Components

Every component that can take focus has a separate focused variant, because Penpot cannot show focus moving or the focus pulse. Example text is invented.

| Penpot component | Variants | Enamel component (DESIGN.md Part 3) | Enamel classes and state |
|---|---|---|---|
| Button / Default | State: Default, Focused | Button | `.en-button`; focus is `:focus-visible` or `data-focused="true"` |
| Button / Primary | State: Default, Focused | Button | `.en-button.en-button--primary` |
| Button / Icon | State: Default, Focused | Button | `.en-button.en-button--icon` |
| List / Row | State: Default, Focused; Message: No, Yes | List row, Message in a row | `.en-row`, `.en-row__meta`, `.en-row__message` |
| Badge | Ground: Default, Focused row | Badge | `.en-badge` (on a focused row it turns to the page colour) |
| Band / Filled | none (never takes focus) | Group band | `.en-band` |
| Band / Outline | none (never takes focus) | Group band | `.en-band.en-band--outline` |
| Hint bar | none | Hint bar | `.en-hintbar` |
| Hint bar / Hint | none | Hint bar | `.en-hint` |
| Hint bar / Glyph | Button: A, B, X, Y, L1, R1 | Hint bar | `.en-glyph`, `.en-glyph--shoulder` (L1 and R1) |
| Action bar | none (its buttons have their own) | Action bar | `.en-actionbar` |
| Picker / Row | State: Default, Current, Focused; Description: No, Yes | Picker dialog | `.en-picker__row`, `.en-picker__desc`; Current is `aria-current="true"` |
| Picker / Panel | none (its rows have their own) | Picker dialog | `.en-picker`, `.en-picker__title`, `.en-picker__rows`, `.en-picker__cancel` |
| Toast | Kind: Text, Icon, Progress | Toast | `.en-toast`, `.en-toast__icon`, `.en-toast__text` |
| Progress | Size: Default, Thin | Progress | `.en-progress`, `.en-progress__fill`, `.en-progress--thin` |
| Progress / Head | none | Progress | `.en-progress__head` |
| Step label | none | Step label | `.en-steplabel` |
| Numbered steps | none | Numbered steps | `.en-steps` |
| Numbered steps / Step | none | Numbered steps | `.en-steps > li` |
| Stat panel | Kind: Counts, Not set | Stat panel | `.en-statpanel`, `.en-statpanel__number`, `.en-statpanel__path`, `.en-statpanel__notset` |
| Stat pair | none | Stat panel | `.en-statpair` |
| Note | Icon: No, Yes | Note | `.en-note` |

The icons are the ones the Components page draws: the drive and the card on bands, the error mark in a row's message, the info mark on notes and toasts, and the search mark on the icon button.

Not in the kit: tabs, tiles and shelves, the toggle, the side menu, the destructive row and the page speckle, which onboarding does not use. Enamel has no text or path field; onboarding chooses folders with the system's folder dialog, so it needs none.

## Tokens

Every token keeps its Enamel name without the leading `--`. Tokens that refer to another token in Enamel refer to it in Penpot too. Penpot sizes are in px, so a rem value is written out at 16px to 1rem, the browser's default text size; a value that grows on wide pages (written as `clamp()`) keeps its base size. Each such token says so in the Note column.

Left out, because Penpot has no place for them: the motion tokens (Group D), the speckle images (`--en-speckle-fill`, `--en-speckle-page`, `--en-speckle-page-accent`), the satin light gradient (`--en-satin-light`), the interface size (`--en-root-size`), and the component tokens the kit's parts do not use.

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
| `en-focus-fill` | color | `{en-cream}` | `--en-focus-fill` | `var(--en-cream)` |  |
| `en-focus-fill-ink` | color | `{en-grey-7}` | `--en-focus-fill-ink` | `var(--en-grey-7)` |  |
| `en-success` | color | `{en-green}` | `--en-success` | `var(--en-green)` |  |
| `en-warning` | color | `{en-yellow}` | `--en-warning` | `var(--en-yellow)` |  |
| `en-danger` | color | `{en-red}` | `--en-danger` | `var(--en-red)` |  |
| `en-font` | font family | `system-ui, sans-serif` | `--en-font` | `system-ui, sans-serif` | Penpot has no font file for system-ui and shows its own fallback |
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
| `en-radius-face` | border radius | `8` | `--en-radius-face` | `8px` |  |
| `en-radius-panel` | border radius | `12` | `--en-radius-panel` | `12px` |  |
| `en-focus-ring-width` | border width | `4` | `--en-focus-ring-width` | `4px` |  |
| `en-focus-ring-offset` | dimension | `4` | `--en-focus-ring-offset` | `4px` |  |
| `en-focus-underside` | dimension | `4` | `--en-focus-underside` | `4px` |  |
| `en-lift` | dimension | `4` | `--en-lift` | `4px` |  |
| `en-focus-affordance` | dimension | `10` | `--en-focus-affordance` | `10px` |  |
| `en-shadow-1` | shadow | the same layers, in px | `--en-shadow-1` | `0px 2px 2px 0px #0000003D` |  |
| `en-shadow-2` | shadow | the same layers, in px | `--en-shadow-2` | `0px 3px 6px 0px #0000003D` |  |
| `en-shadow-3` | shadow | the same layers, in px | `--en-shadow-3` | `0px 12px 16px 0px #0000003D` |  |
| `en-shadow-4` | shadow | the same layers, in px | `--en-shadow-4` | `0px 24px 32px 0px #0000003D` |  |
| `en-satin-edge` | shadow | the same layers, in px | `--en-satin-edge` | `inset 0 0 0 1px rgba(255, 255, 255, 0.05), inset 0 1px 0 rgb…` |  |
| `en-satin-shadow` | shadow | the same layers, in px | `--en-satin-shadow` | `0 4px 8px rgba(0, 0, 0, 0.22)` |  |
| `en-lift-shadow` | shadow | the same layers, in px | `--en-lift-shadow` | `0 12px 16px rgba(0, 0, 0, 0.32)` |  |
| `en-press-shadow` | shadow | the same layers, in px | `--en-press-shadow` | `0 1px 4px rgba(0, 0, 0, 0.3)` |  |
| `en-sunken` | shadow | the same layers, in px | `--en-sunken` | `inset 0 1px 4px rgba(0, 0, 0, 0.6), inset 0 0 0 1px rgba(255…` |  |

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

### Token sets "Accent/coral" and "Accent/sage"

| Penpot token | Value in "Accent/coral" | Value in "Accent/sage" | Enamel |
|---|---|---|---|
| `en-accent` | `{en-accent-coral}` | `{en-accent-sage}` | `--en-accent`, switched by `data-en-accent` |
| `en-accent-ink` | `{en-accent-coral-ink}` | `{en-accent-sage-ink}` | `--en-accent-ink`, switched by `data-en-accent` |
| `en-accent-glow` | `#EE8A726B` | `#B7CC946B` | `--en-accent-glow`, a colour mix of the accent at 42% |

## What Penpot cannot show

- **Motion.** Nothing moves: no rise when focus arrives, no press, no fades, no toast sliding in, no progress gliding. The Motion page of the style guide and DESIGN.md's "Motion" section are the reference.
- **The focus pulse.** A focused tile's ring breathes and then rests in code; Penpot has no way to show it, which is why every focusable component has its own focused variant.
- **The lift.** A focused button or picker row rises `--en-lift` in code. The kit draws it at rest, with its accent underside as a bottom stroke (`en-focus-ring` at `en-focus-underside` wide) and the soft lift shadow.
- **Rem scaling.** In code, rem sizes grow with the text size the person has chosen, `clamp()` sizes grow a fifth on pages wider than 100rem, and `--en-root-size` scales everything. The kit is drawn at one size: 16px to 1rem, on a page no wider than 100rem.
- **Minimum heights and wrapping.** Rows, buttons and bars have a minimum height in code and grow when their text wraps. In the kit, the picker rows and buttons have fixed heights; longer text needs the instance made taller by hand.
- **Two shadows on one face.** A raised face in code has the satin edge and the satin shadow together. A Penpot shape takes one shadow token, so the kit's faces use `en-satin-edge` and leave out the soft shadow, as the lighter fallback does.
- **The font.** `en-font` is `system-ui, sans-serif`. Penpot has no font file for it and draws a fallback font, which only has the weights 200, 300, 400, 600, 700 and 900. The glyph letters and step numbers, 800 in code, are 700 in the kit.
- **Font weight and line height.** Enamel has no token for either, so the kit sets them on each text: 400 or 700, and a line height of 1.4 (the value of `--en-line-height`).
- **Focused text drawn heavier.** In code, text on the cream focus fill is drawn 1px heavier with a text stroke. The kit uses the same: a 1px stroke in `en-focus-fill-ink`, from `en-c-focus-stroke`.
- **The dialog's layer.** The picker's almost black, blurred layer over the page needs a background blur, which Penpot does not have. The kit has the panel only.
- **Progress values.** In code the fill is a percentage (`--value`). In the kit it is a fixed width, set by hand on each instance.
- **The speckle.** The progress fill's cream flecks and the page speckle are images in code; the kit has the plain accent fill.

## Keeping it in step

The kit is not built by a script. When a token or component changes in Enamel, its Penpot counterpart is changed by hand in the same way, and the tables above are updated with it.
