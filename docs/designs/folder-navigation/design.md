# Folder navigation

Screens of Kettle Video, the first app built on Enamel, where a person picks the folder that holds their movies. All titles, names and paths are examples.

## Folder navigation update / Folder navigation / Inside a folder

![A folder screen: two storage pills in a bar at the top, the second one selected, and a list of four folders below](inside-a-folder.png)

The part this design adds to Enamel is the **two pills in the top bar**: tabs with an icon and a second line. The rest of the screen shows where they sit.

### Components

- **Tabs / Tab**, twice, each with an icon and a second line: "Internal storage" (Default) and "SD card" (Selected). They are drawn by hand on the board, because the component has neither option yet.
- **Hint bar / Glyph**, L1 and R1, at the two ends of the top bar.
- **List / Row**, four times: Sintel is Focused, the others are Default.
- **Button / Default**, twice on the focused row: "Open" (Focused) and "Use folder" (Default).
- **Hint bar**, with three hints.

### Layout

- From top to bottom: a black strip with the title of the task; the top bar, pinned; the place the person is in, with a line of counts under it; the list of folders; the hint bar, pinned to the bottom. The list scrolls between the two bars.
- **Top bar:** L1 at the left end, R1 at the right end, and the two pills side by side in the middle.
- **A pill:** the icon first, centred on the height of the pill, then two lines of text aligned at the left: the label, and the second line right under it. The space between the icon and the text is `--en-space-gap`, and the space at each side is `--en-c-tab-padding`. The ends are fully round (`--en-radius-pill`). The pill is as wide as its longest line.
- **Icons:** 24px, Enamel's own: the drive of the filled group band for "Internal storage", the card of the outlined group band for "SD card".
- **Focus** is in the list, on the "Open" button of the Sintel row. No pill has the focus: L1 and R1 switch between them.

### Pill colours and text

| | Default | Selected |
|---|---|---|
| Fill | None | `--en-surface-control`, with the satin light, edge and shadow |
| Icon | The label's colour | The label's colour |
| Label | `--en-text` | `--en-text-strong` |
| Second line | `--en-text-muted` | `--en-text-soft` |

The label is `--en-text-small`, bold, in capitals. The second line is `--en-text-small`, regular weight, written as typed, never in capitals.

### Every text

- Title of the task: "Choose the folder with your movies"
- Top bar: "L1", "R1"
- First pill: "Internal storage", "/home · 6 videos"
- Second pill: "SD card", "SD512 · 24 videos"
- Place: "SD card › Movies", with "Movies" in the accent colour
- Counts: "4 folders · 9 videos"
- Rows:
  - "Elephants Dream", "1 video · 10:53"
  - "Sintel", "2 videos in 2 folders", with the buttons "Open" and "Use folder"
  - "Tears of Steel", "1 video · 12:14"
  - "Shorts", "5 videos in 3 folders · Caminandes, Spring", with "›" at the end
- Hints: Y "Use "Movies" folder", B "Up a folder", A "Open"

### States

- **Shown:** a Default pill and a Selected pill, both with an icon and a second line.
- **Not drawn:** a Focused pill, a pill with an icon only, and a second line too long for its space.

### Not in the design system

- A tab's icon and second line (#87).
- The top bar, with its title strip (#90).
- The centred content column (#92).
- A row's buttons at its right end (#93).
- On the rest of the screen, and not part of either request: the place line with its last part in the accent colour.

### The top bar (#90)

- **Two full-width parts,** pinned to the top, from top to bottom: the title strip, then the tab row. Neither is narrower than the screen.
- **Title strip:** drawn black (`--en-surface-bar`). The title "Choose the folder with your movies" sits at the top left, at the page gutter (`--en-space-gutter`), in the heading size (`--en-text-heading`), bold, in `--en-text-strong`, with `--en-space-gap` above and below it.
- **Tab row:** the two pills side by side, centred. L1 at the left gutter, R1 at the right gutter, both centred on the pills' height.
- **The background:** the board draws the tab row one step lighter (`--en-surface-raised`). #90 follows Gaming Mode's Home instead, for the title strip and the tab row alike, as one bar: near black once pinned, frosted with a heavier shadow once the content scrolls under it. A bar with a title strip is pinned from the start.
- **Not drawn:** the bar with content scrolled under it, and the bar without a title strip.

### The content column (#92)

- Under the full-width top bar, the place line, the counts and the list sit in one centred column, about two thirds of the screen wide. The top bar and the hint bar run the full width and never use it.

### Row actions (#93)

- **Two buttons,** "Open" (Focused) and "Use folder" (Default), side by side at the focused row's right end, `--en-space-gap` apart, centred on the row's height. The first is focused when the row gets the focus; Right moves to "Use folder". The row's title and meta stay where they are on the left. No other row shows buttons.
